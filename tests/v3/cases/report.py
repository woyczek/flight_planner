"""Area G - the Compte rendu screen (modules/report): a write refused by the browser is said, never lost in silence; unsaved work is never
dropped by one tap.  Invented data only: LFXC -> LFXD, F-GXXX, the pilot ABC.

Cases: K2720."""
import datetime

from lib import case, norm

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
