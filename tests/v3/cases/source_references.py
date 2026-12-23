"""Area K - the table of the PUBLIC references of the sources, drawn from the atlas of the user (SOG-0746 lot F, 1 Dec 2026).

« Prends la page comme la source de tout ce que lisent les lecteurs » (the user): the atlas (tools/source_atlas.py) is the reference of what the readers read; `tools/build_source_references.py` keeps of its catalogue only what is PUBLIC (names of documents, sections, publishers, official https addresses, the dates of the PUBLISHER) in `frame/aerodb/source_references.json`, and the cases below read that committed table (never the atlas of the user, never his flights or his base).

Rules covered
  * K787 the builder: what it keeps and what it never keeps (a path, a hash, a root, a number of bytes, a deposit date, an address with a query or credentials), the dates only from a name that a rule of a profile separates from the deposit, determinism, the refusals;
  * K788 the committed table: public only, well formed, sorted, every address official https;
  * K789 the alignment: the name of a document of a card (`steps.files`) and of a member of a profile that is a document of the ENR 3.1, 3.2, 3.3 or 4.4 of a State of the table is a document of that State in the table — otherwise RED; the atlas is the reference.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from lib import ROOT, case


def _tools():
    tools = str(ROOT / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)


def atlas():
    """An INVENTED catalogue of the atlas, with everything that must never be kept."""
    sha = 'a' * 64
    return {'schema': 1, 'generatedAt': '2026-12-01T08:00:00+00:00', 'notes': [],
            'countries': [{'id': 'XA', 'names': ['Pays A', 'Country A', 'Land A', 'País A'], 'documents': 3, 'withData': 1, 'reference': sha},
                          {'id': 'XB', 'names': ['Pays B', 'Country B', 'Land B', 'País B'], 'documents': 1, 'withData': 0, 'reference': 'b' * 64}],
            'originals': [
                {'id': sha, 'name': 'XA_ENR_3_2_en.pdf', 'country': 'xa', 'countryNames': ['Pays A'] * 4, 'section': 'ENR 3.2', 'sha256': sha, 'bytes': 12345, 'publisherUrl': 'https://aip.example.org/xa/ENR_3_2.pdf', 'root': 'workstation', 'url': '/original/' + sha, 'data': [], 'copies': 1},
                {'id': 'c' * 64, 'name': 'XA_ENR_3_1_en.pdf', 'country': 'xa', 'section': 'ENR 3.1', 'sha256': 'c' * 64, 'bytes': 10, 'publisherUrl': 'https://user:secret@aip.example.org/xa/ENR_3_1.pdf', 'root': 'replay', 'url': '/original/' + 'c' * 64},
                {'id': 'd' * 64, 'name': 'XA_ENR_4_4_en.pdf', 'country': 'xa', 'section': 'ENR 4.4', 'sha256': 'd' * 64, 'bytes': 10, 'publisherUrl': 'https://aip.example.org/xa/ENR_4_4.pdf?token=private', 'root': 'replay', 'url': '/original/' + 'd' * 64},
                {'id': '9' * 64, 'name': '9' * 64 + '.pdf', 'country': 'xa', 'section': 'ENR 3.2', 'sha256': '9' * 64, 'bytes': 10, 'publisherUrl': None, 'root': 'replay', 'url': '/original/' + '9' * 64},      # the atlas names a review original by its hash when it has no name: a hash never enters the table
                {'id': '1' * 64, 'name': 'XA_SID_ABCD_1.pdf', 'country': 'xa', 'section': 'SID', 'sha256': '1' * 64, 'bytes': 10, 'publisherUrl': 'https://aip.example.org/xa/SID1.pdf', 'root': 'replay'},
                {'id': '2' * 64, 'name': 'XA_SID_ABCD_2.pdf', 'country': 'xa', 'section': 'SID', 'sha256': '2' * 64, 'bytes': 10, 'publisherUrl': None, 'root': 'replay'},
                {'id': '2' * 64, 'name': 'XA_SID_ABCD_2 (copy).pdf', 'country': 'xa', 'section': 'SID', 'sha256': '2' * 64, 'bytes': 10, 'publisherUrl': None, 'root': 'replay'},
                {'id': '3' * 64, 'name': 'XA_IAC_ABCD.pdf', 'country': 'xa', 'section': 'IAC', 'sha256': '3' * 64, 'bytes': 10, 'publisherUrl': None, 'root': 'replay'},
                {'id': '4' * 64, 'name': 'XZ_STAR_EFGH.pdf', 'country': 'xz', 'section': 'STAR', 'sha256': '4' * 64, 'bytes': 10, 'publisherUrl': None, 'root': 'replay'},
                {'id': '5' * 64, 'name': 'bad.pdf', 'country': 'x!', 'section': 'SID', 'sha256': '5' * 64, 'bytes': 10, 'publisherUrl': None, 'root': 'replay'},
                {'id': 'e' * 64, 'name': 'XA_AD_2_XAAA.pdf', 'country': 'xa', 'section': 'AD', 'sha256': 'e' * 64, 'bytes': 10, 'publisherUrl': None, 'root': 'replay', 'url': '/original/' + 'e' * 64},
                {'id': 'b' * 64, 'name': 'C:\\Users\\someone\\XB_ENR_3_2_en.pdf', 'country': 'xb', 'section': 'ENR 3.2', 'sha256': 'b' * 64, 'bytes': 10, 'publisherUrl': 'http://aip.example.org/xb.pdf', 'root': 'installed', 'url': '/original/' + 'b' * 64},
                {'id': 'f' * 64, 'name': 'XB_ENR_3_2_en.pdf', 'country': 'xb', 'section': 'ENR 3.2', 'sha256': 'f' * 64, 'bytes': 10, 'publisherUrl': None, 'root': 'installed', 'url': '/original/' + 'f' * 64}],
            'data': [{'id': 'g' * 64, 'name': 'anslt_lt_enr_20261126_20261130.geojson', 'country': 'lt', 'root': 'installed', 'originals': [], 'url': '/data/g', 'counts': {'features': 3}, 'methods': []},
                     {'id': 'h' * 64, 'name': 'lgs_lv_enr_20261126.geojson', 'country': 'lv', 'root': 'installed', 'originals': [], 'url': '/data/h', 'counts': {}, 'methods': []},
                     {'id': 'i' * 64, 'name': 'avinor_no_enr_20261126_20261129.geojson', 'country': 'no', 'root': 'installed', 'originals': [], 'url': '/data/i', 'counts': {}, 'methods': []},
                     {'id': 'j' * 64, 'name': 'EBBE.json', 'country': 'be', 'root': 'installed', 'originals': [], 'url': '/data/j', 'counts': {}, 'methods': []}]}


@case('K787', 'Source references, SOG-0746 lot F (1): the builder keeps of the atlas only what is PUBLIC — the name of a document of the ENR 3.1, 3.2, 3.3 or 4.4, its section, the name of the State in four languages, the document of reference, an official https address (no credentials, no query, no http) and the dates of the PUBLISHER read in a name of set that a rule of a profile separates from the deposit — and never a path, a hash, a root, a number of bytes or the day of DEPOSIT; deterministic; refuses what is not a catalogue',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0746 (the ergonomist, on the word of the user, 1 Dec 2026): « ne garde que ce qui est PUBLIC : noms de documents, section, éditeur et pays, adresse officielle https, dates de l\'ÉDITEUR ; jamais la date de DÉPÔT ; ni chemin local, ni hash, ni root ; si un nom de jeu ne sépare pas sûrement l\'amendement du dépôt, on ne prend pas la date » — an invented atlas')
def k787(c):
    _tools()
    import build_source_references as B
    table = B.build(atlas())
    xa, xb = table['states']['xa'], table['states']['xb']
    c.eq(([(d['name'], d['section'], d.get('address')) for d in xa['documents']], xa['names'], xa['reference']),
         ([('XA_ENR_3_1_en.pdf', 'ENR 3.1', None), ('XA_ENR_3_2_en.pdf', 'ENR 3.2', 'https://aip.example.org/xa/ENR_3_2.pdf'), ('XA_ENR_4_4_en.pdf', 'ENR 4.4', None)], ['Pays A', 'Country A', 'Land A', 'País A'], {'name': 'XA_ENR_3_2_en.pdf', 'section': 'ENR 3.2'}),
         'the documents of the four sections with the name and the section (a name that is a hash of 32 characters or more is not kept), the address only when it is official and public (credentials, query: dropped; a document of another section: not kept), the names of the State and the document of reference', what='kept')
    c.eq(([(d['name'], d.get('address')) for d in xb['documents']], 'reference' in xb), ([('XB_ENR_3_2_en.pdf', None)], False), 'a name that is a local path or has a character that a name never has is not kept; an `http` address is not kept; a reference that is not a kept document is not said', what='refused names')
    c.eq((xa['procedures'], table['states']['xz'], 'xa' in table['states']), ({'SID': 2, 'IAC': 1}, {'documents': [], 'procedures': {'STAR': 1}}, True),
         'the charts of procedures (SID, STAR, IAC) are COUNTED by State, an original once whatever its copies, a State with charts only has a line with no document, a code of State that is not one is not counted', what='procedures')
    parts = atlas()      # an original of a numbered part of a section, as the atlas names it
    parts['originals'] += [{'id': 't' * 64, 'name': 'XA_ENR_4_4_1_en.pdf', 'country': 'xa', 'section': 'ENR 4.4.1'}, {'id': 'u' * 64, 'name': 'XA_ENR_4_5_1_en.pdf', 'country': 'xa', 'section': 'ENR 4.5.1'}]
    c.eq([(d['name'], d['section']) for d in B.build(parts)['states']['xa']['documents'] if '_4_' in d['name']], [('XA_ENR_4_4_1_en.pdf', 'ENR 4.4'), ('XA_ENR_4_4_en.pdf', 'ENR 4.4')],
         'a numbered part of one of the four sections is a document of that section; a part of another section is not kept', what='parts')
    sia = atlas()      # the atlas files an original by the prefix of its aerodrome: what the SIA publishes is France, whatever the prefix (FM, TF, SO, NT, NL...), and a look-alike host or an address with credentials is not the SIA
    sia['originals'] += [{'id': 'p' * 64, 'name': 'XS_ENR_3_2_en.pdf', 'country': 'xs', 'section': 'ENR 3.2', 'publisherUrl': 'https://www.sia.aviation-civile.gouv.fr/dvd/eAIP_01_JAN_2026/FRANCE/XS_ENR_3_2_en.pdf'},
                         {'id': 'q' * 64, 'name': 'XS_SID_ABCD_1.pdf', 'country': 'xs', 'section': 'SID', 'publisherUrl': 'https://www.sia.aviation-civile.gouv.fr/dvd/eAIP_01_JAN_2026/FRANCE/XS_SID_ABCD_1.pdf'},
                         {'id': 'r' * 64, 'name': 'XT_ENR_3_2_en.pdf', 'country': 'xt', 'section': 'ENR 3.2', 'publisherUrl': 'https://www.sia.aviation-civile.gouv.fr.example.org/XT_ENR_3_2_en.pdf'},
                         {'id': 's' * 64, 'name': 'XU_ENR_3_2_en.pdf', 'country': 'xu', 'section': 'ENR 3.2', 'publisherUrl': 'https://user:secret@www.sia.aviation-civile.gouv.fr/XU_ENR_3_2_en.pdf'}]
    states = B.build(sia)['states']
    c.eq(({z: [d['name'] for d in v['documents']] for z, v in states.items() if z in ('fr', 'xs', 'xt', 'xu')}, states['fr'].get('procedures'), 'xs' in states),
         ({'fr': ['XS_ENR_3_2_en.pdf'], 'xt': ['XT_ENR_3_2_en.pdf'], 'xu': ['XU_ENR_3_2_en.pdf']}, {'SID': 1}, False),
         'the documents and the charts of an original that the SIA publishes are those of France (`fr`), not of the State of the prefix of the aerodrome; a look-alike host, or an address that has credentials (so is no address), stays with its own State', what='SIA is France')
    text = B.text(table)
    leaks = [w for w in ('a' * 64, 'bytes', 'root', 'workstation', 'replay', 'installed', 'secret', 'token', 'C:', 'Users', '/original/', '20261129', '20261130', 'sha256', 'generatedAt') if w in text]
    c.eq(leaks, [], 'no hash, no path, no root, no size, no credential, no day of deposit, no date of generation anywhere in the table', what='private')
    got = {z: table['states'].get(z, {}).get('editions') for z in ('lt', 'lv', 'no', 'be')}
    c.eq(got, {'lt': None, 'lv': None, 'no': None, 'be': None}, 'a set of a State that is not in the table has no entry (the dates ride with the documents of a State, never alone)', what='no state')
    only = atlas()
    only['originals'].append({'id': 'k' * 64, 'name': 'LT_ENR_3_2_en.pdf', 'country': 'lt', 'section': 'ENR 3.2', 'publisherUrl': None})
    only['originals'].append({'id': 'l' * 64, 'name': 'LV_ENR_3_2_en.pdf', 'country': 'lv', 'section': 'ENR 3.2', 'publisherUrl': None})
    only['originals'].append({'id': 'm' * 64, 'name': 'NO_ENR_3_2_en.pdf', 'country': 'no', 'section': 'ENR 3.2', 'publisherUrl': None})
    dated = B.build(only)['states']
    c.eq((dated['lt'].get('editions'), dated['lv'].get('editions'), dated['no'].get('editions')), (['2026-11-26'], ['2026-11-26'], None),
         'the date is the day of effect of the amendment read in the name of a set that a rule of a profile reads (`{amendment}_{deposit}`, `{effective}`), NEVER the day of deposit; a name that no rule of the profile reads has no date', what='publisher dates')
    c.eq((B.text(B.build(atlas())) == text, list(json.loads(text)['states']) == sorted(json.loads(text)['states'])), (True, True), 'deterministic: the same atlas gives the same bytes, the States are sorted', what='deterministic')
    bad = []
    for value in (None, [], {}, {'countries': [], 'originals': [], 'data': 3}, {'countries': 1, 'originals': [], 'data': []}):
        try:
            B.build(value)
            bad.append('accepted')
        except ValueError:
            bad.append('refused')
    c.eq(bad, ['refused'] * 5, 'something that is not the catalogue of the atlas is refused', what='refusals')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        src, out = Path(td) / 'catalogue.json', Path(td) / 'refs.json'
        src.write_text(json.dumps(atlas()), encoding='utf-8')
        run = lambda *a: subprocess.run([sys.executable, str(ROOT / 'tools' / 'build_source_references.py'), '--atlas', str(src), '--out', str(out), *a], capture_output=True, text=True, encoding='utf-8', timeout=60)
        first, check_ok = run(), None
        written = out.read_text(encoding='utf-8')
        check_ok = run('--check').returncode
        out.write_text(written.replace('XA_ENR_3_2', 'XA_ENR_9_9'), encoding='utf-8')
        check_bad = run('--check').returncode
        src.write_text('not json', encoding='utf-8')
        broken = run().returncode
        c.eq((first.returncode, written == text, check_ok, check_bad, broken), (0, True, 0, 1, 2), 'the command writes the table (atomically, nothing else), `--check` says whether the file is the one that the atlas gives (0 or 1), a catalogue that is not readable is refused (2)', what='command')


@case('K788', 'Source references, SOG-0746 lot F (2): the COMMITTED table frame/aerodb/source_references.json is public only and well formed — States in order, documents of the four sections, an address only if it is an official https one with no credential, no query and no fragment, editions as ISO days, nothing else (no hash, no path, no root, no size, no day of deposit)',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0746 (the ergonomist, on the word of the user, 1 Dec 2026): « jamais la date de dépôt (c\'est l\'état de sa base) ; ni chemin local, ni hash, ni root » — read on the committed file, the atlas of the user is not needed')
def k788(c):
    _tools()
    import build_source_references as B
    text = (ROOT / 'frame' / 'aerodb' / 'source_references.json').read_text(encoding='utf-8')
    table = json.loads(text)
    states = table['states']
    c.eq((table['schema'], list(states) == sorted(states), len(states) >= 10, text == B.text(table)), (1, True, True, True), 'the table is read, sorted, the same bytes as the builder writes (nothing hand-edited)', what='shape')
    bad = []
    for z, entry in states.items():
        if set(entry) - {'documents', 'names', 'reference', 'editions', 'procedures'} or not re.fullmatch(r'[a-z]{2,3}', z):
            bad.append((z, 'keys'))
        counts = entry.get('procedures', {})
        if not isinstance(counts, dict) or set(counts) - set(B.PROC_SECTIONS) or not all(type(n) is int and n >= 1 for n in counts.values()):
            bad.append((z, 'procedures'))
        if not entry['documents'] and not counts:
            bad.append((z, 'empty'))
        for d in entry['documents']:
            if set(d) - {'name', 'section', 'address'} or d['section'] not in B.SECTIONS or not B.NAME.match(d['name']) or ('address' in d and B._clean_url(d['address']) != d['address']):
                bad.append((z, d['name']))
        if not all(re.fullmatch(r'20\d{2}-\d{2}-\d{2}', e) for e in entry.get('editions', [])):
            bad.append((z, 'editions'))
        if 'reference' in entry and not any(entry['reference'] == {'name': d['name'], 'section': d['section']} for d in entry['documents']):
            bad.append((z, 'reference'))
    c.eq(bad, [], 'every State has only the documents of the four sections, public addresses, editions as days, counts (never names) of the charts of procedures SID, STAR and IAC, and a reference that is one of its documents', what='public')
    leaks = [w for w in ('sha256', 'bytes', 'root', 'workstation', 'replay', '/original/', 'C:\\\\', 'password', 'token', 'deposit', 'generatedAt') if w in text] + re.findall(r'[0-9a-f]{40,}', text)
    c.eq(leaks, [], 'no hash, no path, no root, no size, no credential, no deposit', what='private')
    c.ok({'fi', 'lv', 'no', 'lt', 'it', 'dk', 'ch', 'cz', 'sk'} <= set(states), str(sorted(states)), 'the States whose profiles and cards the table must keep in line are in it')


def _cards():
    _tools()
    import shutil as sh
    node = sh.which('node')
    if not node:
        from lib import Skip
        raise Skip('node is not here')
    script = """const fs=require('fs'),vm=require('vm');const dir=process.argv[2];
const ctx={document:{currentScript:{src:'http://x/frame/aerodb/catalogue.js'}},location:{href:'http://x/'},navigator:{}};ctx.window=ctx;vm.createContext(ctx);
for(const f of ['airac.js','catalogue.js'])vm.runInContext(fs.readFileSync(dir+'/'+f,'utf8'),ctx,{filename:f});
const C=ctx.AeroCatalogue;console.log(JSON.stringify(C.SOURCES.filter(s=>s.steps&&s.steps.files).map(s=>({id:s.id,zones:s.zones,files:s.steps.files.map(f=>f.name),page:s.steps.page&&s.steps.page.url}))));"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        js = Path(td) / 'dump.js'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), str(ROOT / 'frame' / 'aerodb')], capture_output=True, encoding='utf-8', timeout=60)
    return out.returncode, out.stderr[-300:], json.loads(out.stdout) if out.returncode == 0 else []


SECTION = re.compile(r'ENR[ _.-]?(3)[ _.-]?([1-3])(?![0-9])|ENR[ _.-]?(4)[ _.-]?(4)(?![0-9])', re.I)


def _section(name):
    m = SECTION.search(name)
    return f'ENR {m[1] or m[3]}.{m[2] or m[4]}' if m else None


# the documents that the profiles read and that the atlas of the user has NOT retained (the State has no document of that section in the table): named here, so that a new one is RED until the atlas has it
UNRETAINED = [('sia_eaip_html', 'ENR 3.2')]  # the HTML routes of France (the eAIP, 22-23 Dec 2026): its ENR 3.2 member is a page of the eAIP, not a document of the atlas


@case('K789', 'Source references, SOG-0746 lot F (3): the atlas is the reference — the name of a document of a card (`steps.files`) and of a member of a profile that is a document of the ENR 3.1, 3.2, 3.3 or 4.4 of a State of the table must be a document of that State in the table, otherwise RED; the documents that the atlas has not retained (a State with no document of that section) are named in the case, so that a new one is red until the atlas has it; the address of a card of Finland, Latvia or Norway is on a host of the atlas',
      'K', static=True, tags=('source-atlas',),
      rule='SOG-0746 (the ergonomist, on the word of the user, 1 Dec 2026): « un nom de fichier de fiche ou un membre de profil absent de la table = rouge ; l\'atlas fait foi » — on the committed table')
def k789(c):
    import urllib.parse
    from lib import Skip  # noqa: F401
    _tools()
    from aip import sources
    states = json.loads((ROOT / 'frame' / 'aerodb' / 'source_references.json').read_text(encoding='utf-8'))['states']
    documents = lambda z, section=None: {d['name'] for d in states.get(z, {}).get('documents', []) if section in (None, d['section'])}
    profiles = sources.load()
    retained = {'ee': {'EE-ENR-4.4-en-GB.html'},
                'nl': {'EH-Merged_ENR 3.2-en-GB.html'},
                'si': {'LJ-ENR-3.2-en-GB.html', 'LJ-ENR-4.4-en-GB.html'}}
    c.eq({z: sorted(names - documents(z)) for z, names in retained.items()},
         {z: [] for z in retained}, what='retained package members remain in the public reference')
    red, unretained = [], []
    for sid, p in sorted(profiles.items()):
        z = p['zone']
        if z not in states:
            continue
        for role, value in (p.get('members') or {}).items():
            for member in [value] if isinstance(value, str) else value:
                base = member.rsplit('/', 1)[-1]
                section = _section(base)
                if section is None:
                    continue
                if not documents(z, section):
                    unretained.append((sid, section))
                elif base not in documents(z, section):
                    red.append((sid, role, base))
    c.eq((red, sorted(set(unretained))), ([], sorted(UNRETAINED)), 'every document that a profile reads is a document of its State in the atlas; no reader document is missing from its retained atlas sections', what='profiles')
    code, err, cards = _cards()
    c.ok(code == 0, err, 'the catalogue loads in node')
    red = []
    for card in cards:
        zone = (card['zones'] or [profiles[card['id']]['zone'] if card['id'] in profiles else None])[0]
        if zone not in states:
            continue
        for name in card['files']:
            section = _section(name) if re.fullmatch(r'[A-Za-z]{2}[_-]ENR[ _.-]?[0-9][ _.-]?[0-9](?:_en)?(?: \(1\))?\.pdf', name) else None
            if section in ('ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4') and name not in documents(zone, section):
                red.append((card['id'], name))
    c.eq(red, [], 'every document named by a card is a document of its State in the atlas (the cards of Italy, Switzerland, Denmark, Czechia and Slovakia name them)', what='cards')
    hosts = {}
    for z in ('fi', 'lv', 'no'):
        hosts[z] = {urllib.parse.urlsplit(d['address']).netloc for d in states[z]['documents'] if d.get('address')}
    expect = {'fintraffic': ('fi', 'www.ais.fi'), 'lgs': ('lv', 'ais.lgs.lv'), 'avinor': ('no', 'aim-prod.avinor.no')}
    out = {card['id']: (urllib.parse.urlsplit(card['page']).netloc in hosts[expect[card['id']][0]]) for card in cards if card['id'] in expect}
    c.eq(out, {'fintraffic': True, 'lgs': True, 'avinor': True}, 'the page of the card of Finland, Latvia and Norway is on a host where the atlas took its documents', what='addresses')
