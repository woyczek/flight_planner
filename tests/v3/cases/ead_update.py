"""Area K - the EAD in « Mettre à jour » (SOG-0772, Q-0173 of the user: « les deux : Mettre à jour la lance, la fiche aussi »; the answers of the ergonomist and the six conditions of Sécurisation, 1 Dec 2026).

`tools/aip/ead_run.py` (the plan, the sub-phase, the stamps), `ead_take.EadSession` (ONE session created and closed by the job), `proc_ead.Session` (the requests counted by the code, the refusals of the host), `base_ead.phase` and `base/ead-plan` (the verbs), `base_state.update` (the call). The library, the documents and the sets are INVENTED; no network.

Rules covered
  * K1044 the stamp of a source (three closed keys, read as UNTRUSTED) and the file of the connection refused (24 h); K1045 the plan: decided WITHOUT any request, `no-account`, `already`, `blocked`, `over` (« {m} others will wait »), the numbers (36 requests for the eight countries, a boolean `configured`); K1046 the sub-phase: ONE session, a country that fails stops nobody, one attempt by source and by cycle, nothing taken when there is nothing to take (the library is not opened); K1047 what stops the WHOLE sub-phase (the connection refused, the host, SystemExit, the bound, the deadline, the cancellation) and what it leaves (24 h without a new connection, the rest `not-tried`); K1048 the requests counted by the code and the refusals of the host seen by the session; K1049 no request without an account, none by a route of reading or by a timer; K1050 `base/update` runs the sub-phase only with the downloads.
  * K1364 and K1365 (SOG-0825) the ONE DOOR: the gesture of a card and the reading of the procedures of an aerodrome obey the same suspension, stop, bounds and « Stop », over a made-up transport.
"""
import contextlib
import datetime
import importlib
import io
import json
import os
import re
import sys
import tempfile
import time
import types
import urllib.error
import urllib.parse
from pathlib import Path
from unittest.mock import patch

from lib import ROOT, case

TODAY = datetime.date(2026, 12, 1)
NOW = 1796122800      # 2026-12-01 11:00 UTC
SECRET = ('invented-user', 'S3cretWord-invented')
CYCLE = '2026-11-26'


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def profile(i, zone, docs, prefix=None):
    """An INVENTED profile that takes the EAD first: `docs` documents of the authority `prefix`."""
    prefix = prefix or (zone[:2].upper())
    members = {'enr32': f'{prefix}_ENR_3_2_en.pdf'} if docs == 1 else {f'doc{n}': f'{prefix}_ENR_{n}_en.pdf' for n in range(docs)}
    return {'id': i, 'zone': zone, 'intake': ['ead', 'deposit-pdf'], 'members': members, 'reader': 'x'}


def library(documents, refuse_open=False, behave=None):
    """A made-up library: the calls of `proc_ead.EadLibrary`, `s` = the session (requests counted, bound, refusal of the host)."""
    class Lib:
        made = []
        calls = []

        def __init__(self, user, password, say=print, **kw):
            self.s = types.SimpleNamespace(n=0, limit=None, blocked='', jar=types.SimpleNamespace(clear=lambda: None))
            Lib.made.append(self)

        def _count(self, k=1):
            if self.s.limit is not None and self.s.n + k > self.s.limit:
                import proc_ead
                raise proc_ead.RequestBudget('bound')
            self.s.n += k

        def open(self):
            Lib.calls.append('open')
            self._count(6)
            return not refuse_open

        def authority(self, prefix):
            Lib.calls.append('authority ' + prefix)
            self._count()
            return True

        def choose(self, kind, value):
            return value

        def search(self, name=None, all_pages=False):
            Lib.calls.append(('search', name, all_pages))
            self._count()
            if behave:
                behave(self, 'search', name)
            rows = [{'cells': [n, 'Invented'], 'links': [(n, '/doc/' + n)], 'buttons': []} for n in documents if n.lower().startswith(name.lower())]
            return {'rows': rows, 'count': len(rows)}

        def fetch(self, row):
            Lib.calls.append(('fetch', row['links'][0][0]))
            self._count()
            if behave:
                behave(self, 'fetch', row['links'][0][0])
            if self.s.blocked:      # a real session that met a 403/429 gives the page of the refusal, not the document
                return b'refused'
            return documents[row['links'][0][0]]
    return Lib


def fake_install(log=None, fail=None):
    """The `install` of `ead_run.run`: asks the SESSION for the document of the source and says what happened, as `base_upload.ead_install` does."""
    _tools()
    import base_upload

    def install(data, source, secrets, today=None, session=None):
        from aip import ead_take
        name = (log or {}).get(source)
        try:
            session.fetch_all([('enr32', name)], all_pages=False)
        except ead_take.EadError as e:
            r = base_upload.Refused('unrecognised', e.message, [], code=e.state)
            r.stop = e.stop
            raise r from None
        if fail and source in fail:
            raise base_upload.Refused('unrecognised', 'writer', [], code=fail[source])
        return {'ok': True, 'replaced': True, 'name': source}
    return install


def env(td, secrets=True, certified=True):
    """The folders of a trial; `certified`: the box « personal use » of the launcher is ticked (`data/local/personal_use.json`, as the route of the launcher writes it)."""
    data, folder = Path(td) / 'data', Path(td) / 'secrets'
    data.mkdir()
    folder.mkdir()
    if certified:
        (data / 'local').mkdir()
        (data / 'local' / 'personal_use.json').write_text('{"certified": true, "at": "2026-12-01T00:00:00Z"}\n', encoding='utf-8')
    if secrets:
        (folder / 'ead.json').write_text(json.dumps({'user': SECRET[0], 'password': SECRET[1]}), encoding='utf-8')
    return str(data), str(folder)


@case('K1044', 'EAD update (1): the stamp of a source `{ source, cycle, day }` (three closed keys) and the file of the connection refused `{ code, at }` (24 h) are written atomically and read as UNTRUSTED (bounded, never a link, the shapes checked again); a forged file says nothing',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (Sécurisation, condition 1 and 2): « une estampille locale dans data/local/, à 3 clés fermées (source, cycle, jour), lue comme non fiable ; pas de nouvelle connexion avant 24 h après un refus de connexion »')
def k1044(c):
    _tools()
    from aip import ead_run
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        ok = ead_run.write_stamp(data, 'anscr', CYCLE, '2026-12-01')
        body = json.loads((Path(data) / 'local' / 'ead' / 'anscr.json').read_text(encoding='utf-8'))
        c.eq((ok, body, ead_run.read_stamp(data, 'anscr'), ead_run.read_stamp(data, 'lps')), (True, {'source': 'anscr', 'cycle': CYCLE, 'day': '2026-12-01'}, {'source': 'anscr', 'cycle': CYCLE, 'day': '2026-12-01'}, None), 'three closed keys, read back; another source has none', what='stamp')
        refused = [ead_run.write_stamp(data, s, CYCLE, '2026-12-01') for s in ('../x', 'A', 'x', None)] + [ead_run.write_stamp(data, 'lps', 'now', '2026-12-01'), ead_run.write_stamp(data, 'lps', CYCLE, 'x')]
        c.eq((refused, sorted(os.listdir(Path(data) / 'local' / 'ead'))), ([False] * 6, ['anscr.json']), 'a source that is not an identifier and a day that is not one are written to nobody', what='refused')
        target = Path(data) / 'local' / 'ead' / 'anscr.json'
        forged = {'extra': {'source': 'anscr', 'cycle': CYCLE, 'day': '2026-12-01', 'text': 'x'}, 'other source': {'source': 'lps', 'cycle': CYCLE, 'day': '2026-12-01'}, 'cycle': {'source': 'anscr', 'cycle': '2026-13-45', 'day': '2026-12-01'},
                  'missing': {'source': 'anscr', 'cycle': CYCLE}, 'list': [1], 'text': 'x'}
        got = {}
        for name, value in forged.items():
            target.write_text(json.dumps(value), encoding='utf-8')
            got[name] = ead_run.read_stamp(data, 'anscr')
        target.write_text('{broken', encoding='utf-8')
        got['broken'] = ead_run.read_stamp(data, 'anscr')
        target.write_text(json.dumps({'source': 'anscr', 'cycle': CYCLE, 'day': '2026-12-01', 'pad': 'x' * 600}), encoding='utf-8')
        got['big'] = ead_run.read_stamp(data, 'anscr')
        c.eq(set(got.values()) == {None} and len(got), 8, 'an extra key, another source, a cycle that is not one, a missing key, a list, a text, a broken file and a file over 512 bytes: nothing', what='forged')
        # SOG-0824: a failed attempt keeps why, in a fourth closed key; the end of a gesture clears or names a PENDING one only
        read = lambda: ead_run.read_stamp(data, 'anscr')
        kept_code = lambda code: (ead_run.write_stamp(data, 'anscr', CYCLE, '2026-12-01', code), read().get('code'))
        c.eq([kept_code('host-refused'), kept_code('Not A Code!'), kept_code(None)], [(True, 'host-refused'), (True, 'failed'), (True, None)], 'the code of a failure is kept; a code of another shape is « failed »; a success has no code', what='code')
        bad = []
        for value in ('Host Refused', 7, 'x' * 61):
            target.write_text(json.dumps({'source': 'anscr', 'cycle': CYCLE, 'day': '2026-12-01', 'code': value}), encoding='utf-8')
            bad.append(read())
        c.eq(bad, [None] * 3, 'a forged code: nothing', what='forged code')
        ead_run.write_stamp(data, 'anscr', CYCLE, '2026-12-01', ead_run.PENDING)
        c.eq((ead_run.note_end(data, 'anscr', 'unread-direction'), read()['code'], ead_run.note_end(data, 'anscr', None), read()['code'], ead_run.note_end(data, 'lps', None), ead_run.read_stamp(data, 'lps')),
             (True, 'unread-direction', False, 'unread-direction', False, None), 'the end names a pending attempt once; a stamp that is not pending is not touched, none is created', what='note end')
        ead_run.write_stamp(data, 'anscr', CYCLE, '2026-12-01', ead_run.PENDING)
        c.eq((ead_run.note_end(data, 'anscr', None), read()), (True, {'source': 'anscr', 'cycle': CYCLE, 'day': '2026-12-01'}), 'a success clears it', what='cleared')
        c.eq((ead_run.read_block(data, NOW), ead_run.write_block(data, 'library-unavailable', NOW), ead_run.read_block(data, NOW + 3600), ead_run.read_block(data, NOW + 24 * 3600 - 1), ead_run.read_block(data, NOW + 24 * 3600)),
             (0, True, 24 * 3600 - 3600, 1, 0), 'a connection refused forbids a new connection for 24 h, then it is free', what='24 h')
        c.eq((ead_run.write_block(data, 'budget', NOW), ead_run.write_block(data, 'x', NOW)), (False, False), 'only the refusals of the connection and of the host are kept (the closed codes)', what='codes')
        (Path(data) / 'local' / 'ead' / 'connection.json').write_text(json.dumps({'code': 'host-refused', 'at': 'yesterday'}), encoding='utf-8')
        c.eq(ead_run.read_block(data, NOW), 0, 'a forged file forbids nothing (and never raises)', what='forged block')


@case('K1045', 'EAD update (2): the plan is decided WITHOUT any request — no account (`no-account`), a source already read for the cycle in force (`already`), a connection refused less than 24 h ago (`blocked`), the documents above the bound of the update (`over`: « {m} others will wait ») — and says the numbers before the launch: the eight countries are 11 documents, 36 requests, at least 36 seconds, ONE connection; `configured` is a boolean',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (the ergonomist, 1 Dec 2026): « le plan dit AVANT : le nombre de documents et de zones, une connexion, une durée minimale, ce qui dépasse, et déjà lu pour l\'édition en vigueur » ; Sécurisation (1, 4): « le plan se décide SANS requête ; plafond de 16 documents »')
def k1045(c):
    _tools()
    from aip import ead_run, sources
    real = sources.load()
    zones = {p['zone'] for p in ead_run.candidates(real, {p['zone'] for p in real.values()})}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        os.makedirs(os.path.join(data, 'local'))
        Path(data, 'local', 'personal_use.json').write_text('{"certified": true, "at": "2026-12-01T00:00:00Z"}\n', encoding='utf-8')      # the box « personal use » is ticked: the states below are those of the plan WITHOUT the licence rule (K1055)
        p = ead_run.plan(data, zones, True, TODAY, NOW, real)
        c.eq((sorted(zones), p['documents'], p['zones'], p['requests'], p['seconds'], p['over'], {r['state'] for r in p['sources']}, p['configured'], p['current']),
             (['at', 'be', 'ch', 'cz', 'dk', 'hu', 'it', 'lt', 'sk'], 16, 9, 47, 47, 0, {'to-read'}, True, CYCLE), 'the nine countries: 16 documents (7 ENR 3.2, the 4 of Lithuania and the 5 of Hungary: the bound of an update is reached, nothing waits), 47 requests (6 + 9 authorities + 2 by document), at least 47 seconds', what='the real profiles')
        q = ead_run.plan(data, zones, False, TODAY, NOW, real)
        c.eq(({r['state'] for r in q['sources']}, q['documents'], q['requests'], q['configured']), ({'no-account'}, 0, 0, False), 'no account: nothing to read, no request, `configured` false', what='no account')
        only = ead_run.plan(data, {'cz'}, True, TODAY, NOW, real)
        c.eq(([r['source'] for r in only['sources']], only['documents'], only['requests']), (['anscr'], 1, 9), '« Mettre à jour ce pays »: only the sources of the zone asked (6 + 1 + 2)', what='one country')
        ead_run.write_stamp(data, 'anscr', CYCLE, '2026-12-01')
        stamped = ead_run.plan(data, {'cz', 'sk'}, True, TODAY, NOW, real)
        c.eq(({r['source']: r['state'] for r in stamped['sources']}, stamped['documents']), ({'anscr': 'already', 'lps': 'to-read'}, 1), 'a source with a stamp of the cycle in force is « already read » and costs nothing', what='already')
        ead_run.write_stamp(data, 'anscr', CYCLE, '2026-12-01', 'document-unavailable-or-invalid')
        failed = ead_run.plan(data, {'cz'}, True, TODAY, NOW, real)
        c.eq(([(r['state'], r.get('code')) for r in failed['sources']], failed['documents'], failed['requests']), ([('unread', 'document-unavailable-or-invalid')], 0, 0),
             'SOG-0824: a stamp of a FAILED attempt is never « already read »: `unread` with why, and it costs nothing (the attempt of the cycle is used)', what='unread')
        ead_run.write_stamp(data, 'anscr', '2026-10-29', '2026-11-05')
        c.eq({r['source']: r['state'] for r in ead_run.plan(data, {'cz'}, True, TODAY, NOW, real)['sources']}, {'anscr': 'to-read'}, 'a stamp of another cycle does not hold: the next cycle takes it again', what='old stamp')
        sets_folder = Path(data) / 'sia' / 'zones' / 'sk'
        sets_folder.mkdir(parents=True)
        (sets_folder / 'lps_sk_enr_20261126_20261201.geojson').write_text('{}', encoding='utf-8')
        c.eq({r['source']: r['state'] for r in ead_run.plan(data, {'sk'}, True, TODAY, NOW, real)['sources']}, {'lps': 'already'}, 'a set in force of the cycle in force (taken by hand or by the EAD) also says « already read »', what='set in force')
        ead_run.write_block(data, 'host-refused', NOW - 3600)
        b = ead_run.plan(data, {'cz', 'it'}, True, TODAY, NOW, real)
        c.eq(({r['source']: r['state'] for r in b['sources']}, b['documents'], b['blockedSeconds'] > 0), ({'anscr': 'blocked', 'enav': 'blocked'}, 0, True), 'a connection refused less than 24 h ago: nothing is attempted, the plan says it', what='blocked')
    synthetic = {f'p{i}': profile(f'p{i}', f'z{i}', 6, prefix=f'A{chr(65 + i)}') for i in range(4)}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        o = ead_run.plan(data, {f'z{i}' for i in range(4)}, True, TODAY, NOW, synthetic)
        c.eq(({r['source']: r['state'] for r in o['sources']}, o['documents'], o['over'], o['overSources']), ({'p0': 'to-read', 'p1': 'to-read', 'p2': 'over', 'p3': 'over'}, 12, 12, ['p2', 'p3']), 'above 16 documents the rest waits for the next update, said BEFORE the launch (never silent)', what='over')


@case('K1046', 'EAD update (3): ONE session (the library is created once, the secret read once) for all the countries; a document that the library does not have, or that the writer refuses, stops nobody; each source attempted consumes its attempt of the cycle (a second update takes nothing and does not open the library); nothing to take: the library is NOT opened',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (Sécurisation 1, 3, 5): « au plus UNE tentative par source et par cycle ; la bibliothèque n\'est pas ouverte s\'il n\'y a rien à prendre ; chaque source a son try ; une session »')
def k1046(c):
    _tools()
    from aip import ead_run
    names = {'p0': 'AA_ENR_3_2_en.pdf', 'p1': 'AB_ENR_3_2_en.pdf', 'p2': 'AC_ENR_3_2_en.pdf', 'p3': 'AD_ENR_3_2_en.pdf'}
    profiles = {k: profile(k, 'z' + k[1], 1, prefix=v[:2]) for k, v in names.items()}
    docs = {n: b'%PDF-1.4 invented ' + n.encode() for n in names.values() if n != 'AB_ENR_3_2_en.pdf'}      # AB is absent from the library
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td)
        Lib = library(docs)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            out = ead_run.run(data, {'z0', 'z1', 'z2', 'z3'}, secrets, TODAY, NOW, Lib, install=fake_install(names, fail={'p2': 'unread-direction'}), profiles=profiles)
        states = {r['source']: (r['state'], r.get('code')) for r in out['results']}
        c.eq((len(Lib.made), states, out['stopped'], out['requests']),
             (1, {'p0': ('read', None), 'p1': ('failed', 'missing-or-ambiguous-documents'), 'p2': ('failed', 'unread-direction'), 'p3': ('read', None)}, '', 6 + 4 + 2 * 3 + 1),
             'ONE library for the four countries; the absent document and the refusal of the writer stop nobody; the requests are counted', what='one session')
        c.eq(sorted(s for s in ('p0', 'p1', 'p2', 'p3') if ead_run.read_stamp(data, s)), ['p0', 'p1', 'p2', 'p3'], 'a success, a failure and a refusal of the writer each consume the attempt of the cycle', what='stamps')
        Lib2 = library(docs)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            again = ead_run.run(data, {'z0', 'z1', 'z2', 'z3'}, secrets, TODAY, NOW + 60, Lib2, install=fake_install(names), profiles=profiles)
        c.eq((len(Lib2.made), {r['source']: (r['state'], r.get('code'), r.get('previous')) for r in again['results']}, again['requests']),
             (0, {'p0': ('already', None, None), 'p1': ('not-tried', 'attempt-failed', 'missing-or-ambiguous-documents'), 'p2': ('not-tried', 'attempt-failed', 'unread-direction'), 'p3': ('already', None, None)}, 0),
             'a second update takes NOTHING and does not open the library (the plan said so before); SOG-0824: a failed source is not said « already read »', what='nothing to take')
        c.eq([x for x in Lib.calls if isinstance(x, tuple) and x[0] == 'search'] and {x[2] for x in Lib.calls if isinstance(x, tuple) and x[0] == 'search'}, {False}, 'a search of an update is ONE page (no `all_pages`)', what='one page')


@case('K1047', 'EAD update (4): what stops the WHOLE sub-phase — the connection refused (nothing else is tried, 24 h without a new connection by an update), a refusal of the HOST in the middle (the rest is `not-tried`, never retried, 24 h), a SystemExit of the library, the bound of requests, the deadline, the cancellation — and what a refusal of one country leaves untouched',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (the ergonomist and Sécurisation 2, 4, 5): « un refus de l\'HÔTE arrête TOUTE la sous-phase, le reste est non tenté ; jamais de second essai ; 24 h ; SystemExit arrête tout ; la borne ; l\'échéance et l\'annulation entre documents »')
def k1047(c):
    _tools()
    from aip import ead_run
    names = {'p0': 'AA_ENR_3_2_en.pdf', 'p1': 'AB_ENR_3_2_en.pdf', 'p2': 'AC_ENR_3_2_en.pdf'}
    profiles = {k: profile(k, 'z' + k[1], 1, prefix=v[:2]) for k, v in names.items()}
    docs = {n: b'%PDF-1.4 invented ' + n.encode() for n in names.values()}
    zones = {'z0', 'z1', 'z2'}

    def go(td, Lib, **kw):
        data, secrets = env(td) if not Path(td, 'data').exists() else (str(Path(td) / 'data'), str(Path(td) / 'secrets'))
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            return data, ead_run.run(data, zones, secrets, TODAY, kw.pop('now', NOW), Lib, install=kw.pop('install', None) or fake_install(names), profiles=profiles, **kw)
    # the connection is refused
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, out = go(td, library(docs, refuse_open=True))
        c.eq((out['stopped'], [(r['state'], r['code']) for r in out['results']], ead_run.read_block(data, NOW)), ('library-unavailable', [('not-tried', 'library-unavailable')] * 3, 24 * 3600), 'the connection is refused: nothing is tried, no second attempt, a new connection is forbidden for 24 h', what='connection refused')
        Lib = library(docs)
        data, soon = go(td, Lib, now=NOW + 3600)
        c.eq((len(Lib.made), {r['code'] for r in soon['results']}), (0, {'connection-refused-recently'}), 'an hour later: no connection at all (the plan says it)', what='blocked')
        data, later = go(td, Lib, now=NOW + 24 * 3600 + 5)
        c.eq((len(Lib.made), {r['state'] for r in later['results']}), (1, {'read'}), 'after 24 h the update may open the library again', what='free again')
    # a refusal of the host in the middle
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        def refuse(lib, kind, name):
            if kind == 'fetch' and name == 'AB_ENR_3_2_en.pdf':
                lib.s.blocked = '429'
        Lib = library(docs, behave=refuse)
        data, out = go(td, Lib)
        c.eq(({r['source']: (r['state'], r.get('code')) for r in out['results']}, out['stopped'], ead_run.read_block(data, NOW) > 0, len([x for x in Lib.calls if isinstance(x, tuple) and x[0] == 'fetch'])),
             ({'p0': ('read', None), 'p1': ('failed', 'host-refused'), 'p2': ('not-tried', 'host-refused')}, 'host-refused', True, 2), 'a 429 in the middle: the country that met it is failed, the rest is NOT TRIED and never retried, 24 h without a new connection', what='host')
    # SystemExit of the library, the bound
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        def leave(lib, kind, name):
            if kind == 'search' and name.startswith('AB'):
                raise SystemExit('address outside the EAD refused')
        data, out = go(td, library(docs, behave=leave))
        c.eq(({r['source']: r['state'] for r in out['results']}, out['stopped'], ead_run.read_block(data, NOW)), ({'p0': 'read', 'p1': 'failed', 'p2': 'not-tried'}, 'outside-ead', 24 * 3600), 'a SystemExit of the library stops the whole sub-phase (the rest not tried) and, as a refusal of the host, forbids a new connection for 24 h (Sécurisation, 1 Dec 2026)', what='SystemExit')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, out = go(td, library(docs), budget=6 + 1 + 2 + 1)
        c.eq(({r['source']: r['state'] for r in out['results']}, out['stopped']), ({'p0': 'read', 'p1': 'failed', 'p2': 'not-tried'}, 'budget'), 'the bound of requests, counted by the code, stops the sub-phase: the rest is not tried, never silent', what='bound')
    # the deadline and the cancellation, between documents
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        ticks = iter([0, 0, 400, 400, 400])
        data, out = go(td, library(docs), clock=lambda: next(ticks))
        c.eq(({r['source']: r['state'] for r in out['results']}, out['stopped']), ({'p0': 'read', 'p1': 'not-tried', 'p2': 'not-tried'}, 'deadline'), 'above 5 minutes the sub-phase stops BETWEEN two documents: the rest is « to take again », never silent', what='deadline')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        installed, take = [], fake_install(names)

        def then_stop(data, source, secrets, today=None, session=None):
            got = take(data, source, secrets, today=today, session=session)
            installed.append(source)
            return got
        Lib = library(docs)
        data, out = go(td, Lib, install=then_stop, cancelled=lambda: bool(installed))
        c.eq(({r['source']: r['state'] for r in out['results']}, out['stopped'], installed, [x[1] for x in Lib.calls if isinstance(x, tuple) and x[0] == 'fetch'], ead_run.read_block(data, NOW)),
             ({'p0': 'read', 'p1': 'not-tried', 'p2': 'not-tried'}, 'cancelled', ['p0'], ['AA_ENR_3_2_en.pdf'], 0), 'the cancellation is looked at between two sources: « Stop » once the first country is installed, the others are not tried, nothing more is asked of them and nothing is suspended', what='cancelled')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        stop = []
        Lib = library(docs, behave=lambda lib, kind, name: stop.append(1) if kind == 'fetch' and name.startswith('AB') else None)
        data, out = go(td, Lib, cancelled=lambda: bool(stop))
        c.eq(({r['source']: r['state'] for r in out['results']}, out['stopped'], ead_run.read_block(data, NOW)), ({'p0': 'read', 'p1': 'failed', 'p2': 'not-tried'}, 'cancelled', 0), '« Stop » while the second country is read: it is not installed, the rest is not tried, and a « Stop » suspends nothing', what='cancelled during')


@case('K1048', 'EAD update (5): the requests are COUNTED by the code (`proc_ead.Session`: one by call, a hard bound that raises `RequestBudget`, the refusals of the host — 403, 429, a protection page behind a 5xx — seen and kept), the session of an update has the bound of 60, and the session is closed (the secret and the cookies dropped) whatever happens',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (Sécurisation 3, 4): « un compteur de requêtes avec une borne dure (≈ 60, 36 attendues) ; la session est créée et fermée dans le travail ; MIN_DELAY 1 s inchangé »')
def k1048(c):
    _tools()
    import proc_ead
    from aip import ead_take
    s = proc_ead.Session(['u', 'p'])
    seen = []

    class Reply:
        status = 200

        def __init__(self, code=200, body=b'ok'):
            self.status, self.body = code, body

        def read(self):
            return self.body

        def geturl(self):
            return proc_ead.HOST + '/x'

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    queue = [Reply(), Reply(), Reply()]
    s.op = types.SimpleNamespace(open=lambda req, timeout=60: queue.pop(0))
    s.limit = 2
    out = [s.call(proc_ead.HOST + '/a')[0], s.call(proc_ead.HOST + '/b')[0]]
    try:
        s.call(proc_ead.HOST + '/c')
        third = 'asked'
    except proc_ead.RequestBudget:
        third = 'refused'
    c.eq((out, third, s.n, len(queue)), ([200, 200], 'refused', 2, 1), 'the third request is refused BEFORE it leaves, the counter says two', what='bound')
    import urllib.error
    import io
    for code, body, blocked in ((403, b'forbidden', '403'), (429, b'slow down', '429'), (503, b'<html>Just a moment... Cloudflare</html>', '503'), (503, b'maintenance', ''), (404, b'not found', '')):
        t = proc_ead.Session(['u', 'p'])

        def refuse(req, timeout=60, code=code, body=body):
            raise urllib.error.HTTPError(proc_ead.HOST + '/x', code, 'x', {}, io.BytesIO(body))
        t.op = types.SimpleNamespace(open=refuse)
        t.call(proc_ead.HOST + '/x')
        seen.append((code, t.blocked))
    c.eq(seen, [(403, '403'), (429, '429'), (503, '503'), (503, ''), (404, '')], 'a 403, a 429 and a protection page behind a 5xx are refusals of the HOST; a plain 5xx or a 404 is not', what='host refusals')
    Lib = library({'AA_ENR_3_2_en.pdf': b'%PDF-1.4 x'})
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            with ead_take.EadSession(secrets, Lib, data=data) as session:
                limit, user = Lib.made[0].s.limit, session.user
                session.fetch('AA_ENR_3_2_en.pdf')
        c.eq((limit, ead_take.BUDGET, user, session.user, session.password, session.lib, session.requests), (60, 60, SECRET[0], '', '', None, 6 + 1 + 2), 'the session of an update is bounded to 60 requests; at its end the secret and the library are dropped', what='session')
    c.eq(ead_take.__dict__['BUDGET'] >= 47, True, 'the bound is above the 47 requests that the nine countries expect', what='47')


@case('K1049', 'EAD update (6): NO request without an account, none by a route of reading or by a timer — the sub-phase is started by `base_state.update` only (a job that the pilot started), `base/ead-plan` is a read and never opens the library, the other verbs of reading do not know the EAD, the launcher has no timer that starts it, and nobody but `proc_ead` and the door (`ead_take`) makes the library (SOG-0825)',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (Sécurisation 6, the ergonomist): « jamais de requête EAD sans une mise à jour lancée par le pilote : ouvrir une fiche ou la carte ne fait rien ; sans compte, AUCUNE requête (cas statique) ; aucun déclenchement par une route de lecture ni par un minuteur (comme K769) »')
def k1049(c):
    _tools()
    import regen_jobs
    from aip import ead_run
    Lib = library({})
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td, secrets=False)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            out = ead_run.run(data, {'cz', 'sk', 'it'}, secrets, TODAY, NOW, Lib)
            nothing = ead_run.run(data, {'cz'}, '', TODAY, NOW, Lib)
        c.eq((len(Lib.made), {r['state'] for r in out['results']}, {r['code'] for r in out['results']}, nothing['plan']['configured'], os.path.exists(Path(data) / 'local' / 'ead')), (0, {'not-tried'}, {'no-credentials'}, False, False),
             'no account (no file, no variable, or no folder of secrets): no library, no request, no file written, the cause said', what='no account')
    c.eq((regen_jobs.ead_configured(''), regen_jobs.ead_configured(None)), (False, False), '`configured` is a boolean (false without a folder of secrets)', what='boolean')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            yes, no = regen_jobs.ead_configured(secrets), regen_jobs.ead_configured(str(Path(td) / 'nowhere'))
        c.eq((yes, no, type(yes), type(no)), (True, False, bool, bool), 'an account declared: true; none: false; never a value of the secret', what='configured')
    c.eq((('base', 'ead-plan') in regen_jobs.READ_ONLY, ('base', 'ead-plan') in regen_jobs.PARALLEL, ('base', 'ead') in regen_jobs.READ_ONLY, ('base', 'ead') in regen_jobs.PARALLEL, ('base', 'update') in regen_jobs.READ_ONLY), (True, True, False, False, False),
         'the plan is a read that goes beside a job that writes; the gesture and the update are WRITES', what='verbs')
    names = ('ead_run', 'ead_install', 'ead_take', 'EadSession', 'proc_ead')
    users = {}
    for path in sorted((ROOT / 'tools').rglob('*.py')):
        if '__pycache__' in path.parts or 'report-vfr' in path.parts:
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        hit = [n for n in ('ead_run.run', 'ead_install(', 'EadSession(', 'read_aerodrome(', 'EadLibrary(') if n in text and (n != 'read_aerodrome(' or 'ead_take' in text)]
        if hit:
            users[str(path.relative_to(ROOT)).replace(chr(92), '/')] = hit
    allowed = {'tools/aip/ead_run.py': ['EadSession('], 'tools/aip/ead_take.py': ['EadSession(', 'read_aerodrome(', 'EadLibrary('], 'tools/proc_ead.py': ['EadLibrary('], 'tools/base_upload.py': ['ead_install('], 'tools/regen/base_ead.py': ['ead_install(', 'ead_run.run'], 'tools/regen/proc.py': ['read_aerodrome(']}
    c.eq({k: v for k, v in users.items() if k not in allowed or any(x not in allowed[k] for x in v)}, {}, 'only the sub-phase (`base_ead.phase`, called by `base_state.update`), the gesture of the card (`base/ead`) and the library of the session name the taking: no other tool, no verb of reading, no route; and no other file than `proc_ead` and the door makes the library (`EadLibrary(`): no door beside the door', what='who takes')
    update = (ROOT / 'tools' / 'regen' / 'base_state.py').read_text(encoding='utf-8')
    launcher = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.eq((update.count("E.phase(job, args, ctx)"), 'ead_run' in launcher or 'base_ead' in launcher, 'Timer(' in update or 'threading' in update), (1, False, False), 'the sub-phase is called ONCE, by `update`; the launcher does not name it and there is no timer in `update`', what='by update only')
    cycle = (ROOT / 'tools' / 'regen' / 'base_cycle.py').read_text(encoding='utf-8')
    c.eq(any(w in cycle for w in ('ead_take', 'ead_run', 'EadSession', 'ead_install')), False, 'the list of the cycles (a read that the page opens) does not know the taking', what='base/cycle')


@case('K1050', 'EAD update (7): `base/update` runs the sub-phase with the downloads only, once, and gives the answer BY COUNTRY under `ead` — a country read, a country failed, one not tried — while the rest of the update (the zones, the build) goes on; without the downloads (`fetch: false`) the EAD is not asked',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (the ergonomist): « un refus ne bloque pas les autres pays ; le résultat le dit par pays » ; Q-0173: « Mettre à jour la lance »')
def k1050(c):
    _tools()
    import regen_jobs
    failed = [] if ('base', 'update') in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    c.ok(failed == [] and ('base', 'update') in regen_jobs.REGISTRY, str(failed), 'the launcher loads the verbs')
    fn, check = regen_jobs.REGISTRY[('base', 'update')]

    class Job:
        data = {}
        logs = []

        def step(self, *a):
            pass

        def log(self, *a):
            Job.logs.append(' '.join(map(str, a)))

        def cancelled(self):
            return False
    docs = {'LK_ENR_3_2_en.pdf': b'%PDF-1.4 invented LK'}      # the Czech document is there, the Slovak one is not
    Lib = library(docs)
    real_fetch, real_check = regen_jobs.REGISTRY[('base', 'fetch')]
    quiet = types.FunctionType((lambda job, a, ctx: {'ok': True}).__code__, real_fetch.__globals__)      # the downloads do nothing here (no network): the names of the module stay those of base/fetch
    stub = {('base', 'fetch'): (quiet, real_check)}
    for fetch in (True, False):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td)
            ctx = {'data': data, 'today': TODAY, 'secrets': secrets, 'downloads': lambda: [], 'ead_library': Lib, 'build': lambda job, a, ctx: {'ok': True, 'built': [], 'failed': []}}
            args = check({'zones': ['cz', 'sk'], 'personal': [], 'fetch': fetch}) if True else None
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}), patch.dict(regen_jobs.REGISTRY, stub), patch('base_upload.ead_install', new=fake_install({'anscr': 'LK_ENR_3_2_en.pdf', 'lps': 'LZ_ENR_3_2_en.pdf'})):
                res = fn(Job(), args, ctx)
            if fetch:
                by = {r['source']: (r['state'], r.get('code')) for r in res['ead']['results']}
                c.eq((by, res['ead']['stopped'], len(Lib.made)), ({'anscr': ('read', None), 'lps': ('failed', 'missing-or-ambiguous-documents')}, '', 1), 'the update says, country by country, what the EAD gave; the Slovak document is absent and stops nobody; ONE library', what='with the downloads')
            else:
                c.eq(('ead' in res, len(Lib.made)), (False, 1), 'without the downloads the sub-phase does not run (no new library)', what='without the downloads')


@case('K2351', 'EAD update (K1050 follows): `base/update { ead: false }` contacts NO host that needs an account — the sub-phase of the EAD is not called (no library made, no plan, no `ead` in the answer) although the credentials are there — while the downloads of the sources WITHOUT an account and the build go on as before; the default and `ead: true` call it once (the spy sees it); a value that is not a boolean is a 400 (`bad-field`, field `ead`), a key outside the closed list is `unknown-field`',
      'K', static=True, tags=('ead-update',),
      rule='the ergonomist (21 Dec 2026, through the relay): « le terrain habituel et les pays proposés ne prennent QUE le sans-compte : jamais l\'EAD, identifiants posés ou non » ; « Mettre à jour ma base » garde sa règle (l\'EAD est contacté s\'il y a des identifiants)')
def k2351(c):
    _tools()
    import regen_jobs
    failed = [] if ('base', 'update') in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    c.ok(failed == [] and ('base', 'update') in regen_jobs.REGISTRY, str(failed), 'the launcher loads the verbs')
    fn, check = regen_jobs.REGISTRY[('base', 'update')]

    class Job:
        data = {}

        def step(self, *a):
            pass

        def log(self, *a):
            pass

        def cancelled(self):
            return False
    real_fetch, real_check = regen_jobs.REGISTRY[('base', 'fetch')]
    quiet = types.FunctionType((lambda job, a, ctx: {'ok': True}).__code__, real_fetch.__globals__)      # the downloads do nothing here (no network)
    stub = {('base', 'fetch'): (quiet, real_check)}
    seen = {}
    for label, extra in (('default', {}), ('ead true', {'ead': True}), ('ead false', {'ead': False})):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td)
            Lib = library({'LK_ENR_3_2_en.pdf': b'%PDF-1.4 invented LK'})
            built = []
            ctx = {'data': data, 'today': TODAY, 'secrets': secrets, 'downloads': lambda: [], 'ead_library': Lib, 'build': lambda job, a, ctx: built.append(a) or {'ok': True, 'built': [], 'failed': []}}
            args = check({'zones': ['cz', 'sk'], 'personal': [], 'fetch': True, **extra})
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}), patch.dict(regen_jobs.REGISTRY, stub), patch('base_upload.ead_install', new=fake_install({'anscr': 'LK_ENR_3_2_en.pdf', 'lps': 'LZ_ENR_3_2_en.pdf'})):
                res = fn(Job(), args, ctx)
            seen[label] = (len(Lib.made), 'ead' in res, res.get('ok'))
    c.eq(seen, {'default': (1, True, True), 'ead true': (1, True, True), 'ead false': (0, False, True)},
         'with the credentials set, the default and `ead: true` open the library once (the spy sees it) and answer under `ead`; `ead: false` opens NO library and answers without `ead`, the rest of the update (status, build) is the same', what='spy')
    c.eq([check({'zones': ['cz'], 'ead': v}) is None for v in ('x', 1, 0, None, 'false', [])], [True] * 6, 'a value that is not a boolean is refused at the check (400)', what='check')
    c.eq(check({'zones': ['cz'], 'ead': False})['ead'], False, 'the checked arguments carry `ead: false`', what='kept')
    from regen import base_state
    why = base_state.explain('update')
    c.eq([why({'zones': ['cz'], 'ead': 'x'}).get('field'), why({'zones': ['cz'], 'ead': 'x'}).get('reason'), why({'zones': ['cz'], 'ead': False}), why({'zones': ['cz'], 'eadd': False}).get('reason')],
         ['ead', 'bad-field', None, 'unknown-field'], 'the refusal says the field and its reason; `ead: false` is not refused; a key outside the list is `unknown-field`', what='explain')


@case('K2355', '`base/hosts { zones, personal?, ead? }` says, for each zone, the sites that « Mettre à jour » would contact — a READ (no network, nothing written, no library opened): the sources of `base/fetch` (a licence source only when declared), the EAD host only with `ead` true, an account declared and a source of the zone that takes the EAD first; the tables are `net_hosts`\'s (every download source has a site)',
      'K', static=True, tags=('ead-update',),
      rule='the ergonomist (21 Dec 2026, through the relay): the page says WHICH sites an update contacts before it does (« ce que vous allez contacter »), from the launcher, never from a copy; Sécurisation: a read, closed arguments, no network')
def k2355(c):
    _tools()
    import socket
    import regen_jobs
    failed = [] if ('base', 'hosts') in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    c.ok(failed == [] and ('base', 'hosts') in regen_jobs.REGISTRY, str(failed), 'the launcher loads the verbs')
    fn, check = regen_jobs.REGISTRY[('base', 'hosts')]
    c.ok(('base', 'hosts') in regen_jobs.READ_ONLY and ('base', 'hosts') in regen_jobs.PARALLEL, 'a read: it goes beside a job that writes, like base/status', 'read only and parallel')
    import net_hosts
    from regen import base_sources
    import aero_cycles
    held = lambda s: 'fetch' not in (aero_cycles.PROFILES.get(s) or {}).get('intake', ['fetch'])      # a profile that is only a deposit (NAV Portugal: a zip, an ISO or a folder taken by hand) contacts no site
    missing = [s for s, v in base_sources.SOURCES.items() if v['kind'] == 'download' and not held(s) and not net_hosts.BASE_SOURCES.get(s) and not (aero_cycles.PROFILES.get(s) or {}).get('host')]
    c.eq(missing, [], 'every download source of base/fetch that goes to the network has a site, in `net_hosts.BASE_SOURCES` or as the host of its publisher profile (a source without one would be contacted unsaid)', what='every source has a site')

    class Lib:
        made = 0

        def __call__(self, *a, **k):
            Lib.made += 1
            raise AssertionError('the library must not be opened')

    def tree(top):
        return sorted(str(p.relative_to(top)) for p in Path(top).rglob('*'))

    def ask(args, td, secrets=True):
        data, folder = env(td, secrets=secrets)
        before = tree(td)
        with patch.object(socket.socket, 'connect', side_effect=AssertionError('no network')), patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            out = fn(None, check(args), {'data': data, 'secrets': folder if secrets else None, 'ead_library': Lib()})
        return out, before == tree(td)
    zones = ['fr', 'cz', 'us', 'nat', 'es', 'is', 'lv']
    rows = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        out, same = ask({'zones': zones}, td)
        rows['default'] = ({z: v for z, v in out['zones'].items() if z in ('fr', 'cz', 'es', 'is', 'lv')}, out['hosts'], same)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        out, same = ask({'zones': zones, 'ead': False, 'personal': ['enaire', 'avians', 'lgs']}, td)
        rows['personal'] = ({z: v for z, v in out['zones'].items() if z in ('cz', 'es', 'is', 'lv')}, out['hosts'], same)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        out, same = ask({'zones': ['cz']}, td, secrets=False)
        rows['no account'] = (out['zones'], out['hosts'], same)
    openaip, sia, ead = 's3.openaip.net', 'www.sia.aviation-civile.gouv.fr', 'www.ead.eurocontrol.int'
    c.eq(rows['default'][0], {'fr': {'hosts': [openaip, sia], 'ead': False}, 'cz': {'hosts': [openaip, ead], 'ead': True}, 'es': {'hosts': [openaip], 'ead': False}, 'is': {'hosts': [openaip], 'ead': False}, 'lv': {'hosts': [openaip], 'ead': False}},
         'by default (an account declared): France says the SIA site and openAIP; a zone that takes the EAD first says the EAD host; a licence source (ENAIRE, Avians, LGS) is not said while it is not declared', what='default')
    c.eq(rows['personal'][0], {'cz': {'hosts': [openaip], 'ead': False}, 'es': {'hosts': ['aip.enaire.es', openaip], 'ead': False}, 'is': {'hosts': ['eaip.avians.is', 'eaip.isavia.is', openaip], 'ead': False}, 'lv': {'hosts': ['ais.lgs.lv', openaip], 'ead': False}},
         '`ead: false`: no EAD host (account declared or not); a licence source declared in `personal` says its publisher sites, from its profile', what='ead false and personal')
    c.eq([rows['no account'][0], ead in rows['default'][1], ead in rows['personal'][1], rows['no account'][1]], [{'cz': {'hosts': [openaip], 'ead': False}}, True, False, [openaip]], 'without an account declared the EAD host is not said, whatever `ead`; the union lists each host once, sorted', what='no account and union')
    c.eq([rows['default'][2], rows['personal'][2], rows['no account'][2], Lib.made], [True, True, True, 0], 'nothing is written (the folder tree is the same), no library is opened, no socket connects', what='a read')
    c.eq([check(a) is None for a in ({}, {'zones': []}, {'zones': ['zz']}, {'zones': ['cz'], 'ead': 'x'}, {'zones': ['cz'], 'fetch': True}, {'zones': ['cz'], 'personal': 'x'}, 'cz')], [True] * 7, 'closed arguments: zones (known, 1 to 60), personal, ead (a boolean) and nothing else — `fetch` is not a field here', what='check')
    from regen import base_state
    why = base_state.explain('hosts')
    c.eq([why({'zones': ['cz'], 'ead': 'x'}).get('field'), why({'zones': ['cz'], 'fetch': True}).get('reason'), why({'zones': ['cz'], 'ead': False})], ['ead', 'unknown-field', None], 'the refusal names the field and its reason', what='explain')


@case('K1052', 'EAD update (8): whatever the attempt of a source does — even an exception that is no refusal (the disk) — the attempt of the cycle is consumed (the stamp is written in a `finally`): the source is not tried again by the next update; the sub-phase stops and the rest is not tried',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (Sécurisation, remark (a), 1 Dec 2026): « dans ead_run.run, seule Refused est estampillée par source : une autre exception de install arrête la sous-phase SANS estampille, et la source serait retentée à la mise à jour suivante ; l\'estampille dans un finally »')
def k1052(c):
    _tools()
    from aip import ead_run
    names = {'p0': 'AA_ENR_3_2_en.pdf', 'p1': 'AB_ENR_3_2_en.pdf', 'p2': 'AC_ENR_3_2_en.pdf'}
    profiles = {k: profile(k, 'z' + k[1], 1, prefix=v[:2]) for k, v in names.items()}
    docs = {n: b'%PDF-1.4 invented ' + n.encode() for n in names.values()}
    good = fake_install(names)

    def disk(data, source, secrets, today=None, session=None):
        if source == 'p1':
            raise OSError('disk full ' + SECRET[1])
        return good(data, source, secrets, today=today, session=session)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td)
        Lib = library(docs)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            out = ead_run.run(data, {'z0', 'z1', 'z2'}, secrets, TODAY, NOW, Lib, install=disk, profiles=profiles)
        by = {r['source']: (r['state'], r.get('code')) for r in out['results']}
        c.eq((by, out['stopped'], sorted(s for s in names if ead_run.read_stamp(data, s))), ({'p0': ('read', None), 'p1': ('failed', 'failed'), 'p2': ('not-tried', 'failed')}, 'failed', ['p0', 'p1']),
             'the source that met the exception is failed AND stamped; the sub-phase stops; the source not tried has no stamp', what='exception')
        c.eq(SECRET[1] in json.dumps(out), False, 'the secret is nowhere in the answer (the exception is named by its type only)', what='no secret')
        Lib2 = library(docs)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            again = ead_run.run(data, {'z0', 'z1', 'z2'}, secrets, TODAY, NOW + 60, Lib2, install=good, profiles=profiles)
        c.eq(({r['source']: r['state'] for r in again['results']}, [x for x in Lib2.calls if isinstance(x, tuple) and x[0] == 'fetch']), ({'p0': 'already', 'p1': 'not-tried', 'p2': 'read'}, [('fetch', 'AC_ENR_3_2_en.pdf')]),
             'the next update does not try the failed source again; it takes the one that was not tried', what='next update')


@case('K1053', 'EAD update (9): a SystemExit of the library (an address or a redirect outside the EAD), at the opening or in the middle, is stamped `outside-ead` and forbids a new connection for 24 h like a refusal of the host: the next update opens NO session',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (Sécurisation, remark (b), 1 Dec 2026): « un arrêt par SystemExit (hors refus de l\'hôte) n\'écrit pas connection.json, et la mise à jour suivante rouvrirait une session tout de suite ; le même blocage de 24 h »')
def k1053(c):
    _tools()
    from aip import ead_run
    names = {'p0': 'AA_ENR_3_2_en.pdf', 'p1': 'AB_ENR_3_2_en.pdf'}
    profiles = {k: profile(k, 'z' + k[1], 1, prefix=v[:2]) for k, v in names.items()}
    docs = {n: b'%PDF-1.4 invented ' + n.encode() for n in names.values()}

    def at_open(lib, kind, name):
        raise SystemExit('redirect outside the EAD')

    class Opening(library(docs)):
        def open(self):
            raise SystemExit('address outside the EAD')
    for label, Lib in (('at the opening', Opening), ('in the middle', library(docs, behave=lambda lib, kind, name: at_open(lib, kind, name) if kind == 'search' and name.startswith('AB') else None))):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td)
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
                out = ead_run.run(data, {'z0', 'z1'}, secrets, TODAY, NOW, Lib, install=fake_install(names), profiles=profiles)
            c.eq((out['stopped'], ead_run.read_block(data, NOW)), ('outside-ead', 24 * 3600), f'{label}: stopped `outside-ead`, no new connection for 24 h', what='block ' + label)
            Next = library(docs)
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
                soon = ead_run.run(data, {'z0', 'z1'}, secrets, TODAY, NOW + 3600, Next, install=fake_install(names), profiles=profiles)
            plan = soon['plan']
            states = {r['state'] for r in plan['sources']}
            c.eq((len(Next.made), plan['blockedSeconds'] > 0, states <= {'blocked', 'already', 'unread'}, states == {'blocked'} if label == 'at the opening' else True), (0, True, True, True), f'{label}: an hour later the next update opens NO session, the plan says `blocked` (a source already stamped stays `already`, or `unread` when its attempt failed)', what='next ' + label)



@case('K1054', 'EAD update (10): the WRITE verb `base/ead-update { zones }` runs the SAME sub-phase as « Mettre à jour » and gives the same answer { plan, results, requests, stopped } — refused while a merge waits, one session, one attempt by source and by cycle, no request without an account; it is no read, no timer: only the screen (between the downloads and the second status) and `base/update` call the sub-phase',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (BUGS and the relay, 1 Dec 2026): « la page ne lance PAS base/update : startUpdate compose status, fetch, status, question, build » — a verb of its own, with the same guards, called by no route of reading and no timer (as K1049)')
def k1054(c):
    _tools()
    import regen_jobs
    failed = [] if ('base', 'update') in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    c.ok(failed == [] and ('base', 'ead-update') in regen_jobs.REGISTRY, str(failed), 'the launcher loads the verb')
    fn, check = regen_jobs.REGISTRY[('base', 'ead-update')]
    c.eq((check({'zones': ['sk', 'cz', 'cz']}), check({'zones': []}), check({'zones': ['CZ']}), check({'zones': ['cz'], 'x': 1}), check({}), check({'zones': 'cz'}), check(None)), ({'zones': ['cz', 'sk']}, None, None, None, None, None, None),
         'the arguments are { zones: [1 to 60 identifiers] } and nothing else (a 400 otherwise)', what='arguments')
    c.eq((('base', 'ead-update') in regen_jobs.READ_ONLY, ('base', 'ead-update') in regen_jobs.PARALLEL), (False, False), 'a WRITE job: it never goes beside another job that writes, it is no read', what='write')

    class Job:
        data = {}

        def log(self, *a):
            pass

        def cancelled(self):
            return False
    names = {'anscr': 'LK_ENR_3_2_en.pdf', 'lps': 'LZ_ENR_3_2_en.pdf'}
    docs = {'LK_ENR_3_2_en.pdf': b'%PDF-1.4 invented LK', 'LZ_ENR_3_2_en.pdf': b'%PDF-1.4 invented LZ'}
    for case_name in ('answer', 'merge', 'again', 'no-account'):
        Lib = library(docs)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td, secrets=case_name != 'no-account')
            ctx = {'data': data, 'today': TODAY, 'secrets': secrets, 'ead_library': Lib}
            args = check({'zones': ['cz', 'sk']})
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}), patch('base_upload.ead_install', new=fake_install(names)):
                if case_name == 'merge':
                    with patch('regen_jobs.merge_pending', new=lambda ctx: True):
                        res = fn(Job(), args, ctx)
                    c.eq((res['ok'], res['stopped'], res['results'], len(Lib.made)), (False, 'merge-pending', [], 0), 'refused while a merge waits: nothing is asked, no library', what='merge')
                    continue
                res = fn(Job(), args, ctx)
                if case_name == 'answer':
                    c.eq((res['ok'], sorted(k for k in res if k != 'ok'), {r['source']: r['state'] for r in res['results']}, res['stopped'], len(Lib.made), Job.data.get('phase')), (True, ['plan', 'requests', 'results', 'stopped'], {'anscr': 'read', 'lps': 'read'}, '', 1, 'ead'),
                         'the same answer as `res.ead` of base/update: { plan, results by country, requests, stopped }, ONE library for the two countries', what='answer')
                elif case_name == 'again':
                    again = fn(Job(), args, ctx)
                    c.eq(({r['source']: r['state'] for r in again['results']}, len(Lib.made)), ({'anscr': 'already', 'lps': 'already'}, 1), 'called again: one attempt by source and by cycle, nothing taken, the library is NOT opened again', what='again')
                else:
                    c.eq((res['ok'], {r['code'] for r in res['results']}, len(Lib.made), res['requests']), (True, {'no-credentials'}, 0, 0), 'no account: no library, no request, the cause said by country', what='no account')
    base = (ROOT / 'tools' / 'regen' / 'base_ead.py').read_text(encoding='utf-8')
    state = (ROOT / 'tools' / 'regen' / 'base_state.py').read_text(encoding='utf-8')
    launcher = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    callers = {}
    for path in sorted((ROOT / 'tools').rglob('*.py')):
        if '__pycache__' in path.parts or 'report-vfr' in path.parts:
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        n = len(re.findall(r'(?<!def )(?<![A-Za-z_])phase\(job, args, ctx\)', text))
        if n:
            callers[str(path.relative_to(ROOT)).replace(chr(92), '/')] = n
    c.eq((callers, 'ead-update' in launcher, 'update_run' in state), ({'tools/regen/base_ead.py': 1, 'tools/regen/base_state.py': 1}, False, False),
         'the sub-phase is called twice in all the tools: by `base/update` and by `base/ead-update`; the launcher does not name the verb (the table loads it) and no verb of reading calls it', what='who calls')


@case('K1055', 'EAD update (11): a source under the PERSONAL licence (the nine sources that take the EAD, Lithuania and Hungary included) is neither read nor ASKED of the EAD while the box « personal use » of the launcher is not ticked — whatever the way: the plan says `undeclared` (no request), the sub-phase of « Mettre à jour » and `base/ead-update` open no library and write no stamp (cause `personal-undeclared`), the gesture `base/ead` take is refused before any session, `base/ead` status says it; ticked, all runs as before',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0772 (the ergonomist and Sécurisation, 1 Dec 2026): « l\'EAD ne change RIEN à la coche : une source personal n\'est ni LUE ni DEMANDÉE à l\'EAD sans la déclaration » — the box is the launcher\'s (`personal_use.certified`), never what the page says')
def k1055(c):
    _tools()
    import importlib
    import regen_jobs
    import base_upload
    from aip import ead_run, sources
    failed = [] if ('base', 'update') in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    c.ok(failed == [], str(failed), 'the launcher loads the verbs')
    real = sources.load()
    ead = sorted(p['id'] for p in real.values() if p['intake'][0] == 'ead')
    c.eq((ead, all(real[i]['licence'] == 'personal' for i in ead)), (['aimbe', 'anscr', 'anslt', 'austrocontrol', 'enav', 'hungarocontrol', 'lps', 'naviair', 'skyguide'], True), 'the sources that take the EAD first are the nine of the catalogue, ALL under the personal licence (Lithuania and Hungary included)', what='sources')
    zones = {real[i]['zone'] for i in ead}
    names = {'anscr': 'LK_ENR_3_2_en.pdf', 'lps': 'LZ_ENR_3_2_en.pdf'}
    docs = {'LK_ENR_3_2_en.pdf': b'%PDF-1.4 invented LK', 'LZ_ENR_3_2_en.pdf': b'%PDF-1.4 invented LZ'}
    # (1) the plan: `undeclared` for the nine, nothing to read, no request, the box said
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td, certified=False)
        p = ead_run.plan(data, zones, True, TODAY, NOW, real)
        c.eq(({r['source']: r['state'] for r in p['sources']}, p['certified'], p['documents'], p['requests'], p['zones']), ({i: 'undeclared' for i in ead}, False, 0, 0, 0),
             'box not ticked: every personal source is `undeclared` (an account does not change it), nothing to read, no request counted', what='plan')
        q = ead_run.plan(data, zones, False, TODAY, NOW, real)
        c.eq({r['state'] for r in q['sources']}, {'undeclared'}, 'the licence comes before the account: the page counts them apart whatever the account', what='plan no account')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td, certified=True)
        p = ead_run.plan(data, {'cz', 'sk'}, True, TODAY, NOW, real)
        c.eq(({r['source']: r['state'] for r in p['sources']}, p['certified']), ({'anscr': 'to-read', 'lps': 'to-read'}, True), 'box ticked: the plan is the one of before', what='plan ticked')
    # (2) the sub-phase: no library, no stamp, the cause by source; a source of another licence is read all the same
    mixed = {'p1': dict(profile('p1', 'z1', 1, 'LK'), licence='personal'), 'p2': dict(profile('p2', 'z2', 1, 'LZ'), licence='')}
    for label, certified in (('uncertified', False), ('ticked', True)):
        Lib = library({'LK_ENR_3_2_en.pdf': b'%PDF-1.4 a', 'LZ_ENR_3_2_en.pdf': b'%PDF-1.4 b'})
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td, certified=certified)
            with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
                out = ead_run.run(data, {'z1', 'z2'}, secrets, TODAY, NOW, Lib, install=fake_install({'p1': 'LK_ENR_3_2_en.pdf', 'p2': 'LZ_ENR_3_2_en.pdf'}), profiles=mixed)
            stamps = sorted(os.listdir(Path(data) / 'local' / 'ead')) if (Path(data) / 'local' / 'ead').is_dir() else []
            got = {r['source']: (r['state'], r.get('code')) for r in out['results']}
            if certified:
                c.eq((got, stamps, len(Lib.made)), ({'p1': ('read', None), 'p2': ('read', None)}, ['p1.json', 'p2.json'], 1), 'ticked: both are read, ONE library', what='run ' + label)
            else:
                c.eq((got, stamps, len(Lib.made)), ({'p1': ('not-tried', 'personal-undeclared'), 'p2': ('read', None)}, ['p2.json'], 1),
                     'not ticked: the personal source is `not-tried` (`personal-undeclared`), no stamp for it, the other source is read', what='run ' + label)
    Lib = library(docs)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td, certified=False)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}), patch('base_upload.ead_install', new=fake_install(names)):
            out = ead_run.run(data, zones, secrets, TODAY, NOW, Lib)
        c.eq((len(Lib.made), out['requests'], {r['code'] for r in out['results']}, {r['state'] for r in out['results']}, len(out['results']), os.path.exists(Path(data) / 'local' / 'ead')), (0, 0, {'personal-undeclared'}, {'not-tried'}, 9, False),
             'the nine real sources, box not ticked: no library built, no request, the cause is the same for each, no stamp and no folder', what='run all')
    # (3) the writer refuses BEFORE any session, any secret, any request (a second guard, for every caller)
    for sid in ('anscr', 'anslt', 'enav'):
        Lib = library(docs)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td, certified=False)
            try:
                base_upload.ead_install(data, sid, secrets, library_factory=Lib)
                why = 'accepted'
            except base_upload.Refused as r:
                why = r.code
            c.eq((why, len(Lib.made), [n for n in os.listdir(data) if n != 'local']), ('personal-undeclared', 0, []), f'{sid}: `ead_install` refuses while the box is not ticked: no library built, nothing written', what='install ' + sid)
    # (4) the verbs
    V = importlib.import_module('regen.base_ead')

    class Job:
        data = {}

        def __init__(self):
            self.steps = []

        def log(self, *a):
            pass

        def cancelled(self):
            return False

        def step(self, *a):
            self.steps.append(a)
    for certified in (False, True):
        word = 'ticked' if certified else 'not ticked'
        Lib = library(docs)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td, certified=certified)
            ctx = {'data': data, 'today': TODAY, 'secrets': secrets, 'ead_library': Lib}
            st = V.run(Job(), {'source': 'anslt', 'action': 'status'}, ctx)
            c.eq((st['ok'], st['personal'], st['undeclared'], st['n'], len(Lib.made)), (True, True, not certified, 4, 0), f'`base/ead` status (box {word}): says `personal` and `undeclared` before the gesture, asks nothing', what='status ' + word)
            pl = V.plan_run(Job(), {'zones': ['cz', 'sk', 'lt']}, ctx)
            c.eq(({r['source']: r['state'] for r in pl['sources']}, pl['certified'], len(Lib.made)),
                 ({'anscr': 'to-read', 'anslt': 'to-read', 'lps': 'to-read'} if certified else {'anscr': 'undeclared', 'anslt': 'undeclared', 'lps': 'undeclared'}, certified, 0),
                 f'`base/ead-plan` (box {word}): the state of each source, no request', what='ead-plan ' + word)
            if not certified:
                tk = V.run(Job(), {'source': 'anslt', 'action': 'take'}, ctx)
                c.eq((tk['ok'], tk.get('code'), len(Lib.made), os.path.exists(Path(data) / 'local' / 'ead')), (False, 'personal-undeclared', 0, False), '`base/ead` take of Lithuania, box not ticked: refused, no library, no stamp', what='take')
                up = V.update_run(Job(), {'zones': ['cz', 'sk', 'lt']}, ctx)
                c.eq((up['ok'], up['stopped'], {r['code'] for r in up['results']}, up['requests'], len(Lib.made)), (True, '', {'personal-undeclared'}, 0, 0), '`base/ead-update`, box not ticked: answers (the plan was decided), every source `personal-undeclared`, no request', what='ead-update')
    # (5) the decision is the launcher's: nothing in the verbs reads a `personal` that the page would send
    text = (ROOT / 'tools' / 'regen' / 'base_ead.py').read_text(encoding='utf-8') + (ROOT / 'tools' / 'aip' / 'ead_run.py').read_text(encoding='utf-8')
    c.eq(("args.get('personal')" in text, "args['personal']" in text), (False, False), "the arguments of the EAD verbs have no `personal`: the box is the launcher's, not the page's", what='no page word')


@case('K1331', 'The how-to of Hungary names the screen and the button of Data: in the four languages, the name of the module and the label of the button are the ones of the texts of Data, copied', 'K', static=True, tags=('ead-update',),
      rule='the ergonomist through the relay, 4 Dec 2026: « le howto nomme l’écran et le bouton exact » ; in the other languages the name of the module and the label of the button are copied from the texts of Data, not translated again ; the case writes the expected text in clear')
def k1331(c):
    page = (ROOT / 'shared' / 'aero_zones.js').read_text(encoding='utf-8')
    want = ['Les documents de la Hongrie se lisent avec votre accès EAD : dans Données, « Mettre à jour ce pays ». Vérifiez l’édition auprès du fournisseur.',
            'The documents of Hungary are read with your EAD access: in Data, “Update this country”. Check the edition with the publisher.',
            'Die Dokumente Ungarns werden mit Ihrem EAD-Zugang gelesen: in Daten, „Dieses Land aktualisieren“. Prüfen Sie die Ausgabe beim Herausgeber.',
            'Los documentos de Hungría se leen con su acceso EAD: en Datos, «Actualizar este país». Compruebe la edición con el editor.']
    c.eq([page.count(f"'{t}'") for t in want], [1, 1, 1, 1], 'the four sentences of the how-to are written as expected, each once', what='how-to')
    button = (ROOT / 'modules' / 'data' / 'texts.js').read_text(encoding='utf-8')
    c.eq(button.count("update: ['Mettre à jour ce pays', 'Update this country', 'Dieses Land aktualisieren', 'Actualizar este país']"), 1,
         'the button of the sheet of a country has these four labels: the ones the how-to copies', what='button of Data')
    app = (ROOT / 'frame' / 'app.js').read_text(encoding='utf-8')
    c.ok("label: ['Données', 'Data', 'Daten', 'Datos']" in app, 'label of the module', 'the screen has these four names: the ones the how-to copies', what='name of Data')


# ------------------------------------------------------------------------------------------------ SOG-0825: the one door to the EAD, the two gestures
class Wire:
    """A made-up EAD at the TRANSPORT of `proc_ead.Session` (no socket): the real library and the real session run over it; every request is noted with its time. `refuse(n, url, form)` gives the HTTP code that the n-th request meets (0: none); `login` is the answer of the login form; `during(n)` runs while the n-th request is out; `count` is the number of results that a search announces (None: the rows given)."""

    def __init__(self, refuse=None, login='{"loggedIn": true}', during=None, count=None):
        self.asked, self.refuse, self.login, self.during, self.count = [], refuse, login, during, count

    def opener(self, *handlers, **kw):
        return types.SimpleNamespace(open=self.open)

    def open(self, req, timeout=60):
        url, form = req.full_url, urllib.parse.parse_qs((req.data or b'').decode())
        self.asked.append((time.monotonic(), url, form))
        n = len(self.asked)
        if self.during:
            self.during(n)
        code = self.refuse(n, url, form) if self.refuse else 0
        if code:
            raise urllib.error.HTTPError(url, code, 'refused', {}, io.BytesIO(b'forbidden'))
        body = self.page(url, req.data is not None, form)

        class Reply:
            status = 200

            def read(self):
                return body

            def geturl(self):
                return url

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        return Reply()

    def page(self, url, posted, q):
        if '/cms-eadbasic/' in url:
            return b'<form id="ajaxLoginForm"></form>'
        if url.endswith('ajax_security_check.jspx'):
            return self.login.encode()
        if url.endswith('home.faces'):
            return b'<a href="/fwf-eadbasic/secure/aip.faces">AIP Library</a>'
        if '/doc/' in url:
            return b'%PDF-1.4 invented ' + url.rsplit('/', 1)[-1].encode()
        if not posted:
            return ('<form id="mainForm" action="/fwf-eadbasic/secure/aip.faces" method="post"><input type="hidden" name="javax.faces.ViewState" value="x"/>'
                    '<select name="mainForm:AuthorityCode"><option value="1">Lithuania (EY)</option><option value="2">United Kingdom (EG)</option></select>'
                    '<select name="mainForm:AipPart"><option value="a">AD</option><option value="e">ENR</option></select>'
                    '<select name="mainForm:AipType"><option value="p">AIP</option><option value="c">Charts</option></select>'
                    '<input type="checkbox" id="mainForm:enableAdvancedSearch_input" name="mainForm:enableAdvancedSearch_input"/>'
                    '<button id="mainForm:search" name="mainForm:search" type="submit">Search</button></form>').encode()
        head, tail = '<?xml version="1.0"?><partial-response><changes>', '</changes></partial-response>'
        source = q.get('javax.faces.source', [''])[0]
        if source == 'mainForm:enableAdvancedSearch':
            return (head + '<update id="mainForm:adv"><![CDATA[<label for="mainForm:docName">Document Name</label><input id="mainForm:docName" name="mainForm:docName" type="text"/>'
                    '<label for="mainForm:docHead">Document Heading</label><input id="mainForm:docHead" name="mainForm:docHead" type="text"/>]]></update>' + tail).encode()
        if source == 'mainForm:AuthorityCode':
            return (head + tail).encode()
        wanted = q.get('mainForm:docName', [''])[0]
        names = [wanted + '.pdf'] if wanted.startswith('EY_') else [f'EG_AD_2_EGXX_{k}.pdf' for k in range(1, 4)] if wanted else []
        rows = ''.join(f'<tr data-ri="{i}"><td>2026-11-26</td><td><a href="/doc/{n}">{n}</a></td><td>Invented title</td></tr>' for i, n in enumerate(names))
        return (head + '<update id="mainForm:results"><![CDATA[<table><tbody id="mainForm:searchResults_data">' + rows + '</tbody></table>'
                f'<div>Number of search results: {len(names) if self.count is None else self.count}</div>]]></update>' + tail).encode()


@contextlib.contextmanager
def wired(wire, delay=0.0):
    """The real library over the made-up transport, its pause lowered; the EAD variables of the workstation emptied."""
    _tools()
    import proc_ead
    with patch.object(proc_ead.outbound, 'opener', wire.opener), patch.object(proc_ead, 'MIN_DELAY', delay), patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
        yield proc_ead


def kept(data):
    """The code of the suspension written in `connection.json`, or ''."""
    path = Path(data) / 'local' / 'ead' / 'connection.json'
    return json.loads(path.read_text(encoding='utf-8'))['code'] if path.is_file() else ''


def written(data, *folders):
    return sorted(p.relative_to(data).as_posix() for f in folders for p in Path(data, f).rglob('*') if p.is_file())


class GestureJob:
    def __init__(self, stop=None):
        self.stop = stop or (lambda: False)

    def step(self, *a):
        pass

    def log(self, *a):
        pass

    def cancelled(self):
        return bool(self.stop())


@case('K1364', 'EAD, the one door (1): the gesture of a card (`base/ead` take) goes through the same door as the update — during a suspension no session, no request and the secret not even read (`connection-refused-recently`, with `until`); a refusal of the host writes the suspension and nothing more is asked, whether it comes at the first request or at a document; « the EAD did not accept these credentials » is said apart from a library that does not answer; « Stop » asks nothing more and installs nothing; one page by search, 60 requests, one second at least between two requests, the opening included; the attempt of the cycle is noted as soon as a session has been tried',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0825 (Sécurisation, the ergonomist, 4 Dec 2026): « lire la suspension avant le secret ; l\'écrire après tout arrêt, quel que soit le geste ; après le premier refus plus aucune requête ; budget=None supprimé : 60 requêtes, une page par recherche, 5 min ; annulation avant chaque document, rien de posé après Arrêter ; le tampon du cycle dès qu\'une session a été tentée ; l\'EAD n\'a pas accepté ces identifiants »')
def k1364(c):
    _tools()
    import regen_jobs
    from aip import ead_run, ead_take
    V = importlib.import_module('regen.base_ead')
    take = {'source': 'anslt', 'action': 'take'}

    def go(wire, job=None, before=None, delay=0.0):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td)
            if before:
                before(data)
            read = []
            real = regen_jobs._ead_credentials
            with wired(wire, delay), patch('regen_jobs._ead_credentials', side_effect=lambda f: (read.append(1), real(f))[1]):
                res = V.run(job or GestureJob(), take, {'data': data, 'secrets': secrets, 'today': TODAY})
            seen_codes.append((ead_run.read_stamp(data, 'anslt') or {}).get('code'))
            return res, len(wire.asked), len(read), kept(data), ead_run.read_stamp(data, 'anslt') is not None, written(data, 'sia', 'local/upload')

    seen_codes = []
    since = int(time.time()) - 3600
    res, asked, read, block, stamp, files = go(Wire(), before=lambda d: ead_run.write_block(d, 'host-refused', since))
    c.eq((res.get('ok'), res.get('code'), res.get('until'), asked, read, stamp, files), (False, 'connection-refused-recently', since + 24 * 3600, 0, 0, False, []),
         'during the suspension: no session, no request, the secret not read, the end of the suspension given, no attempt noted', what='suspended')
    res, asked, read, block, stamp, files = go(Wire(refuse=lambda n, url, q: 403))
    c.eq((res.get('code'), asked, block, stamp, files), ('host-refused', 1, 'host-refused', True, []), 'a 403 at the first request of the opening: ONE request, the suspension written, the attempt noted', what='403 at the opening')
    res, asked, read, block, stamp, files = go(Wire(refuse=lambda n, url, q: 429 if '/doc/' in url else 0))
    c.eq((res.get('code'), asked, block, files), ('host-refused', 11, 'host-refused', []), 'a 429 at the first document: it is the last request (11: 5 to open, 1 for the authority, 4 searches, that one)', what='429 at a document')
    res, asked, read, block, stamp, files = go(Wire(login='{"loggedIn": false, "errorMessage": "x"}'))
    c.eq((res.get('code'), asked, block, stamp), ('credentials-refused', 2, 'credentials-refused', True), 'the EAD answers « not logged in »: the credentials are not accepted; the suspension is written', what='credentials')
    res, asked, read, block, stamp, files = go(Wire(login='<html>maintenance</html>'))
    c.eq((res.get('code'), asked, block), ('library-unavailable', 2, 'library-unavailable'), 'an answer that is not that of the login form: a library that does not answer, as before', what='library')
    stop = []
    res, asked, read, block, stamp, files = go(Wire(during=lambda n: stop.append(1) if n == 11 else None), job=GestureJob(lambda: stop))
    c.eq((res.get('ok'), res.get('code'), asked, block, stamp, files), (False, 'cancelled', 11, '', True, []), '« Stop » while the first document comes: nothing more is asked, nothing is installed or kept, nothing is suspended', what='stop')
    wire = Wire(count=20)
    res, asked, read, block, stamp, files = go(wire)
    c.eq((res.get('code'), [q for _, _, q in wire.asked if 'mainForm:searchResults_pagination' in q]), ('missing-or-ambiguous-documents', []), 'a list of more than one page is incomplete: no further page is asked for a card', what='one page')
    c.eq(seen_codes, [None, 'host-refused', 'host-refused', 'credentials-refused', 'library-unavailable', 'cancelled', 'missing-or-ambiguous-documents'],
         'SOG-0824: the stamp of each failed gesture keeps why (the suspension leaves no stamp)', what='codes kept')
    import base_upload
    for label, end, code in (('installed', None, None), ('the writer refuses', 'unread-direction', 'unread-direction'), ('refused before the door', 'connection-refused-recently', 'absent')):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td)

            def inner(d, source, s, today, library_factory, say, session, *, cancelled, end=end, door=code != 'absent'):
                if door:      # the door has closed: the attempt is noted, its end is not said yet
                    ead_run.write_stamp(d, source, CYCLE, '2026-12-01', ead_run.PENDING)
                if end:
                    raise base_upload.Refused('unrecognised', 'x', [], code=end)
                return {'ok': True}
            with patch('base_upload._ead_install', new=inner):
                try:
                    base_upload.ead_install(data, 'anslt', secrets)
                except base_upload.Refused:
                    pass
            stamp = ead_run.read_stamp(data, 'anslt')
            c.eq('absent' if stamp is None else stamp.get('code'), code, f'SOG-0824: the gesture of the card, {label}: the end is said on the attempt the door noted, never on a gesture that noted none', what='end ' + label)
    wire = Wire(refuse=lambda n, url, q: 403 if '/doc/' in url else 0)
    go(wire, delay=0.05)
    gaps = [b[0] - a[0] for a, b in zip(wire.asked, wire.asked[1:])]
    c.ok(len(gaps) == 10 and min(gaps) >= 0.045, str([round(g, 3) for g in gaps]), 'between two requests, the pause of the library at least, the requests that open it included', what='spacing')
    seen = {}

    def note(lib):
        seen.update(limit=lib.s.limit, documents=None)
        return True
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td)
        with wired(Wire()):
            with ead_take.EadSession(secrets, data=data) as session:
                session.use(note)
                try:
                    session.fetch_all([(str(i), f'EY_ENR_{i}_en.pdf') for i in range(17)])
                    over = ''
                except ead_take.EadError as e:
                    over = e.state
    c.eq((seen['limit'], ead_take.SESSION_DOCUMENTS, over, ead_take.MAX_SECONDS), (60, 16, 'budget', 300), '60 requests, 16 documents, 5 minutes: the bounds of the session of a card as of an update', what='bounds')

    class Leaky:
        def __init__(self, user, password, say=print, **kw):
            raise OSError('cannot reach the library as ' + user + ' with ' + password)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td)
        with patch.dict(os.environ, {'EAD_USER': '', 'EAD_PASSWORD': ''}):
            try:
                with ead_take.EadSession(secrets, Leaky, data=data):
                    said = ('', '')
            except ead_take.EadError as e:
                said = (e.state, e.message)
    c.eq((said[0], SECRET[0] in said[1] or SECRET[1] in said[1]), ('failed', False), 'a library that fails at its making with the secret in its words: the message is cleaned of it', what='secret at the opening')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, secrets = env(td)
        clock = iter([0.0, 301.0, 301.0, 301.0])
        wire = Wire()
        with wired(wire):
            try:
                with ead_take.EadSession(secrets, data=data, clock=lambda: next(clock)):
                    late = ''
            except ead_take.EadError as e:
                late = e.state
        suspended = kept(data)
    c.eq((late, len(wire.asked), suspended), ('deadline', 0, ''), 'after 5 minutes nothing more is asked; a deadline suspends nothing', what='deadline')


@case('K1365', 'EAD, the one door (2): the reading of the procedures of an aerodrome (`proc/ead-fetch`) goes through the same door — the suspension read before the secret and written after a refusal, one gesture suspending the other; after the first refusal of the host no further request (a permanent 403: ONE request); « Stop » asks nothing more and installs nothing; 100 requests at most (and the 60 documents of an aerodrome); one second at least between two requests',
      'K', static=True, tags=('ead-update',),
      rule='SOG-0825 (Sécurisation, the ergonomist, 4 Dec 2026): « proc/ead-fetch : même suspension, même arrêt au premier refus, annulation, 5 min de réseau, son plafond de 60 documents, et une borne neuve de 100 requêtes »')
def k1365(c):
    _tools()
    import regen_jobs
    from aip import ead_run, ead_take
    if ('proc', 'ead-fetch') not in regen_jobs.REGISTRY:
        c.eq(regen_jobs.load_verbs(), [], 'the launcher loads the verbs', what='verbs')
    fn = regen_jobs.REGISTRY[('proc', 'ead-fetch')][0]

    def go(wire, job=None, before=None, delay=0.0, fetch=None):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data, secrets = env(td)
            if before:
                before(data)
            read = []
            real = regen_jobs._ead_credentials
            with wired(wire, delay) as E, patch('regen_jobs._ead_credentials', side_effect=lambda f: (read.append(1), real(f))[1]), patch.object(E, 'fetch_ad', fetch or E.fetch_ad):
                res = fn(job or GestureJob(), {'icao': 'EGXX'}, {'data': data, 'secrets': secrets})
            return res, len(wire.asked), len(read), kept(data), written(data, 'proc')

    since = int(time.time()) - 3600
    res, asked, read, block, files = go(Wire(), before=lambda d: ead_run.write_block(d, 'credentials-refused', since))
    c.eq((res.get('ok'), res.get('reason'), res.get('until'), asked, read, files), (False, 'connection-refused-recently', since + 24 * 3600, 0, 0, []),
         'during a suspension (written by whatever gesture): no session, no request, the secret not read, the end given', what='suspended')
    res, asked, read, block, files = go(Wire(refuse=lambda n, url, q: 403))
    c.eq((res.get('reason'), asked, block, files), ('host-refused', 1, 'host-refused', []), 'a permanent 403: ONE request, the suspension written', what='permanent 403')
    wire = Wire(refuse=lambda n, url, q: 403 if '/doc/' in url else 0)
    res, asked, read, block, files = go(wire)
    c.eq((res.get('reason'), asked, ['/doc/' in u for _, u, _ in wire.asked].count(True), block, files), ('host-refused', 11, 1, 'host-refused', []), 'a 403 at the first of three documents: the two others are not asked', what='403 at a document')
    stop = []
    wire = Wire(during=lambda n: stop.append(1) if n == 11 else None)
    res, asked, read, block, files = go(wire, job=GestureJob(lambda: stop))
    c.eq((res, asked, block, files), ({'ok': False, 'reason': 'cancelled'}, 11, '', []), '« Stop » while the first document comes: nothing more is asked, nothing installed, nothing suspended', what='stop')
    stop = []
    wire = Wire(during=lambda n: stop.append(1) if n == 13 else None)
    res, asked, read, block, files = go(wire, job=GestureJob(lambda: stop))
    c.eq((res, asked, block, files), ({'ok': False, 'reason': 'cancelled'}, 13, '', []), '« Stop » while the last document comes, with nothing left to ask: nothing installed all the same', what='stop at the last')
    res, asked, read, block, files = go(Wire(login='{"loggedIn": false}'))
    c.eq((res.get('reason'), asked, block), ('credentials-refused', 2, 'credentials-refused'), 'the credentials not accepted: said apart, the suspension written', what='credentials')

    def endless(lib, icao, out, say=print, step=None):
        while True:
            lib.s.call(lib.url)
    wire = Wire()
    res, asked, read, block, files = go(wire, fetch=endless)
    c.eq((res.get('ok'), asked, ead_take.AERODROME_BUDGET, block, files), (False, 100, 100, '', []), 'a reading that would never end stops at 100 requests, the opening included', what='bound')
    wire = Wire(refuse=lambda n, url, q: 403 if '/doc/' in url else 0)
    go(wire, delay=0.05)
    gaps = [b[0] - a[0] for a, b in zip(wire.asked, wire.asked[1:])]
    c.ok(len(gaps) == 10 and min(gaps) >= 0.045, str([round(g, 3) for g in gaps]), 'between two requests, the pause of the library at least, the requests that open it included', what='spacing')
    import proc_ead
    c.eq(proc_ead.MAX_DOCS, 60, 'the cap of documents of an aerodrome stays 60', what='documents')
