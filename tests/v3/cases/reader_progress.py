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
    c.eq(({z: v['state'] for z, v in states.items() if not v['referenced']}, {z: v['state'] for z, v in states.items() if v['cause'] == 'reader-to-write'}), ({'es': 'up-to-date'}, {}), 'the States that the reference does not tell are named: Spain has a reader (a dataset) and no line of the reference (a debt of the reference; Slovenia has one since the atlas retains its two members), no State of the reference is left without a reader (Hungary, the last one, has had one since 4 December 2026)', what='named')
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
