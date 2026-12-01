"""Area K - the LAST REFUSAL of reading of a source, kept on the workstation (SOG-0766, 1 December 2026; the decision of the ergonomist: data/local/, three closed keys, the two families of a refusal from ONE table, one refused package and one candidate by source).

The data of these cases is INVENTED (a made-up package, a made-up geojson); the profile is the real one of Slovenia.

Rules covered
  * K1000 `tools/refusals.py`: what is written (three closed keys: the code of the closed table, the edition of the PUBLISHER or null, the day), what is read back (bounded, never a link, every key checked again, the FAMILY from the table of the code and never from the file), what is refused, and that nothing is ever raised.
  * K1002 the list of the cycles (`base/cycle`) carries `lastRefusal` for a source that has one.
"""
import datetime
import json
import os
import sys
import tempfile
from pathlib import Path

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


@case('K1000', 'Last refusal, SOG-0766 (1): the file data/local/refusals/<source>.json has THREE closed keys (code of the closed table, edition of the publisher or null, the day), is read back bounded and re-checked (a forged family, an extra key, a link, a wrong type: nothing), and the family comes from the table of the code; nothing is ever raised',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0766 (the ergonomist, 1 Dec 2026): « data/local/ ; clés fermées code, édition (ou null), at, le jour ; la famille vient de REFUSAL_FAMILY, jamais du fichier ; lu comme non fiable, borné »')
def k900(c):
    _tools()
    import refusals
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data:
        ok = refusals.note(data, 'sloveniacontrol', 'unread-direction', '2026-11-04', today='2026-12-01')
        body = json.loads((Path(data) / 'local' / 'refusals' / 'sloveniacontrol.json').read_text(encoding='utf-8'))
        c.eq((ok, body, refusals.read(data, 'sloveniacontrol')), (True, {'code': 'unread-direction', 'edition': '2026-11-04', 'at': '2026-12-01'}, {'code': 'unread-direction', 'family': 'reader', 'edition': '2026-11-04', 'at': '2026-12-01'}),
             'a refusal is written with three closed keys and read back with its FAMILY from the table of the code (« the reader does not know yet »)', what='write read')
        refusals.note(data, 'sloveniacontrol', 'bad-values', None, today='2026-12-02')
        c.eq(refusals.read(data, 'sloveniacontrol'), {'code': 'bad-values', 'family': 'package', 'edition': None, 'at': '2026-12-02'}, 'the last refusal REPLACES the previous one (one file by source); a refusal of the first family says `package`, an edition not read is null', what='replace')
        refusals.clear(data, 'sloveniacontrol')
        refusals.clear(data, 'sloveniacontrol')
        c.eq((refusals.read(data, 'sloveniacontrol'), os.listdir(os.path.join(data, 'local', 'refusals'))), (None, []), 'a deposit that succeeds clears it (twice: no error)', what='clear')
        refused = [refusals.note(data, 'sloveniacontrol', code) for code in ('ambiguous', 'x', None, ['unread-direction'], 7)] + [refusals.note(data, s, 'bad-values') for s in ('../x', 'A', 'x', 'x' * 30, '', None, 'a/b', 'a.b')]
        c.eq((refused, refusals.note(data, 'sloveniacontrol', 'bad-values', 'yesterday', today='today'), os.listdir(os.path.join(data, 'local', 'refusals'))), ([False] * 13, True, ['sloveniacontrol.json']),
             'a code outside the closed table, a source that is not a profile identifier and a path are written to nobody; an edition that is not a day is null and a day that is not one is today', what='refused')
        body = json.loads((Path(data) / 'local' / 'refusals' / 'sloveniacontrol.json').read_text(encoding='utf-8'))
        c.eq((body['edition'], len(body['at']), set(body)), (None, 10, {'code', 'edition', 'at'}), 'the edition is null and the day is a day', what='sanitised')
        target = Path(data) / 'local' / 'refusals' / 'sloveniacontrol.json'
        forged = {'family': {'code': 'unread-direction', 'edition': None, 'at': '2026-12-01', 'family': 'package'},
                  'extra': {'code': 'unread-direction', 'edition': None, 'at': '2026-12-01', 'text': '5 of 21'},
                  'code': {'code': 'nonsense', 'edition': None, 'at': '2026-12-01'},
                  'edition': {'code': 'unread-direction', 'edition': '2026-13-45', 'at': '2026-12-01'},
                  'at': {'code': 'unread-direction', 'edition': None, 'at': 'now'},
                  'type': {'code': ['unread-direction'], 'edition': None, 'at': '2026-12-01'},
                  'missing': {'code': 'unread-direction', 'at': '2026-12-01'},
                  'list': [1, 2], 'text': 'x'}
        got = {}
        for name, value in forged.items():
            target.write_text(json.dumps(value), encoding='utf-8')
            got[name] = refusals.read(data, 'sloveniacontrol')
        target.write_text('{broken', encoding='utf-8')
        got['broken'] = refusals.read(data, 'sloveniacontrol')
        target.write_text(json.dumps({'code': 'unread-direction', 'edition': None, 'at': '2026-12-01', 'pad': 'x' * 2000}), encoding='utf-8')
        got['big'] = refusals.read(data, 'sloveniacontrol')
        c.eq(set(got.values()) == {None} and len(got), 11, 'a forged family, an extra key, a code outside the table, an edition or a day that is not one, a wrong type, a missing key, something that is not a table, a broken file and a file over 1 KiB: nothing is said, never an exception', what='forged')
        c.eq((refusals.read(data, 'nobody'), refusals.read(data, '../x'), refusals.read(None, 'sloveniacontrol'), refusals.read('', 'sloveniacontrol')), (None, None, None, None), 'no file, a source that is not an identifier, no data: None', what='absent')
        try:
            target.unlink()
            os.symlink(str(Path(data) / 'elsewhere.json'), str(target))
            (Path(data) / 'elsewhere.json').write_text(json.dumps({'code': 'bad-values', 'edition': None, 'at': '2026-12-01'}), encoding='utf-8')
            link = refusals.read(data, 'sloveniacontrol')
            c.eq((link, refusals.note(data, 'sloveniacontrol', 'bad-values') in (True, False)), (None, True), 'a link is never read', what='link')
        except (OSError, NotImplementedError):
            pass      # no symbolic link on this workstation: the other lines of the case say the rest


@case('K1002', 'Last refusal, SOG-0766 (3): the list of the cycles (`base/cycle`) says `lastRefusal` { code, family, edition, at } of a source that has one, the family from the table, nothing for a forged file or for a source without one',
      'K', static=True, tags=('airways-readers',),
      rule='SOG-0766 (the ergonomist, 1 Dec 2026): « base/cycle le lit comme non fiable, borné, avec des codes de la table fermée ; la famille vient de REFUSAL_FAMILY »')
def k902(c):
    _tools()
    import regen_jobs
    import refusals
    failed = [] if ('base', 'cycle') in regen_jobs.REGISTRY else regen_jobs.load_verbs()
    c.ok(failed == [] and ('base', 'cycle') in regen_jobs.REGISTRY, str(failed), 'the launcher loads the verbs')
    fn, check = regen_jobs.REGISTRY[('base', 'cycle')]

    class Job:
        data = {}

        def step(self, *a):
            pass

        def log(self, *a):
            pass

        def cancelled(self):
            return False

    def cycle(setup):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = os.path.join(td, 'data')
            os.makedirs(os.path.join(data, 'sia', 'zones', 'si'))
            setup(data)
            res = fn(Job(), check({}), {'data': data, 'today': datetime.date(2026, 12, 1), 'secrets': os.path.join(td, 'secrets'), 'downloads': lambda: []})
        return {i['id']: i for i in res['items']}
    items = cycle(lambda d: refusals.note(d, 'sloveniacontrol', 'unread-direction', '2026-11-04', today='2026-12-01'))
    c.eq((items['sloveniacontrol'].get('lastRefusal'), 'lastRefusal' in items['anslt']), ({'code': 'unread-direction', 'family': 'reader', 'edition': '2026-11-04', 'at': '2026-12-01'}, False),
         'a source with a last refusal says it (code, family from the table, edition, day); another source says nothing', what='said')

    def forge(d):
        os.makedirs(os.path.join(d, 'local', 'refusals'))
        with open(os.path.join(d, 'local', 'refusals', 'sloveniacontrol.json'), 'w', encoding='utf-8') as f:
            json.dump({'code': 'unread-direction', 'edition': None, 'at': '2026-12-01', 'family': 'package', 'message': 'x'}, f)
    c.eq('lastRefusal' in cycle(forge)['sloveniacontrol'], False, 'a file that carries a family or any other key is read as nothing: the family is never the file\'s', what='forged')
    c.eq('lastRefusal' in cycle(lambda d: None)['sloveniacontrol'], False, 'no file: no key', what='none')
