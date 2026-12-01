"""K860-K879: invented interleaved RNAV geometry and published permissions.

Process: supply text and bound native words, assert clear expected facts, then
exercise common conversion and the existing writer refusal. No PDF is opened.
"""
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
from lib import ROOT, case
from cases import aip_interleaved_fixtures as f
from cases.aip_pdf_fixtures import changed, refuses, word


@case('K860', 'Interleaved RNAV: marked inline rows and independent F/B/FB permissions', 'K', static=True, tags=('airways-readers',))
def k860(c):
    """Expect two points, one NM, both source tracks and each printed permission."""
    for flow in ('F', 'B', 'FB'):
        got = f.read(evidence=f.native(flow)); leg = got['segments'][0]
        c.eq((len(got['points']), len(got['segments']), got['stats']['unjoined']), (2, 1, 0), what='geometry')
        c.eq([leg[k] for k in ('nm', 'magTracks', 'dir', 'lower', 'upper')], [1.0, [0, 180], flow, 3000, 20000], what='printed leg')
        c.eq(got['stats']['direction_unknown'], 0, what='known')
    settings = f.profile(); settings['layout']['bandColumn'] = [240, 278]
    evidence = f.native(); evidence[0]['words'] += [word('FL200', 258, 240), word('/', 267, 240), word('FL100', 274, 240), word('1200 FT AMSL', 258, 265)]
    text = f.page().replace('3000 FT AMSL2900 FT AMSL', 'FL1001200 FT AMSL')
    leg = f.read([text], settings=settings, evidence=evidence)['segments'][0]
    c.eq((leg['lower'], leg['upper']), (10000, 20000), what='native limit line excludes minimum altitude')


@case('K861', 'Interleaved RNAV: wrapped names, decimal commas and dash cells', 'K', static=True, tags=('airways-readers',))
def k861(c):
    """Expect wrapped rows to give the same one NM leg and explicit cruising series."""
    for flow in ('F', 'B', 'FB'):
        got = f.read(wrapped=True, evidence=f.native(flow, wrapped=True)); leg = got['segments'][0]
        c.eq((leg['a']['id'], leg['b']['id'], leg['nm'], leg['dir'], leg['lower'], leg['upper']), ('ABCDE', 'FGHIJ', 1.0, flow, 3000, 20000), what='wrapped leg')
    settings = f.profile(True); settings['layout']['bandColumn'] = [240, 278]
    evidence = f.native(wrapped=True); evidence[0]['words'] += [word('FL200', 258, 240), word('10', 248, 260), word('000', 258, 260), word('ft', 267, 260), word('AMSL', 274, 260)]
    text = f.page(wrapped=True).replace('FL 2003 000', 'FL 20010 000')
    leg = f.read([text], settings=settings, evidence=evidence)['segments'][0]
    c.eq((leg['lower'], leg['upper']), (10000, 20000), what='stacked native limits')


@case('K862', 'Interleaved RNAV: header translation on mirrored pages', 'K', static=True, tags=('airways-readers',))
def k862(c):
    """Expect both positive and negative translations to preserve F/B/FB."""
    for offset in (-37, 43):
        for flow in ('F', 'B', 'FB'):
            got = f.read(evidence=f.native(flow, offset=offset))
            c.eq(got['segments'][0]['dir'], flow, what='translated columns')


@case('K863', 'Interleaved RNAV: missing and corrupt evidence stays unread', 'K', static=True, tags=('airways-readers',))
def k863(c):
    """Expect one unknown direction for missing, repeated and nonfinite pages."""
    duplicate = f.native(); duplicate += changed(duplicate)
    wrong = f.native(); wrong[0]['words'][3]['text'] = '460000N'
    broken = f.native(); broken[0]['words'][0]['x0'] = float('nan')
    for evidence in (None, [], f.native(''), duplicate, wrong, broken):
        got = f.read(evidence=evidence)
        c.eq((got['segments'][0]['dir'], got['stats']['direction_unknown']), (None, 1), what='unread')


@case('K864', 'Interleaved RNAV: complete bilingual series versus unsupported cell text', 'K', static=True, tags=('airways-readers',))
def k864(c):
    """Expect unknown permission if either column has an unread or partial label."""
    for value in ('Unknown', 'OddEven', 'Odd'):
        evidence = f.native(); evidence[0]['words'][-1]['text'] = value
        c.eq(f.read(evidence=evidence)['segments'][0]['dir'], None, what='unsupported bilingual cell')
    evidence = f.native(); evidence[0]['words'].append(word('extra', 340, 250))
    c.eq(f.read(evidence=evidence)['stats']['direction_unknown'], 1, what='extra cell text')


@case('K865', 'Interleaved RNAV: repeated aligned headers and inconsistent headers', 'K', static=True, tags=('airways-readers',))
def k865(c):
    """Expect aligned repeat to read, but incompatible column positions to stay unknown."""
    evidence = f.native(); evidence[0]['words'].append(word('series', 300, 130))
    c.eq(f.read(evidence=evidence)['segments'][0]['dir'], 'FB', what='repeated header')
    evidence[0]['words'][-1]['x0'] += 20; evidence[0]['words'][-1]['x1'] += 20
    c.eq(f.read(evidence=evidence)['segments'][0]['dir'], None, what='ambiguous header')


@case('K866', 'Interleaved RNAV: absent reciprocal track never supplies traffic permission', 'K', static=True, tags=('airways-readers',))
def k866(c):
    """Expect B from the right series column even with only the first track printed."""
    text = f.page().replace('000/180', '000/-')
    leg = f.read([text], evidence=f.native('B'))['segments'][0]
    c.eq((leg['magTracks'], leg['dir'], leg['levelDirections']), ([0], 'B', {'B': ['even']}), what='columns decide')
    c.eq(f.read([text])['segments'][0]['dir'], None, what='track cannot decide')


@case('K867', 'Interleaved RNAV: VOR references, totals and invalid own distances', 'K', static=True, tags=('airways-readers',))
def k867(c):
    """Expect no edge from a reference bearing, a total, or incompatible distance."""
    text = f.page()
    for damaged in (text.replace('(RNAV 5)', 'REF'), text.replace('1.0 NM', '20.0 NM'), text.replace('000/180', '361/180'), text.replace('(RNAV 5) 000/180', 'Total DIST:')):
        c.eq(f.read([damaged])['segments'], [], what='not own geometry')


@case('K868', 'Interleaved RNAV: damaged reporting points break the chain', 'K', static=True, tags=('airways-readers',))
def k868(c):
    """Expect no shortcut around unread marked rows or invalid DMS values."""
    text = f.page()
    for damaged in (text.replace('450100N', '456100N'), text.replace('450100N', '950100N'), text.replace('@ FGHIJ', '@ KLMNO\nunread coordinates\n@ FGHIJ'), text.replace('0100000.0000E', 'unknown longitude')):
        c.eq(f.read([damaged])['segments'], [], what='barrier')


@case('K869', 'Interleaved RNAV: H24 availability and another route are distinct', 'K', static=True, tags=('airways-readers',))
def k869(c):
    """Expect an availability note to preserve Z860 and a new heading to reset it."""
    text = f.page().replace('@ FGHIJ', 'H24\nPERM\nMODEL AVAILABILITY\nOTHER NOTE\n@ FGHIJ')
    c.eq(f.read([text])['segments'][0]['route'], 'Z860', what='H24 is a note')
    text = f.page().replace('@ FGHIJ', 'Z861\n@ FGHIJ')
    c.eq(f.read([text])['segments'], [], what='new route boundary')


@case('K870', 'Interleaved RNAV: typed beacon names and four fractional second digits', 'K', static=True, tags=('airways-readers',))
def k870(c):
    """Expect explicitly typed beacon identity, and reject an untyped nearby code."""
    text = f.page().replace('@ FGHIJ 450100N', '@ ModelDME (QZX) 450100.0000N')
    c.eq(f.read([text])['segments'][0]['b']['id'], 'QZX', what='typed beacon')
    text = text.replace('ModelDME (QZX)', 'Model (QZX)')
    c.eq(f.read([text])['segments'], [], what='untyped code')


@case('K871', 'Interleaved RNAV: conflicts remove every incident leg', 'K', static=True, tags=('airways-readers',))
def k871(c):
    """Expect one surviving point, one conflict and zero legs."""
    body = f.page().split('12 NOV')[0] + '\n(RNAV 5) 000/180 1.0 NM\n@ ABCDE 450200N 0100000E\n12 NOV 26\nAIRAC AMDT 05/26'
    got = f.read([body])
    c.eq((len(got['points']), len(got['segments']), got['stats']['conflicting_points']), (1, 0, 1), what='conflict')


@case('K872', 'Interleaved RNAV: country, publisher, part and page sequence are content checks', 'K', static=True, tags=('airways-readers',))
def k872(c):
    """Expect closed refusals for another owner, section, duplicate or missing page."""
    for text in (f.page().replace('XLAND', 'OTHERLAND'), f.page().replace('MODEL AIS', 'OTHER AIS'), f.page(number=2)):
        refuses(c, 'not-enr', lambda: f.read([text]))
    refuses(c, 'not-enr', lambda: f.read([f.page(), f.page()]))
    refuses(c, 'not-routes', lambda: f.read([f.page().replace('ENR 3.2', 'ENR 3.1')]))


@case('K873', 'Interleaved RNAV: dated amendment on every page and bounded future date', 'K', static=True, tags=('airways-readers',))
def k873(c):
    """Expect exact date refusals and the newest printed amendment."""
    for text in (f.page(date='31 FEB 26'), f.page(amdt='unknown'), f.page().replace('12 NOV 26', '')):
        refuses(c, 'no-amendment', lambda: f.read([text]))
    refuses(c, 'no-amendment', lambda: f.converted([f.page(date='12 NOV 29')]))
    readers, _ = f.modules()
    info = readers.load('interleaved_rnav').identify([f.page(), f.page(number=2, date='29 OCT 26', amdt='04/26')], f.profile())
    c.eq(info['latest'], {'date': '2026-11-12', 'amdt': '005/2026'}, what='printed amendment')


@case('K874', 'Interleaved RNAV: adjacent page continuation with native endpoint proof', 'K', static=True, tags=('airways-readers',))
def k874(c):
    """Expect one continued leg and no edge across an unread intermediate page."""
    first = f.page(body='Z860\n@ ABCDE 450000N 0100000E\n(RNAV 5) 000/180 1.0 NM')
    last = f.page(body='@ FGHIJ 450100N 0100000E', number=2)
    evidence = f.native(); second = changed(evidence[0]); second['page'] = 2
    second['words'] = [second['words'][0], *second['words'][5:8]]
    evidence[0]['words'] = [w for w in evidence[0]['words'] if w['text'] not in ('FGHIJ', '450100N', '0100000E')]; evidence.append(second)
    got = f.read([first, last], evidence=evidence)
    c.eq((len(got['segments']), got['segments'][0]['dir']), (1, 'FB'), what='continued source row')
    blank = f.page(body='UNREAD BODY', number=2)
    c.eq(f.read([first, blank, last.replace('3.2-2', '3.2-3')])['segments'], [], what='unknown page barrier')


@case('K875', 'Interleaved RNAV: native route scoping and explicit beacon versus references', 'K', static=True, tags=('airways-readers',))
def k875(c):
    """Expect own route coordinates; another route cannot donate its permission."""
    evidence = f.native(); evidence[0]['words'] += [word('Z861', 100, 400), word('ABCDE', 100, 440), word('450000N', 125, 450), word('0100000E', 175, 450)]
    c.eq(f.read(evidence=evidence)['segments'][0]['dir'], 'FB', what='route scoping')
    evidence[0]['words'].append(word('ABCDE', 100, 220))
    c.eq(f.read(evidence=evidence)['segments'][0]['dir'], None, what='ambiguous own point')


@case('K876', 'Interleaved RNAV: bounded input, flat settings and finite native work', 'K', static=True, tags=('airways-readers',))
def k876(c):
    """Expect closed bounds refusals and discard long lines without backtracking."""
    refuses(c, 'not-enr', lambda: f.read([]))
    refuses(c, 'too-many-pages', lambda: f.read([f.page()] * 201))
    refuses(c, 'too-many-pages', lambda: f.read(['x' * 200001]))
    for key, value in [('bounds', [50, 40, 0, 20]), ('pointMarkers', [-1]), ('routeTotals', 'true'), ('oddWords', [])]:
        settings = f.profile(); settings['layout'][key] = value
        refuses(c, 'bad-values', lambda: f.read(settings=settings))
    start = time.monotonic(); got = f.read([f.page() + '\n' + ' ' * 100000])
    c.eq(len(got['segments']), 1, what='bounded whitespace')
    c.ok(time.monotonic() - start < 1, 'duration', 'bounded input finishes within one second')


@case('K877', 'Interleaved RNAV: another State changes only profile data', 'K', static=True, tags=('airways-readers',))
def k877(c):
    """Expect schema-valid profiles and identical geometry after parameter changes."""
    f.modules()
    from aip import schema, sources
    spec = json.loads((ROOT / 'frame/aerodb/sources/schema.json').read_text(encoding='utf-8'))
    settings = f.profile(); settings.update(id='anotherais', zone='yy', country='YLAND', publisher='Another AIS')
    text = f.page().replace('XLAND', 'YLAND').replace('MODEL AIS', 'ANOTHER AIS')
    c.eq(len(f.read([text], settings=settings)['segments']), 1, what='profile-only State')
    c.eq(schema.errors(settings, spec), [], what='invented profile schema')
    c.eq(sources.problems(), [], what='all deposited profiles valid')


@case('K878', 'Interleaved RNAV: unknown direction refuses the existing atomic writer', 'K', static=True, tags=('airways-readers',))
def k878(c):
    """Expect unread-direction, one local candidate, and no installed source."""
    settings = f.profile(); packet = f.converted(); f.modules()
    import base_upload
    from aip import sets
    eff, dep = packet[4]; rule = sets.Rule(settings); name = rule.file_name(amendment=eff, deposit=dep)
    info = {'name': name, settings['id']: {'geojson': packet[0]}}
    with tempfile.TemporaryDirectory() as folder, patch('aip.sources.load', return_value={settings['id']: settings}):
        try:
            base_upload._write_pdf_enr(folder, info, 12, 'a' * 64, settings['id'])
        except base_upload.Refused as error:
            c.eq(error.code, 'unread-direction', what='mandatory writer refusal')
        else:
            c.eq('installed', 'unread-direction', what='mandatory writer refusal')
        c.eq((Path(folder) / 'sia').exists(), False, what='no source write')
        c.eq(len(list((Path(folder) / 'local/directions').rglob('*.candidate.json'))), 0, 'no candidate is kept: what nothing re-reads is not kept (SOG-0766, the last refusal says it)', what='no candidate kept')


@case('K879', 'Interleaved RNAV: finite dated derivative and explicit NIL remains no-routes', 'K', static=True, tags=('airways-readers',))
def k879(c):
    """Expect two points/one edge with F permission, and refusal for published NIL."""
    packet = f.converted(evidence=f.native('F')); leg = packet[0]['features'][-1]['properties']
    c.eq((packet[1], packet[2], packet[0]['issue'], leg['dir']), (2, 1, '2026-11-12', 'F'), what='derivative')
    c.eq(packet[0]['skipped']['direction_unknown'], 0, what='directions audited')
    json.dumps(packet[0], allow_nan=False)
    refuses(c, 'no-routes', lambda: f.converted([f.page(body='NIL')]))
