"""Area G - the Compte rendu screen (modules/report): a write refused by the browser is said, never lost in silence; unsaved work is never
dropped by one tap.  Invented data only: LFXC -> LFXD, F-GXXX, the pilot ABC.

Cases: K2720 K2721 K2722."""
import datetime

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
