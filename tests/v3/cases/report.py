"""Area G - the Compte rendu screen (modules/report): a write refused by the browser is said, never lost in silence; unsaved work is never
dropped by one tap.  Invented data only: LFXC -> LFXD, F-GXXX, the pilot ABC.

Cases: K2720 K2721 K2722."""
import datetime
import json
import json
import re

from lib import ROOT, case, norm

R = '[data-module="report"]'
# an IndexedDB write ABORTED with QuotaExceededError after its request succeeded: what a full disk does (the form of A381); only the
# paths of the reports and of the draft, only while window.__full is true
_FULL = """(() => { const put = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (v) {
  const r = put.apply(this, arguments);
  if (window.__full && v && typeof v.path === 'string' && /^(cr\\/reports|cache\\/report)\\//.test(v.path)) {
    const tx = this.transaction; try { Object.defineProperty(tx, 'error', { value: new DOMException('The quota has been exceeded.', 'QuotaExceededError') }) } catch (e) {}
    r.addEventListener('success', () => tx.abort()) }
  return r } })()"""


def _flight():
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return [['pilot/ABC/current_flight.json', {
        'schema': 1, 'by': 'fuel', 'updated_at': now, 'started': {'at': now},
        'aircraft': {'type': 'C30J', 'registration': 'F-GXXX'},
        'route': {'text': 'LFXC LFXD', 'dep': 'LFXC', 'arr': 'LFXD', 'altn': '', 'points': [
            {'id': 'LFXC', 'lat': 46.40, 'lon': -0.70}, {'id': 'LFXD', 'lat': 45.60, 'lon': 0.40}], 'distanceNm': 70, 'trackDeg': 140},
        'level': {'ft': 12000}, 'quote': {'block': 1200, 'unit': 'kg'}}, 'document']]


def _drawn(c):
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    c.wait(500)


def _type(c, path, v):
    sel = f'{R} [data-path="{path}"]'
    c.page.fill(sel, v)
    c.page.locator(sel).blur()


def _val(c, path):
    return c.js(f"document.querySelector('{R} [data-path=\"{path}\"]')?.value || ''")


@case('K2720', 'Report: « Enregistrer » refused by the browser (storage full) says so — one note, the cause in the pilot\'s words, never the browser\'s raw '
      'text — and keeps the form; the same tap works once there is room', 'G', tags=('report',), designs=('standard',), screens=True,
      rule='SOG-0606 (the ergonomist: no raw text of the browser anywhere in the saving path; the cause is said by the frame, ctx.writeFailText): '
           'save() had no catch: the refusal was an unhandled rejection and the screen showed nothing; invented flight LFXC -> LFXD, F-GXXX')
def k2720(c):
    c.page.add_init_script(_FULL)
    c.open('report', docs=_flight())
    _drawn(c)
    c.tap(f'{R} [data-do="current"]')
    c.until(f"{'document.querySelector(' + repr(R + ' [data-path=\"aircraft.0.registration\"]') + ').value'} === 'F-GXXX'", what='the flight prefills the form')
    _type(c, 'aircraft.0.callsign', 'TEST 1')
    c.wait(900)
    c.js('window.__full = true')
    c.js("document.querySelector('#fNotes')?.querySelectorAll('.f-note [data-x]').forEach(x => x.click())")
    c.wait(300)
    before = set(c.doc_paths('cr/reports/'))
    c.tap(f'{R} [data-do="save"]')
    c.until("[...document.querySelectorAll('#fNotes .f-note')].some(n => /non enregistr/i.test(n.textContent))", timeout=8000,
            what='a note says the report is not saved')
    notes = [norm(x) for x in c.note_log()]
    c.ok(any('non enregistré' in n and 'plein' in n for n in notes), notes, 'the note says « non enregistré » and the cause « … plein »')
    c.ok(not any(('quota' in n.lower() or 'exceeded' in n.lower()) for n in notes), notes, 'the browser\'s raw text is in no note')
    c.eq(sorted(set(c.doc_paths('cr/reports/')) - before), [], 'nothing written', what='no record')
    c.eq(_val(c, 'aircraft.0.callsign'), 'TEST 1', 'the form keeps what was typed', what='observations')
    c.eq(c.count(f'{R} [data-do="save"]'), 1, 'the save button is still there', what='save button')
    c.shot(f'K2720_{c.design}_{c.width}_refused.png')
    c.js('window.__full = false')
    c.tap(f'{R} [data-do="save"]')
    c.until("/Modification de/.test(document.querySelector('[data-module=report] .rp-head')?.textContent || '')", timeout=8000,
            what='the same tap saves once there is room: the screen passes to « Modification de … »')
    c.eq(len(set(c.doc_paths('cr/reports/')) - before), 1, 'one record written', what='record')
    c.check_errors()


@case('K2721', 'Report: « Nouveau CR » over unsaved work asks first (the typed values are not thrown away by one tap); « Continuer la saisie » keeps them, '
      '« Abandonner » gives the empty form; an untouched form asks nothing', 'G', tags=('report',), designs=('standard',), screens=True,
      rule='value lost between two gestures: « Nouveau CR » emptied the form and the draft at once, no question; the frame\'s ctx.ask is the way a module asks '
           'before a gesture that overwrites (focus on the safe answer); invented flight LFXC -> LFXD, F-GXXX')
def k2721(c):
    c.open('report', docs=_flight())
    _drawn(c)
    c.tap(f'{R} [data-do="new"]')           # an untouched form: nothing to lose, nothing asked
    c.wait(500)
    c.eq(c.count('.f-modal [data-ok]'), 0, 'an untouched form: no question', what='question on a fresh form')
    c.tap(f'{R} [data-do="current"]')
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]').value === 'F-GXXX'", what='the flight prefills the form')
    _type(c, 'aircraft.0.callsign', 'TEST 1')
    c.tap(f'{R} [data-do="new"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='a question is asked')
    c.shot(f'K2721_{c.design}_{c.width}_ask.png')
    c.eq(_val(c, 'aircraft.0.registration'), 'F-GXXX', 'behind the question nothing is lost yet', what='registration')
    # the frame's `danger` option (1290e5f677): « Continuer la saisie » is the filled button, and a tap on the veil answers « no »; a frame without it keeps the rest
    if 'danger' in (ROOT / 'frame' / 'lib' / 'ask_body.js').read_text(encoding='utf-8'):
        c.eq(c.js("[document.querySelector('.f-modal [data-ok]').classList.contains('primary'), document.activeElement === document.querySelector('.f-modal [data-no]')]"),
             [False, True], '« Abandonner » is the outline button, « Continuer la saisie » the filled one with the focus', what='button weights')
        c.page.mouse.click(4, 4)
        c.until("!document.querySelector('.f-modal')", what='a tap on the veil answers « no »')
        c.eq(_val(c, 'aircraft.0.callsign'), 'TEST 1', 'the veil keeps the work', what='kept by the veil')
        c.tap(f'{R} [data-do="new"]')
        c.until("!!document.querySelector('.f-modal [data-ok]')", what='asked again')
    c.tap('.f-modal [data-no]')
    c.wait(500)
    c.eq([_val(c, 'aircraft.0.registration'), _val(c, 'aircraft.0.callsign')], ['F-GXXX', 'TEST 1'], 'the answer « continue » keeps the work', what='kept')
    c.tap(f'{R} [data-do="new"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='asked again')
    c.tap('.f-modal [data-ok]')
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]').value === ''", what='the form is emptied')
    c.eq(c.doc('cache/report/draft.json'), None, 'the draft goes with it', what='draft')
    c.check_errors()


@case('K2722', 'Report: a saved report opened from « Mes derniers CR » or by the hand-over of another module, over unsaved work, asks first; refused, the unsaved '
      'work stays on screen and in the draft', 'G', tags=('report',), designs=('standard',), screens=False,
      rule='value lost between two gestures: opening another report replaced the form and the next keystroke overwrote the draft; the draft restored at '
           'the start counts as unsaved work too; invented reports LFXC -> LFXD, F-GXXX')
def k2722(c):
    saved = {'schema': 1, 'updated_at': '2026-12-20T10:00:00Z', 'family': 'HEMS', 'metadata': {'date': '2026-12-20', 'missionId': 'X-901A'},
             'aircraft': [{'registration': 'F-GAAA', 'type': 'C30J'}], 'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}}
    draft = {'at': '2026-12-23T10:00:00Z', 'path': None, 'missionSeen': True, 'sources': {},
             'mission': {'family': 'HEMS', 'aircraft': [{'registration': 'F-GXXX'}], 'navigation': {'dep': 'LFXC'}}}
    docs = [['cr/reports/2026/X-901A.json', saved, 'document'], ['cache/report/draft.json', draft, 'cache']]
    # 1. the hand-over of Missions over the restored draft
    c.open('report', docs=docs + [['pilot/handoff.json', {'to': 'report', 'from': 'missions', 'at': '2026-12-23T12:00:00Z', 'open': 'cr/reports/2026/X-901A.json'}, 'document']])
    _drawn(c)
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='the hand-over asks before replacing the draft')
    c.shot(f'K2722_{c.design}_{c.width}_handoff_ask.png')
    c.tap('.f-modal [data-no]')
    c.wait(500)
    c.eq(_val(c, 'aircraft.0.registration'), 'F-GXXX', 'refused: the draft stays on screen', what='registration')
    c.ok(c.doc('cache/report/draft.json') is not None, 'draft gone', 'and in the draft')
    # 2. « Mes derniers CR » over the same unsaved work
    c.js(f"document.querySelector('{R} [data-recent]').open = true")
    c.until(f"!!document.querySelector('{R} [data-open]')", what='the saved report is listed')
    c.tap(f'{R} [data-open]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='asked before opening it')
    c.tap('.f-modal [data-ok]')
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]').value === 'F-GAAA'", what='accepted: the saved report is open')
    c.check_errors()


# the read of the current flight by the adapter of Report waits ONCE, when window.__afterRead is set, for it before giving its — then stale — answer (F519's trap)
_K3390_TRAP = """(() => { let real; Object.defineProperty(window, 'FrameData', { configurable: true, get: () => real, set: v => { real = v;
  if (!v || v.__trapped || typeof v.adapter !== 'function') return;
  const make = v.adapter;
  v.__trapped = true;
  v.adapter = decl => { const a = make(decl);
    if (decl?.id !== 'report') return a;
    const get = a.get;
    return { ...a, get: async (path, ...r) => { const x = await get(path, ...r), f = window.__afterRead;
      if (f && /current_flight\\.json$/.test(path)) { window.__afterRead = null; window.__staleReads = (window.__staleReads || 0) + 1; await f() }
      return x } } } } }) })()"""


@case('K3390', 'Report, the end of a started flight with the order FORCED: Report has just read the current flight when Fuel writes a level; the write that ends the flight '
      '(started and progress to null) keeps the level of Fuel', 'G', tags=('report',), designs=('standard',), screens=False,
      rule='The relay, 30 Dec 2026 (D184, F519): the end of the report wrote the current flight by « read, then write » and could erase what another screen had just '
           'written; it goes through rewrite of frame/lib/current_flight.js (conditional put, Frame 0d952fcfb0). Invented flight LFXC -> LFXD, F-GXXX. Red before: the level is lost')
def k3390(c):
    c.page.add_init_script(_K3390_TRAP)
    c.open('report', docs=_flight())
    _drawn(c)
    c.tap(f'{R} [data-do="current"]')
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]').value === 'F-GXXX'", what='the flight prefills the form')
    _type(c, 'aircraft.0.callsign', 'TEST 1')
    c.wait(900)
    c.js("""([path]) => { window.__staleReads = 0; window.__afterRead = async () => {
      const d = FrameData.adapter({ id: 'fuel', reads: ['pilot/'], writes: [{ prefix: 'pilot/', merge: 'record' }] }), cur = (await d.get(path)) || {};
      await d.put(path, { ...cur, level: { ft: 13000 }, by: 'fuel', updated_at: new Date(Math.max(Date.now(), (Date.parse(cur.updated_at || '') || 0) + 1)).toISOString() }) };
      return true }""", ['pilot/ABC/current_flight.json'])
    c.tap(f'{R} [data-do="save"]')
    c.until("window.__staleReads === 1", timeout=8000, what='Report read the flight, then Fuel wrote its level')
    d = c.until_doc('pilot/ABC/current_flight.json', lambda d: d and d.get('started') is None and d.get('by') == 'report', 'the end of the flight written by Report', timeout=8000)
    c.eq([d.get('started'), (d.get('level') or {}).get('ft')], [None, 13000],
         'the flight ended AND the level Fuel wrote in between kept (red before: the level of the read, 12 000 ft)', what='[started, level]')
    c.check_errors()


def _reports_here(c):
    """The numbers of « Mes derniers CR », read again from a fresh mounting of the report (the list is drawn at mounting)."""
    c.js("() => { location.hash = '#flightlog' }")
    c.until("!!document.querySelector('[data-module=flightlog]')", timeout=12000, what='Mes vols is mounted')
    c.wait(1500)
    log = norm(c.text('[data-module=flightlog]'))
    c.js("() => { location.hash = '#report' }")
    _drawn(c)
    c.js(f"document.querySelector('{R} [data-recent]').open = true")
    c.wait(400)
    mine = c.js(f"[...document.querySelectorAll('{R} [data-open]')].map(b => b.dataset.open)")
    return mine, log


@case('K3417', 'Report: a report saved while the repository cannot take it survives the arrival of newer files from another device (still in « Mes derniers CR » and in '
      'Mes vols, sent at the next synchronisation); the same report number written on both sides keeps the newest, the other one in the conflicts, and says so',
      'G', tags=('report', 'data'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist (30 Dec, the V2 register\'s silent loss checked on the V3 path): V3 writes one file per report through the data layer (docs + pending); '
           'a pull never drops a waiting write, a report number written on both sides goes to the conflicts; invented reports LFXC -> LFXD, F-GXXX, F-GBBB')
def k3417(c):
    import json
    import re
    remote = {'head': 'h1', 'tree': {}, 'files': {}, 'n': 1, 'push': 'down'}
    posts = []

    def changes(r):
        r.fulfill(status=200, content_type='application/json', body=json.dumps({'head': remote['head'], 'tree': remote['tree']}))

    def batch(r):
        if remote['push'] == 'down':
            return r.fulfill(status=503, content_type='application/json', body=json.dumps({'error': 'unavailable'}))
        body = json.loads(r.request.post_data or '{}')
        if body.get('parent') != remote['head']:   # the launcher refuses a send from an older head (« data/ a changé »)
            return r.fulfill(status=409, content_type='application/json', body=json.dumps({'error': 'data/ changed'}))
        posts.append(body)
        remote['n'] += 1
        for ch in body.get('changes', []):
            txt = ch.get('text', ch.get('content'))
            if txt is None:
                remote['tree'].pop(ch['path'], None)
                continue
            remote['files'][ch['path']] = txt
            remote['tree'][ch['path']] = f"p{remote['n']}"
        remote['head'] = f"h{remote['n']}"
        r.fulfill(status=200, content_type='application/json', body=json.dumps({'head': remote['head']}))

    def data_file(r):
        path = re.sub(r'^.*?/data/', '', r.request.url.split('?')[0])
        if path in remote['files']:
            return r.fulfill(status=200, content_type='application/json', body=remote['files'][path])
        r.fallback()

    def arrive(path, value):
        """Another device writes `path`: a new head, a new revision of it."""
        remote['n'] += 1
        remote['files'][path] = json.dumps(value)
        remote['tree'][path] = f"x{remote['n']}"
        remote['head'] = f"h{remote['n']}"

    def sync():
        c.wait(3300)   # the launcher transport keeps a head it read for 3 s (HEAD_FRESH)
        return c.js("() => FrameData.sync().then(r => ({ conflicts: r.conflicts || 0, error: String(r.error || r.lastError || '') }), e => ({ error: String(e && e.message || e) }))")

    def save_from_flight():
        c.tap(f'{R} [data-do="current"]')
        c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]').value === 'F-GXXX'", what='the flight prefills the form')
        before = set(c.js("() => FrameData.pendingList ? FrameData.pendingList().then(l => l.map(p => p.path)) : []") or [])
        c.tap(f'{R} [data-do="save"]')
        c.until("/Modification de/.test(document.querySelector('[data-module=report] .rp-head')?.textContent || '')", timeout=8000, what='saved')
        c.wait(400)
        after = c.js("() => FrameData.pendingList().then(l => l.map(p => p.path))")
        new = [x for x in after if x.startswith('cr/reports/') and x not in before]
        c.eq(len(new), 1, 'one report waits in the queue of the device', what='pending')
        return new[0]

    c.context.route(re.compile(r'/__setup/changes'), changes)
    c.context.route(re.compile(r'/__setup/batch'), batch)
    c.context.route(re.compile(r'/data/(cr|pilot)/'), data_file)
    c.open('report', docs=_flight(), wait=False)
    c.until("!!(window.FrameData && FrameData.launcher)", timeout=20000, what='the frame')
    _drawn(c)
    c.js("() => { FrameData.configure({ transport: { ...FrameData.launcher({}), quick: true }, identity: { trigram: 'ABC' } }) }")
    # 1. a report saved while the repository refuses the send (503): it waits on the device
    mine = save_from_flight()
    c.ok(sync().get('error', '') != '', None, 'the send is refused (the repository is down)')
    c.ok(mine in c.js("() => FrameData.pendingList().then(l => l.map(p => p.path))"), mine, 'refused: the report still waits')
    # newer files arrive from another device, without it
    other = {'schema': 1, 'updated_at': '2026-12-31T08:00:00Z', 'by': 'ABC', 'family': 'HEMS', 'metadata': {'date': '2026-12-29', 'missionId': 'X-903B'},
             'aircraft': [{'registration': 'F-GBBB', 'type': 'C30J', 'callsign': 'DISTANT 1'}], 'navigation': {'dep': 'LFXD', 'arr': 'LFXC'}}
    arrive('cr/reports/2026/X-903B.json', other)
    sync()
    c.eq(c.doc('cr/reports/2026/X-903B.json') and c.doc('cr/reports/2026/X-903B.json')['aircraft'][0]['registration'], 'F-GBBB', 'the file of the other device is read', what='arrived')
    c.ok(c.doc(mine) is not None, mine, 'the report of the device is still there after the pull')
    listed, log = _reports_here(c)
    c.ok(mine in listed and 'cr/reports/2026/X-903B.json' in listed, listed, '« Mes derniers CR » lists both reports')
    c.ok('F-GXXX' in log and 'F-GBBB' in log, log[:400], 'Mes vols shows both flights')
    # 2. the next synchronisation sends it
    remote['push'] = 'up'
    sync()
    sent = [ch['path'] for b in posts for ch in b.get('changes', [])]
    c.ok(mine in sent, sent, 'the report waiting on the device leaves at the next synchronisation')
    c.ok(mine not in c.js("() => FrameData.pendingList().then(l => l.map(p => p.path))"), None, 'sent: the queue no longer holds it')
    c.ok(mine in remote['tree'], sorted(remote['tree']), 'the repository has it')
    # 3. the same report number written on both sides, never sent from here: the newest wins, the other is kept and said
    c.tap(f'{R} [data-do="new"]')
    c.wait(600)
    if c.count('.f-modal [data-ok]'):
        c.tap('.f-modal [data-ok]')
    _drawn(c)
    remote['push'] = 'down'
    twin = save_from_flight()
    c.ok(twin != mine, twin, 'a second report, another number')
    theirs = {'schema': 1, 'updated_at': '2099-01-01T00:00:00Z', 'by': 'ABC', 'family': 'HEMS', 'metadata': {'date': twin.split('/')[2] + '-12-30', 'missionId': twin.split('/')[-1][:-5]},
              'aircraft': [{'registration': 'F-GBBB', 'type': 'C30J', 'callsign': 'DISTANT 2'}], 'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}}
    arrive(twin, theirs)
    remote['push'] = 'up'
    c.js("document.querySelector('#fNotes')?.querySelectorAll('.f-note [data-x]').forEach(x => x.click())")
    c.wait(3300)
    c.tap('#fSync')   # « Synchroniser » of the frame: its note says the conflicts
    c.until("FrameData.status().then(s => s.conflicts > 0)", timeout=12000, what='a conflict is counted')
    c.wait(800)
    got = c.doc(twin)
    c.eq(got and got['aircraft'][0].get('callsign'), 'DISTANT 2', 'the newest version (the other device, later updated_at) is the one kept', what='kept')
    lost = c.js(f"() => FrameData.conflicts().then(cs => cs.filter(x => x.path === '{twin}').map(x => JSON.parse(x.lost).aircraft[0].registration))")
    c.eq(lost, ['F-GXXX'], 'the version of this device is kept in the conflicts', what='lost kept')
    notes = [norm(x) for x in c.note_log()]
    chip = norm(c.text('#fSync'))
    # the words of the screen today: the frame's note of the conflicts and its chip (they name no report)
    c.ok(any('1 fichier modifié ailleurs en même temps' in n and 'la version la plus récente est gardée' in n for n in notes), notes, 'the screen says it: the note of the conflicts')
    c.eq(chip, '1 conflit', 'the chip of the frame counts it', what='chip')
    c.shot(f'K3417_{c.width}_conflit.png')
    c.check_errors()


@case('K3419', 'Report: another pilot\'s report (its `by` is not my trigram) opens for reading and printing, but both « Save » buttons are off, the reason '
      'below (« CR de XYZ : seul son auteur le modifie. »); a hand-over to a report that no longer exists says so in a note', 'G', tags=('report',),
      designs=('standard',), screens=True, langs4=True,
      rule='the ergonomist, 30 Dec (report.8, point c): saving another pilot\'s report replaced its `by` and `metadata.reportedBy` by my trigram — the '
           'report left its author\'s Mes vols for mine without a word; the trigram is a guard against a mistake, not a protection; (b) a hand-over to a '
           'missing report showed nothing; invented reports LFXC -> LFXD, F-GAAA, the pilots ABC and XYZ')
def k3419(c):
    W = {'why': {'fr': 'CR de XYZ : seul son auteur le modifie.', 'en': 'Report by XYZ: only its author changes it.',
                 'de': 'Bericht von XYZ: nur sein Verfasser ändert ihn.', 'es': 'Informe de XYZ: solo su autor lo modifica.'},
         'gone': {'fr': 'Ce compte rendu n’existe plus.', 'en': 'This report no longer exists.', 'de': 'Dieser Bericht existiert nicht mehr.',
                  'es': 'Este informe ya no existe.'}}
    lang = c.lang
    c.page.clock.install(time=datetime.datetime(2031, 6, 14, 9, 0, tzinfo=datetime.timezone.utc))   # an invented day for the captures
    path = 'cr/reports/2026/X-901A.json'
    saved = {'schema': 1, 'updated_at': '2026-12-20T10:00:00Z', 'by': 'XYZ', 'family': 'HEMS',
             'metadata': {'date': '2026-12-20', 'missionId': 'X-901A', 'reportedBy': 'XYZ'},
             'aircraft': [{'registration': 'F-GAAA', 'type': 'C30J'}], 'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}}
    hand = lambda p: ['pilot/handoff.json', {'to': 'report', 'from': 'missions', 'at': '2026-12-23T12:00:00Z', 'open': p}, 'document']
    # 1. another pilot's report: read, never saved over
    c.open('report', docs=[[path, saved, 'document'], hand(path)])
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]')?.value === 'F-GAAA'", what='the report of XYZ is open', timeout=12000)
    c.wait(500)
    off = c.js(f"['save', 'savesite'].map(d => document.querySelector('{R} [data-do=' + d + ']')?.disabled)")
    c.eq(off, [True, True], 'both « Save » buttons are off on another pilot\'s report', what='off')
    why = norm(c.js(f"document.getElementById(document.querySelector('{R} [data-do=save]').getAttribute('aria-describedby') || '')?.textContent || ''"))
    c.eq(why, norm(W['why'][lang]), 'the reason below, tied to the button', what='reason')
    c.eq(c.count(f'{R} [data-do="print"]:not([disabled])'), 1, 'printing stays', what='print')
    HEAD = {'fr': 'CR X-901A de XYZ', 'en': 'Report X-901A by XYZ', 'de': 'Bericht X-901A von XYZ', 'es': 'Informe X-901A de XYZ'}
    c.eq(norm(c.text(f'{R} .rp-head .f-muted')), norm(HEAD[lang]), 'the heading says whose report it is, not « Modification de… »', what='heading')
    _type(c, 'aircraft.0.callsign', 'TEST 1')
    c.wait(900)
    c.js(f"document.querySelector('{R} [data-do=save]').click()")   # a click forced on the button off: nothing is written
    c.wait(800)
    got = c.doc(path)
    c.eq([got.get('by'), got['metadata'].get('reportedBy'), got['aircraft'][0].get('callsign')], ['XYZ', 'XYZ', None], 'the file of XYZ is untouched', what='file')
    c.js(f"document.querySelector('{R} .rp-dock').scrollIntoView({{ block: 'end' }})")
    c.shot(f'K3419_{c.design}_{c.width}_{lang}_autre_pilote.png')
    # 1 bis. a report with no `by` but reported by another pilot (`metadata.reportedBy`): the same guard
    c.js("() => FrameData.adapter({ id: 'k3419', writes: [{ prefix: 'cache/report/', policy: 'cache' }] }).remove('cache/report/draft.json')")
    lone = {k: v for k, v in saved.items() if k != 'by'}
    c.open('report', docs=[[path, lone, 'document'], hand(path)])
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]')?.value === 'F-GAAA'", what='the report reported by XYZ is open', timeout=12000)
    c.wait(500)
    c.eq(c.js(f"['save', 'savesite'].map(d => document.querySelector('{R} [data-do=' + d + ']')?.disabled)"), [True, True],
         'no `by`, reported by XYZ: both « Save » buttons are off too', what='reportedBy')
    # 2. a hand-over to a report that no longer exists (on a form with nothing unsaved: the draft of step 1 goes first)
    c.js("() => FrameData.adapter({ id: 'k3419', writes: [{ prefix: 'cache/report/', policy: 'cache' }] }).remove('cache/report/draft.json')")
    c.open('report', docs=[hand('cr/reports/2026/X-999Z.json')])
    _drawn(c)
    c.until("(window.__notes || []).length > 0", what='a note', timeout=8000)
    notes = [norm(x) for x in c.note_log()]
    c.ok(norm(W['gone'][lang]) in notes, notes, 'the note says the report no longer exists')
    c.shot(f'K3419_{c.design}_{c.width}_{lang}_absent.png')
    c.check_errors()


def _held_open(c, extra=None):
    """The saved report X-901A of ABC opened by the hand-over of Missions; its path."""
    path = 'cr/reports/2026/X-901A.json'
    saved = {'schema': 1, 'updated_at': '2026-12-20T10:00:00Z', 'by': 'ABC', 'family': 'HEMS', 'metadata': {'date': '2026-12-20', 'missionId': 'X-901A'},
             'aircraft': [{'registration': 'F-GAAA', 'type': 'C30J'}], 'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}}
    c.page.clock.install(time=datetime.datetime(2031, 6, 14, 9, 0, tzinfo=datetime.timezone.utc))   # an invented day for the captures
    c.open('report', docs=[[path, saved, 'document'],
                           ['pilot/handoff.json', {'to': 'report', 'from': 'missions', 'at': '2026-12-23T12:00:00Z', 'open': path}, 'document']])
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]')?.value === 'F-GAAA'", what='the saved report is open', timeout=12000)
    c.wait(600)
    return path, saved


def _elsewhere(c, path, value):
    """Another writer (a synchronisation, another tab) changes the report under the open form."""
    c.js(f"() => FrameData.adapter({{ id: 'elsewhere', writes: [{{ prefix: 'cr/reports/', merge: 'record' }}] }}).put('{path}', {json.dumps(value)})")


@case('K3460', 'Report: a report open with typing in progress, changed on another device, is never written over in silence — nothing moves on screen, a warning '
      'note; « Save » asks the frame\'s question; « Cancel » writes nothing, « Save my version » replaces and keeps the other version in the conflicts',
      'G', tags=('report', 'data'), designs=('standard',), screens=True, langs4=True,
      rule='the ergonomist, 30 Dec (the half-silent loss found by the probe of K3417): the form kept the losing version and « Save » wrote it over the winner '
           'without a question; now the report is held open by frame/lib/held_doc.js (V3 Frame: the conditional write, its words); invented reports '
           'LFXC -> LFXD, F-GAAA, F-GBBB, the pilot ABC')
def k3460(c):
    MINE = {'fr': 'Enregistrer ma version', 'en': 'Save my version', 'de': 'Meine Version speichern', 'es': 'Guardar mi versión'}
    lang = c.lang
    path, saved = _held_open(c)
    _type(c, 'aircraft.0.callsign', 'MINE 1')
    c.wait(300)
    other = dict(saved, updated_at='2026-12-29T10:00:00Z', aircraft=[{'registration': 'F-GBBB', 'type': 'C30J', 'callsign': 'OTHER 2'}])
    _elsewhere(c, path, other)
    c.wait(1200)
    c.eq([_val(c, 'aircraft.0.registration'), _val(c, 'aircraft.0.callsign')], ['F-GAAA', 'MINE 1'], 'typing in progress: nothing moves on screen', what='kept')
    c.tap(f'{R} [data-do="save"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='« Save » asks first: the report changed elsewhere since it was opened', timeout=8000)
    c.eq(norm(c.text('.f-modal [data-ok]')), norm(MINE[lang]), 'the button of the question', what='button')
    c.page.mouse.move(2, 2)
    c.shot(f'K3460_{c.design}_{c.width}_{lang}_question.png')
    c.tap('.f-modal [data-no]')
    c.wait(600)
    c.eq(c.doc(path)['aircraft'][0].get('callsign'), 'OTHER 2', '« Cancel »: nothing is written, the other version stays', what='cancel')
    c.eq(_val(c, 'aircraft.0.callsign'), 'MINE 1', '« Cancel »: the form stays as typed', what='form')
    c.tap(f'{R} [data-do="save"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='asked again')
    c.tap('.f-modal [data-ok]')
    c.until_doc(path, lambda d: bool(d) and d['aircraft'][0].get('callsign') == 'MINE 1', what='« Save my version » writes it')
    lost = c.js(f"() => FrameData.conflicts().then(cs => cs.filter(x => x.path === '{path}').map(x => JSON.parse(x.lost).aircraft[0].callsign))")
    c.ok('OTHER 2' in lost, lost, 'the replaced version is kept in the conflicts (the sentence of the question is true)')
    c.check_errors()


@case('K3461', 'Report: a report open with nothing typed, changed on another device, is read again — the form shows the latest version and the note says so; « Save » '
      'then writes on that version, never the old one', 'G', tags=('report', 'data'), designs=('standard',), screens=True,
      rule='the ergonomist, 30 Dec (the probe of K3417: after a conflict won by the other device, the open form still showed the losing version, and one tap '
           'on « Save » wrote it back over the winner); frame/lib/held_doc.js reads it again when nothing is typed; invented reports LFXC -> LFXD, F-GAAA, F-GBBB')
def k3461(c):
    path, saved = _held_open(c)
    other = dict(saved, updated_at='2026-12-29T10:00:00Z', aircraft=[{'registration': 'F-GBBB', 'type': 'C30J', 'callsign': 'OTHER 2'}])
    _elsewhere(c, path, other)
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]')?.value === 'F-GBBB'", what='the form shows the latest version', timeout=8000)
    c.until("(window.__notes || []).some(n => n.includes('autre appareil'))", what='the note says it', timeout=4000)
    c.shot(f'K3461_{c.design}_{c.width}_relu.png')
    c.tap(f'{R} [data-do="save"]')
    c.wait(1200)
    c.eq(c.count('.f-modal'), 0, 'no question: the form holds the latest version', what='no question')
    got = c.doc(path)
    c.eq([got['aircraft'][0].get('registration'), got['aircraft'][0].get('callsign')], ['F-GBBB', 'OTHER 2'], 'the save writes on the latest version, never the old one back', what='saved')
    c.check_errors()


@case('K3462', 'Report: a draft of a saved report, restored after the report changed elsewhere, says so at once (the warning of typing in progress) and « Save » '
      'asks before replacing the other version', 'G', tags=('report', 'data'), designs=('standard',), screens=False,
      rule='V3 Frame, the corrected held_doc.js (since / print): the draft keeps the print of the version its typing started on; restored on a version that '
           'changed since, the replacement is asked; invented reports LFXC -> LFXD, F-GAAA, F-GBBB')
def k3462(c):
    path, saved = _held_open(c)
    _type(c, 'aircraft.0.callsign', 'MINE 1')
    c.wait(1500)   # the draft is written (its quiet time)
    c.ok(bool((c.doc('cache/report/draft.json') or {}).get('print')), c.doc('cache/report/draft.json'), 'the draft keeps the print of the version held')
    other = dict(saved, updated_at='2026-12-29T10:00:00Z', aircraft=[{'registration': 'F-GBBB', 'type': 'C30J', 'callsign': 'OTHER 2'}])
    _elsewhere(c, path, other)
    c.wait(600)
    c.open('report', docs=[])   # the screen opened again: the draft is restored over the changed report
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.callsign\"]')?.value === 'MINE 1'", what='the draft is restored', timeout=12000)
    c.until("(window.__notes || []).some(n => n.includes('autre appareil'))", what='the warning at once', timeout=6000)
    c.tap(f'{R} [data-do="save"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='« Save » asks before replacing the other version', timeout=8000)
    c.tap('.f-modal [data-no]')
    c.wait(500)
    c.eq(c.doc(path)['aircraft'][0].get('callsign'), 'OTHER 2', '« Cancel »: the other version stays', what='kept')
    c.check_errors()


@case('K3464', 'Report: a draft of a saved report, restored after the report was deleted elsewhere, says so (« This report no longer exists. ») — the typing stays, '
      'without a path; never a silent new report', 'G', tags=('report', 'data'), designs=('standard',), screens=False, langs4=True,
      rule='the relay, 30 Dec (on 26266c6ba1): the restored draft of a report deleted in between dropped its path in silence, the pilot believed they edited '
           'it and « Save » made it come back; the two other paths said it (TX.gone); invented report X-901A LFXC -> LFXD, the pilot ABC')
def k3464(c):
    GONE = {'fr': 'Ce compte rendu n’existe plus.', 'en': 'This report no longer exists.', 'de': 'Dieser Bericht existiert nicht mehr.',
            'es': 'Este informe ya no existe.'}
    path, saved = _held_open(c)
    _type(c, 'aircraft.0.callsign', 'MINE 1')
    c.wait(1500)   # the draft is written
    c.ok((c.doc('cache/report/draft.json') or {}).get('path') == path, c.doc('cache/report/draft.json'), 'the draft keeps the path of the report')
    c.js(f"() => FrameData.adapter({{ id: 'elsewhere', writes: [{{ prefix: 'cr/reports/' }}] }}).remove('{path}')")
    c.wait(600)
    c.open('report', docs=[])   # the screen opened again: the draft is restored, its report gone
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.callsign\"]')?.value === 'MINE 1'", what='the draft is restored', timeout=12000)
    c.until(f"(window.__notes || []).some(n => n.includes({json.dumps(GONE[c.lang])}))", what='the note says the report no longer exists', timeout=6000)
    c.eq(norm(c.text(f'{R} .rp-head .f-muted')), 'X-901A', 'no path any more: the heading is the number alone, not « Editing… »', what='no path')
    c.check_errors()


@case('K3465', 'Report: a draft whose path is not a report\'s (pilot/…, from a backup received from someone else) is restored without that path — the form is '
      'a new report, the other file is never held, rewritten nor deleted', 'G', tags=('report', 'data', 'security'), designs=('standard',), screens=False,
      rule='Sécurisation, 30 Dec: cache/report/draft.json travels in a backup, an untrusted input; its path was taken as it was (`S.path = d.path`), so a '
           'file received from someone else could aim the report\'s save (and its deletion) at pilot/ or another file; now crOpenPath (cr/reports/, ASCII '
           'segments, .json, no « .. »); invented draft X-901A, the pilot ABC')
def k3465(c):
    victim = 'pilot/XXX/a.json'
    draft = {'at': '2031-06-14T08:00:00Z', 'path': victim, 'missionSeen': True, 'sources': {},
             'mission': {'family': 'HEMS', 'metadata': {'date': '2031-06-12', 'missionId': 'X-901A'}, 'aircraft': [{'registration': 'F-GAAA', 'type': 'C30J'}],
                         'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}}}
    c.page.clock.install(time=datetime.datetime(2031, 6, 14, 9, 0, tzinfo=datetime.timezone.utc))
    c.open('report', docs=[[victim, {'keep': 'me'}, 'document'], ['cache/report/draft.json', draft, 'cache']])
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]')?.value === 'F-GAAA'", what='the draft is restored', timeout=12000)
    c.wait(800)
    c.eq(norm(c.text(f'{R} .rp-head .f-muted')), 'X-901A', 'the draft\'s path is not a report\'s: a new report (the number alone, not « Modification de… »)', what='no path')
    c.eq(c.count(f'{R} [data-erasecard]'), 0, 'no card « Ce compte rendu »: nothing to delete', what='no card')
    c.tap(f'{R} [data-do="save"]')
    c.wait(1500)
    c.eq(c.doc(victim), {'keep': 'me'}, 'the file named by the draft is untouched', what='victim')
    c.ok(not any(q['path'] == victim for q in c.js("() => FrameData.pendingList()")), None, 'no write nor deletion waits on that file')
    c.check_errors()


# an invented day for the clock of the captures (the new form after a deletion shows the date of the day)
_K3418_DAY = datetime.datetime(2031, 6, 14, 9, 0, tzinfo=datetime.timezone.utc)


def _k3418_saved(by='ABC', mid='X-901A'):
    return {'schema': 1, 'updated_at': '2031-06-12T10:00:00Z', 'by': by, 'family': 'HEMS', 'metadata': {'date': '2031-06-12', 'missionId': mid},
            'aircraft': [{'registration': 'F-GAAA', 'type': 'C30J'}], 'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}}


def _k3418_open(c, by='ABC', pending=False):
    """The saved report X-901A opened by the hand-over of Missions. `pending`: X-902A, saved on this device, never sent (a write that waits)."""
    path = 'cr/reports/2031/X-902A.json' if pending else 'cr/reports/2031/X-901A.json'
    c.open('report', docs=[] if pending else [[path, _k3418_saved(by), 'document']] + [
        ['pilot/handoff.json', {'to': 'report', 'from': 'missions', 'at': '2031-06-14T08:00:00Z', 'open': path}, 'document']])
    # a repository (the launcher of the workstation, its routes played by the case: nothing leaves, the send is refused)
    c.until("!!(window.FrameData && FrameData.launcher)", timeout=20000, what='the frame')
    c.js("() => { FrameData.configure({ transport: { ...FrameData.launcher({}), quick: true }, identity: { trigram: 'ABC' } }) }")
    if pending:   # the write that waits, as the report's save leaves it, then the hand-over
        c.wait(2500)   # the frame settles first (its own passage at the start would take the queue in)
        c.js("() => { FrameData.configure({ transport: { ...FrameData.launcher({}), quick: true }, identity: { trigram: 'ABC' } }) }")
        c.js(f"() => FrameData.adapter({{ id: 'k3418', writes: [{{ prefix: 'cr/reports/', merge: 'record' }}, {{ prefix: 'pilot/handoff.json', policy: 'cache' }}] }})"
             f".put('{path}', {json.dumps(_k3418_saved(by, 'X-902A'))})")
        c.ok(any(q['path'] == path and not q['deletion'] for q in c.js("() => FrameData.pendingList()")), None, 'the report waits on the device')
        c.js(f"() => {{ location.hash = '#flightlog' }}")
        c.wait(800)
        c.js(f"() => FrameData.adapter({{ id: 'k3418b', writes: [{{ prefix: 'pilot/handoff.json', policy: 'cache' }}] }}).put('pilot/handoff.json', "
             f"{{ to: 'report', from: 'missions', at: '2031-06-14T08:00:00Z', open: '{path}' }})")
        c.js("() => { location.hash = '#report' }")
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]')?.value === 'F-GAAA'", what='the saved report is open', timeout=12000)
    c.wait(500)
    return path


@case('K3418', 'Report: « Supprimer ce CR » (report.8) — a card at the foot of a saved report; the frame\'s question says whether the report has left the device and '
      'that the flight stays in Mes vols; the deletion leaves a new form and a note with « Annuler », which writes the same file back; the report of '
      'another pilot has the button off, its reason below', 'G', tags=('report',), designs=('standard',), screens=True, langs4=True,
      rule='report.8 (the ergonomist, 30 Dec: (a) the flight stays in Mes vols, « without report » again; (b) a report already sent: its deletion leaves '
           'for everyone, said; (c) another pilot\'s: no deletion — the trigram is a guard against a mistake, not a protection; (d) « Annuler » in the note, no '
           'bin); before: no gesture; invented reports LFXC -> LFXD, F-GAAA, the pilots ABC and XYZ, the day 14 Jun 2031')
def k3418(c):
    # the report as the application reads it (a deletion that waits hides the cached copy)
    app = lambda p: c.js(f"() => Promise.resolve(FrameData.adapter({{ id: 'k3418r', reads: ['cr/'] }}).get('{p}')).catch(() => null)")
    W = {'card': {'fr': 'Ce compte rendu', 'en': 'This report', 'de': 'Dieser Bericht', 'es': 'Este informe'},
         'btn': {'fr': 'Supprimer ce CR', 'en': 'Delete this report', 'de': 'Diesen Bericht löschen', 'es': 'Eliminar este informe'},
         'local': {'fr': 'pas encore quitté cet appareil', 'en': 'not left this device yet', 'de': 'dieses Gerät noch nicht verlassen', 'es': 'no ha salido de este dispositivo'},
         'sent': {'fr': 'pour tous', 'en': 'for everyone', 'de': 'für alle', 'es': 'para todos'},
         'flight': {'fr': 'LFXC → LFXD reste dans Mes vols', 'en': 'LFXC → LFXD stays in My flights', 'de': 'LFXC → LFXD bleibt in Meine Flüge', 'es': 'LFXC → LFXD sigue en Mis vuelos'},
         'done': {'fr': 'CR X-901A supprimé.', 'en': 'Report X-901A deleted.', 'de': 'Bericht X-901A gelöscht.', 'es': 'Informe X-901A eliminado.'},
         'undo': {'fr': 'Annuler', 'en': 'Undo', 'de': 'Rückgängig', 'es': 'Deshacer'},
         'other': {'fr': 'CR de XYZ', 'en': 'Report by XYZ', 'de': 'Bericht von XYZ', 'es': 'Informe de XYZ'}}
    lang = c.lang
    w = lambda k: norm(W[k][lang])
    c.page.clock.install(time=_K3418_DAY)
    c.context.route(re.compile(r'/__setup/changes'), lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps({'head': 'h1', 'tree': {}})))
    c.context.route(re.compile(r'/__setup/batch'), lambda r: r.fulfill(status=503, content_type='application/json', body=json.dumps({'error': 'unavailable'})))
    # 1. a report already sent (in the repository): the card, the question, « Cancel » keeps it
    path = _k3418_open(c)
    saved = app(path)
    c.until(f"!!document.querySelector('{R} [data-erase]')", what='the card « This report » of a saved report', timeout=6000)
    c.ok(w('card') in norm(c.text(f'{R} [data-erasecard]')), c.text(f'{R} [data-erasecard]'), 'the card is titled « Ce compte rendu »')
    c.eq(norm(c.text(f'{R} [data-erase]')), w('btn'), 'its button', what='button')
    c.js(f"document.querySelector('{R} [data-erasecard]').scrollIntoView({{ block: 'center' }})")
    c.shot(f'K3418_{c.design}_{c.width}_{lang}_carte.png')
    c.tap(f'{R} [data-erase]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='the frame asks first')
    ask = norm(c.text('.f-modal'))
    c.ok('X-901A' in ask and w('sent') in ask and w('flight') in ask, ask, 'the question names the report, says it leaves the repository for everyone and that the flight stays')
    c.ok('site' not in ask.lower() and 'sitio' not in ask.lower() and 'website' not in ask.lower(), ask, 'no website address set: no sentence about the website')
    c.page.mouse.move(2, 2)   # the pointer of the tap off the question
    c.shot(f'K3418_{c.design}_{c.width}_{lang}_question_envoye.png')
    c.tap('.f-modal [data-no]')
    c.wait(400)
    c.eq(app(path) is not None, True, '« Annuler » of the question keeps the report', what='kept')
    # 2. « Supprimer »: the file goes, a new form, the note with « Annuler » writes it back
    c.tap(f'{R} [data-erase]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='asked again')
    c.tap('.f-modal [data-ok]')
    c.until(f"Promise.resolve(FrameData.adapter({{ id: 'k3418r', reads: ['cr/'] }}).get('{path}')).then(v => !v)", what='the report is deleted')
    c.ok(any(q['path'] == path and q['deletion'] for q in c.js("() => FrameData.pendingList()")), None, 'its deletion waits to leave for the repository')
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]')?.value === ''", what='a new form')
    c.eq(c.count(f'{R} [data-erase]'), 0, 'a new form has no card', what='no card')
    c.until("[...document.querySelectorAll('#fNotes .f-note')].some(n => n.querySelector('[data-act]'))", what='the note with its action')
    note = norm(c.js("[...document.querySelectorAll('#fNotes .f-note')].find(n => n.querySelector('[data-act]')).textContent"))
    c.ok(w('done') in note and w('undo') in note, note, 'the note says the report is deleted and offers « Annuler »')
    c.js("() => window.scrollTo(0, 0)")
    c.shot(f'K3418_{c.design}_{c.width}_{lang}_annuler.png')
    c.tap('#fNotes .f-note [data-act]')
    c.until(f"Promise.resolve(FrameData.adapter({{ id: 'k3418r', reads: ['cr/'] }}).get('{path}')).then(v => !!v)", what='« Annuler » writes the report back')
    c.eq(app(path), saved, 'the same report, the same content', what='restored')
    # 3. a report saved on this device, never sent: the question says it has not left the device
    path = _k3418_open(c, pending=True)
    c.until(f"!!document.querySelector('{R} [data-erase]')", what='the card', timeout=6000)
    c.tap(f'{R} [data-erase]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='the question')
    ask = norm(c.text('.f-modal'))
    c.ok(w('local') in ask and w('sent') not in ask, ask, 'never sent: « it has not left this device yet »')
    c.page.mouse.move(2, 2)   # the pointer of the tap off the question
    c.shot(f'K3418_{c.design}_{c.width}_{lang}_question_local.png')
    c.tap('.f-modal [data-no]')
    # 4. the report of another pilot: the button off, its reason below
    _k3418_open(c, by='XYZ')
    c.until(f"!!document.querySelector('{R} [data-erase]')", what='the card', timeout=6000)
    c.ok(c.js(f"document.querySelector('{R} [data-erase]').disabled"), None, 'another pilot\'s report: the button is off')
    why = norm(c.js(f"document.getElementById(document.querySelector('{R} [data-erase]').getAttribute('aria-describedby'))?.textContent || ''"))
    c.ok(w('other') in why, why, 'its reason below, tied to the button')
    c.js(f"document.querySelector('{R} [data-erasecard]').scrollIntoView({{ block: 'center' }})")
    c.shot(f'K3418_{c.design}_{c.width}_{lang}_autre_pilote.png')
    c.check_errors()


def _k3463_reopen(c, transport, ledger, site=False):
    """X-901A of ABC, saved and sent, reopened by a hand-over after the transport `transport` (its id, the launcher's routes played by the case) and the V2
    registry `ledger` (its text, or None) are set; `site`: a company website address is set."""
    path = 'cr/reports/2031/X-901A.json'
    docs = [[path, _k3418_saved(), 'document']]
    if site:
        docs.append(['airline/settings.json', {'schema': 1, 'name': 'Compagnie inventée', 'site': 'https://site.example.test', 'pages': {'recordFlight': '/vol.php'}}, 'document'])
    c.open('report', docs=docs)
    c.until("!!(window.FrameData && FrameData.launcher)", timeout=20000, what='the frame')
    c.js(f"() => {{ FrameData.configure({{ transport: {{ ...FrameData.launcher({{}}), id: '{transport}', quick: true }}, identity: {{ trigram: 'ABC' }} }}) }}")
    c.wait(1500)
    if ledger is not None:
        c.js(f"() => FrameData.adapter({{ id: 'k3463', writes: [{{ prefix: 'cr/missions.yaml' }}] }}).put('cr/missions.yaml', {json.dumps(ledger)})")
    c.js("() => { location.hash = '#flightlog' }")
    c.wait(800)
    c.js(f"() => FrameData.adapter({{ id: 'k3463b', writes: [{{ prefix: 'pilot/handoff.json', policy: 'cache' }}] }}).put('pilot/handoff.json', "
         f"{{ to: 'report', from: 'missions', at: '2031-06-14T08:00:00Z', open: '{path}' }})")
    c.js("() => { location.hash = '#report' }")
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]')?.value === 'F-GAAA'", what='the saved report is open', timeout=12000)
    c.until(f"!!document.querySelector('{R} [data-erase]')", what='the card', timeout=6000)
    c.wait(800)
    return path


@case('K3463', 'Report: « Supprimer ce CR » on a device that reaches the repository without a launcher — off, with its reason, only when the V2 registry already '
      'holds the report (a launcher made the copy); offered otherwise; with a website address set, the question says the website entry is not removed',
      'G', tags=('report',), designs=('standard',), screens=True, langs4=True,
      rule='the ergonomist, 30 Dec (report.8, B1-B3): a pilot with only a phone and a repository has no workstation, « from the workstation » would send '
           'them nowhere: the button is off only when cr/missions.yaml holds the entry (then a launcher exists, and only its batch removes that copy, '
           'tools/report_bridge.py); the website sentence only with an address; invented report X-901A LFXC -> LFXD, the pilot ABC, site.example.test')
def k3463(c):
    W = {'launcher': {'fr': 'depuis le poste où tourne le lanceur', 'en': 'from the workstation where the launcher runs',
                      'de': 'auf dem der Starter läuft', 'es': 'desde el puesto donde funciona el lanzador'},
         'site': {'fr': 'cette inscription n’est pas retirée', 'en': 'that entry is not removed', 'de': 'bleibt dieser Eintrag bestehen',
                  'es': 'ese registro no se retira'},
         'sent': {'fr': 'à la prochaine synchronisation, pour tous', 'en': 'at the next synchronisation, for everyone',
                  'de': 'bei der nächsten Synchronisation hinaus, für alle', 'es': 'en la próxima sincronización, para todos'}}
    lang = c.lang
    w = lambda k: norm(W[k][lang])
    c.page.clock.install(time=_K3418_DAY)
    c.context.route(re.compile(r'/__setup/changes'), lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps({'head': 'h1', 'tree': {}})))
    c.context.route(re.compile(r'/__setup/batch'), lambda r: r.fulfill(status=503, content_type='application/json', body=json.dumps({'error': 'unavailable'})))
    ledger = 'missions:\n  - family: HEMS\n    metadata:\n      missionId: "X-901A"\n      date: "2031-06-12"\n'
    # 1. GitHub, the registry holds X-901A: off, its reason tied to it; a forced click asks nothing
    path = _k3463_reopen(c, 'github', ledger)
    c.until(f"document.querySelector('{R} [data-erase]')?.disabled === true", what='the button is off: a launcher made the copy', timeout=6000)
    why = norm(c.text(f'{R} #rpEraseWhy'))
    c.ok(w('launcher') in why, why, 'its reason says where the report is deleted')
    c.eq(c.js(f"document.querySelector('{R} [data-erase]').getAttribute('aria-describedby')"), 'rpEraseWhy', 'the reason is tied to the button', what='tied')
    c.js(f"document.querySelector('{R} [data-erasecard]').scrollIntoView({{ block: 'center' }})")
    c.shot(f'K3463_{c.design}_{c.width}_{lang}_lanceur.png')
    c.js(f"() => {{ const b = document.querySelector('{R} [data-erase]'); b.disabled = false; b.click(); }}")
    c.wait(800)
    c.eq(c.count('.f-modal'), 0, 'a forced click asks nothing', what='forced')
    c.ok(c.doc(path) is not None, None, 'the report stays')
    # 2. GitHub, the registry without X-901A: offered, as on a device with no repository; a website set: its sentence
    path = _k3463_reopen(c, 'github', ledger.replace('X-901A', 'X-777Z'), site=True)
    c.eq(c.js(f"document.querySelector('{R} [data-erase]').disabled"), False, 'no copy in the registry: the deletion is offered', what='offered')
    c.tap(f'{R} [data-erase]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='the frame asks first')
    ask = norm(c.text('.f-modal'))
    c.ok(w('sent') in ask and w('site') in ask, ask, 'the question: the deletion leaves for everyone; the website entry is not removed')
    c.page.mouse.move(2, 2)
    c.shot(f'K3463_{c.design}_{c.width}_{lang}_question_site.png')
    c.tap('.f-modal [data-no]')
    # 3. the launcher, the registry holding X-901A: offered (the launcher's batch removes the copy with the file)
    _k3463_reopen(c, 'launcher', ledger)
    c.eq(c.js(f"document.querySelector('{R} [data-erase]').disabled"), False, 'with the launcher: offered', what='launcher')
    # 4. the question names the report from the FILE to be deleted, never from the form (Sécurisation, 30 Dec): an arrival typed, not saved
    _type(c, 'navigation.arr', 'LFXZ')
    c.wait(300)
    c.tap(f'{R} [data-erase]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='the question')
    ask = norm(c.text('.f-modal'))
    c.ok('LFXC → LFXD' in ask and 'LFXZ' not in ask and 'X-901A' in ask, ask, 'the question says the stored report (X-901A, LFXC → LFXD), not what the form shows')
    c.tap('.f-modal [data-no]')
    c.check_errors()



@case('K3540', 'SOG-0995 Report: on a report already saved, what the pilot removes leaves the file — « Retirer » the measured flight, then « Enregistrer »: the '
      'record has no `measured` any more (it came back from the previous version, written under the form); the fields the screen does not know stay',
      'G', tags=('report',), designs=('standard',), screens=False,
      rule='save() wrote { ...prev, ...form }: a field deleted from the form came back from prev; invented report LFXC -> LFXD, F-GAAA')
def k3540(c):
    if c.lang != 'fr':
        return
    path = 'cr/reports/2026/X-902A.json'
    saved = {'schema': 1, 'updated_at': '2026-12-20T10:00:00Z', 'family': 'HEMS', 'metadata': {'date': '2026-12-20', 'missionId': 'X-902A'},
             'aircraft': [{'registration': 'F-GAAA', 'type': 'C30J'}], 'navigation': {'dep': 'LFXC', 'arr': 'LFXD'},
             'timeline': {'takeoff': '08:00', 'landing': '08:20', 'tz': 'Z'},
             'measured': {'flightId': 'FPM-1', 'fuelKg': 2, 'minutes': 1, 'phases': [{'phase': 'CRUISE', 'minutes': 1, 'fuelKg': 2}]},
             'futureField': {'kept': True}}
    c.open('report', docs=[[path, saved, 'document'],
                           ['pilot/handoff.json', {'to': 'report', 'from': 'missions', 'at': '2026-12-23T12:00:00Z', 'open': path}, 'document']])
    _drawn(c)
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]').value === 'F-GAAA'", what='the saved report is open')
    c.tap(f'{R} .f-steps button[data-step="2"]')
    c.until(f"!!document.querySelector('{R} [data-do=measdrop]')", what='its measured flight said, with « Retirer »')
    c.tap(f'{R} [data-do=measdrop]')
    c.until(f"!document.querySelector('{R} [data-do=measdrop]')", what='removed on screen')
    c.tap(f'{R} [data-do="save"]')
    d = c.until_doc(path, lambda d: d and d.get('updated_at') != saved['updated_at'], 'the report is saved again')
    c.eq(['measured' in d, d.get('futureField')], [False, {'kept': True}], 'the measured flight removed leaves the file; a field the screen does not know stays',
         what='removed')
    c.check_errors()


_K3484_SLOW = r"""(() => { let v; Object.defineProperty(window, 'FrameData', { configurable: true, get: () => v, set: x => { v = x;
  if (!v || v.__slow || typeof v.adapter !== 'function') return;
  const make = v.adapter;
  v.__slow = true;
  v.adapter = decl => { const a = make(decl);
    if (decl?.id !== 'report') return a;
    const get = a.get;
    // la lecture du brouillon du compte rendu prend 700 ms : l'ouverture de l'écran attend, le temps d'en partir
    return { ...a, get: async (path, ...r) => { if (/draft\.json$/.test(path)) { window.__opens = (window.__opens || 0) + 1; await new Promise(f => setTimeout(f, 700)) }
      return get(path, ...r) } } } } }) })()"""


@case('K3484', 'Report left WHILE it opens (the relay, 30 Dec 2026: « Cannot read properties of null (reading \'body\') at render / mount », seen by Essais on A175): '
      'the opening stops after each wait when the screen is no longer its own — left (nothing drawn, no error) or left and opened again at once (the second opening '
      'alone draws the screen and takes the handoff: the fields of the handoff filled ONCE)', 'K', tags=('report',), designs=('standard',), screens=False, night=False)
def k3484(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.page.add_init_script(_K3484_SLOW)
    c.open('flightlog', docs=_flight() + [['pilot/handoff.json', {'to': 'report', 'fresh': True, 'from': 'Essai', 'values': {'aircraft.0.callsign': 'TEST 7'}}, 'document']])
    c.until("!!document.querySelector('[data-module=flightlog]')", timeout=12000, what='Mes vols')
    # partir pendant l'ouverture : rien ne doit casser
    c.js("() => { location.hash = '#report' }")
    c.until("window.__opens === 1", what='the report opening waits on its draft')
    c.js("() => { location.hash = '#flightlog' }")
    c.wait(1500)
    c.check_errors()
    c.eq(c.count(f'{R} .f-steps'), 0, 'left during the opening: nothing of the report drawn', what='left')
    # partir puis revenir aussitôt : la seconde ouverture seule dessine et prend le passage
    c.js("() => { location.hash = '#report' }")
    c.until("window.__opens === 2", what='the second opening')
    c.js("() => { location.hash = '#flightlog' }")
    c.wait(100)
    c.js("() => { location.hash = '#report' }")
    _drawn(c)
    c.wait(1500)
    c.check_errors()
    c.eq([c.count(f'{R} .f-steps'), _val(c, 'aircraft.0.callsign'), len([n for n in c.note_log() if 'rempli' in n])], [1, 'TEST 7', 1],
         'one screen, the handoff taken once by the opening that stayed', what='reopened')


@case('K3482', 'SOG-0989 lot 2, the box « Atterrissage dur » of the report, under the times (the ergonomist, 30 Dec 2026): unchecked at first, no note; checked, its note '
      'appears and takes the focus; saved, the report carries timeline.hardLanding true and the note (what the maintenance reads); unchecked and saved again, neither '
      'is left; never counted among the fields to fill; the read sheet says it. Invented flight LFXC -> LFXD, F-GXXX', 'K', tags=('report',), designs=('standard',),
      screens=True, night=False)
def k3482(c):
    if c.lang != 'fr':
        return
    c.open('report', docs=_flight())
    _drawn(c)
    c.tap(f'{R} [data-do="current"]')
    c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]').value === 'F-GXXX'", what='the flight prefills the form')
    _type(c, 'aircraft.0.callsign', 'TEST 1')
    need = lambda: c.js(f"document.querySelector('{R} .f-steps')?.outerHTML || ''")
    was = need()
    c.eq(c.js(f"() => [document.querySelector('{R} [data-hard]')?.checked, !!document.querySelector('{R} [data-hardnote]'), (document.querySelector('{R} .rp-hard')?.textContent || '').trim()]"),
         [False, False, 'Atterrissage dur'], 'unchecked, no note', what='at first')
    c.tap(f'{R} [data-hard]')
    c.until(f"document.activeElement === document.querySelector('{R} [data-hardnote]')", what='the note appears and takes the focus')
    c.page.fill(f'{R} [data-hardnote]', 'Rebond au toucher')
    c.page.locator(f'{R} [data-hardnote]').blur()
    c.eq(need(), was, 'the box counts nowhere among the fields to fill', what='not a field to fill')
    c.shot(f'K3482_case_{c.width}.png')
    before = set(c.doc_paths('cr/reports/'))
    c.wait(900)
    c.tap(f'{R} [data-do="save"]')
    c.until("/Modification de/.test(document.querySelector('[data-module=report] .rp-head')?.textContent || '')", timeout=8000, what='saved')
    path = sorted(set(c.doc_paths('cr/reports/')) - before)[0]
    tl = c.doc(path)['timeline']
    c.eq([tl.get('hardLanding'), tl.get('hardLandingNote')], [True, 'Rebond au toucher'], 'the report carries the hard landing and its note', what='written')
    c.tap(f'{R} [data-hard]')
    c.until(f"!document.querySelector('{R} [data-hardnote]')", what='the note goes with the box')
    c.wait(900)
    c.tap(f'{R} [data-do="save"]')
    c.until_doc(path, lambda d: 'hardLanding' not in d['timeline'] and 'hardLandingNote' not in d['timeline'], 'unchecked: neither is left', timeout=8000)
    c.check_errors()



# SOG-0994: invented Fuel Phase Monitor journals (never a file of the user) — FPM-7 a flight of 20 windows with a continuous track, FPM-8 a flight
# of 60 windows each 6 NM from the last (60 pieces: more than keepTrack keeps whole, so its track is refused and its measurements kept)
_TRK_HEAD = ['schema_version', 'flight_id', 'phase', 'aircraft_icao', 'registration', 'start_utc', 'end_utc', 'duration_sec', 'fuel_kg',
             'fuel_coverage_pct', 'mean_fuel_flow_kg_h', 'engine_count', 'engine_fuel_flow_kg_h', 'mean_pressure_altitude_ft', 'mean_ias_kt',
             'mean_tas_kt', 'mean_vertical_speed_fpm', 'mean_engine_rpm', 'quality_flags', 'start_lat', 'start_lon', 'end_lat', 'end_lon']


def _trk_rows(fid, t0, n, at):
    """n windows of 15 s of flight `fid` from t0 (seconds after 2026-11-09 00:00Z); at(i) → (start lat, start lon, end lat, end lon)."""
    def z(sec):
        return f'2026-11-09T{sec // 3600:02d}:{sec // 60 % 60:02d}:{sec % 60:02d}Z'
    return [['0.4.1', fid, 'CRUISE', 'XTST', 'F-TEST', z(t0 + 15 * i), z(t0 + 15 * i + 15), 15, 0.5, 100, 120, 1, 120, 8000 + 10 * i, 150, 170, 0,
             2300, '', *at(i)] for i in range(n)]


def _trk_journal(c, tmp):
    from pathlib import Path
    rows = _trk_rows('FPM-7', 8 * 3600, 20, lambda i: (45 + .01 * i, 1.2 + .004 * i, 45.01 + .01 * i, 1.204 + .004 * i)) + \
        _trk_rows('FPM-8', 9 * 3600, 60, lambda i: (46 + .1 * i, 1.5, 46.005 + .1 * i, 1.5))
    f = Path(tmp) / 'FuelPhaseMonitor_test.csv'
    f.write_text('\n'.join(','.join(str(x) for x in r) for r in [_TRK_HEAD] + rows), encoding='utf-8')
    return str(f)


def _trk_form(c):
    c.open('report')
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    for path, v in (('aircraft.0.registration', 'F-TEST'), ('metadata.date', '2026-11-09'), ('timeline.takeoff', '08:00'), ('timeline.landing', '08:20')):
        c.page.fill(f'{R} [data-path="{path}"]', v)
        c.page.locator(f'{R} [data-path="{path}"]').blur()
    c.tap(f'{R} .f-steps button[data-step="2"]')


def _trk_read(c):
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        c.page.set_input_files(f'{R} input[data-measfile]', _trk_journal(c, tmp))
        c.until(f"document.querySelectorAll('{R} [data-measflight]').length === 2", what='the two flights proposed')


_TRK_SAY = {'fr': 'Le trajet est gardé avec le compte rendu\u202f: toute la compagnie peut le lire.',
            'en': 'The track is kept with the report: the whole airline can read it.',
            'de': 'Die Flugbahn wird mit dem Bericht gespeichert: die ganze Fluggesellschaft kann sie lesen.',
            'es': 'La trayectoria se guarda con el informe: toda la aerolínea puede leerla.'}
_TRK_NO = {'fr': 'Le trajet de ce vol est trop long ou trop haché pour être gardé\u202f; ses mesures le seront.',
           'en': 'The track of this flight is too long or too broken up to be kept; its measurements will be.',
           'de': 'Die Flugbahn dieses Flugs ist zu lang oder zu zerstückelt, um gespeichert zu werden; seine Messwerte schon.',
           'es': 'La trayectoria de este vuelo es demasiado larga o fragmentada para guardarse; sus mediciones sí se guardarán.'}


@case('K3530', 'SOG-0994 « Garder ce vol » keeps the track too (the user, 30 Dec 2026: « oui »): BEFORE the touch, the fold « Mesures » says once, under the '
      'list of the flights read, that the track is kept with the report and readable by the whole airline; a flight whose track cannot be kept whole says so on '
      'its line; the intro says the track is kept. Kept and saved: measured.track is a list of pieces of [lat, lon, alt], 100 points at most, 4 decimals, '
      'no time and no file name, of the SAME flight', 'K', tags=('report',), designs=('standard',), screens=True, night=False, langs4=True,
      rule='Sécurisation and the ergonomist, 30 Dec 2026: by the gesture only; a list of pieces (a flat list would draw a line across a hole); invented journals')
def k3530(c):
    _trk_form(c)
    _trk_read(c)
    txt = lambda sel: c.js(f"[...document.querySelectorAll('{R} {sel}')].map(e => e.textContent.replace(/[ \\t\\n\\r]+/g, ' ').trim())")
    c.eq([txt('[data-meastrack]'), txt('[data-measflight="FPM-7"] [data-meastrackno]'), txt('[data-measflight="FPM-8"] [data-meastrackno]')],
         [[_TRK_SAY[c.lang]], [], [_TRK_NO[c.lang]]], 'before the touch: the sentence once under the list; the refused track said on its own line only',
         what='[under the list, FPM-7 line, FPM-8 line]')
    if c.lang == 'fr':
        intro = norm(c.text(f'{R} [data-measures] > p.f-muted'))
        c.ok('sauf l’agrégat et le trajet du vol que vous gardez' in intro, intro, 'the intro says the track is kept')
    if c.lang == 'fr' and c.width in (390, 1280):
        c.page.locator(f'{R} [data-measures]').scroll_into_view_if_needed()
        c.shot(f'K3530_mesures_{c.width}.png')
    c.tap(f'{R} [data-do="measkeep"][data-id="FPM-7"]')
    c.until(f"!!document.querySelector('{R} [data-measured]')", what='the kept aggregate said')
    c.eq(txt('[data-meastrack]'), [_TRK_SAY[c.lang]], 'kept: the sentence stays under the kept flight', what='kept')
    if c.lang == 'fr' and c.width in (390, 1280):
        c.page.locator(f'{R} [data-measures]').scroll_into_view_if_needed()
        c.shot(f'K3530_garde_{c.width}.png')
    if c.lang != 'fr' or c.width > 1000:
        return c.check_errors()
    before = set(c.doc_paths('cr/reports/'))
    c.tap(f'{R} [data-do="save"]')
    path = None
    for _ in range(40):
        got = [p for p in c.doc_paths('cr/reports/') if p not in before]
        if got:
            path = got[0]
            break
        c.wait(200)
    c.ok(path, 'no record', 'the report is saved')
    m = c.doc(path).get('measured') or {}
    tr = m.get('track')
    pts = [p for piece in (tr or []) for p in piece]
    c.eq([m.get('flightId'), isinstance(tr, list) and all(isinstance(x, list) and x for x in tr), 2 <= len(pts) <= 100,
          all(isinstance(p, list) and len(p) == 3 and round(p[0], 4) == p[0] and round(p[1], 4) == p[1] and (p[2] is None or isinstance(p[2], int)) for p in pts),
          [pts[0][:2], pts[-1][:2]] if pts else None, 'FuelPhaseMonitor' in json.dumps(m), any(':' in json.dumps(p) for p in pts)],
         ['FPM-7', True, True, True, [[45.0, 1.2], [45.2, 1.28]], False, False],
         'the record: the track of FPM-7, a list of pieces, 100 points at most, [lat, lon, alt] with 4 decimals and an integer altitude, its two ends kept, '
         'no file name, no time', what='[flightId, pieces, count, shape, ends, file name, time]')
    c.check_errors()


@case('K3531', 'SOG-0994 the track enters the report by the gesture « Garder ce vol » ONLY, of the same flight: a flight whose track is refused keeps its '
      'measurements without a track; keeping another flight replaces the track; « Retirer » then « Enregistrer » takes it out of the file (SOG-0995)', 'K',
      tags=('report',), designs=('standard',), screens=False, night=False,
      rule='Sécurisation, 30 Dec 2026 (conditions 2 and 1); invented journals')
def k3531(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    _trk_form(c)
    _trk_read(c)
    c.tap(f'{R} [data-do="measkeep"][data-id="FPM-8"]')
    c.until(f"!!document.querySelector('{R} [data-measured]')", what='FPM-8 kept')
    c.eq(c.count(f'{R} [data-meastrack]'), 0, 'a refused track: no sentence once kept', what='refused, kept')
    before = set(c.doc_paths('cr/reports/'))
    c.tap(f'{R} [data-do="save"]')
    path = None
    for _ in range(40):
        got = [p for p in c.doc_paths('cr/reports/') if p not in before]
        if got:
            path = got[0]
            break
        c.wait(200)
    c.ok(path, 'no record', 'the report is saved')
    m = c.doc(path).get('measured') or {}
    c.eq([m.get('flightId'), 'track' in m, m.get('fuelKg')], ['FPM-8', False, 30.0], 'FPM-8 kept: its measurements, no track', what='refused')
    # another flight replaces it, track included
    c.tap(f'{R} [data-do=measdrop]')
    _trk_read(c)
    c.tap(f'{R} [data-do="measkeep"][data-id="FPM-7"]')
    c.until(f"!!document.querySelector('{R} [data-measured]')", what='FPM-7 kept')
    stamp = c.doc(path).get('updated_at')
    c.tap(f'{R} [data-do="save"]')
    d = c.until_doc(path, lambda d: d and d.get('updated_at') != stamp, 'saved with FPM-7')
    c.eq([d['measured'].get('flightId'), bool(d['measured'].get('track'))], ['FPM-7', True], 'another flight kept: its track replaces', what='replaced')
    # « Retirer » then « Enregistrer »: the track leaves the file with its flight
    c.tap(f'{R} .f-steps button[data-step="2"]')
    c.tap(f'{R} [data-do=measdrop]')
    stamp = d.get('updated_at')
    c.tap(f'{R} [data-do="save"]')
    d = c.until_doc(path, lambda d: d and d.get('updated_at') != stamp, 'saved without the flight')
    c.eq('measured' in d, False, 'removed: no measured, no track in the file', what='removed')
    c.check_errors()


_K3532_READ = r"""async () => {
  const M = await import('/modules/flightlog/model.js');
  const base = { metadata: { date: '2026-11-09' }, aircraft: [{ registration: 'F-TEST' }], timeline: { takeoff: '08:00' } };
  const of = track => M.fromReport({ ...base, measured: { flightId: 'FPM-7', fuelKg: 2, track } }).measured;
  const good = [[[45, 1.2, 8000], [45.1, 1.3, null]], [[45.5, 1.5, 9000]]];
  const many = Array.from({ length: 50 }, () => [[45, 1, 0]]);
  const long = [Array.from({ length: 101 }, () => [45, 1, 0])];
  return {
    good: of(good)?.track, id: of(good)?.flightId, old: M.fromReport({ ...base, measured: { fuelKg: 2 } }).measured,
    bad: [of('x'), of([]), of([[]]), of(many), of(long), of([[[45, 1]]]), of([[[45, 1, 0, 0]]]), of([[[91, 1, 0]]]), of([[[45, 181, 0]]]),
      of([[[45, 1, 8000.5]]]), of([[[45, 1, 200000]]]), of([[['45', 1, 0]]]), of([[[45, 1, 0]], [[45, Infinity, 0]]]), of([[{ toString: 1 }]])].map(m => m && m.track),
    fuel: of([[[45, 1, 0]], 'x']).fuelKg
  };
}"""


@case('K3532', 'SOG-0994 the CLOSED reader of a kept track in Mes vols (modules/flightlog/model.js keptTrackOf, through fromReport): a good list of pieces read as '
      'it is with the flight id; an old report without a track reads as before; ONE wrong value — not a list, empty, 50 pieces, 101 points, a point of 2 or 4 '
      'values, lat 91, lon 181, an altitude not an integer or out of range, a text, Infinity, an object — gives NO track at all, never a track cut, and the '
      'measurements stay', 'K', tags=('flightlog',), designs=('standard',), screens=False, night=False,
      rule='Sécurisation, 30 Dec 2026, condition 4: lengths checked before any loop')
def k3532(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.open('flightlog')
    c.until("!!document.querySelector('[data-module=flightlog]')", timeout=12000, what='Mes vols')
    r = c.js(_K3532_READ)
    c.eq([r['good'], r['id'], (r['old'] or {}).get('track'), (r['old'] or {}).get('fuelKg'), r['bad'], r['fuel']],
         [[[[45, 1.2, 8000], [45.1, 1.3, None]], [[45.5, 1.5, 9000]]], 'FPM-7', None, 2, [None] * 14, 2],
         'good: read as it is; old: no track, read as before; every wrong value: no track, the measurements kept',
         what='[good, id, old track, old fuel, bad, fuel kept]')
    c.check_errors()



@case('K3533', 'SOG-0994 a report REOPENED that holds a kept track shows, under « Mesuré : … Retirer », that the track is kept with the report and readable '
      'by the whole airline (the ergonomist, 30 Dec 2026); without a track, or with a track the closed reader refuses, no sentence; « Retirer » then '
      '« Enregistrer »: the file has neither measured nor measured.track', 'K', tags=('report',), designs=('standard',), screens=False, night=False,
      rule='invented reports LFXC -> LFXD, F-GAAA')
def k3533(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    good = [[[45.0, 1.2, 8000], [45.1, 1.3, 8100]]]
    path = 'cr/reports/2026/X-903A.json'

    def saved_with(track):
        meas = {'flightId': 'FPM-7', 'fuelKg': 2, 'minutes': 1, 'phases': [{'phase': 'CRUISE', 'minutes': 1, 'fuelKg': 2}]}
        if track is not None:
            meas['track'] = track
        return {'schema': 1, 'updated_at': '2026-12-20T10:00:00Z', 'family': 'HEMS', 'metadata': {'date': '2026-12-20', 'missionId': 'X-903A'},
                'aircraft': [{'registration': 'F-GAAA', 'type': 'C30J'}], 'navigation': {'dep': 'LFXC', 'arr': 'LFXD'},
                'timeline': {'takeoff': '08:00', 'landing': '08:20', 'tz': 'Z'}, 'measured': meas}

    def reopen(track):
        c.open('report', docs=[[path, saved_with(track), 'document'],
                               ['pilot/handoff.json', {'to': 'report', 'from': 'missions', 'at': '2026-12-23T12:00:00Z', 'open': path}, 'document']])
        _drawn(c)
        c.until(f"document.querySelector('{R} [data-path=\"aircraft.0.registration\"]').value === 'F-GAAA'", what='the saved report is open')
        c.tap(f'{R} .f-steps button[data-step="2"]')
        c.until(f"!!document.querySelector('{R} [data-do=measdrop]')", what='its measured flight said, with « Retirer »')

    for track, say in ((good, True), (None, False), ([[[91, 1, 0]]], False)):
        reopen(track)
        c.eq(c.count(f'{R} [data-measured] ~ [data-meastrack]'), 1 if say else 0, 'reopened: the sentence under the kept flight' if say else
             'reopened without a readable track: no sentence', what=f'track {json.dumps(track)[:30]}')
        c.check_errors()
    reopen(good)
    c.tap(f'{R} [data-do=measdrop]')
    c.until(f"!document.querySelector('{R} [data-meastrack]')", what='removed on screen: the sentence goes with it')
    c.tap(f'{R} [data-do="save"]')
    d = c.until_doc(path, lambda d: d and d.get('updated_at') != '2026-12-20T10:00:00Z', 'saved again')
    c.eq(['measured' in d, '"track":' in json.dumps(d), '45.1' in json.dumps(d)], [False, False, False], '« Retirer » takes the track out with the measurement', what='removed')
    c.check_errors()
