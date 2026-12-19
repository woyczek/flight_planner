"""Area K - the PROGRESS of the readers by State for the layers « Voies et points » and « Procédures » (SOG-0754, lots 1 and G3, 1 Dec 2026).

« La couleur dit l'avancement des lecteurs » (the user, Q-0166): a pure function (`aip/progress.py`) turns the profiles and the table of the public references into a state, a degree and a cause per State; `frame/aerodb/reader_progress.json` is that result, generated and committed, never touched by hand. Nothing here reads the workstation or the atlas of the user.

Rules covered
  * K794 the function on invented profiles and references: the closed list of sections, what a reader reads (its `members` and its `layout.parts`, nothing else), the four states and the five causes, the union rule of `n`, a profile with no degree, a State absent from the reference, a State with no reader;
  * K795 the generator: the same bytes as the function, `--check` (0 or 1), an unreadable table of references refused (2), nothing written but the file;
  * K796 the COMMITTED table: equal to the function on the real profiles and the committed references (otherwise STALE, red), public only, and EVERY reader is described — no State is `reader-undescribed` at the delivery.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def profile(sid, zone, reader='family_x', members=None, parts=None, contents=('points', 'airways'), publisher='Publisher X'):
    p = {'id': sid, 'zone': zone, 'reader': reader, 'publisher': publisher, 'contents': list(contents)}
    if members:
        p['members'] = members
    if parts is not None:
        p['layout'] = {'parts': parts}
    return p


def ref(*sections, editions=('2026-11-26',)):
    return {'documents': [{'name': f'DOC {s}.pdf', 'section': s} for s in sections], 'editions': list(editions)}


@case('K794', 'Reader progress, SOG-0754 lot 1 (1): the function reads two files and nothing else — what a reader reads is the sections that its `members` and its `layout.parts` name (of the CLOSED list ENR 3.1, 3.2, 3.3, 4.4), `n` is the sections that the reference has for the State OR that the reader reads, a State is up to date when every section is read, to resume when one is not (or when the degree cannot be said), to do when the reference has it and no profile reads it; the causes are closed codes; only public facts leave it',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0754 (the ergonomist, on the word of the user, 1 Dec 2026): « une liste close de sections, écrite une fois ; {n} = toutes les sections que la référence a pour l\'État ; États : À jour, À reprendre, À faire ; un profil sans degré : À reprendre, degré « — » ; ES : État absent de la référence » — invented profiles and references')
def k794(c):
    _tools()
    from aip import progress as P
    c.eq(P.SECTIONS, ('ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4'), 'the closed list of sections of the layer, written once', what='sections')
    c.eq([P.sections_read(profile('a', 'xa', members={'points': 'eAIP/XA-ENR 4.4-en-GB.html', 'routes': ['eAIP/XA-ENR 3.2 L1-en-GB.html'], 'cover': 'XA-cover.html', 'gen': 'XA-GEN 0.1-en.html'})),
          P.sections_read(profile('b', 'xb', parts=['3.2', '3.3'])), P.sections_read(profile('c', 'xc')), P.sections_read(profile('d', 'xd', parts=['5.1', 'x', 7])),
          P.sections_read(profile('e', 'xe', members={'enr31': 'EY_ENR_3_1_en.pdf', 'enr44': 'EY_ENR_4_4_en.pdf'}, parts=['3.2']))],
         [('ENR 3.2', 'ENR 4.4'), ('ENR 3.2', 'ENR 3.3'), None, None, ('ENR 3.1', 'ENR 3.2', 'ENR 4.4')],
         'the sections are read in the names of the `members` (the cover and the GEN are not sections) and in `layout.parts`; a profile that names none has no degree; a part outside the list is ignored', what='read')
    profiles = {p['id']: p for p in (
        profile('full', 'xa', parts=['3.1', '3.2', '3.3', '4.4']), profile('some', 'xb', parts=['3.2']), profile('blind', 'xc'), profile('nothere', 'xd', parts=['3.2']),
        profile('merged', 'xe', parts=['3.2', '4.4']), profile('space', 'xf', parts=['3.2'], contents=('airspace',)), profile('aixm', 'xh', reader='aixm5'), profile('aixm4', 'xi', reader='sia'))}
    references = {'xh': ref('ENR 4.4'), 'xa': ref('ENR 3.2'), 'xb': ref('ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4', editions=('2026-03-19', '2026-11-26')), 'xc': ref('ENR 3.2'), 'xe': ref('ENR 3.1', 'ENR 3.3', 'ENR 4.4'), 'xg': ref('ENR 3.2', 'ENR 3.3')}
    out = P.derive(profiles, references)
    brief = {z: (v['state'], v['cause'], v['done'], v['n'], v['read'], v['unread']) for z, v in out.items()}
    c.eq(brief, {
        'xa': ('up-to-date', 'all-read', 4, 4, ['ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4'], []),
        'xb': ('to-resume', 'sections-unread', 1, 4, ['ENR 3.2'], ['ENR 3.1', 'ENR 3.3', 'ENR 4.4']),
        'xc': ('to-resume', 'reader-undescribed', None, None, [], []),
        'xd': ('up-to-date', 'all-read', 1, 1, ['ENR 3.2'], []),
        'xh': ('up-to-date', 'all-read', 4, 4, ['ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4'], []),
        'xi': ('up-to-date', 'all-read', 4, 4, ['ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4'], []),
        'xe': ('to-resume', 'sections-unread', 2, 4, ['ENR 3.2', 'ENR 4.4'], ['ENR 3.1', 'ENR 3.3']),
        'xg': ('to-do', 'reader-to-write', 0, 2, [], ['ENR 3.2', 'ENR 3.3'])},
        'a reader that reads every section is up to date (even when the reference has fewer: a dataset), one that does not is to resume with the sections named, a profile without a degree is to resume with « — », a State that a reader reads and the reference lacks keeps its state (`referenced: false`), a reader of an AIXM dataset (the families `sia` and `aixm5`) counts for the four sections whatever the reference has, a reference with no reader is to do with its documents; a profile that gives neither routes nor points (airspace only) is not of the layer; a section that the reader reads and the atlas has not kept counts (xe: 3.2)', what='states')
    c.eq(({z: out[z]['referenced'] for z in ('xa', 'xd', 'xh', 'xg')}, {z: out[z]['reads'] for z in ('xa', 'xh', 'xi', 'xg')}), ({'xa': True, 'xd': False, 'xh': True, 'xg': True}, {'xa': 'sections', 'xh': 'dataset', 'xi': 'dataset', 'xg': None}),
         'the line says whether the reference has the State (a debt of the reference when it does not) and whether the reader reads sections or a dataset (a card never says « read: ENR 3.1… » for a dataset)', what='mentions')
    c.eq((out['xb']['source'], out['xb']['family'], out['xb']['publisher'], out['xb']['edition'], out['xb']['documents'], out['xg']['source'], out['xg']['family'], out['xg']['publisher'], out['xg']['documents'], out['xd']['edition']),
         ('some', 'family_x', 'Publisher X', '2026-11-26', 4, None, None, None, 2, None), 'the facts of a line: the profile, the family of the reader, the publisher of the profile, the latest edition of the reference, the documents of the reference; nothing for a State with no profile or no reference', what='facts')
    leaks = [k for v in out.values() for k in v if k not in {'state', 'cause', 'source', 'family', 'publisher', 'read', 'unread', 'done', 'n', 'documents', 'edition', 'referenced', 'reads', 'gaps'}]
    c.eq((leaks, sorted(out) == list(out), set(P.STATES) == {'up-to-date', 'to-resume', 'to-do'}, {v['cause'] for v in out.values()} <= set(P.CAUSES)), ([], True, True, True), 'a line carries only the public fields, the States are sorted, the states and the causes are the closed ones', what='public')
    weird = P.derive({'p': profile('p', 'xa', parts=['3.2'])}, {'xa': [1, 2], 'xb': 7, 'xc': {'documents': 3, 'editions': 'x'}, 'xd': {'documents': [None, 1, {'section': 'ENR 3.2'}], 'editions': [4, '2026-11-26']}})
    c.eq({z: (v['state'], v['n'], v['edition']) for z, v in weird.items()}, {'xa': ('up-to-date', 1, None), 'xd': ('to-do', 1, '2026-11-26')}, 'a line of the references that is not a table (a list, a number, a document that is not one) is read as no line, never an exception, and a State with no reader and nothing to read has no line', what='types')
    from aip.common import GAP_CODES
    gap = [{'code': 'unread-direction', 'edition': '2026-11-04'}]
    gapped = P.derive({'g': dict(profile('g', 'xa', parts=['3.2']), gaps=gap), 'h': dict(profile('h', 'xb', parts=['3.2']), gaps=gap), 'k': profile('k', 'xc', parts=['3.2']),
                       'm': dict(profile('m', 'xd', parts=['3.2']), gaps=[{'code': 'nonsense', 'edition': '2026-11-04'}, {'code': 'bad-values', 'edition': 'yesterday'}, 7, {'code': 'not-enr', 'edition': '2026-11-04'}, {'code': 'bad-values', 'edition': '2026-11-04'}])},
                      {'xa': ref('ENR 3.2'), 'xb': ref('ENR 3.2', 'ENR 3.3'), 'xc': ref('ENR 3.2'), 'xd': ref('ENR 3.2')})
    c.eq({z: (v['state'], v['cause'], v['done'], v['n'], v.get('gaps')) for z, v in gapped.items()},
         {'xa': ('to-resume', 'gap-declared', 1, 1, gap), 'xb': ('to-resume', 'sections-unread', 1, 2, gap), 'xc': ('up-to-date', 'all-read', 1, 1, None), 'xd': ('up-to-date', 'all-read', 1, 1, None)},
         'the rule of the ergonomist (SOG-0765): « up to date » is every known section read AND no declared gap — a reader that reads all but whose profile declares a gap is to resume with the cause `gap-declared`, the degree unchanged (1 section of 1 known), the gaps listed (code and edition); a reader that misses a section stays `sections-unread` and still lists its gaps; a profile without a gap is as before; a code outside the closed list, an edition that is not a day or a thing that is not a gap declare nothing', what='gaps')
    schema = json.loads((ROOT / 'frame' / 'aerodb' / 'sources' / 'schema.json').read_text(encoding='utf-8'))['properties']['gaps']
    from aip.common import REASONS, REFUSAL_CODES, REFUSAL_FAMILY
    c.eq((sorted(REFUSAL_FAMILY), sorted(REFUSAL_CODES), set(REFUSAL_FAMILY.values()), GAP_CODES, [k for k, f in REFUSAL_FAMILY.items() if f == 'reader']),
         (sorted(REASONS + ('unread-direction',)), sorted(REASONS + ('unread-direction',)), {'package', 'reader'}, ('unread-direction',), ['unread-direction']),
         'the TWO FAMILIES of a refusal of reading are ONE closed table in `aip.common` that names every refusal once (the eight reasons of the readers and `unread-direction`): « the package is not the right one » (`package`: a gesture exists) and « the reader does not know yet » (`reader`: none today); the codes that a profile may declare as a gap are the second family ONLY', what='families')
    c.eq(sorted(c_ for c_ in REFUSAL_CODES if c_ not in GAP_CODES) == sorted(REASONS) and not [x for x in REASONS if x in GAP_CODES], True, 'no refusal of the first family can be declared as a gap', what='no package gap')
    c.eq((tuple(schema['items']['properties']['code']['enum']), sorted(schema['items']['required']), 'unread-direction' in GAP_CODES), (GAP_CODES, ['code', 'edition'], True),
         'the closed list of the codes of a gap is written once in `aip.common` and the schema of the profiles repeats it (a code and an edition, no free text and no count)', what='closed list')
    from aip import schema as S
    bad = [S.errors({**{'id': 'x'}, 'gaps': g}, {'type': 'object', 'properties': {'gaps': schema}}) for g in ([{'code': 'unread-direction'}], [{'code': 'x', 'edition': '2026-11-04'}], [{'code': 'bad-values', 'edition': '2026-13-04'}],
                                                                                                         [{'code': 'bad-values', 'edition': '2026-11-04', 'text': '5 of 21'}], [])]
    c.eq([bool(e) for e in bad], [True] * 5, 'a gap with no edition, a code outside the list, a day that is not one, a free text or an empty list is refused by the schema', what='schema refuses')
    pkg = [S.errors({'id': 'x', 'gaps': [{'code': code, 'edition': '2026-11-04'}]}, {'type': 'object', 'properties': {'gaps': schema}}) for code in REASONS]
    c.eq((all(bool(e) for e in pkg), len(pkg), P.gaps_of([{'gaps': [{'code': code, 'edition': '2026-11-04'} for code in REASONS]}])), (True, 8, []),
         'a gap of the FIRST family (« the package is not the right one »: not-enr, bad-values… every reason of the readers) is refused by the schema and counted by nothing: it is never a declared gap (the second family only)', what='package family refused')
    twice = P.derive({**profiles, 'second': profile('second', 'xb', parts=['3.3', '4.4'])}, references)
    c.eq((twice['xb']['read'], twice['xb']['done'], twice['xb']['source']), (['ENR 3.2', 'ENR 3.3', 'ENR 4.4'], 3, 'second'), 'two profiles of a State: the sections they read are added', what='two profiles')


@case('K795', 'Reader progress, SOG-0754 lot 1 (2): the generator writes the same bytes as the function (atomically, nothing else), `--check` says whether the file is the one that the function gives (0 or 1) and a table of references that cannot be read is refused (2)',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0754 (the ergonomist, 1 Dec 2026): « frame/aerodb/reader_progress.json, généré et commité, jamais retouché à la main ; un cas le dit périmé s\'il diverge de la fonction » — invented references')
def k795(c):
    _tools()
    import build_reader_progress as B
    from aip import sources
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        refs, out = Path(td) / 'refs.json', Path(td) / 'out.json'
        refs.write_text(json.dumps({'schema': 1, 'states': {'xg': ref('ENR 3.2')}}), encoding='utf-8')
        run = lambda *a: subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_reader_progress.py'), '--references', str(refs), '--out', str(out), *a], capture_output=True, text=True, encoding='utf-8', timeout=60)
        first = run()
        debt = 'debt of the reference' in first.stderr
        body = out.read_text(encoding='utf-8')
        want = B.text(B.build(sources.load(), {'xg': ref('ENR 3.2')}))
        ok = run('--check').returncode
        out.write_text(body.replace('"to-do"', '"to-resume"'), encoding='utf-8')
        stale = run('--check').returncode
        refs.write_text('not json', encoding='utf-8')
        broken = run().returncode
        c.eq((first.returncode, body == want, ok, stale, broken, sorted(p.name for p in Path(td).iterdir()), debt), (0, True, 0, 1, 2, ['out.json', 'refs.json'], True), 'the command writes the table, `--check` says 0 when it is the one of the function and 1 when it is not, an unreadable table of references is refused, nothing else is written, and the report of the run lists the States that a reader reads and the reference lacks (a debt of the reference)', what='command')
    table = json.loads(body)
    c.eq((table['schema'], table['layer'], table['sections']), (1, 'routes-points', ['ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4']), 'the table names its layer and the closed list of its sections', what='head')


@case('K796', 'Reader progress, SOG-0754 lot 1 (3): the COMMITTED table frame/aerodb/reader_progress.json is the one that the function gives on the real profiles and the committed references (otherwise it is STALE: red), it is public only, and every reader is DESCRIBED — no State says « reader-undescribed » at the delivery; the datasets (SIA, NATS, ENAIRE) are read as datasets (the four sections), from the family of the profile, with no field of its own',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0754 (the ergonomist, 1 Dec 2026): « AeroDB décrit les sept profils anciens dans le même lot : aucun État dans ce cas à la livraison ; un cas le dit périmé s\'il diverge de la fonction ; contenu public seulement » — read on the committed files')
def k796(c):
    _tools()
    import build_reader_progress as B
    from aip import sources
    path = ROOT / 'frame' / 'aerodb' / 'reader_progress.json'
    text = path.read_text(encoding='utf-8')
    references = json.loads((ROOT / 'frame' / 'aerodb' / 'source_references.json').read_text(encoding='utf-8'))['states']
    want = B.text(B.build(sources.load(), references))
    c.eq(text == want, True, 'the committed table is the one that the function gives: if a profile or the references change, it is regenerated (`python tools/build_reader_progress.py`), never edited', what='fresh')
    table = json.loads(text)
    states = table['states']
    c.eq({z: v['cause'] for z, v in states.items() if v['cause'] == 'reader-undescribed'}, {}, 'every profile of the layer says what its reader reads (`members` or `layout.parts`): no State is « undescribed »', what='described')
    c.eq(({z: v['state'] for z, v in states.items() if not v['referenced']}, {z: v['state'] for z, v in states.items() if v['cause'] == 'reader-to-write'}), ({'al': 'up-to-date', 'es': 'up-to-date', 'kz': 'up-to-date'}, {}), 'the States that the reference does not tell are named: Albania (its profile of the Balkans lot), Spain and Kazakhstan (its profile of 18 Dec 2026, « extend the airways and points by declaration ») have a reader and no line of the reference (a debt of the reference; Slovenia has one since the atlas retains its two members), no State of the reference is left without a reader (Hungary, the last one, has had one since 4 December 2026)', what='named')
    c.eq(tuple(states['hu'][k] for k in ('state', 'cause', 'source', 'family', 'done', 'n', 'unread')), ('up-to-date', 'all-read', 'hungarocontrol', 'fra_points', 4, 4, []),
         'Hungary: the profile `hungarocontrol` reads the four sections of the reference, by the family of the FRA points', what='Hungary')
    si = states['si']
    c.eq((si['state'], si['cause'], si['done'], si['n'], si['read'], si['gaps'], [z for z, v in states.items() if v.get('gaps')]), ('to-resume', 'gap-declared', 2, 2, ['ENR 3.2', 'ENR 4.4'], [{'code': 'unread-direction', 'edition': '2026-11-04'}], ['si']),
         'Slovenia (SOG-0765): every known section is read (2 of 2) and the profile declares the gap `unread-direction` found in the edition of 4 November 2026 of the publisher: the State is to resume, not up to date; no other State declares a gap; no count of legs, no free text', what='Slovenia')
    private = [w for w in ('sha256', 'bytes', 'root', 'workstation', '/original/', 'C:\\\\', 'password', 'token', 'deposit', 'address', 'http') if w in text] + re.findall(r'[0-9a-f]{32,}', text)
    c.eq(private, [], 'nothing private in the table: codes, sections, counts, families, publishers, days of the publisher', what='public')
    datasets = {sid: (sources.load()[sid]['reader'], states[sources.load()[sid]['zone']]['reads'], states[sources.load()[sid]['zone']]['done']) for sid in ('sia', 'nats', 'enaire')}
    c.eq(datasets, {'sia': ('sia', 'dataset', 4), 'nats': ('aixm5', 'dataset', 4), 'enaire': ('aixm5', 'dataset', 4)}, 'SIA, NATS and ENAIRE read an AIXM dataset (the family that their profile already names, no field of its own): every route segment and every designated point of the State, so the four sections, said as a dataset and never as sections read', what='datasets')


def entry(i, zones, kinds=(), reader='proc_layouts'):
    return {'id': i, 'reader': reader, 'zones': tuple(zones), 'kinds': tuple(kinds)}


@case('K798', 'Reader progress, SOG-0754 lot G3 (1): the layer « Procédures » from the register of the readers and the counts of the charts — `n` is the kinds (SID, STAR, IAC) that the reference has for the State OR that its reader is PROVED to read, a State is up to date when every kind is read, to resume when one is not (or when no kind is proved: degree « — »), to do when the register DECLARES it without a reader (even with no chart) or the reference has a chart of a kind and no reader reads it; a State in neither has no line; types are checked',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0754 (the ergonomist, 1 Dec 2026): « {n} = sortes de la référence ∪ sortes lues ; « À faire » : au moins un original de la sorte et aucun lecteur, OU un État que le registre déclare sans lecteur, même sans original ; sans original ni ligne au registre : « Pas de source » ; une sorte sans cas n\'est pas lue » — an invented register and invented counts')
def k798(c):
    _tools()
    import proc_readers
    from aip import progress as P
    c.eq(P.PROC_KINDS, proc_readers.KINDS, 'the closed list of kinds of the layer is the one of the register', what='kinds')
    registry = [entry('all', ('xa',), ('SID', 'STAR', 'IAC')), entry('part', ('xb',), ('SID',)), entry('blind', ('xc',)), entry('norefs', ('xd',), ('IAC',)), entry('none', ('xe', 'xf'), reader=None),
                entry('both', ('xg',), ('SID',)), entry('second', ('xg',), ('STAR',)), entry('notazone', (), ('SID',)), 'junk', {'id': 'weird', 'reader': 'proc', 'zones': 7}]
    references = {'xa': {'procedures': {'SID': 5, 'IAC': 2}}, 'xb': {'procedures': {'SID': 1, 'STAR': 4, 'IAC': 2}}, 'xc': {'procedures': {'SID': 1}}, 'xe': {'procedures': {'STAR': 1}}, 'xh': {'procedures': {'IAC': 3}},
                  'xi': {'procedures': {'XYZ': 3, 'SID': 0, 'STAR': True}}, 'xj': [1], 'xk': {'documents': []}, 'xg': {'procedures': {'IAC': 1}}}
    out = P.derive_procedures(registry, references)
    c.eq({z: (v['state'], v['cause'], v['done'], v['n'], v['read'], v['unread']) for z, v in out.items()}, {
        'xa': ('up-to-date', 'all-read', 3, 3, ['SID', 'STAR', 'IAC'], []),
        'xb': ('to-resume', 'kinds-unread', 1, 3, ['SID'], ['STAR', 'IAC']),
        'xc': ('to-resume', 'kinds-unproved', None, None, [], []),
        'xd': ('up-to-date', 'all-read', 1, 1, ['IAC'], []),
        'xe': ('to-do', 'reader-to-write', 0, 1, [], ['STAR']),
        'xf': ('to-do', 'reader-to-write', 0, 0, [], []),
        'xg': ('to-resume', 'kinds-unread', 2, 3, ['SID', 'STAR'], ['IAC']),
        'xh': ('to-do', 'reader-to-write', 0, 1, [], ['IAC'])},
        'a reader proved on every kind is up to date (even when the reference has fewer), one that is not is to resume with the kinds unread, a reader with no proved kind is to resume with « — », a State declared without a reader is to do even with no chart, a State with a chart and no reader is to do, two entries of a State add their kinds; a State in neither, a count that is not a count, a kind that is not one, a register line that is not one: no line, never an exception', what='states')
    c.eq(({z: out[z]['referenced'] for z in ('xa', 'xd', 'xe', 'xf', 'xh')}, out['xb']['documents'], out['xa']['source'], out['xa']['family'], out['xh']['source'], out['xa']['reads'], out['xh']['reads']),
         ({'xa': True, 'xd': False, 'xe': True, 'xf': False, 'xh': True}, 7, 'all', 'proc_layouts', None, 'kinds', None),
         'the facts of a line: the reference has charts for the State or not (the reference is what the user RETAINED), the number of charts, the entry of the register and its family, the same fields as the layer of the routes', what='facts')
    c.eq(sorted(P.derive_procedures(registry, {'xa': {'procedures': 'x'}})), ['xa', 'xb', 'xc', 'xd', 'xe', 'xf', 'xg'], 'a register alone gives a line for each State that it names (a reference that is not a table adds none)', what='register alone')


@case('K799', 'Reader progress, SOG-0754 lot G3 (2): the COMMITTED layer « Procédures » of frame/aerodb/reader_progress.json — the States that the register proves (Armenia, Austria, Croatia, France, Germany, Ireland, Italy, Spain, the United Kingdom, the United States), the States with a reader and no proved kind (Georgia) or a missing kind (Belgium), the States without a reader (to do), the degrees, and nothing private (K796 compares the whole file to the function: it is fresh)',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0754 (the ergonomist, 1 Dec 2026): « reader_progress.json porte la couche ; la ligne fixe sur la faiblesse de la référence est un texte d\'écran (BUGS) » — read on the committed files')
def k799(c):
    _tools()
    import proc_readers
    text = (ROOT / 'frame' / 'aerodb' / 'reader_progress.json').read_text(encoding='utf-8')
    layer = json.loads(text)['procedures']
    states = layer['states']
    c.eq((layer['layer'], layer['sections'], list(states) == sorted(states)), ('procedures', ['SID', 'STAR', 'IAC'], True), 'the layer names itself and its closed list of kinds; the States are sorted', what='head')
    by = lambda state, cause=None: sorted(z for z, v in states.items() if v['state'] == state and (cause is None or v['cause'] == cause))
    c.eq((by('up-to-date'), by('to-resume', 'kinds-unproved'), by('to-resume', 'kinds-unread')), (['am', 'at', 'de', 'es', 'fr', 'gb', 'hr', 'it', 'us'], ['ge'], ['be', 'ie']), 'the States that the register proves on every kind that they have (the kinds are proved on invented pages read with no warning: K797), the readers with no proved kind (Georgia), the readers that miss a kind (Belgium: the approaches only; Ireland: the approaches, whose invented pages all carry a warning)', what='readers')
    declared = {z for e in proc_readers.READERS if e['reader'] is None for z in e['zones']}
    c.eq((sorted(declared), sorted(z for z in by('to-do') if z in declared)), (['ca', 'dk', 'fo', 'gl', 'se'], ['ca', 'dk', 'fo', 'gl', 'se']), 'the States that the register declares with no reader are to do, with or without a chart', what='declared none')
    c.eq({z: (v['done'], v['n']) for z, v in states.items() if z in ('fr', 'gb', 'us', 'be', 'pt', 'hr')}, {'fr': (3, 3), 'gb': (3, 3), 'us': (3, 3), 'be': (1, 2), 'pt': (0, 3), 'hr': (1, 1)}, 'the degrees: « {read} kinds read of {n} known »', what='degrees')
    private = [w for w in ('sha256', 'bytes', 'root', 'workstation', '/original/', 'password', 'token', 'deposit', 'http') if w in text] + re.findall(r'[0-9a-f]{32,}', text)
    c.eq(private, [], 'nothing private: codes, kinds, counts, the id of an entry of the register', what='public')


@case('K1247', 'Reader progress, SOG-0782 (c) (1): the layers « Spaces » and « P R D zones » from the register of the official space readers and the table of the references — the owed kinds (FIR, CTA, TMA, CTR; P, R, D) are the same for every State and are a CAPACITY proved by a case; UIR, free route, TRA, TSA, MOA, W and A enter the degree when proved and are never missing; `up-to-date` / `to-resume` (kinds-unread) with a reader; without one, `to-do` where the State is known (the table of the references, or an official reader of any type), no line otherwise',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0782 (c) (the ergonomist, 3 Dec 2026): two types, the same owed kinds for every State, a proved kind is a capacity of the reader; « to do » is not every State')
def k1247(c):
    _tools()
    from aip import progress as P
    reg = [{'id': 'all', 'zones': ('xa',), 'reader': 'r1', 'publisher': 'A', 'proofs': {k: 'K0' for k in ('FIR', 'CTA', 'TMA', 'CTR', 'UIR', 'P', 'R', 'D', 'MOA')}},
           {'id': 'part', 'zones': ('xb',), 'reader': 'r2', 'publisher': 'B', 'proofs': {'CTR': 'K0', 'FRA': 'K0', 'R': 'K0'}},
           {'id': 'a', 'zones': ('xc',), 'reader': 'r3', 'publisher': 'C', 'proofs': {'FIR': 'K0', 'CTA': 'K0'}}, {'id': 'b', 'zones': ('xc',), 'reader': 'r4', 'publisher': 'D', 'proofs': {'TMA': 'K0', 'CTR': 'K0'}},
           {'id': 'prdonly', 'zones': ('xd',), 'reader': 'r5', 'publisher': 'E', 'proofs': {'P': 'K0'}}, {'id': 'counted', 'zones': ('xe',), 'reader': 'r6', 'publisher': 'F', 'proofs': {'UIR': 'K0'}},
           {'id': 'junk', 'zones': 7, 'proofs': []}, 'junk']
    refs = {'xa': {'documents': []}, 'xb': {}, 'xf': {'documents': []}, 'xd': {'procedures': {'SID': 1}}, 'xg': [1], 5: {}}
    air, prd = P.derive_spaces(reg, 'airspace', refs), P.derive_spaces(reg, 'prd', refs)
    brief = lambda r: (r['state'], r['cause'], r['done'], r['n'], r['read'], r['unread'])
    c.eq(brief(air['xa']), ('up-to-date', 'all-read', 5, 5, ['FIR', 'CTA', 'TMA', 'CTR', 'UIR'], []), 'every owed kind proved, UIR counted because proved: up to date, 5 of 5', what='up to date')
    c.eq((brief(air['xb']), brief(air['xc'])), (('to-resume', 'kinds-unread', 2, 5, ['CTR', 'FRA'], ['FIR', 'CTA', 'TMA']), ('up-to-date', 'all-read', 4, 4, ['FIR', 'CTA', 'TMA', 'CTR'], [])),
         'a reader that misses owed kinds is to resume and a proved free route enters the degree; two readers of one State add their proofs', what='resume and union')
    c.eq((brief(prd['xa']), brief(prd['xb']), brief(prd['xd'])), (('up-to-date', 'all-read', 4, 4, ['P', 'R', 'D', 'MOA'], []), ('to-resume', 'kinds-unread', 1, 3, ['R'], ['P', 'D']), ('to-resume', 'kinds-unread', 1, 3, ['P'], ['R', 'D'])),
         'the same rules for the zones P R D', what='prd')
    c.eq((brief(air['xd']), brief(air['xe']), brief(air['xf'])), (('to-do', 'reader-to-write', 0, 4, [], ['FIR', 'CTA', 'TMA', 'CTR']), ('to-resume', 'kinds-unread', 1, 5, ['UIR'], ['FIR', 'CTA', 'TMA', 'CTR']), ('to-do', 'reader-to-write', 0, 4, [], ['FIR', 'CTA', 'TMA', 'CTR'])),
         'a State that the references know and no reader of the type: to do; a counted kind alone still leaves the owed ones to read', what='to do')
    c.eq((sorted(air), sorted(prd), 'xg' in air, 'xa' in air and air['xa']['referenced'], air['xc']['referenced'], air['xc']['source'], air['xc']['reads']), (['xa', 'xb', 'xc', 'xd', 'xe', 'xf'], ['xa', 'xb', 'xc', 'xd', 'xe', 'xf'], False, True, False, 'a', 'sorts'),
         'a State with an official reader of any type is known and has a line in both layers (`xc`, `xe`: spaces of ENR 2 only, « to do » for P R D); no line where nothing is (a junk reference); a reader says its State even outside the references', what='lines')


@case('K1248', 'Reader progress, SOG-0782 (c) (2): the register of the official space readers cites a case that exists for every kind it claims, claims only the kinds of the two types, and the COMMITTED layers of frame/aerodb/reader_progress.json say France, the United Kingdom and Spain complete, Germany and the United States to resume for the spaces of ENR 2; openAIP and X-Plane are in no layer',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0782 (c): a kind of a reader is proved by a case on invented data, official readers only')
def k1248(c):
    _tools()
    import re
    import scope_rows
    import space_register
    ids = set()
    for path in sorted((ROOT / 'tests' / 'v3' / 'cases').glob('*.py')):
        ids |= set(re.findall(r"^@case\('(\w+)'", path.read_text(encoding='utf-8'), re.M))
    allowed = {k for t in scope_rows.SPACE_TYPES for k in scope_rows.SPACE_OWED[t] + scope_rows.SPACE_COUNTED[t]}
    missing = [(e['id'], k, v) for e in space_register.READERS for k, v in e['proofs'].items() if v not in ids]
    c.eq((missing, [(e['id'], k) for e in space_register.READERS for k in e['proofs'] if k not in allowed]), ([], []), 'every proof is a case of the repository and every kind is of the two types', what='proofs')
    c.eq(sorted(e['id'] for e in space_register.READERS), ['dfs', 'enaire', 'faa', 'nats', 'navcan', 'sia', 'ukmil'], 'the official readers only: no openAIP, no X-Plane', what='official')
    table = json.loads((ROOT / 'frame' / 'aerodb' / 'reader_progress.json').read_text(encoding='utf-8'))
    got = {t: {z: (r['state'], r['done'], r['n']) for z, r in table[t]['states'].items() if r['reads']} for t in scope_rows.SPACE_TYPES}
    c.eq(got['airspace'], {'de': ('to-resume', 2, 4), 'es': ('up-to-date', 5, 5), 'fr': ('up-to-date', 6, 6), 'gb': ('up-to-date', 6, 6), 'us': ('to-resume', 2, 4)}, 'the spaces of ENR 2 of the States with a reader', what='airspace layer')
    c.eq(got['prd'], {'ca': ('to-resume', 4, 5), 'de': ('to-resume', 2, 3), 'es': ('up-to-date', 6, 6), 'fr': ('up-to-date', 4, 4), 'gb': ('up-to-date', 7, 7), 'us': ('up-to-date', 6, 6)}, 'the zones P R D of the States with a reader', what='prd layer')
    c.eq((table['airspace']['sections'], table['prd']['sections'], table['schema']), (['FIR', 'CTA', 'TMA', 'CTR', 'UIR', 'FRA'], ['P', 'R', 'D', 'TRA', 'TSA', 'MOA', 'W', 'A'], 1), 'the closed lists of kinds of the two layers', what='sections')


@case('K1250', 'Reader progress, SOG-0782 (c) (3): a State is KNOWN to the two space layers when it is in the table of the references OR has an official reader of ANY type — Canada, whose only space reader reads P R D zones, has its line « to do » in the spaces of ENR 2 (0 of 4), and Armenia, read by a reader of procedures only, has both; a State that nothing knows has no line',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0782 (c) (the ergonomist, 3 Dec 2026): every AIP has an ENR 2 and an ENR 5, so a State that is known has these two chapters: « to do » without a reader')
def k1250(c):
    _tools()
    import space_register
    from aip import progress as P
    table = json.loads((ROOT / 'frame' / 'aerodb' / 'reader_progress.json').read_text(encoding='utf-8'))
    ca, am = table['airspace']['states']['ca'], (table['airspace']['states']['am'], table['prd']['states']['am'])
    c.eq((ca['state'], ca['cause'], ca['done'], ca['n'], ca['unread'], ca['referenced'], table['prd']['states']['ca']['state']), ('to-do', 'reader-to-write', 0, 4, ['FIR', 'CTA', 'TMA', 'CTR'], False, 'to-resume'),
         'Canada: known by its P R D reader, so its spaces of ENR 2 are « to do », with a line, although the table of the references does not know it', what='Canada')
    c.eq(([x['state'] for x in am], [x['referenced'] for x in am]), (['to-do', 'to-do'], [False, False]), 'Armenia, read by a reader of procedures only: known, both layers « to do »', what='another type')
    only = P.derive_spaces(space_register.READERS, 'airspace', {}, others=('qq',))
    c.eq((only['qq']['state'], only['ca']['state'], 'zz' in only), ('to-do', 'to-do', False), 'invented: a State of another reader is known; a State that nothing knows has no line', what='invented')


@case('K1433', 'VAC reader, SOG-0836: the reporting points of a VAC chart are read from the text of an INVENTED page (`vfr_core.extract_document`) — code before or after its coordinates, nothing without the heading, nothing from an impossible latitude or minute, a conflicting duplicate kept once and said',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0836 (the ergonomist, 6 Dec 2026): a reader reads a type when a case of the repository proves it on invented data; the tests of tools/report-vfr/tests_vfr.py need pypdf and are played here on the same invented text, without the library')
def k1433(c):
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    import importlib
    core = importlib.import_module('vfr_core')
    head = 'Points de compte rendu\n'
    read = lambda text: core.extract_document('LFZZ', [{'pdfPage': 1, 'text': text}], {})
    pts = lambda ad: {p['code']: [round(x, 6) for x in p['coordinates']] for p in ad['points']}
    two = read(head + 'E1 45\u00b039\u201903\u2019\u2019N - 000\u00b015\u201909\u2019\u2019W Carrefour\nTour 48\u00b053\u201955\u201dN - 002\u00b033\u201926\u201dEE2\n')
    c.eq(pts(two), {'E1': [-0.2525, 45.650833], 'E2': [2.557222, 48.898611]}, 'a code before its coordinates (E1) and a code after them (E2): longitude first, west negative, degrees, minutes, seconds exact', what='two points')
    c.eq((pts(read('E1 45\u00b039\u201903\u2019\u2019N - 000\u00b015\u201909\u2019\u2019W Carrefour\n')), pts(read(head + 'E1 95\u00b039\u201903\u2019\u2019N - 000\u00b015\u201909\u2019\u2019W Carrefour\n')), pts(read(head + 'E1 45\u00b069\u201903\u2019\u2019N - 000\u00b015\u201909\u2019\u2019W Carrefour\n')), pts(read(''))),
         ({}, {}, {}, {}), 'no heading, a latitude above 90, a minute above 59 and an empty page give no point: nothing is guessed', what='refused')
    dup = read(head + 'E1 45\u00b039\u201903\u2019\u2019N - 000\u00b015\u201909\u2019\u2019W Carrefour\nE1 46\u00b039\u201903\u2019\u2019N - 001\u00b015\u201909\u2019\u2019W Autre\n')
    same = read(head + 'E1 45\u00b039\u201903\u2019\u2019N - 000\u00b015\u201909\u2019\u2019W Carrefour\nE1 45\u00b039\u201903\u2019\u2019N - 000\u00b015\u201909\u2019\u2019W Carrefour\n')
    c.eq((pts(dup), len(dup['pointConflicts']), pts(same), len(same['pointConflicts'])), ({'E1': [-0.2525, 45.650833]}, 1, {'E1': [-0.2525, 45.650833]}, 0),
         'a code printed twice with two positions is kept once and the conflict is said; the same position twice is one point and no conflict', what='duplicates')


@case('K1434', 'Reader progress, SOG-0836: the layers « Ground », « VAC » and « VACH » from the register of the official readers — a State has a line only when the register names it; a proved sort is a case that exists; the COMMITTED layers say Ground started for France, the United Kingdom, Ireland and Sweden, VAC and VACH started for France',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0836 (the ergonomist, 6 Dec 2026): « un lecteur avec un cas du dépôt donne commencé ; aucun à écrire sans preuve ; un État qui ne publie pas ce type ne l\'a pas dans son entrée » — the evidence is a case on invented data, never a measure on the workstation')
def k1434(c):
    _tools()
    import chart_register as R
    from aip import progress as P
    ids = set()
    for path in sorted((ROOT / 'tests' / 'v3' / 'cases').glob('*.py')):
        ids |= set(re.findall(r"^@case\('(\w+)'", path.read_text(encoding='utf-8'), re.M))
    allowed = {k: R.OWED[k] + R.COUNTED[k] for k in R.TYPES}
    entries = [(k, e) for k in R.TYPES for e in R.READERS[k]]
    c.eq(([(k, e['id'], s, v) for k, e in entries for s, v in e['proofs'].items() if v not in ids], [(k, e['id'], s) for k, e in entries for s in e['proofs'] if s not in allowed[k]], sorted(R.READERS)), ([], [], sorted(R.TYPES)),
         'every proof is a case of the repository, every sort is of its type, the register has the three types', what='proofs')
    reg = {'ground': ({'id': 'a', 'zones': ('xa',), 'reader': 'r', 'publisher': 'A', 'proofs': {'NAMES': 'K0', 'POS': 'K0', 'GEOM': 'K0'}}, {'id': 'b', 'zones': ('xb',), 'reader': 'r', 'publisher': 'B', 'proofs': {'ANCHOR': 'K0'}},
                         {'id': 'c', 'zones': ('xc',), 'reader': 'r', 'publisher': 'C', 'proofs': {'NAMES': 'K0', 'OTHER': 'K0', 'POS': 7}}, {'id': 'd', 'zones': ('xc',), 'reader': 'r2', 'publisher': 'C', 'proofs': {'POS': 'K0'}},
                         {'id': 'e', 'zones': ('xd',), 'reader': None, 'publisher': 'E', 'proofs': {}}, {'id': 'junk', 'zones': 7, 'proofs': []}, 'junk')}
    g = P.derive_charts(reg['ground'], 'ground')
    brief = lambda r: (r['state'], r['cause'], r['done'], r['n'], r['read'], r['unread'])
    c.eq((brief(g['xa']), brief(g['xb']), brief(g['xc'])), (('to-resume', 'kinds-unread', 3, 4, ['NAMES', 'POS', 'GEOM'], ['ANCHOR']), ('to-resume', 'kinds-unread', 1, 4, ['ANCHOR'], ['NAMES', 'POS', 'GEOM']), ('to-resume', 'kinds-unread', 2, 3, ['NAMES', 'POS'], ['GEOM'])),
         'every owed sort proved leaves the counted one to prove (not finished); a counted sort alone leaves the owed ones to read; two readers of one State add their proofs; a sort of another type or a proof that is not a case name counts for nothing', what='sorts')
    c.eq((brief(g['xd']), g['xd']['reads'], g['xa']['reads'], sorted(g), P.derive_charts(None, 'vac'), P.derive_charts(reg['ground'], 'vac')['xd']['n']), (('to-do', 'reader-to-write', 0, 3, [], ['NAMES', 'POS', 'GEOM']), None, 'sorts', ['xa', 'xb', 'xc', 'xd'], {}, 3),
         'an entry DECLARED without proof is « to do »; a State the register does not name has no line (nothing from a junk entry); no register, no line', what='lines')
    full = lambda kind: ({'id': 'f', 'zones': ('xf',), 'reader': 'r', 'publisher': 'F', 'proofs': {s: 'K0' for s in R.OWED[kind] + R.COUNTED[kind]}},)
    c.eq(tuple((lambda r: (r['state'], r['cause'], r['done'], r['n'], r['unread']))(P.derive_charts(full(k), k)['xf']) for k in R.TYPES), tuple(('up-to-date', 'all-read', len(R.OWED[k]) + len(R.COUNTED[k]), len(R.OWED[k]) + len(R.COUNTED[k]), []) for k in R.TYPES),
         'a State is finished (up to date) only when EVERY section of its type has a case, the owed ones and the counted one: Ground NAMES, POS, GEOM and ANCHOR; VAC and VACH POINTS, SEQ, TRACES and INVENT', what='finished')
    table = json.loads((ROOT / 'frame' / 'aerodb' / 'reader_progress.json').read_text(encoding='utf-8'))
    c.eq([(k, z) for k in R.TYPES for z, r in table[k]['states'].items() if r['state'] == 'up-to-date' and sorted(r['read']) != sorted(table[k]['sections'])], [], 'in the committed file no State is finished without a case for EACH section of its type (the sections list of the layer)', what='committed finished')
    got = {t: {z: (r['state'], r['cause'], r['done'], r['n'], r['read']) for z, r in table[t]['states'].items()} for t in R.TYPES}
    c.eq(got, {'ground': {'fr': ('to-resume', 'kinds-unread', 1, 3, ['NAMES']), 'gb': ('to-resume', 'kinds-unread', 2, 3, ['NAMES', 'POS']), 'ie': ('to-resume', 'kinds-unread', 1, 3, ['NAMES']), 'se': ('to-resume', 'kinds-unread', 1, 4, ['ANCHOR'])},
               'vac': {'fr': ('to-resume', 'kinds-unread', 2, 4, ['POINTS', 'INVENT'])}, 'vach': {'fr': ('to-resume', 'kinds-unread', 2, 4, ['POINTS', 'INVENT'])}},
         'the committed layers: Ground started for FR, GB, IE and SE (no State finished: nowhere is the geometry of the ground read); VAC started for France (the points, the inventory); VACH started for France (the points of a heliport chart read on an invented page, the inventory); no other State has a line', what='committed')
    c.eq(({t: table[t]['sections'] for t in R.TYPES}, table['schema']), ({'ground': ['NAMES', 'POS', 'GEOM', 'ANCHOR'], 'vac': ['POINTS', 'SEQ', 'TRACES', 'INVENT'], 'vach': ['POINTS', 'SEQ', 'TRACES', 'INVENT']}, 1), 'the closed lists of sorts of the three layers', what='sections')


def _ground_page(icao, designators=('A', 'K1'), aprons=('AIRE NORD', 'AIRE SUD')):
    """An INVENTED page on the model of the semantic markup of the eAIP (spans `SD` and `sdParams` TTWY / TAPRON of AD 2.8; a holding position in the prose of AD 2.9) with an effective date in its head: nothing here is a real page of the SIA."""
    sd = lambda value, params, n: f'<span class="SD" id="ID_{n}">{value}</span><span class="sdParams" style="display: none;">{params}</span>'
    body = ''.join(f'<p>{sd(name, f"TAPRON;TXT_NAME;{100 + i}", 10 + i)}</p>' for i, name in enumerate(aprons)) + ''.join(f'<p>{sd(d, f"TTWY;TXT_DESIG;{200 + i}", 20 + i)}</p>' for i, d in enumerate(designators))
    return (f'<html><head><meta name="EM.effectiveDateStart" content="2026-11-26"/></head><body><div id="{icao}-AD-2.8"><h4>{icao} AD 2.8 APRONS, TAXIWAYS</h4>{body}<p>{sd("NIL", "TTWY;TXT_DESIG;299", 30)}</p></div>'
            f'<div id="{icao}-AD-2.9"><p>{sd("Z9", "TTWY;TXT_DESIG;298", 31)}</p><p>Holding position K1 is marked.</p></div></body></html>')


@case('K1435', 'Ground, France, SOG-0836: the names of the aprons, taxiways and holding positions are read from an INVENTED page FR-AD-2.LFZA-fr-FR.html on the semantic markup of the eAIP (TTWY / TAPRON), by `read()` and by the `FR-AD-2.*-fr-FR.html` pattern of `build` — no position, no geometry, a NIL and a field of another section ignored, a changed page refuses the batch',
      'K', static=True, tags=('procedure-readers', 'aip-ground', 'source-atlas'),
      rule='SOG-0836 (the ergonomist, 6 Dec 2026: « un lecteur avec un cas du dépôt → commencé »): the page is INVENTED on the semantic markup of the eAIP, in the form that K618 and K619 prove for the UK and Ireland; it is not a real page of the SIA (the repository has none of AD 2.8), so the case proves this markup read under the French pattern, not the SIA\'s own pages')
def k1435(c):
    _tools()
    import hashlib
    import aip_ground_names as G
    page = _ground_page('LFZA')
    doc = G.read(page, 'LFZA')
    c.eq([(f['kind'], f['name'], f['native_id'], f['section']) for f in doc['items']],
         [('apron', 'AIRE NORD', 'TAPRON;TXT_NAME;100', 'AD 2.8'), ('apron', 'AIRE SUD', 'TAPRON;TXT_NAME;101', 'AD 2.8'), ('twy', 'A', 'TTWY;TXT_DESIG;200', 'AD 2.8'), ('twy', 'K1', 'TTWY;TXT_DESIG;201', 'AD 2.8'), ('hold', 'K1', None, 'AD 2.9')],
         'the printed names with their native identities; « NIL » and a taxiway field of AD 2.9 are not read; a holding position is named only by the prose of AD 2.9', what='names')
    c.ok(all(f['position'] is None and f['geometry'] is None for f in doc['items']) and doc['installed'] is False, str(doc), 'names alone are never placed on the map')
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / 'work').mkdir()
        file = root / 'work' / 'FR-AD-2.LFZA-fr-FR.html'
        file.write_text(page, encoding='utf-8')
        manifest = {'files': {'work/FR-AD-2.LFZA-fr-FR.html': {'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}, 'work/FR-AD-2.LFZB-fr-FR.html': {'sha256': 'x'}}}
        (root / 'inputs-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        report = G.build(root, root / 'out')
        out = json.loads((root / 'out' / 'France' / 'LFZA.json').read_text(encoding='utf-8'))
        c.eq((report['countries']['France'], report['airports']['LFZA']['country'], out['source']['cycle'], out['source']['authority'], sorted(p.name for p in (root / 'out').iterdir())),
             ({'ad_inputs': 1, 'facts': {'apron': 2, 'twy': 2, 'hold': 1}}, 'France', '2026-11-26', 'France', ['France', 'report.json']), 'the French pattern finds the page, reads it and writes under France with the cycle of its head; a file that the manifest lists and that is absent is not read', what='build')
        file.write_text(page + ' ', encoding='utf-8')
        try:
            G.build(root, root / 'out2')
            refused = False
        except ValueError as e:
            refused = str(e) == 'changed AIP source: work/FR-AD-2.LFZA-fr-FR.html'
        c.eq((refused, (root / 'out2').exists()), (True, False), 'a page whose bytes changed since the manifest refuses the batch and writes nothing', what='changed')
    other = page.replace('LFZA-AD-2.8', 'LFZB-AD-2.8')
    c.eq([(f['kind'], f['name']) for f in G.read(other, 'LFZA')['items']], [('hold', 'K1')], 'a page whose AD 2.8 is of another aerodrome gives nothing of AD 2.8 for this one (only the holding position of its AD 2.9 remains)', what='section of the aerodrome')


@case('K1436', 'VAC and VACH, SOG-0836: the charts of heliports and aerodromes that are dropped are INVENTORIED by name (`AD-2.<code>`, `AD-3.<code>`, `FR-AD-3.<code>-fr-FR`: the chart and its chapters) and the workshop serves the chart and its chapter separately — the two bodies of tools/report-vfr that run on invented data (test_vac_auto, test_vac), replayed here; no reading of a chart',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0836 (the ergonomist, 6 Dec 2026: VACH « commencé » on condition that the tests of tools/report-vfr run on invented data of the repository and a case of tests/v3 plays them): only two of its tests do (the others read the extracts under data/ in their setUpClass), and they prove the inventory and the service, not a reading of a chart')
def k1436(c):
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    import importlib
    from types import SimpleNamespace
    vp, srv = importlib.import_module('vac_parser'), importlib.import_module('vac_server')
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / 'VAC').mkdir()
        (root / 'VACH').mkdir()
        for kind, name in [('VAC', 'AD-2.LFAJ'), ('VAC', 'AD-2.SIV_NE'), ('VACH', 'AD-3.LF001'), ('VACH', 'FR-AD-3.FMEH-fr-FR'), ('VACH', 'AD-3.LFWM'), ('VACH', 'FR-AD-3.LFWM-fr-FR'), ('VACH', 'FR-AD-3.0-fr-FR')]:
            (root / kind / (name + '.pdf')).write_bytes(b'filename inventory fixture')
        entries = vp.inventory(root)
        primary = entries['LFWM']['sources']['VACH']
        c.eq((set(entries), primary['name'], primary['supplements'][0]['name'], sorted(entries['LFAJ']['sources']), sorted(entries['FMEH']['sources'])),
             ({'LFAJ', 'LF001', 'FMEH', 'LFWM'}, 'AD-3.LFWM.pdf', 'FR-AD-3.LFWM-fr-FR.pdf', ['VAC'], ['VACH']),
             'a heliport with a local identifier (LF001) and an overseas one (FMEH) is inventoried; a name that is not a code (SIV_NE, 0) is not; when the chart and its chapter coexist the chart stays primary and the chapter is a supplement', what='inventory')
    with tempfile.TemporaryDirectory() as folder:
        data = Path(folder)
        main, extra = data / 'chart.pdf', data / 'chapter.pdf'
        main.write_bytes(b'map')
        extra.write_bytes(b'chapter')
        vp.write(data / 'index.json', {'aerodromes': [{'icao': 'LF001', 'sources': {'VACH': {'file': str(main), 'supplements': [{'file': str(extra)}]}}}]})
        handler = srv.make_handler(data, 'test-token')
        got = []
        for path in ('/source/VACH/LF001', '/source/VACH/LF001/0'):
            obj = object.__new__(handler)
            obj.path, obj.headers, obj.server, result = path, {'Host': '127.0.0.1:8766'}, SimpleNamespace(server_port=8766), []
            obj.response = lambda status, value, *args, result=result: result.append((status, value))
            obj.do_GET()
            got.append(result[0])
        c.eq(got, [(200, b'map'), (200, b'chapter')], 'the chart of the heliport and its chapter are served separately', what='served')
        obj = object.__new__(handler)
        c.eq(obj.code('/api/ad/LF001'), 'LF001', 'a local heliport identifier is accepted by the routes of the workshop', what='identifier')
        c.eq(_raises(obj.code, '/api/ad/../../escape'), True, 'a path that climbs is refused', what='escape')


@case('K1437', 'VACH, France, SOG-0836: the reporting points and the specific points of a HELIPORT chart are read from the text of an INVENTED page by `vac_parser.extract_points(…, \'VACH\')` — a code before or after its coordinates, the identifier `<code>:VACH:<point>` kept distinct from a VAC\'s, the page that carries them, nothing without the heading, nothing from an impossible minute, the BMC radial stuck to a code removed',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0836 (the ergonomist, 6 Dec 2026: « un VACH inventé lu par vac_parser, avec un contre-exemple »): the page is INVENTED (text of a heliport chart, no PDF library: `extract_points` reads the text that the bounded child gives), on the form of the reporting-point rows of the VAC; it proves the reading of the POINTS of a VACH, not its traces or its sequences')
def k1437(c):
    sys.path.insert(0, str(ROOT / 'tools' / 'report-vfr'))
    import importlib
    vp = importlib.import_module('vac_parser')
    head = 'VACH LFZH - points de compte rendu\n'
    row = '45\u00b039\u203203\u2032\u2032N - 000\u00b015\u203209\u2032\u2032W'
    brief = lambda pts: sorted((p['id'], round(p['coordinates'][0], 6), round(p['coordinates'][1], 6), p['chartKind'], p['pdfPage']) for p in pts)
    two = vp.extract_points([head + 'HA ' + row + ' Pylone\nTour 48\u00b053\u203255\u201dN - 002\u00b033\u203226\u201dE HB\n'], 'LFZH', 'VACH')
    c.eq(brief(two), [('LFZH:VACH:HA', -0.2525, 45.650833, 'VACH', 1), ('LFZH:VACH:HB', 2.557222, 48.898611, 'VACH', 1)],
         'a code before its coordinates (HA) and a code after them (HB): the identifier says VACH, the longitude comes first and the west is negative, the page is kept', what='two points')
    c.eq(vp.extract_points([head + 'HA ' + row + ' Pylone\n'], 'LFZH', 'VAC')[0]['id'], 'LFZH:VAC:HA', 'the same row on a VAC chart gives the identifier of a VAC: the two kinds stay distinct', what='kinds')
    c.eq(brief(vp.extract_points(['page one: no heading', 'Specific points\nHC 45\u00b041\u203203\u2032\u2032N - 000\u00b017\u203209\u2032\u2032E z\n'], 'LFZH', 'VACH')), [('LFZH:VACH:HC', 0.285833, 45.684167, 'VACH', 2)],
         'a heading in English (« Specific points ») on the second page: the point is read and says page 2', what='page 2')
    c.eq((vp.extract_points(['HA ' + row + ' Pylone\n'], 'LFZH', 'VACH'), vp.extract_points([head + 'HA 45\u00b069\u203203\u2032\u2032N - 000\u00b015\u203209\u2032\u2032W Pylone\n'], 'LFZH', 'VACH'), vp.extract_points([], 'LFZH', 'VACH')),
         ([], [], []), 'no heading, a minute above 59 and no page give no point: nothing is guessed', what='refused')
    bmc = vp.extract_points([head + 'BMC ' + row + ' x\nNMNW 45\u00b040\u203203\u2032\u2032N - 000\u00b016\u203209\u2032\u2032W y\n'], 'LFZH', 'VACH')
    c.eq([p['code'] for p in bmc], ['NW'], 'the label BMC is not a point and a BMC radial stuck to a code (NMNW) is cut off', what='BMC')


def _raises(fn, arg):
    try:
        fn(arg)
    except ValueError:
        return True
    return False
