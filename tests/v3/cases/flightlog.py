"""Area G - flightlog and report (PLAN.md section G; frame/INTEGRATION.md section 10, modules/flightlog and modules/report).

Rules covered
  * a flight still to report, published by flightlog in `cache/flightlog/pending.json` (schema 2): the gear's badge turns
    green, the Status block at the top of Settings offers a row for it (rule 14), a tap writes `pilot/handoff.json` and opens
    `#report?from=flightlog`, and report takes the hand-over (G1);
  * the flight log opens without error, with its filters and totals, and its empty state in four languages (G2);
  * the report has its three steps, the first one active, and 44 px controls; without data the form is empty (G3);
  * the report screen with a prefilled flight is uniform and never overflows on a phone (G4).

Cases: G1 G2 G3 G4.  Seeding: `lib.pending_doc()` (cache policy) through the frame's IndexedDB cache, no launcher.
"""
import datetime
import json
import os
import re

from lib import ROOT, Fail, Skip, case, flight_docs, norm, tx

FL = 'modules/flightlog/module.js'


@case('G1', 'Pending record', 'G', tags=('frame', 'flightlog'), screens=False, langs4=True, rule='frame/INTEGRATION 10')
def g1(c):
    c.open('fuel', pending=1)
    c.wait(1200)
    c.eq(c.js("document.getElementById('fDevice').hasAttribute('data-badge')"), True, 'the gear\'s badge is green when a report is to write', what='gear data-badge')
    c.js("""() => { window.__puts = []; const o = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (v, k) {
        try { if (v && v.path) window.__puts.push({ path: v.path, text: String(v.text || '') }) } catch (e) {} return o.call(this, v, k) } }""")
    c.tap('#fDevice')
    c.until("!!document.querySelector('[data-card=\"status\"] .f-status-row[data-go=\"report:0\"]')", what='the Status block of Settings has a row for the flight to report')
    rowtext = c.text('.f-status-row[data-go="report:0"]') or ''
    c.ok('LFRS' in rowtext and 'LFML' in rowtext, f'row text {rowtext!r}', 'the row names the flight (LFRS, LFML)')
    c.tap('.f-status-row[data-go="report:0"]')
    c.until("location.hash === '#report?from=flightlog'", what='a tap on the row opens #report?from=flightlog')
    c.until("window.__puts.some(p => p.path === 'pilot/handoff.json')", what='pilot/handoff.json is written')
    import json
    rec = json.loads(next(p for p in c.js('window.__puts') if p['path'] == 'pilot/handoff.json')['text'])
    c.eq([rec.get('to'), rec.get('from'), rec.get('family')], ['report', 'flightlog', 'AIRBORNE'], 'the hand-over names its target, origin and family', what='handoff to / from / family')
    c.eq(rec.get('source'), tx('frame/app.js', 'label', c.lang, after="id: 'flightlog'"), 'the source is "My flights" in the language of the run', what='handoff source')
    c.eq(rec['values'].get('navigation.dep'), 'LFRS', 'the values carry the flight', what='handoff navigation.dep')
    c.until("[...document.querySelectorAll('[data-module=report] input')].some(i => i.value === 'LFRS')", what='report takes the hand-over (its departure field shows LFRS)')
    vals = c.js("Object.fromEntries([...document.querySelectorAll('[data-module=report] input')].map(i => [i.name || i.dataset.path || '', i.value]))")
    c.eq([vals.get('metadata.date'), vals.get('aircraft.0.registration'), vals.get('navigation.arr')], ['2026-10-23', 'F-ZBMC', 'LFML'], 'report is prefilled from the hand-over', what='report fields (date, registration, arrival)')


@case('G2', 'Flightlog loads', 'G', tags=('flightlog',), langs4=True, rule='modules/flightlog/SPEC')
def g2(c):
    c.open('flightlog')
    c.until("!!document.querySelector('[data-module=flightlog] .f-tiles')", what='the totals are drawn')
    tiles = c.boxes('[data-module="flightlog"] .f-tiles > div')
    c.eq(len(tiles), 3, 'three totals (flights, block hours, without report)', what='total tiles')
    c.ok(c.count('[data-module="flightlog"] .f-tools select[data-k="days"]') == 1 and c.count('[data-module="flightlog"] .f-tools input[data-k="find"]') == 1
         and c.count('[data-module="flightlog"] .f-tools input[data-k="noReport"]') == 1, 'a filter is missing from .f-tools', 'period, search and "without report" filters')
    empty = c.text('[data-module="flightlog"] .f-list') or ''
    c.eq(norm(empty), norm(tx(FL, 'empty', c.lang)), 'the empty state is worded in the language of the run', what='empty-state text')
    c.eq(c.js("document.documentElement.scrollWidth <= window.innerWidth"), True, 'no horizontal scroll', what='page fits the window')


@case('G3', 'Report three steps', 'G', tags=('report',), rule='modules/report/SPEC')
def g3(c):
    c.open('report')
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the three steps are drawn')
    steps = c.js("[...document.querySelectorAll('[data-module=report] .f-steps button')].map(b => ({ t: b.textContent.trim(), cur: b.getAttribute('aria-current'), h: b.getBoundingClientRect().height }))")
    c.eq([s['cur'] for s in steps], ['step', None, None], 'the first step is the active one', what=f'steps {[s["t"] for s in steps]}')
    nxt = c.box('[data-module="report"] .rp-next, [data-module="report"] button[data-next]') or c.js("(() => { const b = [...document.querySelectorAll('[data-module=report] button')].find(b => /→/.test(b.textContent) && window.__t.shown(b)); return b ? window.__t.box(b) : null })()")
    if c.phone:
        c.ok(nxt and nxt['shown'], 'no next control on the first step', 'a "Next" button')
        c.ge(round(nxt['h']), 44, 'the next control is at least 44 px high', what='next control height')
        c.tap(f'[data-module="report"] .f-steps button[data-step="1"]')
        c.until("document.querySelector('[data-module=report] .f-steps button[data-step=\"1\"]').getAttribute('aria-current') === 'step'", what='the second step becomes active')
        prev = c.js("(() => { const b = [...document.querySelectorAll('[data-module=report] button')].find(b => /←/.test(b.textContent) && window.__t.shown(b)); return b ? window.__t.box(b) : null })()")
        if prev:
            c.ge(round(prev['h']), 44, 'the previous control is at least 44 px high', what='previous control height')
    filled = c.js("[...document.querySelectorAll('[data-module=report] input[name^=\"aircraft.0\"], [data-module=report] input[name^=\"navigation.\"]')].filter(i => i.value && i.type !== 'hidden').map(i => i.name + '=' + i.value)")
    c.ok(not filled, f'fields filled without any data: {filled}', 'an empty form')


@case('G5', 'Report: the record carries the code of the current airline (airline)', 'G', tags=('report',), screens=False,
      designs=('standard',), rule='V3 spec 10.38 step 1: the CR names its airline (ctx.airline.code); a record already saved keeps its own')
def g5(c):
    idx = [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}, {'code': 'bbb', 'name': 'Bravo Air'}]}, 'document'],
           ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air'}, 'document']]
    for docs, want in ((idx, 'aaa'),):   # without an index the code is « default »: the frame's A94 (ctx.airline.code)
        c.open('report', docs=docs)
        c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
        c.wait(600)   # ctx.airline is read in the background (frame-airline)
        before = set(c.doc_paths('cr/reports/'))
        c.tap('[data-module="report"] [data-do="save"]')
        path = None
        for _ in range(40):
            got = [p for p in c.doc_paths('cr/reports/') if p not in before]
            if got:
                path = got[0]
                break
            c.wait(200)
        c.ok(path, 'no record', 'the report is saved')
        c.eq(c.doc(path).get('airline'), want, f'the record names its airline ({want})', what='airline')


@case('G6', 'Report: « Mesures » reads Fuel Phase Monitor journals, proposes the flight whose registration and UTC times overlap the report, keeps its aggregate once kept',
      'G', tags=('report',), screens=False, designs=('standard',), langs4=True,
      rule='V3 spec 10.37 A step 3: modules/stats/phases.js flights(); the report\'s times are UTC (timeline.tz Z); one aggregate written in the record '
      '(measured: flightId, fuelKg, minutes, phases, cruise) after « Garder ce vol », nothing raw kept; an invented journal, never a file of the user')
def g6(c):
    import tempfile
    from pathlib import Path
    head = ['schema_version', 'flight_id', 'phase', 'aircraft_icao', 'registration', 'start_utc', 'end_utc', 'duration_sec', 'fuel_kg', 'fuel_coverage_pct',
            'mean_fuel_flow_kg_h', 'engine_count', 'engine_fuel_flow_kg_h', 'mean_pressure_altitude_ft', 'mean_ias_kt', 'mean_tas_kt', 'mean_vertical_speed_fpm',
            'mean_engine_rpm', 'quality_flags', 'start_lat', 'start_lon', 'end_lat', 'end_lon']
    rows = [['0.4.1', 'FPM-1', 'CRUISE', 'XTST', 'F-TEST', f'2026-11-09T08:{i:02d}:00Z', f'2026-11-09T08:{i:02d}:15Z', 15, 0.5, 100, 120, 1, 120, 8000, 150, 170, 0, 2300, '',
             45, 1, 45.2, 1.2] for i in range(4)]
    rows += [['0.4.1', 'FPM-0', 'CRUISE', 'XTST', 'F-TEST', '2026-11-08T10:00:00Z', '2026-11-08T10:00:15Z', 15, 0.5, 100, 120, 1, 120, 8000, 150, 170, 0, 2300, '',
              45, 1, 45.2, 1.2]]
    c.open('report')
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    for path, v in (('aircraft.0.registration', 'F-TEST'), ('metadata.date', '2026-11-09'), ('timeline.takeoff', '08:00'), ('timeline.landing', '08:20')):
        c.page.fill(f'[data-module="report"] [data-path="{path}"]', v)
        c.page.locator(f'[data-module="report"] [data-path="{path}"]').blur()
    c.tap('[data-module="report"] .f-steps button[data-step="2"]')
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_test.csv'
        f.write_text('\n'.join(','.join(str(x) for x in r) for r in [head] + rows), encoding='utf-8')
        c.page.set_input_files('[data-module="report"] input[data-measfile]', str(f))
        c.until("!!document.querySelector('[data-module=report] [data-measflight]')", what='the matching flight proposed')
    c.eq(c.js("[...document.querySelectorAll('[data-module=report] [data-measflight]')].map(e => e.dataset.measflight)"), ['FPM-1'],
         'only the flight of F-TEST whose UTC times overlap 08:00–08:20Z (not the one of the day before)', what='proposed')
    c.tap('[data-module="report"] [data-do="measkeep"][data-id="FPM-1"]')
    c.until("!!document.querySelector('[data-module=report] [data-measured]')", what='the kept aggregate said')
    before = set(c.doc_paths('cr/reports/'))
    c.tap('[data-module="report"] [data-do="save"]')
    path = None
    for _ in range(40):
        got = [p for p in c.doc_paths('cr/reports/') if p not in before]
        if got:
            path = got[0]
            break
        c.wait(200)
    c.ok(path, 'no record', 'the report is saved')
    m = c.doc(path).get('measured') or {}
    c.eq([m.get('flightId'), m.get('fuelKg'), m.get('minutes'), (m.get('cruise') or {}).get('rpm'), 'rows' in m],
         ['FPM-1', 2.0, 1, 2300, False], 'the aggregate in the record (2 kg, 1 min, 2300 rpm), no raw window', what='measured')



_G25_HEAD = ['schema_version', 'flight_id', 'phase', 'aircraft_icao', 'registration', 'start_utc', 'end_utc', 'duration_sec', 'fuel_kg',
             'fuel_coverage_pct', 'mean_fuel_flow_kg_h', 'engine_count', 'engine_fuel_flow_kg_h', 'mean_pressure_altitude_ft', 'mean_ias_kt',
             'mean_tas_kt', 'mean_vertical_speed_fpm', 'mean_engine_rpm', 'quality_flags', 'start_lat', 'start_lon', 'end_lat', 'end_lon']


def _g25_row(i, phase, fuel):
    """One invented 15 s window of FPM-7 at 08:00 + 15 s × i; fuel '' = a window whose fuel is not known."""
    return ['0.4.1', 'FPM-7', phase, 'XTST', 'F-TEST', f'2026-11-09T08:{i // 4:02d}:{i % 4 * 15:02d}Z',
            f'2026-11-09T08:{(i + 1) // 4:02d}:{(i + 1) % 4 * 15:02d}Z', 15, fuel, 100 if fuel != '' else 0, 120 if fuel != '' else '', 1,
            120 if fuel != '' else '', 8000, 150, 170, 0, 2300, '', 45, 1, 45.2, 1.2]


@case('G25', 'Report, SOG-0896: a flight measured IN PART says its fuel as a minimum — « au moins 2 kg » and « mesures de carburant '
      'incomplètes : 1 min sans débit connu » — in the list of the flights read, in the kept aggregate and in the saved record; a phase '
      'with no known fuel keeps « — » (null), never 0', 'G', tags=('report',), screens=False, designs=('standard',), langs4=True,
      rule='SOG-0896 (the ergonomist, 10 Dec): a window without fuel_kg was counted as zero without a sign — a flight covered in half showed '
           'a total too low; the measured total is a MINIMUM and says so; one function writes the form (modules/stats/fuel_text.js); '
           'an invented journal, never a file of the user')
def g25(c):
    import tempfile
    from pathlib import Path
    # FPM-7: 4 CRUISE windows of 0.5 kg (2 kg known), then 4 CRUISE windows without fuel (1 min) and 2 DESCENT windows without fuel (30 s)
    rows = [_g25_row(i, 'CRUISE', 0.5) for i in range(4)] + [_g25_row(i, 'CRUISE', '') for i in range(4, 8)] + \
        [_g25_row(i, 'DESCENT', '') for i in range(8, 10)]
    want = {'fr': ('au moins 2\u00a0kg', 'mesures de carburant incomplètes\u202f: 2 min sans débit connu'),
            'en': ('at least 2\u00a0kg', 'incomplete fuel measurements: 2 min without a known flow'),
            'de': ('mindestens 2\u00a0kg', 'unvollständige Kraftstoffmessungen: 2 min ohne bekannten Durchfluss'),
            'es': ('al menos 2\u00a0kg', 'mediciones de combustible incompletas: 2 min sin caudal conocido')}[c.lang]
    c.open('report')
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    for path, v in (('aircraft.0.registration', 'F-TEST'), ('metadata.date', '2026-11-09'), ('timeline.takeoff', '08:00'), ('timeline.landing', '08:20')):
        c.page.fill(f'[data-module="report"] [data-path="{path}"]', v)
        c.page.locator(f'[data-module="report"] [data-path="{path}"]').blur()
    c.tap('[data-module="report"] .f-steps button[data-step="2"]')
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_test.csv'
        f.write_text('\n'.join(','.join(str(x) for x in r) for r in [_G25_HEAD] + rows), encoding='utf-8')
        c.page.set_input_files('[data-module="report"] input[data-measfile]', str(f))
        c.until("!!document.querySelector('[data-module=report] [data-measflight]')", what='the flight proposed')
    row = c.js("document.querySelector('[data-module=report] [data-measflight=\"FPM-7\"]').textContent.replace(/[ \\t\\n\\r]+/g, ' ')")
    c.ok(want[0] in row and want[1] in row, row, f'the list of the flights read: « {want[0]} » and « {want[1]} »')
    c.tap('[data-module="report"] [data-do="measkeep"][data-id="FPM-7"]')
    c.until("!!document.querySelector('[data-module=report] [data-measured]')", what='the kept aggregate said')
    kept = c.js("document.querySelector('[data-module=report] [data-measured]').textContent.replace(/[ \\t\\n\\r]+/g, ' ')")
    c.ok(want[0] in kept and want[1] in kept, kept, f'the kept aggregate: « {want[0]} » and « {want[1]} »')
    if c.lang == 'fr' and c.width == 390:
        c.shot('G25_report_mesures_390.png')
    before = set(c.doc_paths('cr/reports/'))
    c.tap('[data-module="report"] [data-do="save"]')
    path = None
    for _ in range(40):
        got = [p for p in c.doc_paths('cr/reports/') if p not in before]
        if got:
            path = got[0]
            break
        c.wait(200)
    c.ok(path, 'no record', 'the report is saved')
    m = c.doc(path).get('measured') or {}
    ph = m.get('phases') or {}
    c.eq([m.get('fuelKg'), m.get('fuelUnknownMin'), (ph.get('CRUISE') or {}).get('fuelKg'), (ph.get('CRUISE') or {}).get('unknownMin'),
          (ph.get('DESCENT') or {}).get('fuelKg'), (ph.get('DESCENT') or {}).get('unknownMin')],
         [2.0, 2, 2.0, 1, None, 1],
         'the record: 2 kg known, 2 min without a known fuel (rounded up per flight); CRUISE 2 kg and 1 min unknown; DESCENT nothing known (null, '
         'not 0) and 1 min unknown (30 s rounded up)', what='[fuelKg, fuelUnknownMin, CRUISE kg, CRUISE unknown, DESCENT kg, DESCENT unknown]')



@case('K3335', 'Report, SOG-0921: a SAVED report that keeps a measured flight shows « Débriefing du vol » (the words of the entry of Mes vols) under the kept '
      'aggregate; the link is the address #flightlog?debrief=<key> of Mes vols, its key made by its own functions; a touch opens the debriefing of that flight', 'K',
      tags=('report', 'flightlog'), screens=True, designs=('standard',), langs4=False,
      rule='The ergonomist, 29 Dec 2026 (night, choice 3): « Débriefing de ce vol » in Mes vols, the report\'s address first — modules/flightlog/SPEC.md « Not yet »: '
           'the line at the end of a sent report. An invented journal (F-TEST, FPM-7), never a file of the user')
def k3335(c):
    import tempfile
    from pathlib import Path
    rows = [_g25_row(i, 'CRUISE', 0.5) for i in range(4)]
    c.open('report')
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    for path, v in (('aircraft.0.registration', 'F-TEST'), ('metadata.date', '2026-11-09'), ('timeline.takeoff', '08:00'), ('timeline.landing', '08:20')):
        c.page.fill(f'[data-module="report"] [data-path="{path}"]', v)
        c.page.locator(f'[data-module="report"] [data-path="{path}"]').blur()
    c.tap('[data-module="report"] .f-steps button[data-step="2"]')
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_test.csv'
        f.write_text('\n'.join(','.join(str(x) for x in r) for r in [_G25_HEAD] + rows), encoding='utf-8')
        c.page.set_input_files('[data-module="report"] input[data-measfile]', str(f))
        c.until("!!document.querySelector('[data-module=report] [data-measflight]')", what='the flight proposed')
    c.tap('[data-module="report"] [data-do="measkeep"][data-id="FPM-7"]')
    c.until("!!document.querySelector('[data-module=report] [data-measured]')", what='the kept aggregate said')
    c.eq(c.js("!!document.querySelector('[data-module=report] [data-debrieflink]')"), False, 'not saved yet: no link (the flight is not in Mes vols)', what='before saving')
    c.tap('[data-module="report"] [data-do="save"]')
    c.until("!!document.querySelector('[data-module=report] [data-debrieflink] a')", timeout=8000, what='the saved report shows the link (red before: none)')
    a = c.js("(() => { const a = document.querySelector('[data-module=report] [data-debrieflink] a'); return [a.textContent.trim(), a.getAttribute('href')] })()")
    c.eq(a, ['Débriefing du vol', '#flightlog?debrief=' + '2026-11-09%7C%7CFTEST%7C08%3A00'], 'the words of Mes vols, the address with the key of Mes vols', what='link')
    if c.width == 390:
        c.js("document.querySelector('[data-module=report] [data-debrieflink]').scrollIntoView({ block: 'center' })")
        c.wait(300)
        c.shot('K3335_report_debrief_390.png')
    c.tap('[data-module="report"] [data-debrieflink] a')
    c.until("location.hash.startsWith('#flightlog') && !!document.querySelector('[data-module=flightlog] [data-debrief]')", timeout=10000,
            what='the touch opens the debriefing of that flight in Mes vols')
    c.check_errors()


# G4: what the screen of a prefilled report measures (one round trip).  Fields are the inputs and selects of the grids of the
# visible step; a "card" is the `.f-card` that holds them; the grid's font sizes are those of its labels and its controls.
_G4_JS = r"""() => {
  const root = document.querySelector('[data-module=report]'), W = window.innerWidth, r2 = Math.round;
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden' };
  const steps = [...root.querySelectorAll('.rp-step')].filter(s => !s.hidden && s.offsetParent);
  const out = { sw: document.documentElement.scrollWidth, iw: W, over: [], cards: [], sizes: [], badges: 0, h2: [], bar: null };
  for (const e of root.querySelectorAll('*')) {
    if (!vis(e) || e.closest('.f-scroll')) continue;
    const r = e.getBoundingClientRect();
    if (r.right > W + 1 || r.left < -1) out.over.push(e.tagName.toLowerCase() + '.' + (e.className || '') + ' right=' + r2(r.right));
  }
  const sizes = new Set();
  for (const st of steps) {
    for (const c of st.querySelectorAll('.f-card')) {
      if (!vis(c)) continue;
      const hs = [...c.querySelectorAll('.f-grid input:not([type=hidden]), .f-grid select')].filter(vis).map(i => i.getBoundingClientRect().height);
      if (hs.length) out.cards.push({ n: hs.length, min: Math.min(...hs), max: Math.max(...hs), t: (c.querySelector('h2, summary') || {}).textContent });
      c.querySelectorAll('.f-grid label > span, .f-grid input, .f-grid select').forEach(e => { if (vis(e)) sizes.add(getComputedStyle(e).fontSize) });
    }
    st.querySelectorAll('h2').forEach(h => { if (vis(h)) out.h2.push(getComputedStyle(h).fontSize) });
    out.badges += st.querySelectorAll('.f-grid .f-badge, label .f-badge').length;
  }
  out.sizes = [...sizes];
  const bar = root.querySelector('.f-bar');
  if (bar) {
    const bs = [...bar.querySelectorAll('button')];
    out.bar = { h: bar.getBoundingClientRect().height, btns: bs.map(b => ({ t: b.textContent.trim(), h: b.getBoundingClientRect().height, fs: getComputedStyle(b).fontSize,
      fw: getComputedStyle(b).fontWeight, right: b.getBoundingClientRect().right })) };
  }
  out.prefill = root.querySelectorAll('.rp-src').length;
  return out;
}"""


@case('G4', 'Report screen uniform, no overflow', 'G', tags=('report',), langs4=True, rule='modules/report/SPEC 2; frame/design/SPEC 2 (tokens)')
def g4(c):
    where = lambda w, tone, step: f'{w}px {tone} step {step + 1}'
    widths = (390, 360) if c.phone else (c.width,)
    for w in widths:
        for tone in ('day', 'night'):
            c.page.set_viewport_size({'width': w, 'height': 780 if w == 360 else c.height})
            c.open('report', flight=True, tone=tone)
            c.until("!!document.querySelector('[data-module=report] [data-do=current]')", what='the current-flight card is offered')
            c.tap('[data-module="report"] [data-do="current"]')
            c.until("[...document.querySelectorAll('[data-module=report] input')].some(i => i.value === 'F-RAJA')", what='the flight prefills the form')
            c.settle()
            for step in (0, 1, 2) if c.phone else (0,):
                if step:
                    c.tap(f'[data-module="report"] .f-steps button[data-step="{step}"]')
                    c.settle()
                m = c.js(_G4_JS)
                at = where(w, tone, step)
                c.le(m['sw'], m['iw'], f'no horizontal scroll ({at})', what='scrollWidth')
                c.ok(not m['over'], f'{at}: {m["over"][:3]}', 'no element beyond the right edge of the window', 'modules/report/SPEC 2')
                c.ok(not m['badges'], f'{at}: {m["badges"]} source badge(s) in the field grids', 'no badge in the grid (one muted line under the title)')
                for k in m['cards']:
                    c.le(round(k['max'] - k['min'], 1), 2, f'the fields of a card have one height ({at}, card "{(k["t"] or "").strip()[:24]}")', what='height spread (px)')
                    c.ge(round(k['min']), 44, f'a field is at least 44 px high ({at})', what='field height')
                c.ok(len(m['sizes']) <= 2, f'{at}: {m["sizes"]}', 'at most two font sizes in the grids (label, value)')
                c.ok(len(set(m['h2'])) <= 1, f'{at}: {sorted(set(m["h2"]))}', 'one size for the card titles (h2 of the frame)')
                if m['bar']:
                    b = m['bar']
                    c.le(round(b['h']), 112, f'the save bar is low ({at})', what='bar height')
                    for x in b['btns']:
                        c.ok(x['h'] <= 48, f'{at}: "{x["t"]}" is {round(x["h"])} px high', 'one line of 44 px per button, never folded')
                        c.ge(round(x['right']), 1, 'the button is drawn')
                    c.ok(len({(x['fs'], x['fw']) for x in b['btns']}) == 1, f'{at}: {[(x["fs"], x["fw"]) for x in b["btns"]]}', 'both save buttons have the same font size and weight')
            if tone == 'day' and w == widths[0]:
                c.ok(m['prefill'] >= 1, 'no provenance line', 'a muted line "Prefilled from: ..." under a card title')
    own = re.findall(r'font-size\s*:\s*(?!var\(--sog-size)[^;}"]+', (ROOT / 'modules/report/module.js').read_text(encoding='utf-8'))
    c.ok(not own, f'font-size of the module: {own[:3]}', 'no font-size of its own, only --sog-size-* tokens')
    c.check_errors()


def _cat_docs(category, draft=False):
    """An invented airline of kind « va » (its commercial group is active: frame/lib/mission_categories.js) and the planned flight of a
    mission of that category (current_flight.missionCategory, written by Fuel from the mission); draft=True keeps the report's draft."""
    from lib import flight_docs
    docs = flight_docs()
    docs[1][1]['mission'] = 'X-201A'
    docs[1][1]['missionCategory'] = category
    return docs + [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}]}, 'document'],
                   ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'va'}, 'document'],
                   # an empty draft: each scenario starts a new report (the browser's store outlives c.open, and a draft is the report in progress)
                   *([] if draft else [['cache/report/draft.json', {}, 'cache']])]


@case('G7', 'Report: a flight of a mission of category « fret » asks the freight carried, « passagers » the passengers; an unknown category is ignored',
      'G', tags=('report', 'missions'), designs=('standard',), screens=False, langs4=True,
      rule='V3 spec 10.38 / SOG-0041: the report of a commercial flight carries the load its category says (freight in kg, passengers), '
      'nothing else; categories.json absent = the common base; a category the airline does not know is ignored, nothing invented; '
      'SOG-0202 T2 (§ 10.48): the category is read as its theme and series (fret → COMMERCIAL / CARGO), the load is the series\' and the report has '
      'the last word on its family and series: a flight without theme keeps them')
def g7(c):
    for cat, want in (('fret', 'freight'), ('passagers', 'passengers'), ('zzz-inconnue', None)):
        c.open('report', docs=_cat_docs(cat))
        c.until("!!document.querySelector('[data-module=report] [data-do=current]')", timeout=10000, what='the current-flight card is offered')
        c.wait(400)   # the airline's categories are read at mount
        c.tap('[data-module="report"] [data-do="current"]')
        c.until("[...document.querySelectorAll('[data-module=report] input')].some(i => i.value === 'F-RAJA')", what='the flight prefills the form')
        c.settle()
        got = c.js("[...document.querySelectorAll('[data-module=report] [data-loadcard]')].map(e => [e.dataset.loadcard, [...e.querySelectorAll('input[data-load]')].map(i => i.dataset.load)])")
        if want is None:
            fam = c.js("[document.querySelector('[data-module=report] select[data-family]')?.value || '', (document.querySelector('[data-module=report] [data-path=series]') || {}).value || '']")
            c.ok(fam[0] != 'ZZZ-INCONNUE' and 'zzz' not in str(fam).lower(), fam, f'an unknown category ({cat}) invents no family nor series')
            exp = [['freight', ['freightKg']]] if fam == ['COMMERCIAL', 'CARGO'] else [['passengers', ['passengers']]] if fam[0] == 'COMMERCIAL' and fam[1] in ('PASSENGERS', 'VIP') else []
            c.eq(got, exp, 'the load asked is the series\' only (nothing from the unknown category)', what='unknown category')
            continue
        c.eq(got, [[want, ['freightKg' if want == 'freight' else 'passengers']]], f'the category {cat} asks one field: its load', what=cat)
        if want == 'freight':
            if c.js("!!document.querySelector('[data-module=report] .f-steps button[data-step=\"2\"]')?.offsetParent"):
                c.tap('[data-module="report"] .f-steps button[data-step="2"]')   # a phone: one step at a time, the load is on the third
                c.settle()
            sel = '[data-module="report"] input[data-load="freightKg"]'
            c.page.fill(sel, '1200')
            c.page.locator(sel).dispatch_event('input')
            before = set(c.doc_paths('cr/reports/'))
            c.tap('[data-module="report"] [data-do="save"]')
            path = None
            for _ in range(40):
                new = [p for p in c.doc_paths('cr/reports/') if p not in before]
                if new:
                    path = new[0]
                    break
                c.wait(200)
            c.ok(path, 'no record', 'the report is saved')
            c.eq(c.doc(path).get('load'), {'category': 'fret', 'freightKg': 1200}, 'the record carries the category and the freight, nothing else', what='load')
    # the load belongs to the flight's category, not to the draft (Simplification, 9 Nov): a draft of a freight flight (1 200 kg), then a flight
    # without category taken: the load is gone
    c.open('report', docs=_cat_docs('fret'))
    c.until("!!document.querySelector('[data-module=report] [data-do=current]')", timeout=10000, what='the current-flight card (freight)')
    c.wait(400)
    c.tap('[data-module="report"] [data-do="current"]')
    c.until("!!document.querySelector('[data-module=report] input[data-load=freightKg]')", what='the freight field')
    c.page.locator('[data-module="report"] input[data-load="freightKg"]').evaluate("e => { e.value = '1200'; e.dispatchEvent(new Event('input', { bubbles: true })) }")
    c.until_doc('cache/report/draft.json', lambda d: ((d or {}).get('mission') or {}).get('load') == {'category': 'fret', 'freightKg': 1200}, 'the draft keeps the freight', timeout=8000)
    c.open('report', docs=_cat_docs('', draft=True))
    c.until("!!document.querySelector('[data-module=report] [data-do=current]')", timeout=10000, what='the current-flight card (no category)')
    c.wait(400)
    c.tap('[data-module="report"] [data-do="current"]')
    c.until("[...document.querySelectorAll('[data-module=report] input')].some(i => i.value === 'F-RAJA')", what='the flight prefills the form')
    c.settle()
    # SOG-0202 T2: the report has the last word on its family and series; a flight without theme keeps them, and the load follows the series
    c.eq(c.js("document.querySelector('[data-module=report] select[data-family]')?.value"), 'COMMERCIAL', 'a flight without theme: the report keeps its family', what='family kept')
    c.eq(c.count('[data-module="report"] [data-loadcard="freight"]'), 1, 'the load follows the series (CARGO: freight)', what='load card')



@case('G8', 'Report: the family list says each family by its acronym first, then its long name (« SAR · Récupération de personnel »), never the long name alone, never the acronym twice',
      'G', tags=('report',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0179 (user, 10 Nov: « le nom abrégé a disparu. c\'est pourtant comme ça que l\'utilisateur mémorise une looooongue catégorie »): '
      'the V2 wrote « SAR — … » (shared/mission_core/core.js familyOptions); in a native list the acronym leads, as plain text; captures 390 and 1 280')
def g8(c):
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        c.open('report')
        c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the three steps are drawn')
        c.tap('[data-module="report"] .f-steps button[data-step="1"]')
        c.until("!!document.querySelector('[data-module=report] select[data-family]')", what='the family list')
        opts = c.js("[...document.querySelectorAll('[data-module=report] select[data-family] option')].map(o => [o.value, o.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim()])")
        c.ge(len(opts), 16, f'{w} px: the sixteen families', what='options')
        short = lambda v: 'CAT' if v == 'COMMERCIAL' else v  # the acronym of a theme (SOG-0202: COMMERCIAL is said CAT)
        bad = [o for o in opts if not o[1].startswith(short(o[0]) + ' · ') or not o[1][len(short(o[0])) + 3:].strip() or re.match(re.escape(short(o[0])) + r'\s*[/—–-]', o[1][len(short(o[0])) + 3:].upper())]
        c.eq(bad, [], f'{w} px: each option « SIGLE · Nom long », the acronym not repeated', what='options not « SIGLE · long »')
        sar = dict(opts).get('SAR', '')
        c.ok(sar.startswith('SAR · ') and sar[6:7].isupper(), sar, f'{w} px: « SAR · Récupération de personnel »')
        c.js("document.querySelector('[data-module=report] select[data-family]').scrollIntoView({block: 'center'})")
        c.shot(f'G8_{c.design}_{w}_{c.lang}.png')



_CO_IDX = [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}, {'code': 'bbb', 'name': 'Bravo Air'}]}, 'document'],
           ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'sog'}, 'document'],
           ['airline/bbb/settings.json', {'schema': 1, 'name': 'Bravo Air', 'kind': 'va'}, 'document']]
_KIND_JS = """async (lang) => { const M = await import('/frame/lib/mission_categories.js'), i = Math.max(0, M.LANGS.indexOf(lang));
  return { sog: M.KIND_NAMES.sog[i], va: M.KIND_NAMES.va[i] } }"""
_CO_LINE_JS = """() => { const e = document.querySelector('[data-module=report] [data-crairline]'); return e ? { text: e.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim(),
  saved: e.dataset.saved, href: e.querySelector('a')?.getAttribute('href') || '', shown: !e.hidden && e.getBoundingClientRect().height > 0 } : null }"""


def _save_report(c):
    before = set(c.doc_paths('cr/reports/'))
    c.tap('[data-module="report"] [data-do="save"]')
    for _ in range(40):
        got = [p for p in c.doc_paths('cr/reports/') if p not in before]
        if got:
            return got[0]
        c.wait(200)
    raise Fail('the report is not saved')


@case('G9', 'Report: the header says the airline of the report — « Alpha Air · Escadrille SO » —, « Changer » beside it until it is saved; a saved report keeps its own airline; « Mes vols » says the airline of each report when there is more than one',
      'G', tags=('report', 'flightlog'), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0181 (user: « on ne sait pas pour quelle compagnie on fait le cr »): the airline of the aircraft when the report is created, its '
      'name and kind written with the record and never changed after; the kind read where Settings writes it (settings.json kind, '
      'mission_categories KIND_NAMES); captures 390 and 1 280')
def g9(c):
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        c.open('report', docs=_CO_IDX)
        c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
        c.js("async () => { await window.FrameData.setAirline('aaa'); return true }")
        words = c.js(_KIND_JS, c.lang)
        c.until("(w) => (document.querySelector('[data-module=report] [data-crairline]')?.textContent || '').includes(w)", f'Alpha Air · {words["sog"]}', timeout=8000,
                what='the header says the current airline and its kind')
        line = c.js(_CO_LINE_JS)
        c.ok(line['shown'] and line['saved'] == '0' and c.count('[data-module=report] [data-crairline] [data-crairline-change]') == 1, line,
             f'{w} px: shown under the title, « Changer » beside it while not saved (SOG-0181: chosen here)')
        c.shot(f'G9_{c.design}_{w}_{c.lang}.png')
        path = _save_report(c)
        doc = c.doc(path)
        c.eq([doc.get('airline'), doc.get('airlineName'), doc.get('airlineKind')], ['aaa', 'Alpha Air', 'sog'], 'the record keeps the airline, its name and its kind', what='record')
        c.until("() => document.querySelector('[data-module=report] [data-crairline]')?.dataset.saved === '1'", what='saved: the airline of the record, no gesture')
        # the current airline changes: the saved report keeps its own; a new report takes the current one
        c.js("async () => { await window.FrameData.setAirline('bbb'); return true }")
        c.wait(800)
        line = c.js(_CO_LINE_JS)
        c.ok(f'Alpha Air · {words["sog"]}' in line['text'] and not line['href'] and c.count('[data-module=report] [data-crairline-change]') == 0, line,
             'the saved report keeps its airline when the current one changes, no « Changer »')
        c.tap('[data-module="report"] [data-do="new"]')
        c.until("(w) => (document.querySelector('[data-module=report] [data-crairline]')?.textContent || '').includes(w)", f'Bravo Air · {words["va"]}', timeout=8000,
                what='a new report: the current airline')
        # Mes vols: two airlines exist, each report line says its own
        c.open('flightlog', docs=_CO_IDX)
        c.until("!!document.querySelector('[data-module=flightlog] [data-flairline]')", timeout=10000, what='the airline on the report line')
        got = c.js("[...document.querySelectorAll('[data-module=flightlog] [data-flairline]')].map(e => e.textContent.trim())")
        c.ok(f'Alpha Air · {words["sog"]}' in got, got, f'{w} px: « Mes vols » says the airline of the report')
        c.shot(f'G9_flightlog_{c.design}_{w}_{c.lang}.png')



_LISTS_JS = """async () => {
  const V = await import('/modules/report/vocab.js'), T = await import('/frame/lib/mission_themes.js');
  const files = ['aar', 'airborne', 'airlift', 'combat', 'command', 'fire', 'flight_inspection', 'hadr', 'hems', 'isr', 'law_enforcement', 'maritime', 'sar', 'sof', 'special', 'survey'];
  const families = {};
  for (const f of files) {
    const F = (await import(`/modules/report/families/${f}.js`)).default;
    families[F.id] = { title: F.title, series: (F.series || []).map(s => ({ value: s.value, label: s.label })) };
  }
  const com = T.themeOf('COMMERCIAL');
  return {
    lists: JSON.parse(JSON.stringify({ familyLabels: V.familyLabels, familyLetters: V.familyLetters, families })),
    themes: T.THEMES.map(t => t.id), military: T.MILITARY.length,
    commercial: com && { short: com.short, letter: com.letter, military: com.military, series: com.series.map(s => s.value), load: Object.fromEntries(com.series.filter(s => s.load).map(s => [s.value, s.load])) },
    chosen: { va: T.defaultChosen('va'), sog: T.defaultChosen('sog').length, perso: T.defaultChosen('perso').length, none: T.defaultChosen('').length },
    fileChosen: T.chosenOf({ schema: 1, chosen: ['sar', 'commercial', 'NOPE'] }, 'va'), noFile: T.chosenOf(null, 'va'),
    clean: T.cleanThemes({ schema: 1, added: { themes: [{ id: 'SAR', short: 'SAR', labels: ['Autre SAR'] }, { id: 'GLIDER', short: 'GLD', labels: ['Planeur <b>x</b>'] },
      ...Array.from({ length: 12 }, (_, i) => ({ id: `EXTRA_${i}`, short: `X${i}`, labels: ['Extra ' + 'y'.repeat(80)] }))],
      series: { SAR: [{ value: 'SAR-LAND', labels: ['Doublon'] }, { value: 'MOUNTAIN', labels: ['Montagne'] }], UNKNOWN: [{ value: 'A', labels: ['A'] }] } } }),
    frozen: (() => { try { T.THEMES[0].series.push({}); return false } catch { return Object.isFrozen(T.THEMES[0].labels) } })(),
    bounds: { label: T.LABEL_MAX, themes: T.ADDED_MAX.themes, series: T.ADDED_MAX.seriesPerTheme }
  };
}"""


@case('G10', 'Mission themes: one table (frame/lib/mission_themes.js) — the report\'s families, letters and series ×4 read from it are those of the V2, unchanged; COMMERCIAL is the 17th theme, pre-ticked by the airline\'s kind; an airline\'s file is filtered and bounded',
      'G', tags=('report', 'missions'), designs=('standard',), screens=False,
      rule='SOG-0202 T1 (user, 10 Nov 15 h 20: « airlift et special sont des thèmes militaires. « commercial » est un grand thème … »; V3_SPECIFICATION § 10.48): '
      'the lists moved from modules/report/vocab.js and families/*.js are equal to tests/v3/fixtures/report_lists_v2.json (taken before the move); '
      'the report still offers its sixteen families (no visible change); captures 390 and 1 280')
def g10(c):
    want = json.loads((ROOT / 'tests/v3/fixtures/report_lists_v2.json').read_text(encoding='utf-8'))
    c.open('report')
    got = c.js(_LISTS_JS)
    lists = got['lists']
    fams = lists['families']
    c.eq(sorted(fams), sorted(want['families']), 'the sixteen families', what='families')
    diff = {k: {'now': [s for s in fams[k]['series'] if s not in v['series']] or fams[k]['title'], 'v2': [s for s in v['series'] if s not in fams[k]['series']] or v['title']}
            for k, v in want['families'].items() if k in fams and fams[k] != v}
    c.eq(diff, {}, 'each family: the same title ×4 and the same series (value, label ×4), in the same order', what='families that differ')
    c.eq({k: v for k, v in lists['familyLabels'].items() if k in want['familyLabels']}, want['familyLabels'], 'the sixteen family names ×4 unchanged', what='family names')
    c.eq(sorted(set(lists['familyLabels']) - set(want['familyLabels'])), ['COMMERCIAL'], 'the only new family name is COMMERCIAL', what='new names')
    c.eq({k: v for k, v in lists['familyLetters'].items() if k in want['familyLetters']}, want['familyLetters'], 'the report number letters unchanged', what='letters')
    c.ok(lists['familyLetters'].get('COMMERCIAL') not in want['familyLetters'].values(), lists['familyLetters'].get('COMMERCIAL'), 'COMMERCIAL\'s letter is not one of the sixteen')
    c.eq(len(got['themes']), 17, 'seventeen themes', what='themes')
    c.eq(got['military'], 16, 'sixteen military themes', what='military')
    c.eq(got['commercial'], {'short': 'CAT', 'letter': 'E', 'military': False, 'series': ['CARGO', 'PASSENGERS', 'EMPTY_LEG', 'VIP', 'TRAINING', 'TRANSIT', 'FLIGHT_TEST'],
                             'load': {'CARGO': 'freight', 'PASSENGERS': 'passengers', 'VIP': 'passengers'}}, 'COMMERCIAL and its seven series, the load as a series attribute', what='COMMERCIAL')
    c.eq(got['chosen'], {'va': ['COMMERCIAL'], 'sog': 16, 'perso': 17, 'none': 17}, 'pre-ticked by kind: va → COMMERCIAL, sog → the sixteen, perso and none → all', what='defaults')
    c.eq(got['fileChosen'], ['SAR', 'COMMERCIAL'], 'an airline\'s file says its themes (unknown ids dropped)', what='chosen')
    c.eq(got['noFile'], ['COMMERCIAL'], 'without a file, the kind\'s defaults (nothing written)', what='no file')
    cl = got['clean']['added']
    ids = [t['id'] for t in cl['themes']]
    c.ok('SAR' not in ids and ids[0] == 'GLIDER' and len(ids) == got['bounds']['themes'], ids, 'an added theme never replaces a known id; at most ADDED_MAX.themes')
    c.ok('<' not in cl['themes'][0]['labels'][0] and all(len(l) <= got['bounds']['label'] for t in cl['themes'] for l in t['labels']), cl['themes'][:2], 'labels cleaned and bounded (LABEL_MAX)')
    c.eq(cl['series'], {'SAR': [{'value': 'MOUNTAIN', 'labels': ['Montagne'] * 4}]}, 'an added series never replaces a known one; a series of an unknown theme is dropped', what='series')
    c.ok(got['frozen'], got['frozen'], 'the table cannot be changed by a reader')
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        c.open('report')
        c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the three steps are drawn')
        c.tap('[data-module="report"] .f-steps button[data-step="1"]')
        c.until("!!document.querySelector('[data-module=report] select[data-family]')", what='the family list')
        vals = c.js("[...document.querySelectorAll('[data-module=report] select[data-family] option')].map(o => o.value)")
        c.eq(vals, list(want['familyLabels']) + ['COMMERCIAL'], f'{w} px: the report offers its sixteen families in the same order, then COMMERCIAL (T2: no kind = the seventeen themes)', what='options')
        c.js("document.querySelector('[data-module=report] select[data-family]').scrollIntoView({block: 'center'})")
        c.shot(f'G10_{c.design}_{w}_{c.lang}.png')



@case('G11', 'Site: leaving it while it is still reading (another page chosen at once) leaves no JavaScript error — the mount stops, nothing is set on an unmounted module',
      'G', tags=('website',), designs=('standard',), screens=False,
      rule='A66 red one run in two on origin/v3 (Simplification and V3 Frame, 10 Nov): « TypeError: Cannot set properties of null (setting \'onAirline\') '
      'at Module.mount (modules/website/module.js:398) »: the mount went on after its reads although unmount had set S to null')
def g11(c):
    c.open('fuel', flight=True)
    # the Site's reads made slow, so that the page is left during them every time (the race of A66, made certain)
    c.js("""() => { const d = window.FrameData; if (!d || d.__slowSite) return; d.__slowSite = true;
      const ad = d.adapter; d.adapter = decl => { const a = ad(decl); if (decl?.id !== 'website') return a;
        const get = a.get; return { ...a, get: (p, o) => new Promise(r => setTimeout(r, 400)).then(() => get(p, o)) } } }""")
    for _ in range(3):
        c.js("() => { location.hash = '#website' }")
        c.wait(60)
        c.js("() => { location.hash = '#fuel' }")
        c.wait(700)
    c.js("() => { location.hash = '#website' }")
    c.until("!!document.querySelector('[data-module=website] [data-body]')", timeout=10000, what='the Site, mounted to the end, still works')
    c.wait(600)
    c.eq([e for e in c.errors if 'onAirline' in e or 'website' in e], [], 'no error of the Site module', what='errors')



@case('G12', 'Report: the airline is chosen ON the report (« Changer » beside « Compte rendu pour … »): the draft stays as it was, the screen stays the report; a saved report of another airline is said in the header (« BBB ≠ AAA »)',
      'G', tags=('report',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0181 refused on 10 Nov (« on peut bien choisir en sortie, mais on ne revient pas sur l\'écran « CR » »): the choice is made on the report '
      '(FrameData.setAirline, as the header\'s selector of SOG-0213), never by leaving it; ctx.workAirline (frame INTEGRATION § 15.5); captures 390 and 1 280')
def g12(c):
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        c.open('report', docs=_CO_IDX)
        c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
        c.js("async () => { await window.FrameData.setAirline('aaa'); return true }")
        c.until("!!document.querySelector('[data-module=report] [data-crairline]:not([hidden])')", timeout=8000, what='the airline line')
        if c.js("document.querySelector('[data-module=report] [data-crairline]')?.dataset.saved === '1'"):
            c.tap('[data-module="report"] [data-do="new"]')  # a report saved by an earlier run of this browser: a new one
        c.until("!!document.querySelector('[data-module=report] [data-crairline-change]')", timeout=8000, what='« Changer » beside the airline')
        # a draft: a field typed
        path = c.js("(() => { const i = [...document.querySelectorAll('[data-module=report] input[data-path]')].find(x => x.type === 'text' && x.getClientRects().length && !x.value); return i ? i.dataset.path : '' })()")
        c.ok(path, path, 'an empty text field of the report')
        sel = f'[data-module=report] input[data-path="{path}"]'
        c.page.fill(sel, 'BROUILLON 42')
        c.page.locator(sel).blur()
        c.tap('[data-module="report"] [data-crairline-change]')
        c.until("!!document.querySelector('[data-module=report] select[data-crairline-pick]')", what='the airlines, on the report')
        c.eq(c.js("[...document.querySelectorAll('[data-module=report] select[data-crairline-pick] option')].map(o => o.value)"), ['aaa', 'bbb', 'perso'],
             'the airlines of the index, then Personnel', what='choices')
        c.shot(f'G12_{c.design}_{w}_{c.lang}.png')
        c.page.select_option('[data-module=report] select[data-crairline-pick]', 'bbb')
        c.until("(document.querySelector('[data-module=report] [data-crairline]')?.textContent || '').includes('Bravo Air')", timeout=8000, what=f'{w} px: the report is now for Bravo Air')
        c.ok(c.js("location.hash").startswith('#report'), c.js("location.hash"), f'{w} px: still on the report')
        c.until(f"(document.querySelector('{sel}')?.value || '') === 'BROUILLON 42'", what=f'{w} px: the draft as it was')
        # saved for Bravo Air, then the current airline changes: the header says the report keeps its own
        c.page.fill(sel, 'BROUILLON 43')  # typed just before saving: its draft timer must not write the draft back after the save
        _save_report(c)
        c.until("() => document.querySelector('[data-module=report] [data-crairline]')?.dataset.saved === '1'", what='saved')
        c.wait(900)
        c.eq(c.doc('cache/report/draft.json'), None, f'{w} px: no draft left after the save (a pending draft is not written back)', what='draft')
        c.js("async () => { await window.FrameData.setAirline('aaa'); return true }")
        c.until("(() => { const e = document.getElementById('fCo'); return !!e && e.hasAttribute('data-differs') && /AAA\\s*≠/.test(e.textContent) && /BBB/.test(e.title) })()", timeout=8000,
                what=f'{w} px: the header says « AAA ≠ BBB » (current ≠ the report\'s)')
        c.go('flightlog')
        c.until("(() => { const e = document.getElementById('fCo'); return !!e && !e.hasAttribute('data-differs') })()", timeout=8000, what='another screen: no longer said')



@case('G13', 'Report: it takes the theme and sub-theme of the flight (COMMERCIAL / PASSENGERS) and can change them — it has the last word; the family list offers the airline\'s themes; the load follows the sub-theme; a COMMERCIAL report is numbered E',
      'G', tags=('report',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0202 T2 (user, 10 Nov: « à quel moment le cr match ce choix ? que faire si j\'ai oublié de choisir au départ du vol… ? »): the report takes them '
      'at « Utiliser » and can change them; COMMERCIAL: family of its own, letter E (CRE-…), sigle CAT; captures 390 and 1 280')
def g13(c):
    from lib import flight_docs
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        docs = flight_docs()
        docs[1][1]['theme'] = 'COMMERCIAL'
        docs[1][1]['series'] = 'PASSENGERS'
        docs += [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}]}, 'document'],
                 ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'va'}, 'document'],
                 ['cache/report/draft.json', {}, 'cache']]
        c.open('report', docs=docs)
        c.until("!!document.querySelector('[data-module=report] [data-do=current]')", timeout=10000, what='the current-flight card')
        c.wait(400)  # the airline's themes are read at mount
        c.tap('[data-module="report"] [data-do="current"]')
        c.tap('[data-module="report"] .f-steps button[data-step="1"]')  # the step Mission (a phone shows one step at a time)
        c.until("document.querySelector('[data-module=report] select[data-family]')?.value === 'COMMERCIAL'", what=f'{w} px: the flight\'s theme taken')
        c.eq(c.js("(document.querySelector('[data-module=report] [data-path=series]') || {}).value"), 'PASSENGERS', 'its sub-theme taken', what='series')
        c.eq(c.js("[...document.querySelectorAll('[data-module=report] select[data-family] option')].map(o => o.value)"), ['COMMERCIAL'],
             'a commercial airline: its themes only', what='families')
        c.ok(c.js("(document.querySelector('[data-module=report] select[data-family] option') || {}).textContent || ''").startswith('CAT · '), '', 'said by its sigle CAT')
        c.until("!!document.querySelector('[data-module=report] [data-loadcard=passengers]')", what='PASSENGERS asks the passengers')
        c.shot(f'G13_{c.design}_{w}_{c.lang}.png')
        # the report has the last word: another sub-theme, the load follows
        c.page.select_option('[data-module=report] [data-path=series]', 'CARGO')
        c.until("!!document.querySelector('[data-module=report] [data-loadcard=freight]')", what=f'{w} px: CARGO chosen in the report asks the freight')
        path = _save_report(c)
        c.ok(path.split('/')[-1].startswith('CRE-'), path, f'{w} px: a COMMERCIAL report is numbered E')
        d = c.doc(path)
        c.eq([d.get('family'), d.get('series')], ['COMMERCIAL', 'CARGO'], 'the record keeps the report\'s choice', what='record')



@case('G14', 'The V2 report ledgers file refused by the data guard (code after its literal) is repaired by tools/repair_ledger_defaults.py: the correction moved into the literal, the code removed, nothing written without --write, the original kept',
      'G', static=True, rule='SOG-0219 (3) (the launcher wrote seven times « Fichier de données refusé … data\\cr\\mission_ledger_defaults.js — texte après le littéral »): '
      'the V2 file of 23 Sep, migrated as it was, ends with a block of code fixing « 1:50 » → « 19:50 »; tools/data_guard.py refuses any code after the literal; '
      'invented ledger texts in a temporary folder, never the user\'s data')
def g14(c):
    import base64, subprocess, sys, tempfile
    sys.path.insert(0, str(ROOT / 'tools'))
    import data_guard
    led = base64.b64encode('"missionId";"time"\n"X-001";"1:50";"ok"\n'.encode('utf-8')).decode('ascii')
    gaar = base64.b64encode('"missionId";"risk"\n"X-002";"low"\n'.encode('utf-8')).decode('ascii')
    text = ('// Registres CSV embarqués (essai, inventés).\nwindow.MissionLedgerDefaultsB64={\ngaarLedgerName:"' + gaar + '",\nledgerName:"' + led + '"\n};\n'
            '// Preserve the exact value.\n{\n  const binary=atob(window.MissionLedgerDefaultsB64.ledgerName);\n}\n')
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'mission_ledger_defaults.js')
        open(path, 'w', encoding='utf-8', newline='\n').write(text)
        try:
            data_guard.check(text)
            refused = ''
        except data_guard.Refused as e:
            refused = str(e)
        c.eq(refused, 'texte après le littéral', 'the file as the V2 left it is refused by the guard', what='before')
        tool = [sys.executable, '-I', str(ROOT / 'tools/repair_ledger_defaults.py'), path]
        p = subprocess.run(tool, capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
        c.eq([p.returncode, open(path, encoding='utf-8').read() == text], [0, True], 'without --write: said, nothing written', what='dry run')
        p = subprocess.run(tool + ['--write'], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
        out = open(path, encoding='utf-8').read()
        c.eq(data_guard.check(out), 'literal', 'the repaired file passes the guard', what='after')
        c.ok('"19:50"' in base64.b64decode(re.search(r'\nledgerName:"([^"]*)"', out).group(1)).decode('utf-8'), out[:200], 'the correction is in the literal: « 19:50 »')
        c.ok(out.startswith('// Registres CSV embarqués') and os.path.exists(path + '.avant'), p.stdout[-300:], 'the head comment kept, the original kept beside (.avant)')



@case('G15', 'Report: a family the airline ADDED (Settings) is offered with its families, said « SIGLE · Nom », with its added series; the common form only, no load card',
      'G', tags=('report',), designs=('standard',), screens=False, langs4=True,
      rule='Refactoring day 11 Nov (ergonomist\'s queue, after Settings\' T3b): « une famille ajoutée est aussi une famille du compte rendu : formulaire commun seul, '
      'sans charge propre »; an invented family GLD of an invented airline; captures 390 and 1 280')
def g15(c):
    from lib import flight_docs
    th = {'schema': 1, 'chosen': ['COMMERCIAL', 'GLD'], 'added': {'themes': [{'id': 'GLD', 'short': 'GLD', 'labels': ['Planeur', 'Glider', 'Segelflug', 'Planeador']}],
                                                               'series': {'GLD': [{'value': 'WINCH', 'labels': ['Treuil', 'Winch', 'Winde', 'Torno']}]}}}
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        docs = flight_docs() + [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}]}, 'document'],
                                ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'va'}, 'document'],
                                ['airline/aaa/themes.json', th, 'document'], ['cache/report/draft.json', {}, 'cache']]
        c.open('report', docs=docs)
        c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
        c.js("async () => { await window.FrameData.setAirline('aaa'); return true }")
        c.tap('[data-module="report"] .f-steps button[data-step="1"]')
        c.until("[...document.querySelectorAll('[data-module=report] select[data-family] option')].some(o => o.value === 'GLD')", timeout=8000,
                what=f'{w} px: the added family offered')
        opts = c.js("[...document.querySelectorAll('[data-module=report] select[data-family] option')].map(o => [o.value, o.textContent.trim()])")
        c.ok(['GLD', {'fr': 'GLD · Planeur', 'en': 'GLD · Glider', 'de': 'GLD · Segelflug', 'es': 'GLD · Planeador'}[c.lang]] in opts, opts, 'said « SIGLE · Nom »')
        c.page.select_option('[data-module=report] select[data-family]', 'GLD')
        c.until("(document.querySelector('[data-module=report] [data-path=series]') || {}).value === 'WINCH'", what='its added series')
        c.eq(c.count('[data-module="report"] [data-loadcard]'), 0, 'no load card of its own', what='load')
        c.js("document.querySelector('[data-module=report] select[data-family]').scrollIntoView({block: 'center'})")
        c.shot(f'G15_{c.design}_{w}_{c.lang}_delivered.png')
        path = _save_report(c)
        d = c.doc(path)
        c.eq([d.get('family'), d.get('series')], ['GLD', 'WINCH'], f'{w} px: the report saved with its family and series', what='record')



@case('G16', 'Report: a Commercial report starts on the series « Passagers » (a default series said by the family), the other families on their first series',
      'G', tags=('report',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0239 (user, 11 Nov: « passagers », not Fret: a new report after a Commercial one asked for freight): defaultSeries of the common '
      'table (frame/lib/mission_themes.js); the order of the series unchanged')
def g16(c):
    from lib import flight_docs
    th = {'schema': 1, 'chosen': ['COMMERCIAL', 'HEMS']}
    docs = flight_docs() + [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}]}, 'document'],
                            ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'va'}, 'document'],
                            ['airline/aaa/themes.json', th, 'document'], ['cache/report/draft.json', {}, 'cache']]
    c.open('report', docs=docs)
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    c.js("async () => { await window.FrameData.setAirline('aaa'); return true }")
    c.tap('[data-module="report"] .f-steps button[data-step="1"]')
    fam = '[data-module=report] select[data-family]'
    ser = "(document.querySelector('[data-module=report] [data-path=series]') || {}).value"
    c.until(f"[...document.querySelectorAll('{fam} option')].some(o => o.value === 'COMMERCIAL')", timeout=8000, what='Commercial offered')
    c.page.select_option(fam, 'COMMERCIAL')
    c.until(f"{ser} === 'PASSENGERS'", timeout=5000, what='Commercial starts on « Passagers »')
    order = c.js("[...document.querySelectorAll('[data-module=report] [data-path=series] option')].map(o => o.value).filter(Boolean)")
    c.eq(order[:2], ['CARGO', 'PASSENGERS'], 'the order of the series is unchanged', what='series order')
    c.page.select_option(fam, 'HEMS')
    first = c.js("[...document.querySelectorAll('[data-module=report] [data-path=series] option')].map(o => o.value).filter(Boolean)[0]")
    c.until(f"(v) => {ser} === v", first, timeout=5000, what='another family keeps its first series')
    # a new report after a Commercial one: « Nouveau » keeps the family, on « Passagers »
    c.page.select_option(fam, 'COMMERCIAL')
    c.until(f"{ser} === 'PASSENGERS'", timeout=5000, what='Commercial again')
    c.tap('[data-module="report"] [data-do="new"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='the family chosen is unsaved work: « Nouveau CR » asks first (K2721)')
    c.tap('.f-modal [data-ok]')
    c.tap('[data-module="report"] .f-steps button[data-step="1"]')
    c.until(f"{ser} === 'PASSENGERS'", timeout=5000, what='a new report after a Commercial one starts on « Passagers », never asking for freight first')



@case('G17', 'Report: an added family numbers its reports with its own letter (anti-overlap: a letter of the table, « X » or another added family\'s is refused)',
      'G', tags=('report',), designs=('standard',), screens=False, langs4=False,
      rule='SOG-0202 (user, 11 Nov: « oui, avec anti recouvrement »): added.themes[i].letter, written by Settings, kept by cleanThemes only when free; '
      'takenLetters / freeLetters / letterOf of frame/lib/mission_themes.js; invented families GLD, BAL and WTR')
def g17(c):
    from lib import flight_docs
    # the pure rules: GLD asks « H » (a letter of the table: refused), BAL asks « Q », WTR asks « Q » too (taken by BAL: refused)
    raw = {'schema': 1, 'chosen': ['GLD', 'BAL', 'WTR'], 'added': {'themes': [
        {'id': 'GLD', 'short': 'GLD', 'labels': ['Planeur', 'Glider', 'Segelflug', 'Planeador'], 'letter': 'H'},
        {'id': 'BAL', 'short': 'BAL', 'labels': ['Ballon', 'Balloon', 'Ballon', 'Globo'], 'letter': 'q'},
        {'id': 'WTR', 'short': 'WTR', 'labels': ['Hydravion', 'Seaplane', 'Wasserflugzeug', 'Hidroavión'], 'letter': 'Q'}]}}
    c.page.goto(c.base + '/frame/manifest.webmanifest')
    r = c.js("""async (raw) => { const MT = await import('/frame/lib/mission_themes.js'); const cl = MT.cleanThemes(raw);
      return { letters: cl.added.themes.map(t => [t.id, t.letter || '']), taken: [...MT.takenLetters(raw)].sort().join(''),
        free: MT.freeLetters(raw).join(''), freeBal: MT.freeLetters(cl, 'BAL').includes('Q'), of: [MT.letterOf('BAL', raw), MT.letterOf('GLD', raw),
        MT.letterOf('HEMS', raw)], idem: JSON.stringify(MT.cleanThemes(cl)) === JSON.stringify(cl) } }""", raw)
    c.eq(r['letters'], [['GLD', ''], ['BAL', 'Q'], ['WTR', '']], 'a letter of the table refused, a free one kept (upper case), a taken one refused', what='letters')
    c.ok('X' in r['taken'] and 'Q' in r['taken'] and 'Q' not in r['free'] and 'X' not in r['free'] and r['free'], r, 'taken and free letters')
    c.ok(r['freeBal'], r, 'the family being edited keeps its own letter proposable')
    c.eq(r['of'][0], 'Q', 'letterOf: an added family\'s letter', what='letterOf BAL')
    c.eq(r['of'][1], '', 'letterOf: none for an added family without a letter', what='letterOf GLD')
    c.ok(r['of'][2] and r['idem'], r, 'letterOf of a family of the table; cleanThemes idempotent (Settings may pass its result)')
    # the report numbers BAL with « Q »
    docs = flight_docs() + [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}]}, 'document'],
                            ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'va'}, 'document'],
                            ['airline/aaa/themes.json', raw, 'document'], ['cache/report/draft.json', {}, 'cache']]
    c.open('report', docs=docs)
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    c.js("async () => { await window.FrameData.setAirline('aaa'); return true }")
    c.tap('[data-module="report"] .f-steps button[data-step="1"]')
    c.until("[...document.querySelectorAll('[data-module=report] select[data-family] option')].some(o => o.value === 'BAL')", timeout=8000,
            what='the added family offered')
    c.page.select_option('[data-module=report] select[data-family]', 'BAL')
    path = _save_report(c)
    d = c.doc(path)
    mid = (d.get('metadata') or {}).get('missionId', '')
    c.ok(mid.startswith('CRQ-'), mid, 'the report of BAL is numbered with « Q »')



@case('G18', 'Report: « Mesures » matches a flight of the journals by its departure, arrival and times, never by the registration (an X-Plane livery has its own)',
      'G', tags=('report',), screens=False, designs=('standard',), langs4=False,
      rule='SOG-0250 (user: « l\'imat X-Plane ne collera jamais, c\'est une imat de livrée. simplement, source/dest, horaire. »): the journal\'s start near '
      'the departure, its end near the arrival (aerodb positions), its times within the report\'s (± 1 h); several candidates listed; an invented journal')
def g18(c):
    import tempfile
    from pathlib import Path
    head = ['schema_version', 'flight_id', 'phase', 'aircraft_icao', 'registration', 'start_utc', 'end_utc', 'duration_sec', 'fuel_kg', 'fuel_coverage_pct',
            'mean_fuel_flow_kg_h', 'engine_count', 'engine_fuel_flow_kg_h', 'mean_pressure_altitude_ft', 'mean_ias_kt', 'mean_tas_kt', 'mean_vertical_speed_fpm',
            'mean_engine_rpm', 'quality_flags', 'start_lat', 'start_lon', 'end_lat', 'end_lon']
    row = lambda fid, reg, i, a, b: ['0.4.1', fid, 'CRUISE', 'C30J', reg, f'2026-11-09T08:{i:02d}:00Z', f'2026-11-09T08:{i:02d}:15Z', 15, 0.5, 100, 120, 1, 120,
                                     8000, 150, 170, 0, 2300, '', a[0], a[1], b[0], b[1]]
    lfrs, lfml, away = (47.16, -1.61), (43.44, 5.21), (45.0, 1.0)
    rows = [row('FPM-LIVERY', 'F-LIVR', i, lfrs, lfml) for i in (5, 10, 15)]      # the flight of the report, an X-Plane livery's registration
    rows += [row('FPM-AWAY', 'F-TEST', i, away, away) for i in (5, 10)]           # the same times and the report's registration, from elsewhere
    c.open('report', airfields=True)
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    for path, v in (('aircraft.0.registration', 'F-TEST'), ('navigation.dep', 'LFRS'), ('navigation.arr', 'LFML'), ('metadata.date', '2026-11-09'),
                    ('timeline.takeoff', '08:00'), ('timeline.landing', '08:20')):
        sel = f'[data-module="report"] [data-path="{path}"]'
        if c.count(sel):
            c.page.fill(sel, v)
            c.page.locator(sel).blur()
    c.tap('[data-module="report"] .f-steps button[data-step="2"]')
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_livery.csv'
        f.write_text('\n'.join(','.join(str(x) for x in r) for r in [head] + rows), encoding='utf-8')
        c.page.set_input_files('[data-module="report"] input[data-measfile]', str(f))
        c.until("!!document.querySelector('[data-module=report] [data-measflights], [data-module=report] [data-measnone]')", what='the journals read')
        c.wait(800)
    got = c.js("[...document.querySelectorAll('[data-module=report] [data-measflight]')].map(e => e.dataset.measflight)")
    c.eq(got, ['FPM-LIVERY'], 'the flight from LFRS to LFML at the report\'s times, whatever its registration; not the one from elsewhere', what='proposed')



@case('G19', 'Report: a point imposed by the mission that a direct from ATC skipped is said in the observations (« PT4 non survolé : direct du '
      'contrôle vers NEPIX (…) »), added after what the pilot wrote, never twice',
      'G', tags=('report',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0088 (a) (the ergonomist, 12 Nov: the mission report keeps the trace of an imposed point skipped by a direct); route.directs is '
      'written by Fuel (F154); an invented flight')
def g19(c):
    from lib import flight_docs
    docs = flight_docs(True)
    docs[1][1]['route']['directs'] = [{'at': '2026-11-12T18:07:00Z', 'to': 'NEPIX', 'from': 'actual', 'skipped': ['4600N00030W'], 'notOverflown': ['PT4']}]
    c.open('report', docs=docs + [['cache/report/draft.json', {'at': '2026-11-12T18:30:00Z', 'missionSeen': True,
                                                     'mission': {'family': 'HEMS', 'remarks': {'observations': 'Vol calme.'}}}, 'cache']])
    c.until("!!document.querySelector('[data-module=report] [data-do=current]')", timeout=10000, what='the current-flight card is offered')
    c.tap('[data-module="report"] [data-do="current"]')
    c.until("[...document.querySelectorAll('[data-module=report] input')].some(i => i.value === 'F-RAJA')", what='the flight prefills the form')
    raw = lambda: c.js("document.querySelector('[data-module=report] [data-path=\"remarks.observations\"]')?.value || ''")
    obs = lambda: norm(raw())
    line = lambda: [x for x in raw().splitlines() if 'PT4' in x]
    c.until("/PT4/.test(document.querySelector('[data-module=report] [data-path=\"remarks.observations\"]')?.value || '')", what='the trace in the observations')
    c.ok(len(line()) == 1 and 'NEPIX' in line()[0] and '18:07' in line()[0], line(), 'one line: the point, the direct, its time')
    c.ok(obs().startswith('Vol calme.'), obs(), 'after what the pilot wrote')
    c.tap('[data-module="report"] [data-do="current"]')
    c.settle()
    c.eq(len(line()), 1, 'taken again: never twice', what='once')



@case('G20', 'Report: « Vol en cours » of a flight of another company than the device\'s offers the families of the FLIGHT\'s company, and the '
      'heading says that company; the report is saved with it', 'G', tags=('report',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0041 (the ergonomist, 12 Nov: « la liste des familles du CR suit la compagnie DU VOL repris, pas la compagnie courante de '
      'l\'appareil »); current_flight.airline written by Fuel; invented companies (Alpha Air: Commercial and SAR; Bravo Air: HEMS)')
def g20(c):
    from lib import flight_docs
    docs = flight_docs(True)
    f = docs[1][1]
    f.update({'airline': 'aaa', 'theme': 'COMMERCIAL', 'series': 'CARGO'})
    docs += [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}, {'code': 'bbb', 'name': 'Bravo Air'}]}, 'document'],
             ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'va'}, 'document'],
             ['airline/aaa/themes.json', {'schema': 1, 'chosen': ['COMMERCIAL', 'SAR']}, 'document'],
             ['airline/bbb/settings.json', {'schema': 1, 'name': 'Bravo Air', 'kind': 'sog'}, 'document'],
             ['airline/bbb/themes.json', {'schema': 1, 'chosen': ['HEMS']}, 'document'], ['cache/report/draft.json', {}, 'cache']]
    c.open('report', docs=docs)
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    c.js("async () => { await window.FrameData.setAirline('bbb'); return true }")   # the device is on Bravo Air
    c.until("!!document.querySelector('[data-module=report] [data-do=current]')", timeout=10000, what='the current-flight card')
    c.tap('[data-module="report"] [data-do="current"]')
    c.until("(document.querySelector('[data-module=report] select[data-family]') || {}).value === 'COMMERCIAL'", timeout=8000, what='the flight\'s family')
    opts = lambda: c.js("[...document.querySelectorAll('[data-module=report] select[data-family] option')].map(o => o.value)")
    c.until("[...document.querySelectorAll('[data-module=report] select[data-family] option')].some(o => o.value === 'SAR')", timeout=8000,
            what='the families of Alpha Air (the flight\'s company), SAR among them')
    c.ok('HEMS' not in opts() or (c.js("(document.querySelector('[data-module=report] select[data-family]') || {}).value") == 'HEMS'), opts(),
         'not the families of Bravo Air (the device\'s)')
    c.until("/Alpha Air/.test(document.querySelector('[data-crairline]')?.textContent || '')", timeout=6000, what='the heading says Alpha Air')
    path = _save_report(c)
    c.eq((c.doc(path) or {}).get('airline'), 'aaa', 'saved with the flight\'s company', what='record airline')



@case('G21', 'Report: after « Vol en cours » of another company\'s flight, a saved report opened from « Mes derniers CR » offers the families of '
      'ITS company (the one its heading says), never those of the flight taken before', 'G', tags=('report',), designs=('standard',), screens=False,
      langs4=False,
      rule='SOG-0041, remark of Sécurisation (audit 173): S.flightCo was cleared only at saving or at the next « Vol en cours »; openReport kept the '
      'families of the old flight while the heading said the report\'s company; invented companies (Alpha Air: Commercial and SAR; Bravo Air: HEMS)')
def g21(c):
    from lib import flight_docs
    docs = flight_docs(True)
    f = docs[1][1]
    f.update({'airline': 'aaa', 'theme': 'COMMERCIAL', 'series': 'CARGO'})
    saved = {'schema': 1, 'updated_at': '2026-11-10T10:00:00Z', 'family': 'HEMS', 'airline': 'bbb', 'airlineName': 'Bravo Air',
             'metadata': {'date': '2026-11-10', 'missionId': 'X-901A'}}
    docs += [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}, {'code': 'bbb', 'name': 'Bravo Air'}]}, 'document'],
             ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'va'}, 'document'],
             ['airline/aaa/themes.json', {'schema': 1, 'chosen': ['COMMERCIAL', 'SAR']}, 'document'],
             ['airline/bbb/settings.json', {'schema': 1, 'name': 'Bravo Air', 'kind': 'sog'}, 'document'],
             ['airline/bbb/themes.json', {'schema': 1, 'chosen': ['HEMS']}, 'document'], ['cache/report/draft.json', {}, 'cache'],
             ['cr/reports/2026-11-10_TST_1.json', saved, 'document']]
    c.open('report', docs=docs)
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    c.js("async () => { await window.FrameData.setAirline('bbb'); return true }")   # the device is on Bravo Air
    c.until("!!document.querySelector('[data-module=report] [data-do=current]')", timeout=10000, what='the current-flight card')
    c.tap('[data-module="report"] [data-do="current"]')
    c.until("[...document.querySelectorAll('[data-module=report] select[data-family] option')].some(o => o.value === 'SAR')", timeout=8000,
            what='the families of Alpha Air (the flight\'s company) first')
    c.js("(() => { const d = document.querySelector('[data-module=report] details[data-recent]'); d.open = true; return true })()")
    c.until("!!document.querySelector('[data-module=report] [data-open=\"cr/reports/2026-11-10_TST_1.json\"]')", timeout=8000, what='the saved report listed')
    c.tap('[data-module="report"] [data-open="cr/reports/2026-11-10_TST_1.json"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='the flight taken is unsaved work: opening another report asks first (K2722)')
    c.tap('.f-modal [data-ok]')
    c.until("/Bravo Air/.test(document.querySelector('[data-crairline]')?.textContent || '')", timeout=6000, what='the heading says Bravo Air')
    c.until("(document.querySelector('[data-module=report] select[data-family]') || {}).value === 'HEMS'", timeout=8000, what='the report\'s family')
    c.wait(600)
    opts = c.js("[...document.querySelectorAll('[data-module=report] select[data-family] option')].map(o => o.value)")
    c.ok('SAR' not in opts and 'COMMERCIAL' not in opts, opts, 'the families of Bravo Air (the report\'s company), none of Alpha Air (the flight taken before)')


_BPS_JS = r"""() => { const out = new Set(); const walk = rules => { for (const r of rules) { if (r.conditionText && /min-width/.test(r.conditionText) && r.constructor.name.includes('Container')) { const m = /min-width:\s*(\d+)px/.exec(r.conditionText); if (m) out.add(+m[1]); } if (r.cssRules) walk(r.cssRules); } };
  for (const s of document.styleSheets) { try { walk(s.cssRules) } catch (e) {} } return [...out].sort((a, b) => a - b) }"""


def _no_breakpoint_lost(c, mod, upto=1300):
    """La règle d'A191 (SOG-0331) sur un module : une fois le module large de N px (N, un seuil @container des styles chargés), il le
    reste quand la fenêtre grandit — la barre de gauche qui passe de 56 à 210 px à 1 100 px ne doit pas lui reprendre un seuil."""
    bps = c.js(f"({_BPS_JS})()")
    c.ok(bps, bps, 'the container breakpoints of the loaded styles are read')
    got = []
    for w in range(780, upto, 5):
        c.page.set_viewport_size({'width': w, 'height': 800})
        c.page.wait_for_timeout(60)
        got.append([w, c.js(f"(document.querySelector('[data-module={mod}]') || {{}}).clientWidth || 0")])
    bad = []
    for b in bps:
        if b > 1400:
            continue
        seen = False
        for w, cw in got:
            if cw >= b:
                seen = True
            elif seen:
                bad.append((b, w, cw))
                break
    c.eq(bad, [], 'once the module is N px wide it stays at least N px wide while the window grows', what=f'{mod}: {got[60:68]}')
    c.page.set_viewport_size({'width': 1280, 'height': 800})


@case('L135', "Growing the window never takes Mes vols' container breakpoint away: the wide layout from 850 px of module, kept when the left "
      "bar becomes the whole bar at 1 100 px of window (SOG-0331)", 'L', tags=('flightlog', 'layout'), designs=('standard',), screens=False,
      langs4=False,
      rule="SOG-0331 (the ergonomist, 18 h 47: Mes vols had `@container (min-width: 900px)`; at 1 100 px of window the module falls from "
      "1 010 to 858 px and lost its wide layout as the window grew): the threshold is 850 px, the frame's `.f-cols` one")
def l135(c):
    c.page.set_viewport_size({'width': 1000, 'height': 800})
    c.open('flightlog')
    c.until("!!document.querySelector('[data-module=flightlog]')", timeout=20000, what='Mes vols mounted')
    _no_breakpoint_lost(c, 'flightlog')


# SOG-0516 (Features SOG's part): the report of the flight of a mission is prefilled with its precision landings, the tier RECOMPUTED from
# the logbook on the mission's rule (frame/lib/precision.js). Invented data only: a helicopter, a marked point, one pilot.
_PL_REGISTRY = """updatedAt: 2026-11-19
missions:
  - { id: X-916A, family: TESTTIROIR, title: Posé de précision, folder: X_TIR/X-916A, files: [missionX-916A.yaml], created: 2026-11-19 }
"""  # unquoted dates: read as texts (CORE schema, Sécurisation), the same lines
_PL_MISSION = """mission: { id: X-916A, type: SAR, subtype: RECHERCHE }
date: 2026-11-19
title: Posé de précision
summary: Un hélicoptère inventé doit se poser sur un point repéré.
origin: { name: Base Test (XTST), lat: 45.0, lon: 1.0 }
destination: { name: Base Test (XTST), lat: 45.0, lon: 1.0 }
aircraft: [{ type: EC25, cruise_level: 1500 ft, cruise_speed_kt: 120 }]
turning_points:
  - { id: PT1, lat: 44.75, lon: 1.25 }
route_order: [ORIGIN, PT1, DESTINATION]
phases:
  - id: B
    title: Briefing
    trigger: Au décollage
    message: "Rejoignez le point repéré."
  - id: C
    title: Le point repéré
    message: "Posez-vous sur le marquage."
    trigger_condition: { kind: landing, point: PT1, radius_m: 30, duration_sec: 10, max_gap_sec: 10 }
    fallback_delay_min: 120
"""
_PL_TEXTS_JS = """async (texts) => { const db = await new Promise((res, rej) => { const r = indexedDB.open('sogFrame');
  r.onupgradeneeded = () => { const d = r.result; for (const [n, o] of [['docs', { keyPath: 'path' }], ['pending', { keyPath: 'path' }], ['meta', { keyPath: 'key' }],
    ['conflicts', { keyPath: 'id', autoIncrement: true }]]) if (!d.objectStoreNames.contains(n)) d.createObjectStore(n, o) };
  r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error) });
  await new Promise((res, rej) => { const tx = db.transaction('docs', 'readwrite');
    for (const [path, text] of texts) tx.objectStore('docs').put({ path, text, base: text, rev: '', at: Date.now(), policy: 'reference' });
    tx.oncomplete = res; tx.onerror = () => rej(tx.error) }); db.close(); return texts.length }"""


# the frame's floating notes closed (their ✕), until none comes for 0.6 s: a capture for the relay shows the screen, not the notes
_PL_NOTES_OFF = """async () => { let calm = 0; for (let i = 0; i < 40 && calm < 4; i++) { const x = document.querySelector('#fNotes .f-note [data-x]');
  if (x) { x.click(); calm = 0 } else calm++; await new Promise(r => setTimeout(r, 150)) } return document.querySelectorAll('#fNotes .f-note').length }"""


@case('G22', 'Report: the flight of a mission is prefilled with its precision landings — the tier RECOMPUTED from the logbook on the '
      'mission\'s rule (a tier written in the logbook is never read), the distance to the point, said « Carnet de la mission »; a corrected '
      'distance re-judges the tier; a landing before the flight started is not this flight\'s',
      'G', tags=('report', 'missions'), designs=('standard',), screens=True, langs4=True,
      rule='SOG-0516 (the user, 19 Nov, Q-0117: « a minima : débrief de mission, CR de mission (pré-remplissage) »; the ergonomist: the tier '
      'recomputed at the reader, never the one written; the prefill stays editable, nothing is sent without the pilot); frame/lib/precision.js '
      'precisionLandings; invented mission X-916A, the logbook forged « excellent, 0.001 NM » for a landing held at 0.15 NM; the registry and the '
      'mission read in the CORE schema (Sécurisation: an unquoted date stays a text, the same lines)')
def g22(c):
    import datetime
    from lib import flight_docs
    now = datetime.datetime.now(datetime.timezone.utc)
    iso = lambda s: (now + datetime.timedelta(seconds=s)).strftime('%Y-%m-%dT%H:%M:%SZ')
    # a landing held ten seconds, 0.15 NM south of PT1 (44.75, 1.25), ending twelve minutes ago
    fix = lambda s: {'lat': round(44.75 - 0.15 / 60, 6), 'lon': 1.25, 'at': iso(s), 'altFt': 0, 'onGround': True, 'gsKt': 1}
    book = {'schema': 1, 'mission': 'X-916A', 'seance': 'S:' + iso(-1800)[:19] + '.000Z', 'by': 'ABC',
            'drawer_B': {'state': 'open', 'at': iso(-1700), 'how': 'hand'},
            'drawer_C': {'state': 'open', 'at': iso(-720), 'how': 'landing', 'tier': 'excellent', 'distNm': 0.001, 'from': fix(-730), 'to': fix(-720)}}
    src = {'fr': 'Carnet de la mission', 'en': 'Mission logbook', 'de': 'Einsatzlogbuch', 'es': 'Cuaderno de la misión'}[c.lang]
    R = '[data-module="report"]'
    COL = f'{R} [data-col="results.precisionLandings"]'

    def opened(started_s, w):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        c.page.goto(c.base + '/frame/manifest.webmanifest')
        c.js(_PL_TEXTS_JS, [['missions/mission_registry.yaml', _PL_REGISTRY], ['missions/X_TIR/X-916A/missionX-916A.yaml', _PL_MISSION]])
        docs = flight_docs(started=True)
        docs[1][1]['mission'] = 'X-916A'
        docs[1][1]['started'] = {'at': iso(started_s)}
        c.open('report', docs=docs + [['pilot/ABC/missions/X-916A.json', book, 'document'], ['cache/report/draft.json', {}, 'cache']])
        c.until(f"!!document.querySelector('{R} [data-do=current]')", timeout=10000, what='the current-flight card is offered')
        c.wait(400)
        c.tap(f'{R} [data-do="current"]')
        c.until(f"[...document.querySelectorAll('{R} input')].some(i => i.value === 'F-RAJA')", what='the flight prefills the form')
        c.settle()
        if c.js(f"!!document.querySelector('{R} .f-steps button[data-step=\"2\"]')?.offsetParent"):
            c.tap(f'{R} .f-steps button[data-step="2"]')  # a phone: one step at a time, the outcome is on the third
            c.settle()

    for w in (390, 1280):
        # 1. the flight started thirty minutes ago: the landing of twelve minutes ago is its own
        opened(-1800, w)
        c.until(f"!!document.querySelector('{COL} select[data-path=\"results.precisionLandings.0.tier\"]')", timeout=8000, what=f'{w} px: the precision landings')
        got = c.js(f"[...document.querySelectorAll('{COL} .rp-item')].map(i => [i.querySelector('select').value, i.querySelector('input').value])")
        c.eq(got, [['réussi', '0.15']], f'{w} px: one landing, the tier RECOMPUTED (held at 0.15 NM: « réussi »), never the « excellent » written in the logbook', what=f'{w} tier')
        c.ok(src in (c.text(COL) or ''), c.text(COL), f'{w} px: said « Prérempli depuis : {src} »')
        c.js(_PL_NOTES_OFF)
        c.js(f"document.querySelector('{COL}').scrollIntoView({{ block: 'center' }})")  # the block on screen, clear of the save bar
        c.wait(300)
        c.shot(f'G22_{c.design}_{w}_{c.lang}_prefill.png')
        # a corrected distance re-judges the tier (the pilot has the last word; nothing is sent here)
        sel = f'{COL} input[data-path="results.precisionLandings.0.distNm"]'
        c.page.fill(sel, '0.04')
        c.page.locator(sel).dispatch_event('input')
        c.eq(c.js(f"document.querySelector('{COL} select[data-path=\"results.precisionLandings.0.tier\"]').value"), 'excellent',
             f'{w} px: 0.04 NM corrected: « excellent »', what=f'{w} rejudged')
    # 2. the flight started five minutes ago: the landing of twelve minutes ago belongs to an earlier flight — nothing prefilled
    opened(-300, 1280)
    c.wait(800)
    c.eq(c.count(COL), 0, 'a landing before the flight started is not this flight\'s: no precision landing', what='earlier flight')
    c.check_errors()


# SOG-0827: « PDF / Imprimer » of the report — the words of the suite (shared/mission_core) in the four languages; the steps' titles
_G23_WORDS = {'fr': 'PDF / Imprimer', 'en': 'PDF / Print', 'de': 'PDF / Drucken', 'es': 'PDF / Imprimir'}
_G23_STEPS = {'fr': ['Vol', 'Mission', 'Résultat'], 'en': ['Flight', 'Mission', 'Result'], 'de': ['Flug', 'Einsatz', 'Ergebnis'],
              'es': ['Vuelo', 'Misión', 'Resultado']}
_G23_SUCCESS = {'fr': 'Succès', 'en': 'Success', 'de': 'Erfolgreich', 'es': 'Éxito'}
_G23_TYPE = {'fr': 'Type (OACI)', 'en': 'Type (ICAO)', 'de': 'Muster (ICAO)', 'es': 'Tipo (OACI)'}
# the take-ups of 4 Dec: the date as the frame writes it, the fuel followed by its unit (thousands in the language), no « Unité » line,
# the heading (the module's title, or « Compte rendu pour {a} » as the screen says it; « Brouillon » for a report without a number),
# family and series side by side
_G23_DATE = {'fr': '04/12/2026', 'en': '04/12/2026', 'de': '04.12.2026', 'es': '04/12/2026'}
_G23_FUEL = {'fr': ['12\u202f000 kg', '9\u202f800 kg'], 'en': ['12,000 kg', '9,800 kg'], 'de': ['12.000 kg', '9.800 kg'],
             'es': ['12.000 kg', '9800 kg']}
_G23_UNIT = {'fr': 'Unité', 'en': 'Unit', 'de': 'Einheit', 'es': 'Unidad'}
_G23_TITLE = {'fr': 'Compte rendu', 'en': 'Mission report', 'de': 'Einsatzbericht', 'es': 'Informe de misión'}
_G23_FOR = {'fr': 'Compte rendu pour ', 'en': 'Report for ', 'de': 'Bericht für ', 'es': 'Informe para '}
_G23_DRAFT = {'fr': 'Brouillon', 'en': 'Draft', 'de': 'Entwurf', 'es': 'Borrador'}
_G23_EDITING = {'fr': 'Modification de ', 'en': 'Editing ', 'de': 'Bearbeitung von ', 'es': 'Edición de '}
# the head of the screen: the label, then the two gestures of the same rank (their box), and the row's right edge against the page
_G23_HEAD = """(() => {
  const row = document.querySelector('[data-module=report] [data-do=new]').closest('.f-row'), box = e => e && e.getBoundingClientRect(),
    lab = box(row.querySelector(':scope > .f-muted')), nw = box(row.querySelector('[data-do=new]')), pr = box(row.querySelector('[data-do=print]'));
  return { label: row.querySelector(':scope > .f-muted')?.textContent || '', labTop: lab && Math.round(lab.top),
    labBottom: lab && Math.round(lab.bottom), newTop: Math.round(nw.top), printTop: Math.round(pr.top),
    right: Math.round(Math.max(nw.right, pr.right, lab ? lab.right : 0)), page: document.documentElement.clientWidth };
})()"""
_G23_FAMILY = {'fr': 'Famille', 'en': 'Family', 'de': 'Familie', 'es': 'Familia'}
_G23_SERIES = {'fr': 'Série', 'en': 'Series', 'de': 'Serie', 'es': 'Serie'}
# a third-party text (a report reopened is a file any pilot writes): tags and an ampersand stay text on the sheet
_G23_HOSTILE = '<b>Note</b> & <img src=x onerror="window.__g23=1">essai'
# what print media shows: the elements drawn outside the sheet (neither in it nor containing it), the sheet's sections and fields,
# the colours of the sheet and of everything in it, the page rule of the module
_G23_MEASURE = """(() => {
  const on = e => !!e && getComputedStyle(e).display !== 'none' && e.getClientRects().length > 0,
    sheet = document.querySelector('[data-module=report] .rp-sheet'),
    all = sheet ? [sheet, ...sheet.querySelectorAll('*')] : [],
    pages = [...document.styleSheets].flatMap(s => { try { return [...s.cssRules] } catch (e) { return [] } })
      .flatMap(r => r.cssRules ? [r, ...r.cssRules] : [r]).filter(r => r.type === CSSRule.PAGE_RULE).map(r => r.style.size);
  return {
    others: [...document.body.querySelectorAll('*')].filter(e => !e.closest('.rp-sheet') && !e.querySelector('.rp-sheet') && on(e))
      .map(e => e.tagName + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '')).slice(0, 8),
    sheet: on(sheet),
    h2: [...document.querySelectorAll('.rp-sheet h2')].map(e => e.textContent.trim()),
    dt: [...document.querySelectorAll('.rp-sheet dt')].map(e => e.textContent.trim()),
    dd: [...document.querySelectorAll('.rp-sheet dd')].map(e => e.textContent),
    tags: document.querySelectorAll('.rp-sheet b, .rp-sheet img').length,
    color: [...new Set(all.map(e => getComputedStyle(e).color))],
    bg: [...new Set(all.map(e => getComputedStyle(e).backgroundColor).filter(b => b !== 'rgba(0, 0, 0, 0)'))],
    page: [getComputedStyle(document.documentElement).backgroundColor, getComputedStyle(document.body).backgroundColor,
      getComputedStyle(document.body).backgroundImage],
    avoid: [...document.querySelectorAll('.rp-sheet section')].map(e => getComputedStyle(e).breakInside),
    head: [...document.querySelectorAll('.rp-sheet header h1, .rp-sheet header p')].map(e => e.textContent.trim()),
    screenHead: (document.querySelector('[data-module=report] [data-crairline] span')?.textContent || '').trim(),
    ddx: [...document.querySelectorAll('.rp-sheet dd')].map(e => [Math.round(e.getBoundingClientRect().left), !!e.closest('.rp-full')]),
    // a label against its value: its right edge before the value's left, nothing of it hidden
    cover: [...document.querySelectorAll('.rp-sheet dl > div')].filter(d => { const t = d.querySelector('dt'), v = d.querySelector('dd');
      return t.getBoundingClientRect().right > v.getBoundingClientRect().left + 0.5 || t.scrollWidth > t.clientWidth + 1 })
      .map(d => d.querySelector('dt').textContent),
    pairs: [...document.querySelectorAll('.rp-sheet dl > div')].map(d => [d.querySelector('dt').textContent.trim(),
      Math.round(d.getBoundingClientRect().top), Math.round(d.getBoundingClientRect().left),
      [...document.querySelectorAll('.rp-sheet dl')].indexOf(d.parentElement)]),
    pages
  };
})()"""


@case('G23', 'Report: « PDF / Imprimer » prints the report alone (SOG-0827) — the browser\'s print, nothing downloaded; in print media '
      'no bar, navigation, button or note, the three steps with their filled fields only, black on white whatever the design, by day '
      'and by night, A4 portrait, a step not cut across two pages; a third-party text stays text', 'G', tags=('report',),
      langs4=True, rule='SOG-0827 criteria 1 to 6; modules/report/SPEC')
def g23(c):
    c.open('report')
    c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
    # invented values, set as typed (input then change), whatever step is shown
    for path, v in (('aircraft.0.registration', 'F-ZXYZ'), ('aircraft.0.callsign', 'SOG123'), ('navigation.dep', 'LFXA'), ('navigation.arr', 'LFXB'),
                    ('remarks.observations', _G23_HOSTILE), ('results.outcome', 'SUCCESS'), ('metadata.date', '2026-12-04'),
                    ('fuel.start', '12000'), ('fuel.landing', '9800'), ('series', None)):
        # the series: the first one the family offers (None)
        c.page.locator(f'[data-module="report"] [data-path="{path}"]').evaluate(
            "(e, v) => { e.value = v === null ? [...e.options].find(o => o.value).value : v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })) }", v)
    c.wait(300)
    btn = '[data-module="report"] button[data-do="print"]'
    b = c.box(btn)
    c.ok(b and b['shown'], 'no print gesture', f'« {_G23_WORDS[c.lang]} » among the gestures of the report', what='print button')
    c.eq(c.js(f"document.querySelector('{btn}').textContent.trim()"), _G23_WORDS[c.lang], 'the words of the suite', what='button words')
    if c.phone:
        c.ge(round(b['h']), 44, 'a gesture of the phone is at least 44 px high', what='print button height')
    # the browser's print, counted instead of opened; nothing else is asked (no download, no request)
    c.js("() => { window.__prints = 0; window.print = () => { window.__prints++ } }")
    c.tap(btn)
    c.until("window.__prints === 1", what='the browser\'s print asked once')
    c.page.emulate_media(media='print')
    try:
        for tone in ('day', 'night'):
            if tone == 'night':
                c.js("document.documentElement.dataset.tone = 'dark'")
                c.wait(200)
            m = c.js(_G23_MEASURE)
            c.eq(m['others'], [], 'only the report is printed: no bar, navigation, button, note or form', what=f'{tone}: drawn outside the sheet')
            c.ok(m['sheet'], 'the sheet is hidden', 'the sheet printed', what=tone)
            c.eq(m['h2'], _G23_STEPS[c.lang], 'the three steps of the report, in their order', what=f'{tone}: sections')
            c.ok(_G23_TYPE[c.lang] not in m['dt'], m['dt'], 'an empty field is not printed', what=f'{tone}: fields')
            for want in ('F-ZXYZ', 'LFXA', 'LFXB', _G23_HOSTILE, _G23_SUCCESS[c.lang]):
                c.ok(want in m['dd'], m['dd'], f'« {want} » printed as it reads', what=f'{tone}: values')
            c.eq(m['tags'], 0, 'a third-party text is never markup', what=f'{tone}: elements made of the text')
            c.eq(m['color'], ['rgb(0, 0, 0)'], 'black ink whatever the design', what=f'{tone}: ink')
            c.ok(all(x == 'rgb(255, 255, 255)' for x in m['bg']), m['bg'], 'white paper whatever the design', what=f'{tone}: sheet')
            c.eq(m['page'], ['rgb(255, 255, 255)', 'rgb(255, 255, 255)', 'none'], 'a white page', what=f'{tone}: page')
            c.eq(set(m['avoid']), {'avoid'}, 'a step that fits on one page is not cut', what=f'{tone}: sections')
            c.ok(_G23_DATE[c.lang] in m['dd'], m['dd'], f'the date written by the frame « {_G23_DATE[c.lang]} », without time', what=f'{tone}: date')
            for want in _G23_FUEL[c.lang]:
                c.ok(want in m['dd'], m['dd'], f'« {want} »: the unit follows the quantity', what=f'{tone}: fuel')
            c.ok(_G23_UNIT[c.lang] not in m['dt'], m['dt'], 'no « Unité » line', what=f'{tone}: fuel unit')
            # the heading: the module's title, or the screen's « Compte rendu pour {a} »; below it, « Brouillon » (no number yet)
            want_h1 = m['screenHead'] if m['screenHead'].startswith(_G23_FOR[c.lang]) else _G23_TITLE[c.lang]
            c.eq(m['head'], [want_h1, _G23_DRAFT[c.lang]], 'the title (with the airline as the screen says it), then « Brouillon »',
                 what=f'{tone}: heading')
            # one label width: every value of the left column and of the full rows on the same vertical, the right column on another
            half = sorted({x for x, full in m['ddx'] if not full})
            full = {x for x, f in m['ddx'] if f}
            c.ok(len(half) <= 2 and full and full <= set(half[:1]), m['ddx'], 'the values on one vertical per column, the full rows on the first',
                 what=f'{tone}: label column')
            fam = [p for p in m['pairs'] if p[0] == _G23_FAMILY[c.lang]]
            ser = [p for p in m['pairs'] if p[0] == _G23_SERIES[c.lang]]
            c.eq(m['cover'], [], 'a long label goes to the line in its column, never over its value', what=f'{tone}: labels')
            c.ok(fam and ser and fam[0][3] == ser[0][3] and fam[0][1] == ser[0][1] and fam[0][2] < ser[0][2], m['pairs'],
                 '« Famille » and « Série » side by side', what=f'{tone}: family and series')
            # written « A4 portrait », given back « a4 » by Chrome (portrait is the default): A4, never landscape
            c.ok(any(p.lower().split()[:1] == ['a4'] and 'landscape' not in p.lower() for p in m['pages']), m['pages'], 'A4 portrait',
                 what='page rule')
        c.eq(c.js("window.__g23 || 0"), 0, 'nothing of a third-party text runs', what='script of the text')
    finally:
        c.page.emulate_media(media='screen')
    # Android sends « afterprint » before its preview is drawn: the sheet stays until the next gesture on the page
    c.js("window.dispatchEvent(new Event('afterprint'))")
    c.wait(100)
    c.eq(c.js("document.querySelectorAll('[data-module=report] .rp-sheet').length"), 1, 'the sheet kept after « afterprint »',
         what='sheet after print')
    c.js("document.body.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")
    c.wait(100)
    c.eq(c.js("document.querySelectorAll('[data-module=report] .rp-sheet').length"), 0, 'the sheet removed at the next gesture',
         what='sheet after a gesture')
    # the head before and after saving: a new report has the row of gestures alone; a saved one says « Modification de … » —
    # on a phone alone on its line, the two gestures side by side below it; at 1280 one row as before
    h = c.js(_G23_HEAD)
    c.eq([h['label'], h['newTop']], ['', h['printTop']], 'a new report without a number: the two gestures alone, side by side',
         what='head, new report')
    c.tap('[data-module="report"] button[data-do="save"]')
    c.until(f"(document.querySelector('[data-module=report] [data-do=new]').closest('.f-row').querySelector(':scope > .f-muted')?.textContent || '').startsWith({_G23_EDITING[c.lang]!r})",
            what='the report saved')
    c.wait(300)
    h = c.js(_G23_HEAD)
    c.eq(h['newTop'], h['printTop'], '« Nouveau CR » and « PDF / Imprimer » side by side', what='head, saved: gestures')
    if c.phone:
        c.ok(h['labBottom'] <= h['newTop'], h, 'the label alone on its line, the gestures below it', what='head, saved: label')
    else:
        c.ok(abs(h['labTop'] - h['newTop']) < 44, h, 'one row, as before', what='head, saved: label')
    c.ok(h['right'] <= h['page'], h, 'nothing past the edge of the page', what='head, saved: width')
    c.check_errors()


@case('K2923', 'Mes vols mounted BEFORE the trigram is set: once it is set, the journal of the site written under it appears (the path of the journal was fixed at the mount)', 'G',
      tags=('flightlog',), designs=('standard',), screens=False, night=False,
      rule='Parcours / the relay (23 Dec 2026): the Map listened to pilot/ANON/current_flight.json for ever because its path was computed once at the mount, before the trigram of a first start; Mes vols had the same fault on pilot/<trigram>/site_log.json. It follows the change of owner (the window event frame-owner): it listens again under the new path and reads the journal')
def k2923(c):
    row = {'date': '2026-12-01', 'time': '08:00', 'callsign': 'XXX1', 'registration': 'F-GXXX', 'dep': 'LFXC', 'arr': 'LFXD', 'durationMin': 40, 'mission': 'LIAISON'}
    c.open('flightlog', trigram='', flight=False, docs=[['pilot/ABC/site_log.json', {'schema': 1, 'entries': [row]}, 'document']])
    c.wait(1200)
    c.ok('LFXC' not in c.js("() => document.querySelector('[data-module=flightlog]')?.innerText || ''"), '', 'no trigram: the journal of ABC is not shown (the check means something)', what='before')
    c.js("""async () => { await window.FrameData.adapter({ id: 'case-device', reads: ['device/'], writes: [{ prefix: 'device/', policy: 'cache' }] }).put('device/identity.json', { trigram: 'ABC' }); return true }""")
    c.until("() => /LFXC/.test(document.querySelector('[data-module=flightlog]')?.innerText || '')", timeout=12000, what='the journal of the site under the new trigram')
    c.check_errors()


# what Mes vols reads, held on demand: a read whose path contains window.__hold waits until the case releases it
_G24_HOLD = """() => { const d = window.FrameData, ad = d.adapter, airlines = d.airlines; window.__hold = ''; window.__held = []
  const held = v => new Promise(r => window.__held.push(r)).then(v)
  d.adapter = decl => { const a = ad(decl); if (decl?.id !== 'flightlog') return a
    return { ...a,
      get: (p, o) => { window.__calls?.push('get ' + p); return window.__hold && p.includes(window.__hold) ? held(() => a.get(p, o)) : a.get(p, o) },
      put: (p, v, o) => { window.__calls?.push('put ' + p); return a.put(p, v, o) },
      // ac45c5454f: the reports are read in ONE pass of the frame (heldDocs, heldPaths): held like get, or the case would hold nothing for 'cr/reports/'
      ...(typeof a.heldDocs === 'function' ? { heldDocs: (p, o) => { window.__calls?.push('heldDocs ' + p)
        return window.__hold && p.includes(window.__hold) ? held(() => a.heldDocs(p, o)) : a.heldDocs(p, o) } } : {}),
      ...(typeof a.heldPaths === 'function' ? { heldPaths: (p, o) => { window.__calls?.push('heldPaths ' + p)
        return window.__hold && p.includes(window.__hold) ? held(() => a.heldPaths(p, o)) : a.heldPaths(p, o) } } : {}) } }
  d.airlines = () => window.__hold === '@airlines'
    ? held(() => [{ code: 'AAA', name: 'Alpha Air', kind: '' }, { code: 'BBB', name: 'Beta Air', kind: '' }]) : airlines.call(d) }"""
_G24_PUT = """async () => { await window.FrameData.adapter({ id: 'case-pilot', reads: ['pilot/'], writes: [{ prefix: 'pilot/', policy: 'document' }] })
  .put('pilot/ABC/site_log.json', { schema: 1, entries: [] }) }"""


@case('G24', 'Mes vols: leaving it while it is still loading (during any of its reads, or while IVAO answers) leaves no JavaScript error, and a '
      'mount left during its first read writes nothing and watches nothing', 'G', tags=('flightlog',), designs=('standard',), screens=False, night=False,
      rule='Relay and Essais, 5 Dec 2026: A437 unstable under load, « TypeError: Cannot read properties of null (reading "ctx") » — network() read '
      'S.ctx again after `await S.ctx.data.get(NET)` when the module had been left (modules/flightlog/module.js)')
def g24(c):
    held, hold = [], [False]

    def ivao(route):
        if hold[0]:
            held.append(route)
        else:
            route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body='{"items": [], "pages": 1}')
    c.context.route(re.compile(r'api\.ivao\.aero'), ivao)
    c.open('fuel', flights=3, reports=1, identity={'ivao': '123456'}, docs=[d for d in flight_docs(True) if d[0].endswith('current_flight.json')])
    c.js(_G24_HOLD)
    seen = {}

    def left(name):
        c.js("() => { location.hash = '#fuel' }")
        c.until("!document.querySelector('[data-module=flightlog]') && !!document.querySelector('[data-module=fuel]')", timeout=8000,
                what=f'{name}: Mes vols left')

    def record(name):
        c.wait(600)
        if c.errors:
            seen[name] = c.errors[0].split(' (http')[0].split(chr(10))[-1].strip()[:40]  # « at <function> »
            c.errors.clear()

    def enter(name):
        c.js("() => { window.__held = []; location.hash = '#flightlog' }")
        c.until("window.__held.length >= 1", timeout=8000, what=f'{name}: the read is held')
        c.wait(400)

    def release():
        c.js("() => { window.__hold = ''; for (const r of window.__held.splice(0)) r() }")

    # 1 — left while IVAO answers (the first visit: nothing of the network is kept yet)
    hold[0] = True
    c.js("() => { location.hash = '#flightlog' }")
    for _ in range(80):
        if held:
            break
        c.wait(100)
    c.ok(held, 'IVAO not asked', 'Mes vols asks IVAO', what='network read')
    left('IVAO answer')
    hold[0] = False
    for r in held:
        r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body='{"items": [], "pages": 1}')
    record('IVAO answer')
    # 2 to 5 — left during each read of the loading
    for path in ('cache/flightlog/network.json', 'current_flight.json', 'cr/reports/', '@airlines'):
        c.js(f"() => {{ window.__hold = {path!r} }}")
        enter(path)
        left(path)
        release()
        record(path)
    # 6 — left during the first read of the mount, then a record the module watches arrives
    c.js("() => { window.__hold = 'cache/flightlog/view.json' }")
    enter('first read')
    left('first read')
    c.js("() => { window.__calls = [] }")
    release()
    c.wait(400)
    c.js(_G24_PUT)
    record('first read')
    calls = c.js("window.__calls.splice(0)")
    if calls:
        seen['dead module'] = calls[:3]
    c.eq(seen, {}, 'no JavaScript error, wherever the screen was left', what='errors by moment')
    # the module still works after all that
    c.js("() => { location.hash = '#flightlog' }")
    c.until("!!document.querySelector('[data-module=flightlog] .f-tiles')", timeout=10000, what='Mes vols, opened again')
    c.check_errors()


# ---------------------------------------------------------------- SOG-0894 L2: the debriefing of a flight (invented flights, files and values)
_DB_FL = 'cr/reports/2026/2026-11-14_XQZ123.json'
_DB_FL2 = 'cr/reports/2026/2026-11-20_XQZ124.json'


def _db_report(date, mid, measured=None, cs='XQZ123'):
    """An invented report V3 (times in UTC, timeline.tz 'Z'), with the fuel « Garder ce vol » kept or none."""
    r = {'metadata': {'date': date, 'missionId': mid}, 'family': 'TRAINING', 'aircraft': [{'callsign': cs, 'type': 'C172', 'registration': 'F-XQZT'}],
         'timeline': {'tz': 'Z', 'offBlock': '09:12', 'onBlock': '11:05'}, 'navigation': {'dep': 'LFRS', 'arr': 'LFML'}}
    if measured:
        r['measured'] = measured
    return r


_DB_MEASURED = {'source': 'fpm', 'flightId': 'f1', 'registration': 'F-XQZT', 'startUtc': '2026-11-14T09:12:00Z', 'endUtc': '2026-11-14T11:05:00Z',
                'fuelKg': 34.5, 'fuelUnknownMin': 0, 'minutes': 113, 'phases': [], 'cruise': {'rpm': 2300, 'altFt': 6000, 'flowKgH': 19.7}}

# the landing file (the V2 rich format): its times are those of the WORKSTATION (local; the browser of the bench has the host's zone),
# written from UTC instants
def _db_csv():
    from datetime import datetime
    H = 'Timestamp,Aircraft,Class,Score,Rating,TouchdownFPM,PeakG,FloatSeconds,NoseRateDegSec,Flare,PitchDeg,BankDeg,GroundspeedKts,Source,EstimatedFields'

    def row(iso, fpm, score=80, g=1.3, fl=2.5, nose=3.1, flare='Good flare', gs=64, est=''):
        loc = datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone().strftime('%Y-%m-%d %H:%M:%S')
        return ','.join(str(x) for x in (loc, 'C172', 'GA', score, 'GOOD', -fpm, g, fl, nose, flare, 3, 1, gs, 'CSV+LOG', est))
    return chr(10).join([H, row('2026-11-01T10:00:00Z', 200), row('2026-11-03T10:00:00Z', 220), row('2026-11-05T10:00:00Z', 240),
                      row('2026-11-07T10:00:00Z', 260), row('2026-11-09T10:00:00Z', 280),
                      row('2026-11-14T10:31:00Z', 320, g=1.42, gs=65), row('2026-11-14T10:38:00Z', 260, g=1.36),
                      row('2026-11-14T10:45:00Z', 230, g=1.33, gs=63), row('2026-11-14T10:52:00Z', 190, g=1.30, gs=63),
                      row('2026-11-14T10:59:00Z', 150, score=86, g=1.24, fl=3.6, nose=3.4, flare='Good flare but late', gs=62, est='Score')])


_DB_W = {'entry': 'Débriefing du vol', 'title': 'Exercice : 4 touchers et un complet',
         'concl': '4 touchers puis un complet : de 320 à 150 ft/min. Votre médiane sur C172 : 240 ft/min (5 touchers).',
         'kg': '34,5 kg', 'cruise': '2 300 tr/min · 6 000 ft · 19,7 kg/h (fiche : 19,5 kg/h)', 'flare': 'Bon arrondi, mais tardif',
         'partial': 'au moins 34,5 kg — mesures de carburant incomplètes : 3 min sans débit connu',
         'how': 'Touchers et carburant retrouvés par l’heure et l’aéronef.', 'howFuel': 'Carburant retrouvé par l’heure et l’aéronef.', 'cr': 'Compte rendu XQZ123 du 14/11/2026',
         'noTouch': 'Atterrissage non retrouvé pour ce vol'}
_FL = '[data-module=flightlog]'


def _db_open_row(c, cs):
    """Unfolds the row of the flight `cs` in « Mes vols »."""
    c.until(f"[...document.querySelectorAll('{_FL} .f-list .f-item')].some(b => b.textContent.includes('{cs}'))", timeout=10000, what=f'the row {cs}')
    c.js(f"() => [...document.querySelectorAll('{_FL} .f-list .f-item')].find(b => b.textContent.includes('{cs}')).click()")
    c.until(f"!!document.querySelector('{_FL} .fl-detail')", timeout=5000, what='the detail')


@case('G26', 'Mes vols, SOG-0894 L2: the debriefing of a flight — the line « Débriefing du vol » in the detail of a flight with measures '
      '(never without), the touches of the flight found in a landing file chosen by hand (time and aircraft type), « Exercice : 4 touchers '
      'et un complet », the sentence of progression and the median of the type before the flight, a row unfolds its detail; the fuel the '
      'report kept, in the one form of fuel_text.js (whole, then « au moins … — mesures … incomplètes … » in the same cell); nothing written; '
      '#flightlog?debrief=<key> opens it', 'G', tags=('flightlog',), designs=('standard',), screens=True,
      rule='SOG-0894 L2 (mock-up v6 validated by the user, 11 Dec; Q-0376: the folder by default, the choice by hand stays; the relay: the '
      'measured never replaces the declared, the debriefing writes nothing in the report); invented reports, landing file and values')
def g26(c):
    c.page.set_viewport_size({'width': 390, 'height': c.height})
    docs = [[_DB_FL, _db_report('2026-11-14', 'XQZ123', _DB_MEASURED), 'document'],
            [_DB_FL2, _db_report('2026-11-20', 'XQZ124', dict(_DB_MEASURED, startUtc='2026-11-20T09:12:00Z', endUtc='2026-11-20T11:05:00Z',
                                                                fuelUnknownMin=3), cs='XQZ124'), 'document'],
            ['cr/reports/2026/2026-11-21_XQZ125.json', _db_report('2026-11-21', 'XQZ125', cs='XQZ125'), 'document'],
            # the aircraft's sheet (invented): its cruise flow said beside the measured one (mock-up v6)
            ['airline/fleet.json', {'schema': 1, 'aircraft': [{'registration': 'F-XQZT', 'type': 'C172', 'sheetId': 'XQC172'}]}, 'document'],
            ['aircraft/sheets/XQC172.json', {'id': 'XQC172', 'icao': 'C172', 'unit': 'kg', 'cruise': {'tasKt': 110, 'fuelFlowPerHour': 19.5}},
             'document']]
    c.open('flightlog', docs=docs)
    view = c.js(f"() => document.querySelector('{_FL} select[data-k=days]').value")
    if view != '0':
        c.js(f"() => {{ const s = document.querySelector('{_FL} select[data-k=days]'); s.value = '0'; s.dispatchEvent(new Event('change', {{bubbles: true}})) }}")
    # a flight without any measure: no entry
    _db_open_row(c, 'XQZ125')
    c.eq(c.count(f'{_FL} [data-do=debrief]'), 0, 'a flight without measures: no « Débriefing du vol »', what='no entry')
    before = {p: json.dumps(c.doc(p), sort_keys=True) for p in (_DB_FL, _DB_FL2)}
    # the landing file chosen by hand (« Plus »)
    csv = _db_csv()
    c.until(f"!!document.querySelector('{_FL} input[data-landfile]')", timeout=5000, what='the landing file chosen by hand, in « Plus » (red before: none)')
    c.page.set_input_files(f'{_FL} input[data-landfile]', files=[{'name': 'landings.csv', 'mimeType': 'text/csv', 'buffer': csv.encode('utf-8')}])
    _db_open_row(c, 'XQZ123')
    c.until(f"!!document.querySelector('{_FL} [data-do=debrief]')", timeout=5000, what='« Débriefing du vol » (red before: no debriefing)')
    c.eq(norm(c.text(f'{_FL} [data-do=debrief]')), _DB_W['entry'], 'the entry', what='entry')
    c.tap(f'{_FL} [data-do=debrief]')
    c.until(f"!!document.querySelector('{_FL} [data-debrief]')", timeout=5000, what='the debriefing')
    c.eq(c.count('[data-welcome]'), 0, 'the welcome card belongs to the list, never under a debriefing (the ergonomist)', what='welcome card')
    c.eq(norm(c.text(f'{_FL} [data-dbland] h2')), _DB_W['title'], 'the exercise', what='title')
    c.eq(norm(c.text(f'{_FL} [data-dbconcl]')), norm(_DB_W['concl']), 'the progression, then the median of the type before the flight', what='sentence')
    rows = c.js(f"() => [...document.querySelectorAll('{_FL} [data-dbtouch]')].map(r => r.textContent.replace(/\\s+/g, ' ').trim())")
    c.eq(len(rows), 5, 'five touches: the flight\'s, the earlier ones out', what='rows')
    c.ok('complet' in rows[-1] and '150' in rows[-1], rows, 'the last one is the « complet »')
    c.tap(f'{_FL} [data-dbtouch="4"] [data-do=dbtouch]')
    c.until(f"!!document.querySelector('{_FL} .fl-dbopen')", timeout=3000, what='the detail of the touch')
    c.ok(_DB_W['flare'] in c.text(f'{_FL} .fl-dbopen') and '◇' in c.text(f'{_FL} .fl-dbopen'), c.text(f'{_FL} .fl-dbopen'),
         'the flare in words, the estimated score marked')
    c.eq(norm(c.text(f'{_FL} [data-dbkg]')), norm(_DB_W['kg']), 'the fuel the report kept, the one form', what='kg')
    c.until(f"(document.querySelector('{_FL} [data-dbfuel]')?.textContent || '').includes('19,5')", timeout=8000,
            what='the sheet\'s cruise flow (red before: not said)')
    c.ok(norm(_DB_W['cruise']) in norm(c.text(f'{_FL} [data-dbfuel]')), c.text(f'{_FL} [data-dbfuel]'), 'the cruise line, the sheet\'s flow beside')
    c.js(f"() => document.querySelector('{_FL} [data-dbfuel]').scrollIntoView({{block: 'center'}})")
    c.shot(f'G26_{c.design}_390_{c.lang}_fuel.png')
    c.eq(norm(c.text(f'{_FL} [data-debrief] .fl-dblink')), norm(_DB_W['cr']), 'the link to the report', what='report')
    c.eq(norm(c.text(f'{_FL} [data-dbhow]')), norm(_DB_W['how']), 'the footer: touches and fuel found', what='footer, both')
    c.eq(c.js(f"() => document.documentElement.scrollWidth > innerWidth"), False, 'no horizontal scroll at 390', what='width')
    c.js(f"() => document.querySelector('{_FL} [data-debrief]').scrollIntoView()")
    c.shot(f'G26_{c.design}_390_{c.lang}_debrief.png')
    # back to the list
    c.tap(f'{_FL} [data-do=dbback]')
    c.until(f"!document.querySelector('{_FL} [data-debrief]') && !!document.querySelector('{_FL} .f-list')", timeout=3000, what='the list again')
    # the fuel with a part unknown: « au moins » and its line in the same cell
    _db_open_row(c, 'XQZ124')
    c.tap(f'{_FL} [data-do=debrief]')
    c.until(f"!!document.querySelector('{_FL} [data-dbkg]')", timeout=5000, what='the second debriefing')
    c.eq(norm(c.text(f'{_FL} [data-dbkg]')), norm(_DB_W['partial']), 'a partial fuel: « au moins », the gap in the same cell', what='partial')
    c.ok(_DB_W['noTouch'] in c.text(f'{_FL} [data-dbland]'), c.text(f'{_FL} [data-dbland]'), 'no touch at that time: said')
    c.eq(norm(c.text(f'{_FL} [data-dbhow]')), norm(_DB_W['howFuel']),
         'the footer names only what was found: the fuel (the ergonomist; red before: « Touchers et carburant … »)', what='footer, fuel only')
    c.shot(f'G26_{c.design}_390_{c.lang}_partial.png')
    # nothing written in the reports
    c.wait(500)
    c.eq({p: json.dumps(c.doc(p), sort_keys=True) for p in (_DB_FL, _DB_FL2)}, before, 'the debriefing writes nothing in the reports', what='writes')
    # the address of the report's link (SOG-0921): #flightlog?debrief=<key>
    key = '2026-11-20|XQZ124|FXQZT'
    c.js(f"() => {{ location.hash = '#fuel' }}")
    c.until("!!document.querySelector('[data-module=fuel]')", timeout=8000, what='another screen')
    c.js(f"() => {{ location.hash = '#flightlog?debrief=' + encodeURIComponent({json.dumps(key)}) }}")
    c.until(f"!!document.querySelector('{_FL} [data-debrief]')", timeout=8000, what='the debriefing opened by the address')
    c.ok('debrief=' not in c.js("() => location.hash"), c.js("() => location.hash"), 'the request consumed')
    # the link to the report opens THAT report (the hand-over `open`, modules/report openReport), not the list (the relay, 11 Dec)
    c.tap(f'{_FL} [data-debrief] .fl-dblink')
    c.until("location.hash.startsWith('#report')", timeout=8000, what='the report screen')
    # a new report would carry today's date: 2026-11-20 is that report's, read from its file
    c.until("(document.querySelector('[data-module=report] [data-path=\"metadata.date\"]')?.value || '') === '2026-11-20'", timeout=8000,
            what='the report of 2026-11-20 is open (red before: the link is not drawn)')
    c.check_errors()


def _db_launcher(c, files, texts):
    """A FAKE launcher (never a real one) with the job stats/landings only: `status` lists `files`, `read` gives texts[name]."""
    import urllib.parse
    from cases.fuel import _LAUNCHER_STATUS
    st = {'posts': []}

    def handler(route):
        req = route.request
        u = urllib.parse.urlparse(req.url)
        body = {}
        if u.path.endswith('/__setup/status'):
            body = _LAUNCHER_STATUS
        elif u.path.endswith('/__setup/regen/verbs'):
            body = {'verbs': ['stats/landings']}
        elif u.path.endswith('/__setup/regen/job') and req.method == 'POST':
            st['posts'].append(json.loads(req.post_data or '{}'))
            body = {'job': 'j' + str(len(st['posts']))}
        elif u.path.endswith('/__setup/regen/job'):
            i = urllib.parse.parse_qs(u.query).get('id', [''])[0]
            n = int(i[1:]) if i[:1] == 'j' and i[1:].isdigit() else len(st['posts'])
            a = (st['posts'][n - 1].get('args') or {}) if 1 <= n <= len(st['posts']) else {}
            res = {'ok': True, 'set': False, 'exists': True, 'label': 'X-Plane 12 › Output', 'from': 'xplane',
                   'files': [{'name': k, 'size': len(texts.get(k, '')), 'mtime': 1700000000 + j} for j, k in enumerate(files)]} \
                if a.get('action') == 'status' else \
                ({'ok': True, 'name': a.get('name'), 'size': len(texts[a['name']]), '_text': texts[a['name']]} if a.get('name') in texts
                 else {'ok': False, 'reason': 'no-file'})
            body = {'id': i or 'j1', 'state': 'done', 'step': '', 'done': 1, 'total': 1, 'unit': '', 'log': [], 'result': res}
        route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    c.context.route(re.compile(r'/__setup/'), handler)
    return st


@case('G27', 'Mes vols, SOG-0894 L2: the landing files of the workstation\'s folder, read by the launcher (job stats/landings: status, then '
      'read of each file) — the debriefing of a flight finds its touches without any file chosen by hand; a file the launcher cannot read '
      'leaves the others', 'G', tags=('flightlog',), designs=('standard',), screens=False,
      rule='SOG-0894 L2 (Q-0376: the folder of the workstation by default, read by the launcher); AeroDB\'s job stats/landings (its shape, '
      '11 Dec); a fake launcher, invented files and values')
def g27(c):
    c.page.set_viewport_size({'width': 390, 'height': c.height})
    st = _db_launcher(c, ['landings.csv', 'gone.csv'], {'landings.csv': _db_csv()})
    c.open('flightlog', docs=[[_DB_FL, _db_report('2026-11-14', 'XQZ123'), 'document']])
    c.js(f"() => {{ const s = document.querySelector('{_FL} select[data-k=days]'); s.value = '0'; s.dispatchEvent(new Event('change', {{bubbles: true}})) }}")
    _db_open_row(c, 'XQZ123')
    c.until(f"!!document.querySelector('{_FL} [data-do=debrief]')", timeout=8000, what='« Débriefing du vol » from the folder (red before: no read)')
    acts = [(p.get('verb'), (p.get('args') or {}).get('action'), (p.get('args') or {}).get('name')) for p in st['posts']]
    c.ok(('landings', 'status', None) in acts and ('landings', 'read', 'landings.csv') in acts, acts, 'status, then read of each file')
    c.tap(f'{_FL} [data-do=debrief]')
    c.until(f"!!document.querySelector('{_FL} [data-dbconcl]')", timeout=5000, what='the debriefing')
    c.eq(norm(c.text(f'{_FL} [data-dbconcl]')), norm(_DB_W['concl']), 'the touches found in the folder\'s file', what='sentence')
    c.check_errors()


@case('G28', 'Report: a hand-over `open` outside cr/reports/ (forged on a device, or written by another module) is refused — the '
      'hand-over is erased all the same, the screen shows nothing more; a path of cr/reports/ still opens that report', 'G',
      tags=('report', 'security'), designs=('standard',), screens=False,
      rule='Sécurisation, 11 Dec: pilot/handoff.json is an untrusted input; report reopens only what the expression of missions '
      '(follow.js crPath) accepts — cr/reports/, ASCII segments, a .json name, no « .. », 200 signs at most; invented files')
def g28(c):
    forged = {'metadata': {'date': '2031-01-02', 'missionId': 'XQZ999'}, 'family': 'TRAINING', 'aircraft': [{'callsign': 'XQZ999'}]}
    for bad in ('pilot/forged.json', 'cr/reports/../pilot/forged.json'):
        c.page.goto('about:blank')
        c.open('report', docs=[['pilot/forged.json', forged, 'document'],
                               ['pilot/handoff.json', {'to': 'report', 'from': 'flightlog', 'at': '2026-12-11T12:00:00Z', 'open': bad}, 'document']])
        c.until("document.querySelectorAll('[data-module=report] .f-steps button').length === 3", what='the report is drawn')
        c.wait(800)
        got = c.js("() => document.querySelector('[data-module=report] [data-path=\"metadata.date\"]')?.value || ''")
        c.ok(got != '2031-01-02', got, f'the forged « open » {bad} is not reopened (red before: its date shown)')
        c.eq(c.doc('pilot/handoff.json'), None, 'the hand-over erased all the same', what='handoff erased')
    c.check_errors()


# the verdict (SOG-0894 landing.1): invented flights and touches, one per form
def _vd_csv():
    from datetime import datetime
    H = 'Timestamp,Aircraft,Class,Score,Rating,TouchdownFPM,PeakG,FloatSeconds,NoseRateDegSec,Flare,PitchDeg,BankDeg,GroundspeedKts,Source,EstimatedFields'

    def row(iso, fpm, flare):
        loc = datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone().strftime('%Y-%m-%d %H:%M:%S')
        return ','.join(str(x) for x in (loc, 'C172', 'GA', 80, 'GOOD', -fpm, 1.3, 2.5, 3.1, flare, 3, 1, 64, 'CSV+LOG', ''))
    return chr(10).join([H, row('2026-11-14T10:31:00Z', 320, 'Good flare'), row('2026-11-14T10:38:00Z', 260, 'Good flare'),
                         row('2026-11-14T10:59:00Z', 150, 'Good flare but late'),
                         row('2026-11-15T10:40:00Z', 480, 'Poor flare late aggressive'),
                         row('2026-11-16T10:40:00Z', 90, '')])


@case('G29', 'Mes vols, SOG-0894 landing.1: the verdict first, the figures after — one line in bold above the sentence of figures, the '
      'class of the touch judged (the five rate classes of the V2, the same construction from the softest to the hardest) then the flare '
      'when the source measured it; « Complet : … » in an exercise; no verdict without a touch found', 'G', tags=('flightlog',),
      designs=('standard',), screens=True,
      rule='SOG-0894 landing.1 (the ergonomist, 11 Dec: « franc mais sobre », « Très doux » not « Butter », no « Verdict : », nothing about '
      'the runway); thresholds of the V2 (Landing Rate for Lua, sourceLandingRating); invented reports, landing file and values')
def g29(c):
    c.page.set_viewport_size({'width': 390, 'height': c.height})
    fuel = dict(_DB_MEASURED, startUtc='2026-11-17T09:12:00Z', endUtc='2026-11-17T11:05:00Z')
    c.open('flightlog', docs=[['cr/reports/2026/2026-11-14_XQZ131.json', _db_report('2026-11-14', 'XQZ131', cs='XQZ131'), 'document'],
                              ['cr/reports/2026/2026-11-15_XQZ132.json', _db_report('2026-11-15', 'XQZ132', cs='XQZ132'), 'document'],
                              ['cr/reports/2026/2026-11-16_XQZ133.json', _db_report('2026-11-16', 'XQZ133', cs='XQZ133'), 'document'],
                              ['cr/reports/2026/2026-11-17_XQZ134.json', _db_report('2026-11-17', 'XQZ134', fuel, cs='XQZ134'), 'document']])
    c.js(f"() => {{ const s = document.querySelector('{_FL} select[data-k=days]'); s.value = '0'; s.dispatchEvent(new Event('change', {{bubbles: true}})) }}")
    c.until(f"!!document.querySelector('{_FL} input[data-landfile]')", timeout=5000, what='the landing file chosen by hand')
    c.page.set_input_files(f'{_FL} input[data-landfile]', files=[{'name': 'landings.csv', 'mimeType': 'text/csv',
                                                                   'buffer': _vd_csv().encode('utf-8')}])
    want = {'XQZ131': 'Complet : atterrissage doux. Bon arrondi, mais tardif.',
            'XQZ132': 'Atterrissage dur. Arrondi médiocre et tardif, agressif.',
            'XQZ133': 'Atterrissage très doux.'}
    for cs, text in want.items():
        _db_open_row(c, cs)
        c.until(f"!!document.querySelector('{_FL} [data-do=debrief]')", timeout=5000, what=f'« Débriefing du vol » of {cs}')
        c.tap(f'{_FL} [data-do=debrief]')
        c.until(f"!!document.querySelector('{_FL} [data-dbconcl]')", timeout=5000, what=f'the debriefing of {cs}')
        c.until(f"!!document.querySelector('{_FL} [data-dbverdict]')", timeout=3000, what=f'the verdict of {cs} (red before: none)')
        c.eq(norm(c.text(f'{_FL} [data-dbverdict]')), norm(text), f'the verdict of {cs}', what=f'verdict {cs}')
        c.eq(c.js(f"() => !!(document.querySelector('{_FL} [data-dbverdict]').compareDocumentPosition(document.querySelector('{_FL} [data-dbconcl]')) & 4)"),
             True, 'the verdict first, the figures after', what=f'order {cs}')
        c.eq(c.count(f'{_FL} [data-dbverdict] b'), 1, 'one line in bold', what=f'bold {cs}')
        if cs == 'XQZ131':
            c.js(f"() => document.querySelector('{_FL} [data-debrief]').scrollIntoView()")
            c.shot(f'G29_{c.design}_390_{c.lang}_verdict.png')
        c.tap(f'{_FL} [data-do=dbback]')
        c.until(f"!document.querySelector('{_FL} [data-debrief]')", timeout=3000, what='the list again')
    # no touch found: no verdict, the card « Atterrissage non retrouvé » alone
    _db_open_row(c, 'XQZ134')
    c.tap(f'{_FL} [data-do=debrief]')
    c.until(f"!!document.querySelector('{_FL} [data-dbland] .fl-dbnone')", timeout=5000, what='the debriefing without a touch')
    c.eq(c.count(f'{_FL} [data-dbverdict]'), 0, 'no touch found: no verdict', what='no verdict')
    c.eq(c.js("() => document.documentElement.scrollWidth > innerWidth"), False, 'no horizontal scroll at 390', what='width')
    c.check_errors()


# K2243: invented aerodromes of the published base (three sharing the prefix XQR), for the aerodrome fields of the report
_RP_AD = [{'icao': f'XQR{i}', 'name': f'Report Field {i}', 'lat': 46.0 + i / 10, 'lon': 1.0, 'elev': 120} for i in range(1, 4)]
_RP_KEYS = ['dep', 'arr', 'baseDeparture', 'baseReturn', 'landingAd', 'altn']


@case('K2243', 'Report: its six aerodrome fields (Départ, Arrivée, and under « Plus » the two bases, the actual landing aerodrome, the alternate) '
      'are the shared aerodrome field — completion by code or name, the name under the field; a pick is written in the draft', 'G',
      tags=('report', 'aerodb'), designs=('standard',), screens=False,
      rule='The ergonomist (21 Dec 2026, alpha 7): Features plugs the common aerodrome field (frame/lib/ad_field.js) into the aerodrome '
      'fields of the report, a connection only; red before: plain inputs, no list, no name line')
def k2243(c):
    R = '[data-module="report"]'
    c.open('report', aero_extra={'aerodromes': _RP_AD})
    c.until(f"document.querySelectorAll('{R} .f-steps button').length === 3", timeout=15000, what='the report is drawn')
    # every aerodrome field carries the shared field's marks: its key, a combobox, a name line under it
    marks = c.js(f"""(keys) => keys.map(k => {{ const i = document.querySelector('{R} input[data-k="' + k + '"]');
      return [k, !!i && i.getAttribute('role') === 'combobox', !!i?.closest('label')?.querySelector('[data-adline="' + k + '"]')] }})""", _RP_KEYS)
    c.eq(marks, [[k, True, True] for k in _RP_KEYS], 'the six aerodrome fields are the shared field (key, combobox, name line)', what='marks')
    c.eq(c.count(f'{R} [data-adsug]'), 1, 'one list for the whole step', what='lists')
    c.until("Promise.resolve(window.SogFrame?.aerodb?.coords?.('XQR1')).then(x => !!x, () => false)", timeout=15000,
            what='the published base is read')
    opts = f"[...document.querySelectorAll('{R} [data-adsug] [role=option]')].map(o => o.dataset.code)"
    dep = f'{R} input[data-k="dep"]'
    c.page.locator(dep).click()
    c.page.keyboard.type('XQR')
    c.until(f"(() => {{ const o = {opts}; return o.length === 3 && o.every(x => x.startsWith('XQR')) }})()", timeout=8000,
            what='« XQR » proposes the three aerodromes under Départ')
    c.tap(f'{R} [data-adsug] [data-code="XQR2"]')
    c.until(f"document.querySelector('{dep}').value === 'XQR2'", what='a tap on a proposal writes the code in the field')
    c.until(f"(document.querySelector('{R} [data-adline=dep]')?.textContent || '').includes('Report Field 2')", what='the name line under Départ')
    c.until_doc('cache/report/draft.json', lambda d: ((d or {}).get('mission') or {}).get('navigation', {}).get('dep') == 'XQR2',
                'the picked code is in the draft')
    # under « Plus »: the alternate, by its name
    altn = f'{R} input[data-k="altn"]'
    c.tap(f"{R} details.f-card:has(input[data-k=altn]) > summary")
    c.until(f"!!document.querySelector('{altn}')?.closest('details')?.open", what='« Plus » is open')
    c.page.locator(altn).click()
    c.page.keyboard.type('Report Field 3')
    c.until(f"{opts}.includes('XQR3')", timeout=8000, what='the alternate field proposes by the name')
    c.key('ArrowDown')
    c.key('Enter')
    c.until(f"document.querySelector('{altn}').value === 'XQR3'", what='Enter picks the aerodrome')
    c.until(f"(document.querySelector('{R} [data-adline=altn]')?.textContent || '').includes('Report Field 3')", what='the name line under Dégagement')
    c.check_errors()


@case('K2244', 'Report on a device without an airline index: the line under the title never says the internal code « default » — no airline '
      'named, no line (and no « Changer »), the printed sheet is titled « Compte rendu »; a saved report says it no more', 'G',
      tags=('report',), designs=('standard',), screens=False,
      rule='The ergonomist (21 Dec 2026, alpha 7, first start): « Compte rendu pour default » showed the code of the airline without an index '
      'to a beginner; without an airline named, the line takes the form without an airline that the sheet already has')
def k2244(c):
    R = '[data-module="report"]'
    c.open('report')
    c.until(f"document.querySelectorAll('{R} .f-steps button').length === 3", timeout=15000, what='the report is drawn')
    c.until("Promise.resolve(window.FrameData?.airline?.()).then(a => a?.code === 'default', () => false)", timeout=8000,
            what='the bench has no airline index (code default)')
    c.settle(quiet=800)
    line = c.js(_CO_LINE_JS)
    c.ok(line is not None and not line['shown'] and 'default' not in line['text'], line, 'a draft: no line naming « default »')
    c.eq(c.count(f'{R} [data-crairline-change]'), 0, 'no « Changer » without an airline named', what='Changer')
    c.js("() => { window.print = () => {}; return true }")
    c.tap(f'{R} [data-do="print"]')
    c.until(f"!!document.querySelector('{R} .rp-sheet h1')", what='the printed sheet')
    c.eq(c.js(f"document.querySelector('{R} .rp-sheet h1').textContent.trim()"), 'Compte rendu', 'the sheet title, without an airline', what='sheet')
    c.js(f"() => {{ document.querySelector('{R} .rp-sheet')?.remove(); return true }}")
    # saved: the record carries default and no name; reopened, the line says nothing either
    c.page.fill(f'{R} input[data-path="aircraft.0.registration"]', 'F-TEST')
    path = _save_report(c)
    c.eq(c.doc(path).get('airline'), 'default', 'the record keeps the code (unchanged)', what='record')
    c.until(f"document.querySelector('{R} [data-crairline]')?.dataset.saved === '1'", what='the saved report')
    c.wait(500)
    line = c.js(_CO_LINE_JS)
    c.ok(not line['shown'] and 'default' not in line['text'], line, 'a saved report: no line naming « default »')
    c.check_errors()


_RP_LABELS_JS = """() => [...document.querySelectorAll('[data-module=report] .rp-step[data-s="0"] .f-grid > .f-field')].filter(f => f.offsetParent)
  .map(f => { const s = f.querySelector(':scope > span'), i = f.querySelector(':scope > input, :scope > select');
    return { label: s.textContent.trim(), cut: s.scrollWidth > s.clientWidth + 1 || s.scrollHeight > s.clientHeight + 1,
             lines: Math.round(s.getBoundingClientRect().height / parseFloat(getComputedStyle(s).lineHeight || '20')),
             top: i ? Math.round(i.getBoundingClientRect().top) : null, ltop: Math.round(s.getBoundingClientRect().top),
             gap: i ? Math.round(i.getBoundingClientRect().top - (() => { const r = document.createRange(); r.selectNodeContents(s); return r.getBoundingClientRect().bottom })()) : null } })"""


@case('K2245', 'Report at 390: the labels of the Flight step (and under « Plus de champs ») are never cut by an ellipsis — two lines at most; '
      'the fields of a row stay aligned when one label takes two lines, and a short label beside a long one stands at the bottom, against its field', 'G',
      tags=('report',), designs=('standard',), screens=False, langs4=True,
      rule='The ergonomist (21 Dec 2026): « Terrain d’atterrissage r… », « Indicatif plan de vol (7 … » cut at 390; on two lines, no new word; then (21 Dec 2026): « Base de départ », « Base de retour » at the top of their '
      'row, a blank under them: « Un libellé se lit avec son champ : qu’il s’aligne en bas, contre lui »')
def k2245(c):
    R = '[data-module="report"]'
    c.open('report')
    c.until(f"document.querySelectorAll('{R} .f-steps button').length === 3", timeout=15000, what='the report is drawn')
    c.tap(f"{R} details.f-card:has(input[data-k=altn]) > summary")
    c.until(f"!!document.querySelector('{R} input[data-k=altn]')?.closest('details')?.open", what='« Plus de champs » is open')
    rows = c.js(_RP_LABELS_JS)
    c.ok(len(rows) >= 12, len(rows), 'the fields of the step are measured')
    c.eq([r['label'] for r in rows if r['cut']], [], 'no label cut (ellipsis or third line)', what='cut labels')
    c.eq([r['label'] for r in rows if r['lines'] > 2], [], 'two lines at most', what='long labels')
    # the fields side by side (their labels start on the same line of the grid) have their inputs at the same height
    rows_of = {}
    for r in rows:
        rows_of.setdefault(r['ltop'], set()).add(r['top'])
    c.eq({k: sorted(v) for k, v in rows_of.items() if len(v) > 1}, {}, 'the inputs of a row line up', what='misaligned rows')
    # the ergonomist, 21 Dec 2026: « Un libellé se lit avec son champ : qu'il s'aligne en bas, contre lui » — a short label beside one on two lines
    # sits on its field (the row gap of the grid, 4 px), not at the top of the row with a blank under it: measured on its TEXT (the label's box
    # stretches to the row, its words stayed at the top; red before: 28 px under « Base de départ » and « Base de retour »)
    c.eq([r['label'] for r in rows if r['gap'] is not None and r['gap'] > 6], [], 'each label stands against its field (4 px)', what='label far from its field')
    c.js("() => document.querySelector('[data-module=report] input[data-k=baseDeparture], [data-module=report] [data-k*=baseDeparture]')?.scrollIntoView({ block: 'center' })")
    c.wait(300)
    c.shot(f'K2245_{c.lang}_390_bases.png')  # for the ergonomist: « Base de départ » and « Base de retour » against their fields
    c.check_errors()


# K2725: two flights of the same day, same callsign and registration (a round trip LFXC <-> LFXD) are two lines of the list, each
# counted in the totals, found by the search and opened alone; a website-log line of each leg covers its own report, not the other.
def _k_cr(date, mid, dep, arr, off, on, cs='GXXX1'):
    return [f'cr/reports/{date[:4]}/{date}_{mid}.json',
            {'metadata': {'date': date, 'missionId': mid}, 'family': 'AIRLIFT',
             'aircraft': [{'callsign': cs, 'type': 'C172', 'registration': 'F-GXXX'}],
             'timeline': {'tz': 'Z', 'offBlock': off, 'onBlock': on}, 'navigation': {'dep': dep, 'arr': arr}}, 'document']


@case('K2725', 'Mes vols: a round trip of one day with one aircraft keeps its two legs', 'K', tags=('flightlog',), designs=('standard',),
      langs4=False, rule='ergonomist 23/12: functional defects of Mes vols; a leg dropped = wrong list, wrong totals')
def k2725(c):
    log = lambda dep, arr, cs, d, t: {'date': d, 'time': t, 'callsign': cs, 'registration': 'F-GXXX', 'dep': dep, 'arr': arr, 'durationMin': 90}
    docs = [_k_cr('2026-12-20', 'XA1', 'LFXC', 'LFXD', '08:00', '09:30'), _k_cr('2026-12-20', 'XA2', 'LFXD', 'LFXC', '10:30', '12:00'),
            _k_cr('2026-12-18', 'XA3', 'LFXC', 'LFXC', '14:00', '15:00', cs='GXXX2'),
            ['pilot/ABC/site_log.json', {'entries': [log('LFXC', 'LFXD', 'GXXX1', '2026-12-20', '08:00'), log('LFXD', 'LFXC', 'GXXX1', '2026-12-20', '10:30'),
                                                   {'date': '2026-12-21', 'time': '07:00', 'callsign': 'GXXX3', 'registration': 'F-GXXX', 'dep': 'LFXD', 'arr': 'LFXC', 'durationMin': 45}]}, 'document']]
    c.open('flightlog', docs=docs)
    c.until("!!document.querySelector('[data-module=flightlog] .f-item')", timeout=10000, what='the list')
    c.wait(800)
    c.eq(c.count('[data-module=flightlog] .f-item'), 4, 'four lines: two legs of 20/12, one of 18/12, one of the log of 21/12', what='lines of the list')
    c.eq(c.js("[...document.querySelectorAll('[data-module=flightlog] .f-tiles b')].map(b => b.textContent)"), ['4', '4:45', '1'],
         'tiles: 4 flights, 1:30 + 1:30 + 1:00 + 0:45 = 4:45, 1 without report', what='tiles')
    c.shot(f'K2725_list_{c.js("window.innerWidth")}.png')
    c.js("() => { const i = document.querySelector('[data-module=flightlog] input[data-k=find]'); i.value = 'LFXD'; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})) }")
    c.wait(300)
    c.eq(c.count('[data-module=flightlog] .f-item'), 3, 'searching LFXD: both legs of 20/12 and the log line of 21/12', what='lines after search')
    c.js("() => { const i = document.querySelector('[data-module=flightlog] input[data-k=find]'); i.value = ''; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})) }")
    c.wait(300)
    c.tap('[data-module=flightlog] [data-key]:nth-child(2) .f-item')
    c.wait(300)
    c.eq([c.count('[data-module=flightlog] .fl-detail'), c.js("document.querySelector('[data-module=flightlog] .fl-detail')?.closest('[data-key]')?.querySelector('.f-item').textContent.includes('LFXD → LFXC') || false")],
         [1, True], 'opening the 2nd leg (LFXD → LFXC) opens it alone', what='detail')
    c.shot(f'K2725_open_{c.js("window.innerWidth")}.png')


# K2726: two flights of the same route on one day (two circuits LFXC -> LFXC) with a website-log line each, the log's hours two
# hours after the reports' (another time zone): four raw lines make TWO, the order matching each log line to a report; a log line
# of another day that no report covers keeps its « without report » line.
@case('K2726', 'Mes vols: two circuits of one day, log hours shifted by two hours: four lines make two, the uncovered one stays', 'K',
      tags=('flightlog',), designs=('standard',), langs4=False,
      rule='ergonomist 23/12: matching across sources by order (a constant zone offset never changes it); nothing uncovered is merged away')
def k2726(c):
    log = lambda d, t, mins: {'date': d, 'time': t, 'callsign': 'GXXX1', 'registration': 'F-GXXX', 'dep': 'LFXC', 'arr': 'LFXC', 'durationMin': mins}
    docs = [_k_cr('2026-12-20', 'XB1', 'LFXC', 'LFXC', '08:00', '09:00'), _k_cr('2026-12-20', 'XB2', 'LFXC', 'LFXC', '10:00', '11:30'),
            ['pilot/ABC/site_log.json', {'entries': [log('2026-12-20', '10:00', 60), log('2026-12-20', '12:00', 90), log('2026-12-19', '09:00', 45)]}, 'document']]
    c.open('flightlog', docs=docs)
    c.until("!!document.querySelector('[data-module=flightlog] .f-item')", timeout=10000, what='the list')
    c.wait(800)
    c.eq(c.count('[data-module=flightlog] .f-item'), 3, 'three lines: two circuits of 20/12 (each with its report) and the log line of 19/12', what='lines of the list')
    c.eq(c.js("[...document.querySelectorAll('[data-module=flightlog] .f-tiles b')].map(b => b.textContent)"), ['3', '3:15', '1'],
         'tiles: 3 flights, 1:00 + 1:30 + 0:45 = 3:15, only the log line of 19/12 without report', what='tiles')
    c.shot(f'K2726_list_{c.js("window.innerWidth")}.png')


# ---------------------------------------------------------------------------------------------- the site of the company (BUGS n° 8)
# « Enregistrer la compagnie » writes the field `site` through the launcher's verb POST /__setup/company-site ONLY (decision J, tools/company_site.py), and
# only when the pilot typed or changed it; the other fields keep the generic write (ctx.data.put). A FAKE launcher answered by routes: /__setup/status
# says a launcher is here (its data/ not served: the documents stay in the browser's store, `c.doc`), the verb answers a fixture; nothing else of the
# launcher is answered (a 404: a launcher that answers, so that the frame never takes it for gone), no real launcher write, no real network. Invented data only: the company, its site (example.test), the trigram XXX.
_K281_STATUS = {'server': True, 'root': '', 'git': True, 'data': False, 'dataGit': False, 'dataRepo': '', 'lfs': False, 'csp': True, 'relaxNav': False,
                'host': 'TEST', 'lan': False}
# the stored site ends with « / »: the screen shows it without (airlineSettings), so a save that does not touch it must still not rewrite it
_K281_OLD = 'https://ancien.example.test/'
_K281_SETTINGS = {'schema': 1, 'name': 'Compagnie inventée', 'site': _K281_OLD,
                  'pages': {'recordFlight': '/vol.php', 'log': '/log.php', 'fleet': '/flotte.php', 'aircraft': '/avion.php?id={id}'}}
_K281_SAVED = 'Compagnie enregistrée : elle partira à la prochaine synchronisation.'
# faultWords (frame/lib/fault_text.js) with the action of the screen, written here by hand
_K281_FAILED = 'L’enregistrement du site de la compagnie n’a pas abouti : erreur du lanceur. Le détail est dans la fenêtre noire du lanceur.'
# the code `invalid` (a refusal, not a breakdown: the ergonomist, 42d855d4bd): its sentence says the cause, then the way out
_K281_INVALID = 'L’enregistrement du site de la compagnie n’a pas abouti : une valeur saisie n’est pas acceptée. Vérifiez la saisie.'
# no answer at all: the launcher is gone, said by the frame's own note (ctx.sayLauncher), with its « Réessayer »
_K281_GONE = 'Le lanceur du poste ne répond pas : relancez-le, puis réessayez.Réessayer'


def _k281_open(c, answers, trigram='XXX', settings=_K281_SETTINGS, shown='https://ancien.example.test', viewport=1280):
    """Opens the Site at 1280 (the Airline card is a form there) behind the fake launcher; `answers`: the fixtures of the verb, one per call, in order
    ((status, body) or 'abort': no answer); `settings`: the stored airline, `shown`: its site as the card shows it. Returns the list of the calls of the verb (method, body)."""
    from urllib.parse import urlparse
    calls, queue = [], list(answers)

    def launcher(route):
        req = route.request
        path = urlparse(req.url).path
        if path.endswith('/__setup/status'):
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(_K281_STATUS))
        if path.endswith('/__setup/company-site'):
            calls.append({'method': req.method, 'body': json.loads(req.post_data or 'null')})
            a = queue.pop(0) if queue else (500, {'ok': False, 'code': 'failed', 'message': 'unexpected call'})
            if a == 'abort':
                return route.abort()
            return route.fulfill(status=a[0], content_type='application/json', body=json.dumps(a[1]))
        return route.fulfill(status=404, content_type='application/json', body=json.dumps({'ok': False, 'message': 'unknown route'}))
    c.context.route(re.compile(r'/__setup/'), launcher)
    if viewport:                                                 # None: the width of the run
        c.page.set_viewport_size({'width': viewport, 'height': 900})
    c.open('website', trigram=trigram, docs=[['device/level.json', {'level': 3}, 'cache'], ['airline/settings.json', settings, 'document']])
    c.until("s => document.querySelector('[data-a=\"site\"]')?.value === s", shown, timeout=20000, what='the Airline card, its site shown')
    return calls


def _k281_save(c, name=None, site=None):
    """Types in the Airline card, then « Enregistrer la compagnie »; returns the notes said within 2.5 s."""
    if name is not None:
        c.page.fill('[data-a="name"]', name)
    if site is not None:
        c.page.fill('[data-a="site"]', site)
    c.js("() => { window.__notes.length = 0 }")
    c.js("() => document.querySelector('[data-do=\"airline\"]').click()")
    c.until("window.__notes.length > 0", timeout=10000, what='the save says something')
    c.wait(2500)
    return [norm(x) for x in c.js('window.__notes')]


@case('K2810', 'Site, « Enregistrer la compagnie » without touching the site: no call of the verb of the site (POST /__setup/company-site), the other fields saved as '
      'before, and the stored site left exactly as it is (its final « / » too: the generic batch never changes `site`)', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='BUGS n° 8, decided by the ergonomist (23 Dec 2026): `site` written by its verb ONLY, called only when the pilot typed or changed it (decision J); '
      'the generic batch of the frame refuses, whole, any change of `site` (tools/company_site.site_moved); a fake launcher, invented company; French only')
def k2810(c):
    calls = _k281_open(c, [])
    said = _k281_save(c, name='Compagnie renommée')
    doc = c.until_doc('airline/settings.json', lambda d: d and d.get('name') == 'Compagnie renommée', what='the name saved')
    c.eq(calls, [], 'the site was not touched: no call of the verb', what='calls')
    c.eq(doc.get('site'), _K281_OLD, 'the stored site is left as it is (red before: rewritten without its « / », a change the batch refuses whole)', what='site of the batch')
    c.eq(doc.get('pages', {}).get('log'), '/log.php', 'the other fields as before', what='pages')
    c.eq(said, [norm(_K281_SAVED)], 'the save is said, once', what='notes')
    c.check_errors()


@case('K2811', 'Site, « Enregistrer la compagnie » with a new site: exactly ONE call of POST /__setup/company-site with { site, author: the trigram, code }, '
      'the site never in the generic write (the stored one kept there), the other fields saved, the save said', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='BUGS n° 8, decided by the ergonomist (23 Dec 2026): the closed body { site, author, code? } of tools/company_site.accept, author = the pilot\'s '
      'trigram; the answer { ok, host, head }; a fake launcher, invented company and trigram XXX; French only')
def k2811(c):
    calls = _k281_open(c, [(200, {'ok': True, 'host': 'nouveau.example.test', 'head': 'abcdef0123456789'})])
    said = _k281_save(c, name='Compagnie renommée', site='https://nouveau.example.test')
    doc = c.until_doc('airline/settings.json', lambda d: d and d.get('name') == 'Compagnie renommée', what='the name saved')
    c.eq(calls, [{'method': 'POST', 'body': {'site': 'https://nouveau.example.test', 'author': 'XXX', 'code': 'default'}}],
         'one call of the verb, its closed body (red before: none)', what='calls')
    c.eq(doc.get('site'), _K281_OLD, 'the typed site is not in the generic write: the stored one stays there, the verb writes the new one', what='site of the batch')
    c.eq(said, [norm(_K281_SAVED)], 'the save is said, once', what='notes')
    c.check_errors()


@case('K2812', 'Site, the verb of the site refuses (an HTTP error, `ok: false`): the sentence of faultWords, the action named; no answer: the frame\'s note of '
      'a launcher gone; nothing is said to be saved; the next « Enregistrer » tries the site again', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='BUGS n° 8, decided by the ergonomist (23 Dec 2026): a refusal of the launcher is said by faultWords (frame/lib/fault_text.js), never its message, '
      'no new sentence; a fake launcher, invented company; French only; the capture at 390 after the refused save')
def k2812(c):
    w = c.width
    calls = _k281_open(c, [(400, {'ok': False, 'code': 'invalid', 'message': 'Invalid request'}), (200, {'ok': False}), 'abort'])
    said = _k281_save(c, site='https://nouveau.example.test')
    c.eq(said, [norm(_K281_INVALID)], 'HTTP 400 `invalid`: the sentence of faultWords for a refused value, alone, no « Compagnie enregistrée » (red before: the save said)', what='400')
    if w == 390:
        c.page.set_viewport_size({'width': 390, 'height': 844})
        c.wait(400)
        c.shot('K2812_390_fr_refus.png')
        c.page.set_viewport_size({'width': 1280, 'height': 900})
        c.until("!!document.querySelector('[data-a=\"site\"]')", timeout=10000, what='the form again')
    c.eq(c.js("document.querySelector('[data-a=\"site\"]').value"), 'https://nouveau.example.test', 'the typed site stays in its field', what='field')
    said = _k281_save(c)
    c.eq(said, [norm(_K281_FAILED)], '200 with `ok: false` and no code: the sentence of a launcher error', what='ok false')
    said = _k281_save(c)
    c.eq(said, [norm(_K281_GONE)], 'no answer: the frame\'s note of a launcher gone, once; no « Compagnie enregistrée »', what='no answer')
    c.eq(len(calls), 3, 'each « Enregistrer » tried the site again (it was never written)', what='calls')
    c.eq(c.doc('airline/settings.json').get('site'), _K281_OLD, 'the generic write never carries it', what='site of the batch')
    c.check_errors()


@case('K2813', 'Site, no trigram on the device: the site field is off (its cause is said before any gesture: K2880), « Enregistrer la compagnie » saves the other '
      'fields, makes no call of the verb, says the save once and no refusal; the stored site stays', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='BUGS n° 8 and the ergonomist (24 Dec 2026): the missing trigram is NOT a refusal of the launcher (no faultWords), it is said BEFORE the gesture; '
      '`author` is the pilot\'s trigram, never ANON (tools/company_site.accept); a fake launcher, invented company; French only')
def k2813(c):
    calls = _k281_open(c, [(200, {'ok': True, 'host': 'nouveau.example.test', 'head': 'abcdef0123456789'})], trigram='')
    c.eq(c.js("document.querySelector('[data-a=\"site\"]').disabled"), True, 'the site field is off', what='field')
    said = _k281_save(c, name='Compagnie renommée')
    doc = c.until_doc('airline/settings.json', lambda d: d and d.get('name') == 'Compagnie renommée', what='the name saved')
    c.eq(calls, [], 'no trigram: no call', what='calls')
    c.eq(said, [norm(_K281_SAVED)], 'the save of the other fields is said, once; no refusal (red before: the field was on)', what='notes')
    c.eq(doc.get('site'), _K281_OLD, 'the stored site stays', what='site of the batch')
    c.check_errors()


@case('K2814', 'Site, the stored site changed elsewhere while the pilot typed another field (« the settings have changed », then a second « Enregistrer »): '
      'the site the pilot never touched is not sent (no call of the verb) and stays as stored; the typed name is saved; the card shows the stored site', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='BUGS n° 8, decided by the ergonomist (23 Dec 2026): the verb is called only when the PILOT typed or changed the site; a field drawn before a change '
      'made elsewhere is not a typed one (found by A437 on the first form of this lot); a fake launcher, invented company; French only')
def k2814(c):
    calls = _k281_open(c, [(200, {'ok': True, 'host': 'nouveau.example.test', 'head': 'abcdef0123456789'})])
    c.page.fill('[data-a="name"]', 'Compagnie renommée')      # the focus stays in the card: the frame's new reading does not redraw it
    other = dict(_K281_SETTINGS, site='https://ailleurs.example.test')
    c.js("""async (doc) => { await window.FrameData.adapter({ id: 'case-airline', reads: ['airline/'], writes: [{ prefix: 'airline/', policy: 'document' }] })
      .put('airline/settings.json', doc) }""", other)
    c.wait(600)
    _k281_save(c)                                               # « the settings have changed »: nothing written
    said = _k281_save(c)
    doc = c.until_doc('airline/settings.json', lambda d: d and d.get('name') == 'Compagnie renommée', what='the name saved by the second « Enregistrer »')
    c.eq(calls, [], 'the pilot never touched the site: no call of the verb', what='calls')
    c.eq(doc.get('site'), 'https://ailleurs.example.test', 'the stored site stays (red before: replaced by the field drawn before the change)', what='site')
    c.eq(said, [norm(_K281_SAVED)], 'the save is said, once', what='notes')
    c.eq(c.js("document.querySelector('[data-a=\"site\"]').value"), 'https://ailleurs.example.test', 'the card shows the stored site', what='field')
    c.check_errors()


@case('K2816', 'Site, the verb of the site answers `warning: \'merge-pending\'` (written, a merge waits in data/): the save is said as a success, and ONE '
      'information note says the words of warningWords (frame/lib/fault_text.js), never an alert, nothing else invented', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='BUGS n° 8 and the coordinator (23 Dec 2026): the words of `merge-pending` are Frame\'s (warningWords, 48fabb3a4d, the ergonomist\'s sentence), '
      'said by the screen once, as information; a fake launcher, invented company; French only')
def k2816(c):
    calls = _k281_open(c, [(200, {'ok': True, 'host': 'nouveau.example.test', 'head': 'abcdef0123456789', 'warning': 'merge-pending'})])
    c.js("() => { window.__k2816 = []; window.addEventListener('frame-note', e => window.__k2816.push([e.detail.text, e.detail.kind])) }")
    said = _k281_save(c, site='https://nouveau.example.test')
    words = c.js("async () => (await import('/frame/lib/fault_text.js')).warningWords('merge-pending')?.[0] || ''")      # read in the page, never copied here
    c.ok(bool(words), words, 'the words of warningWords are read in the page', what='words')
    c.eq(len(calls), 1, 'one call of the verb (red before: none)', what='calls')
    c.eq(sorted(said), sorted([norm(_K281_SAVED), norm(words)]), 'the success, and the words of warningWords once (red before: no call, no words)', what='notes')
    c.eq([k for x, k in c.js('window.__k2816') if norm(x) == norm(words)], ['info'], 'an information note, never an alert', what='kind')
    c.check_errors()


# the causes said BEFORE the gesture, under the site field (the words of ctx.needLauncherText and ctx.needTrigram, written here by hand, in the four languages)
_K2880_NONE = {'fr': 'Cette fonction passe par le lanceur du poste, et aucun lanceur ne sert cette page : ouvrez la suite par le lanceur de votre ordinateur.',
               'en': 'This function goes through the workstation’s launcher, and no launcher serves this page: open the suite through your computer’s launcher.',
               'de': 'Diese Funktion läuft über den Starter des Arbeitsplatzes, und diese Seite wird von keinem Starter ausgeliefert: Öffnen Sie die Suite über den Starter Ihres Rechners.',
               'es': 'Esta función pasa por el lanzador del puesto y ningún lanzador sirve esta página: abra la suite desde el lanzador de su ordenador.'}
_K2880_TRIGRAM = {'fr': 'Indiquez votre trigramme : Réglages › Identité', 'en': 'Enter your trigram: Settings › Identity',
                  'de': 'Geben Sie Ihr Kürzel an: Einstellungen › Identität', 'es': 'Indique su trigrama: Ajustes › Identidad'}


@case('K2880', 'Site, why the site cannot be saved here is said BEFORE any gesture, under its field, which is off: no launcher (the words of ctx.needLauncher), '
      'then, a launcher being there, no trigram (the words of the Synchronisation card, a link to the Identity card); the trigram set, the field comes back', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=True,
      rule='The ergonomist (24 Dec 2026) on BUGS n° 8: the missing trigram is not a refusal of the launcher; the pilot must not find out after typing an address '
      'and touching « Enregistrer »; ONE function, two causes, the launcher first; the frame\'s words, read through ctx.needLauncherText and ctx.needTrigram, never '
      'copied (Frame baa3e92d58); a fake launcher, invented company; the four languages; '
      'the form of the Airline card exists from 980 px: the captures are of the card at 1280, taken in the 390 run')
def k2880(c):
    from lib import SHOTS
    mode = {'up': False}
    _k281_open_fn = _k281_open

    def gate(route):                               # scene 1: no launcher at all (no answer on /__setup/); scene 2: the fake launcher of the other cases
        if not mode['up']:
            return route.abort()
        route.fallback()
    c.context.route(re.compile(r'/__setup/'), gate)
    form = lambda: c.js("""(() => { const i = document.querySelector('[data-a="site"]'), p = i?.closest('div')?.querySelector('[data-site-need]'), a = p?.querySelector('a');
      return i ? { off: i.disabled, max: i.getAttribute('maxlength'), why: p?.dataset.siteNeed || '', text: (p?.textContent || '').replace(/[\\s\u00a0\u202f]+/g, ' ').trim(),
        href: a?.getAttribute('href') || '' } : null })()""")

    def shot(name):
        SHOTS.mkdir(exist_ok=True)
        c.page.locator('[data-module=website] .f-card:has([data-a="site"])').screenshot(path=str(SHOTS / name))
    # scene 1: no launcher serves the page, a trigram is set
    c.page.set_viewport_size({'width': 1280, 'height': 900})
    c.open('website', trigram='XXX', launcher='none', docs=[['device/level.json', {'level': 3}, 'cache'], ['airline/settings.json', _K281_SETTINGS, 'document']])
    c.until("document.querySelector('[data-a=\"site\"]')?.value === 'https://ancien.example.test'", timeout=20000, what='the Airline card')
    c.wait(800)
    got = form()
    c.eq([got['off'], got['why'], norm(got['text']), got['href'], got['max']], [True, 'none', norm(_K2880_NONE[c.lang]), '', '2048'],
         'no launcher: the site field is off, the cause of ctx.needLauncher under it, before any gesture (red before: on, nothing said)', what='no launcher')
    shot(f'K2880_sans_lanceur_{c.lang}.png')
    # scene 2: the launcher is there, no trigram
    mode['up'] = True
    c.js("""async () => { await window.FrameData.adapter({ id: 'case-device', reads: ['device/'], writes: [{ prefix: 'device/', policy: 'cache' }] })
      .put('device/identity.json', { trigram: '' }) }""")      # the trigram of scene 1 kept by the device: taken away
    calls = _k281_open_fn(c, [], trigram='')
    c.wait(800)
    got = form()
    c.eq([got['off'], got['why'], norm(got['text']), got['href']], [True, 'trigram', norm(_K2880_TRIGRAM[c.lang]), '#settings?card=identity'],
         'no trigram: the field is off, the words of the Synchronisation card under it, a link to the Identity card', what='no trigram')
    shot(f'K2880_sans_trigramme_{c.lang}.png')
    # the trigram set: the field comes back, nothing said under it
    c.js("""async () => { await window.FrameData.adapter({ id: 'case-device', reads: ['device/'], writes: [{ prefix: 'device/', policy: 'cache' }] })
      .put('device/identity.json', { trigram: 'XXX' }) }""")
    c.until("document.querySelector('[data-a=\"site\"]')?.disabled === false", timeout=10000, what='the field comes back with the trigram')
    c.eq(form()['why'], '', 'nothing under the field', what='trigram set')
    c.eq(calls, [], 'no call of the verb at any moment', what='calls')
    src = (ROOT / 'modules/website/module.js').read_text(encoding='utf-8')
    c.eq([w for w in (*_K2880_NONE.values(), *_K2880_TRIGRAM.values()) if w in src], [], 'the module holds no copy of these words: it reads the frame\'s (red before: its copies)', what='copies')
    c.check_errors()


_K2881_REMOVED = 'Site de la compagnie retiré.'


@case('K2881', 'Site, the pilot EMPTIES the field of a site shown: « Enregistrer la compagnie » sends `site: \'\'` (never null, never left out) to POST /__setup/company-site, '
      'says « Site de la compagnie retiré. » once (no « Compagnie enregistrée »), the field stays empty, and no request goes to the old host any more; an empty field '
      'with no site stored sends nothing', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='BUGS n° 8, the removal (BUGS 9f018ece37, the coordinator and Sécurisation, 24 Dec 2026): `{ site: \'\', author, code }` → 200 { ok: true, host: \'\', head }; '
      'offered only when a site is shown; the same conditions as a new site (a launcher, a trigram); a fake launcher (after the removal its list of sites has no '
      'company any more), invented company; French only; the capture of the card at 1280, taken in the 390 run')
def k2881(c):
    old = []                                                     # every request that names the old host (its address or its body), from the removal on
    watch = {'on': False}

    def seen(req):
        if watch['on'] and ('ancien.example.test' in req.url or 'ancien.example.test' in (req.post_data or '')):
            old.append(req.url)
    c.context.on('request', seen)
    calls = _k281_open(c, [(200, {'ok': True, 'host': '', 'head': 'abcdef0123456789'})])
    removed = {'done': False}
    c.context.route(re.compile(r'/__setup/sites'), lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps(
        {} if removed['done'] else {'company': {'host': 'ancien.example.test', 'name': ['Le site de votre compagnie'] * 4, 'confirmed': True}})))
    c.ok(c.count('[data-kind="log"] [data-do="fetch"]') == 1, c.count('[data-kind="log"] [data-do="fetch"]'), 'before: « Lire depuis le lanceur » reads the old site')
    # scene 1: the field of the site shown is emptied
    c.page.fill('[data-a="site"]', '   ')                       # blanks only: empty once trimmed
    watch['on'] = True
    c.js("() => { window.__notes.length = 0 }")
    c.js("() => document.querySelector('[data-do=\"airline\"]').click()")
    c.until("window.__notes.length > 0", timeout=10000, what='the save says something')
    removed['done'] = True
    if c.width == 390:
        c.wait(500)
        c.shot('K2881_retire_fr.png')                          # the page with its note (the form of the card exists from 980 px: the window is 1280 here)
    c.wait(2500)
    said = [norm(x) for x in c.js('window.__notes')]
    c.eq(calls, [{'method': 'POST', 'body': {'site': '', 'author': 'XXX', 'code': 'default'}}], 'one call, `site: \'\'` (red before: …)', what='calls')
    c.eq(said, [norm(_K2881_REMOVED)], '« Site de la compagnie retiré. » once, nothing else (red before: « Compagnie enregistrée »)', what='notes')
    c.eq(c.js("document.querySelector('[data-a=\"site\"]').value"), '', 'the field stays empty', what='field')
    c.eq([c.count('[data-kind="log"] [data-do="fetch"]'), c.count('[data-kind="fleet"] [data-do="fetch"]'),
          c.js("[...document.querySelectorAll('[data-module=website] a[href]')].filter(a => a.href.includes('ancien.example.test')).length")], [0, 0, 0],
         'no « Lire depuis le lanceur » and no link to the old site any more', what='the page')
    c.wait(3000)
    c.eq(old, [], 'no request to the old host from the removal on', what='requests to the old host')
    # scene 2: an empty field with no site stored sends nothing
    calls2 = _k281_open(c, [], settings={k: v for k, v in _K281_SETTINGS.items() if k != 'site'}, shown='')
    said = _k281_save(c, name='Compagnie renommée')
    c.eq(calls2, [], 'an empty field with no site stored: no call', what='empty, nothing stored')
    c.eq(said, [norm(_K281_SAVED)], 'the save of the other fields, once', what='notes 2')
    c.check_errors()


_K2891_CHANGED = 'Les réglages de la compagnie ont changé depuis leur affichage. Rien n’a été modifié. Un second « Enregistrer la compagnie » les remplace par votre saisie.'


@case('K2891', 'Site, the head that POST /__setup/company-site gives is ADOPTED by the data layer (ctx.data.adoptHead): after the site is set, a second « Enregistrer '
      'la compagnie » of another field, with no read of the tree in between, does not say « the settings have changed », and its write leaves from the head given', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='The coordinator (24 Dec 2026), condition of train n° 8: Frame\'s adoptHead (e1a5821432, K2879) wired at the spot left for it; a FAKE launcher that serves '
      'data/ (its tree, the file, the batch and the verb, each commit a new head), never a real one; invented company; French only')
def k2891(c):
    import hashlib
    import time
    from urllib.parse import urlparse
    path = 'airline/settings.json'
    blob = lambda text: hashlib.sha1(b'blob %d\0' % len(text.encode()) + text.encode()).hexdigest()
    st = {'n': 1, 'text': json.dumps(_K281_SETTINGS, ensure_ascii=False)}
    st['head'] = 'a%011x' % st['n']
    batches, calls = [], []

    def commit(text):
        st['n'] += 1
        st['head'], st['text'] = 'a%011x' % st['n'], text
        return st['head']

    def launcher(route):
        req = route.request
        u = urlparse(req.url)
        ok = lambda body: route.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
        if u.path.endswith('/__setup/status'):
            return ok(dict(_K281_STATUS, data=True, dataGit=True))
        if u.path.endswith('/__setup/changes'):
            since = (u.query.split('since=')[1:] or [''])[0]
            return ok({'head': st['head'], 'same': True} if since == st['head'] else {'head': st['head'], 'tree': {path: blob(st['text'])}})
        if u.path.endswith('/data/' + path):
            return route.fulfill(status=200, content_type='application/json', body=st['text'])
        if u.path.endswith('/__setup/batch'):
            b = json.loads(req.post_data or '{}')
            ch = [x for x in b.get('changes', []) if x.get('path') == path]
            batches.append({'parent': b.get('parent'), 'head': st['head'], 'site': json.loads(ch[0]['text']).get('site') if ch and ch[0].get('text') else None})
            if b.get('parent') != st['head']:
                return route.fulfill(status=409, content_type='application/json', body=json.dumps({'ok': False, 'message': 'conflict'}))
            return ok({'ok': True, 'head': commit(ch[0]['text']) if ch else st['head']})
        if u.path.endswith('/__setup/company-site'):
            b = json.loads(req.post_data or 'null')
            calls.append(b)
            doc = json.loads(st['text'])
            doc['site'] = b['site']
            return ok({'ok': True, 'host': 'nouveau.example.test', 'head': commit(json.dumps(doc, ensure_ascii=False))})
        return route.fulfill(status=404, content_type='application/json', body=json.dumps({'ok': False, 'message': 'unknown route'}))
    c.context.route(re.compile(r'/__setup/|/data/airline/'), launcher)
    c.page.set_viewport_size({'width': 1280, 'height': 900})
    c.open('website', trigram='XXX', docs=[['device/level.json', {'level': 3}, 'cache']])
    c.until("document.querySelector('[data-a=\"site\"]')?.value === 'https://ancien.example.test'", timeout=30000, what='the Airline card, read from the fake launcher')
    said = _k281_save(c, site='https://nouveau.example.test')
    c.eq([len(calls), said], [1, [norm(_K281_SAVED)]], 'the site set by the verb, the save said', what='first save')
    c.wait(2500)                                                 # the write of the first save, if any, has left
    given = st['head']                                           # the head of data/ now: the verb's, or the one after that write
    first = len(batches)
    said = _k281_save(c, name='Compagnie renommée')             # no read of the tree asked in between
    c.eq(said, [norm(_K281_SAVED)], 'no « the settings have changed » (red before: said, the copy of the file being the old one)', what='second save')
    c.js("async () => { await FrameData.sync({ reason: 'manual' }) }")      # the pass that sends it (the queue waits otherwise), as K2879
    end = time.time() + 15
    while len(batches) <= first and time.time() < end:
        c.wait(300)
    mine = batches[first:]
    c.ok(bool(mine), batches, 'the write of the second save leaves', what='batch')
    c.eq([mine[0]['parent'], mine[0]['site']], [given, 'https://nouveau.example.test'], 'it leaves from the head given, and carries the site the verb wrote (never the old one)', what='parent')
    c.eq(json.loads(st['text']).get('name'), 'Compagnie renommée', 'the name is written', what='written')
    c.check_errors()


# two invented airlines in one data repository (data/airline/index.json; one folder each), and « Personnel »
_K2884_PAGES = {'recordFlight': '/vol.php', 'log': '/log.php', 'fleet': '/flotte.php', 'aircraft': '/avion.php?id={id}'}
_K2884_FILES = {
    'airline/index.json': {'airlines': [{'code': 'xa', 'name': 'Compagnie XA'}, {'code': 'xb', 'name': 'Compagnie XB'}]},
    'airline/xa/settings.json': {'schema': 1, 'code': 'xa', 'name': 'Compagnie XA', 'site': 'https://xa.example.test', 'pages': _K2884_PAGES},
    'airline/xa/fleet.json': {'schema': 1, 'updated_at': '2026-12-01T10:00:00Z', 'aircraft': [{'registration': 'F-XAAA', 'type': 'A320'}]},
    'airline/xb/settings.json': {'schema': 1, 'code': 'xb', 'name': 'Compagnie XB', 'site': 'https://xb.example.test', 'pages': _K2884_PAGES},
    'airline/xb/fleet.json': {'schema': 1, 'updated_at': '2026-12-01T10:00:00Z', 'aircraft': [{'registration': 'F-XBBA', 'type': 'A321'}, {'registration': 'F-XBBB', 'type': 'A321'}]},
}


@case('K2884', 'Site, one folder per airline (ctx.airline.root): switching ten times between two airlines, the card shows the files of the current one, '
      '« Enregistrer la compagnie » writes under its folder and sends its code to the verb of the site; no write refused, no extra copy, the site of xa never '
      'written under xb; « Personnel » offers no site (its field off, its cause under it)', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='The coordinator (24 Dec 2026), the storage by airline in the train of BUGS (cc7376220d, 15c08f0b74) and Frame (5c9a908fd9: ctx.airline.root); '
      'a fake launcher, invented airlines xa and xb; French only; the form of the Airline card at 1280')
def k2884(c):
    from lib import SHOTS
    calls = []

    def launcher(route):
        req = route.request
        path = re.sub(r'\?.*$', '', req.url)
        if path.endswith('/__setup/status'):
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(_K281_STATUS))
        if path.endswith('/__setup/company-site'):
            b = json.loads(req.post_data or 'null')
            calls.append(b)
            return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'host': re.sub(r'^https://|/.*$', '', b.get('site') or '')}))
        return route.fulfill(status=404, content_type='application/json', body=json.dumps({'ok': False, 'message': 'unknown route'}))
    c.context.route(re.compile(r'/__setup/'), launcher)
    c.page.set_viewport_size({'width': 1280, 'height': 900})
    c.open('website', trigram='XXX', docs=[['device/level.json', {'level': 3}, 'cache']] + [[k, v, 'document'] for k, v in _K2884_FILES.items()])
    shown = lambda: c.js("""(() => ({ site: document.querySelector('[data-a="site"]')?.value ?? null, name: document.querySelector('[data-a="name"]')?.value ?? null,
      fleet: (document.querySelector('[data-kind="fleet"]')?.textContent || '').match(/Gardée\\s*:\\s*(\\d+)\\s*aéronef/)?.[1] || '' }))()""")
    want = {'xa': {'site': 'https://xa.example.test', 'name': 'Compagnie XA', 'fleet': '1'}, 'xb': {'site': 'https://xb.example.test', 'name': 'Compagnie XB', 'fleet': '2'}}
    read = lambda p: c.js("async p => await FrameData.adapter({ id: 'case-read', reads: ['airline/', 'pilot/'] }).get(p)", p)
    paths = lambda: sorted(d['path'] for d in c.js("async () => await FrameData.cached('')") if d['path'].startswith(('airline/', 'pilot/')))
    c.until("document.querySelector('[data-a=\"site\"]')?.value === 'https://xa.example.test'", timeout=30000, what='the first airline of the index, xa')
    before = paths()
    seen = []
    for i in range(10):
        code = 'xb' if i % 2 == 0 else 'xa'
        c.js("async code => { await FrameData.setAirline(code) }", code)
        c.until("w => { const s = document.querySelector('[data-a=\"site\"]')?.value, f = (document.querySelector('[data-kind=\"fleet\"]')?.textContent || '').match(/Gardée\\s*:\\s*(\\d+)\\s*aéronef/)?.[1]; return s === w.site && f === w.fleet }",
                want[code], timeout=15000, what=f'switch {i + 1}: the card of {code}')
        got = shown()
        seen.append(got == want[code])
        if i == 3:                                               # on xa: a new site typed and saved
            said = _k281_save(c, site='https://xa2.example.test')
            c.eq(said, [norm(_K281_SAVED)], 'the save of xa, said once', what='xa saved')
            # the fake launcher writes nothing into the data of the page: back on xa, the card shows the site of its file again
        if i == 6:                                               # on xb: the name changed, the site untouched
            said = _k281_save(c, name='Compagnie XB renommée')
            c.eq(said, [norm(_K281_SAVED)], 'the save of xb, said once', what='xb saved')
            want['xb']['name'] = 'Compagnie XB renommée'
    c.eq(seen, [True] * 10, 'every switch shows the files of the airline chosen', what='switches')
    c.eq(calls, [{'site': 'https://xa2.example.test', 'author': 'XXX', 'code': 'xa'}], 'one call of the verb, with the code of xa (red before: `default`)', what='calls')
    xb = read('airline/xb/settings.json') or {}
    c.eq([xb.get('name'), xb.get('site'), (read('airline/xa/settings.json') or {}).get('name')], ['Compagnie XB renommée', 'https://xb.example.test', 'Compagnie XA'],
         'xb written under its folder, its site untouched; xa untouched by the save of xb', what='files')
    c.eq(paths(), before, 'no extra copy: the same files under airline/ and pilot/ (red before: airline/settings.json written)', what='paths')
    # « Personnel »: no site
    c.js("async () => { await FrameData.setAirline('perso') }")
    c.until("document.querySelector('[data-a=\"site\"]')?.disabled === true", timeout=15000, what='Personnel: the site field off')
    why = c.js("document.querySelector('[data-site-need]')?.dataset.siteNeed || ''")
    c.eq(why, 'perso', 'Personnel: its cause under the field', what='perso')
    SHOTS.mkdir(exist_ok=True)
    c.page.locator('[data-module=website] .f-card:has([data-a="site"])').screenshot(path=str(SHOTS / 'K2884_personnel_fr.png'))
    said = _k281_save(c, name='Personnel')
    c.eq(len(calls), 1, 'Personnel: no call of the verb', what='perso calls')
    # every write of the module went to the folder the frame gives (ctx.airline.root): the only new files are the two of « Personnel », created by the frame
    c.eq(sorted(set(paths()) - set(before)), ['pilot/XXX/airline/perso/fleet.json', 'pilot/XXX/airline/perso/settings.json'],
         'no file outside the folders of the frame (a module computing its own folder writes elsewhere for Personnel)', what='perso paths')
    c.check_errors()



@case('K2990', 'Site, the Airline card is a form at every width (one path): at 390 its fields are there, in one column, inside the screen, no « read only » sentence; '
      '« Enregistrer la compagnie » saves as on a computer', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='The ergonomist (OUI, 24 Dec 2026): the Airline form at every width, one column at 390, the sentence « Se modifie sur un écran d’ordinateur » removed; '
      'a fake launcher, invented company; French only')
def k2923(c):
    calls = _k281_open(c, [], viewport=None)
    c.until("!!document.querySelector('[data-a=\"site\"]')", timeout=15000, what='the form at this width')
    lay = c.js("""(() => { const f = [...document.querySelectorAll('[data-module=website] [data-a]')].map(i => i.getBoundingClientRect());
      return { n: f.length, lefts: [...new Set(f.map(r => Math.round(r.left)))].length, inside: f.every(r => r.right <= innerWidth + 0.5),
        over: document.documentElement.scrollWidth > innerWidth + 1, ro: (document.body.innerText || '').includes('Se modifie sur un écran') } })()""")
    c.eq([lay['n'] >= 6, lay['lefts'] == 1 if c.width <= 480 else True, lay['inside'], lay['over'], lay['ro']], [True, True, True, False, False],
         'the six fields, one column on a phone, inside the screen, no « read only » (red before: a list at 390)', what='form')
    if c.width == 390:
        c.page.locator('[data-module=website] .f-card:has([data-a="site"])').screenshot(path=str(__import__('lib').SHOTS / 'K2990_390_fr.png'))
    said = _k281_save(c, name='Compagnie renommée')
    c.eq([said, calls], [[norm(_K281_SAVED)], []], 'saved as on a computer, the site untouched: no call', what='save')
    c.check_errors()



# the state « to confirm » (decision J; Sécurisation and the ergonomist, 24 Dec 2026): the words, written here by hand
_K292_ASK = {'fr': 'À confirmer, vérifiez l’adresse : {site}', 'en': 'To be confirmed, check the address: {site}', 'de': 'Zu bestätigen, prüfen Sie die Adresse: {site}',
             'es': 'Pendiente de confirmar, compruebe la dirección: {site}'}
_K292_CONFIRM = {'fr': 'Enregistrer et confirmer le site', 'en': 'Save and confirm the website', 'de': 'Speichern und Website bestätigen', 'es': 'Guardar y confirmar el sitio'}
_K292_SAVE = {'fr': 'Enregistrer la compagnie', 'en': 'Save the airline', 'de': 'Fluggesellschaft speichern', 'es': 'Guardar la aerolínea'}
# the frame's sentence for a paired device (Frame d5252ea65e, need_words.js), written here by hand
_K292_PAIRED = 'Le site de la compagnie est à confirmer : faites-le sur l’ordinateur (Site › Site de la compagnie).'


def _k292_open(c, company, settings=_K281_SETTINGS, shown='https://ancien.example.test', lan=False, viewport=None):
    """Opens the Site behind a fake launcher that answers GET /__setup/sites?code= with `company` (a dict { host, confirmed } read at each call, None: no site,
    'abort': no answer) and POST /__setup/company-site with { ok, host, head }, the host then confirmed. Returns (calls of the verb, codes asked to `sites`)."""
    from urllib.parse import urlparse, parse_qs
    calls, asked = [], []

    def launcher(route):
        req = route.request
        u = urlparse(req.url)
        ok = lambda b: route.fulfill(status=200, content_type='application/json', body=json.dumps(b, ensure_ascii=False))
        if u.path.endswith('/__setup/status'):
            return ok(dict(_K281_STATUS, lan=lan))
        if u.path.endswith('/__setup/sites'):
            asked.append(parse_qs(u.query).get('code', [''])[0])
            if company.get('abort'):
                return route.abort()
            # the whole view of the launcher: the module reads its `company` line only
            return ok({'fixed': ['a.example.test'], 'user': ['mine.example.test'], **({'company': {'host': company['host'], 'name': ['x'] * 4, 'confirmed': company['confirmed']}} if company.get('host') else {})})
        if u.path.endswith('/__setup/company-site'):
            b = json.loads(req.post_data or 'null')
            calls.append(b)
            company['confirmed'] = True
            return ok({'ok': True, 'host': company.get('host', ''), 'head': 'abcdef0123456789'})
        return route.fulfill(status=404, content_type='application/json', body=json.dumps({'ok': False, 'message': 'unknown route'}))
    c.context.route(re.compile(r'/__setup/'), launcher)
    if viewport:
        c.page.set_viewport_size({'width': viewport, 'height': 900})
    c.open('website', trigram='XXX', docs=[['device/level.json', {'level': 3}, 'cache'], ['airline/settings.json', settings, 'document']])
    c.until("s => document.querySelector('[data-a=\"site\"]')?.value === s", shown, timeout=20000, what='the Airline card, its site shown')
    c.wait(800)
    return calls, asked


def _k292_state(c):
    """What the card says about the confirmation: the mark of the field, the sentence under it, the label of the button."""
    return c.js("""(() => { const i = document.querySelector('[data-a="site"]'), p = document.querySelector('[data-site-confirm]');
      const lab = document.querySelector('[data-module=website] label.f-field:has([data-a="name"]) > span');
      return { mark: i?.getAttribute('aria-invalid') || '', by: i?.getAttribute('aria-describedby') || '', byIs: !!p && document.getElementById(i?.getAttribute('aria-describedby') || '-') === p,
        ink: p ? getComputedStyle(p).color : '', label: lab ? getComputedStyle(lab).color : '', said: (p?.textContent || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim(),
        button: (document.querySelector('[data-do="airline"]')?.textContent || '').trim(), off: !!i?.disabled,
        need: document.querySelector('[data-site-need]')?.dataset.siteNeed || '', needText: (document.querySelector('[data-site-need]')?.textContent || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() } })()""")


def _k292_doc(c, path='airline/settings.json'):
    return c.js("async p => await FrameData.adapter({ id: 'case-read', reads: ['airline/'] }).get(p)", path)


@case('K2991', 'Site, « to confirm »: a site shown whose host the launcher has not confirmed for this code is marked, the name the launcher will read said under it, the '
      'button « Enregistrer et confirmer le site »; the click sends the exact field even unchanged (a change of the name alone too), then « Enregistrer la '
      'compagnie »; confirmed, a click without change sends nothing; a station from before n° 8: the click confirms and no other byte of the setting changes', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='Decision J (the ergonomist), the rule of confirmation of the coordinator with Sécurisation\'s OUI and its additions (d, f, g), 24 Dec 2026; GET /__setup/sites '
      '(public poste) read for its `company` line only; a fake launcher, invented company; French only; the same path at 390 and 1280')
def k2924(c):
    from lib import SHOTS
    co = {'host': 'ancien.example.test', 'confirmed': False}
    calls, asked = _k292_open(c, co)
    st = _k292_state(c)
    c.eq([st['mark'], st['byIs'], norm(st['said']), st['button']], ['', True, norm(_K292_ASK['fr'].format(site='ancien.example.test')), _K292_CONFIRM['fr']],
         'to confirm: a state, not a wrong entry — no aria-invalid, the field described by the sentence under it (the name of the site); the button says the effect',
         what='to confirm')
    c.eq(st['ink'], st['label'], 'the sentence in ordinary ink: the colour of a label of the form, not the grey of the helps (the ergonomist)', what='ink')
    c.eq(asked[:1], ['default'], 'the state read from the launcher for the code of the airline', what='sites')
    SHOTS.mkdir(exist_ok=True)
    c.page.locator('[data-module=website] .f-card:has([data-a="site"])').screenshot(path=str(SHOTS / f'K2991_a_confirmer_{c.width}_fr.png'))
    # (3) the name alone changed, to confirm: the click confirms with the exact field
    said = _k281_save(c, name='Compagnie renommée')
    c.eq(calls, [{'site': 'https://ancien.example.test', 'author': 'XXX', 'code': 'default'}], 'the click confirms: the exact field, unchanged', what='confirm')
    c.eq(said, [norm(_K281_SAVED)], 'one note, no double', what='notes 1')
    st = _k292_state(c)
    c.eq([st['by'], st['said'], st['button']], ['', '', _K292_SAVE['fr']], 'confirmed, on the answer of the launcher: nothing said nor linked, « Enregistrer la compagnie »', what='confirmed')
    c.eq((_k292_doc(c) or {}).get('name'), 'Compagnie renommée', 'the name written', what='name')
    # (2) confirmed: a click without change sends nothing
    _k281_save(c)
    c.eq(len(calls), 1, 'confirmed, a click without change: no call (decision J)', what='no call')
    # a station from before n° 8: to confirm, a click without any change: confirmed, and no other byte of the setting written
    co.update(confirmed=False)
    calls2, _ = _k292_open(c, co)
    before = _k292_doc(c)
    said = _k281_save(c)
    c.eq([calls2, said], [[{'site': 'https://ancien.example.test', 'author': 'XXX', 'code': 'default'}], [norm(_K281_SAVED)]], 'before n° 8: the click confirms', what='before 8')
    c.eq(_k292_doc(c), before, 'no other byte of the setting written by the page (no updated_at, no by)', what='bytes')
    c.check_errors()


@case('K2992', 'Site, « to confirm » is said only from what the LAUNCHER will read: an internationalised name is said with its ASCII form, the click sends the field as it '
      'is; a host of the launcher that is not the one of the field, or no answer: nothing to confirm (decision J); a site rewritten by the synchronisation after '
      'confirmation: to confirm again', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='Sécurisation (d) and (g), 24 Dec 2026: the pilot never confirms a host he has not seen; a fake launcher, invented names; French only')
def k2925(c):
    idn = {'host': 'café.example.test', 'confirmed': False}
    site = 'https://café.example.test'
    calls, _ = _k292_open(c, idn, settings=dict(_K281_SETTINGS, site=site), shown=site)
    st = _k292_state(c)
    c.eq([st['byIs'], norm(st['said'])], [True, norm(_K292_ASK['fr'].format(site='café.example.test (xn--caf-dma.example.test)'))],
         'an IDN: its name and its ASCII form (red before: nothing)', what='idn')
    _k281_save(c)
    c.eq(calls, [{'site': site, 'author': 'XXX', 'code': 'default'}], 'the field sent as it is', what='idn sent')
    # the launcher reads another host than the field's: nothing to confirm
    calls, _ = _k292_open(c, {'host': 'autre.example.test', 'confirmed': False})
    st = _k292_state(c)
    c.eq([st['mark'], st['said'], st['button']], ['', '', _K292_SAVE['fr']], 'another host at the launcher: nothing to confirm', what='other')
    _k281_save(c)
    c.eq(calls, [], 'and decision J: the site untouched is not sent', what='other calls')
    # no answer of the launcher about the sites
    calls, _ = _k292_open(c, {'abort': True})
    st = _k292_state(c)
    c.eq([st['mark'], st['said'], st['button']], ['', '', _K292_SAVE['fr']], 'no answer: nothing to confirm', what='no answer')
    # confirmed, then rewritten by the synchronisation: to confirm again
    co = {'host': 'ancien.example.test', 'confirmed': True}
    calls, _ = _k292_open(c, co)
    c.eq(_k292_state(c)['said'], '', 'confirmed: nothing said', what='confirmed')
    co.update(host='neuf.example.test', confirmed=False)
    c.js("""async () => { await FrameData.adapter({ id: 'case-sync', reads: ['airline/'], writes: [{ prefix: 'airline/', merge: 'record' }] })
      .put('airline/settings.json', { schema: 1, name: 'Compagnie inventée', site: 'https://neuf.example.test', pages: {} }) }""")
    c.until("document.querySelector('[data-site-confirm]')?.textContent.includes('neuf.example.test')", timeout=15000, what='the rewritten site: to confirm again')
    c.check_errors()


@case('K2993', 'Site, a paired device (local network or relay: ctx.needSiteConfirm().here false) never confirms a site: a site shown, its field is off with the '
      'frame\'s sentence that sends to the computer; no state asked to the launcher, no call of the verb', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=False,
      rule='The ergonomist (b) and Sécurisation (g), 24 Dec 2026; the sentence is a constant of the frame (need_words.js, Frame d5252ea65e), never copied; a fake launcher '
      'that says `lan`; French only')
def k2926(c):
    calls, asked = _k292_open(c, {'host': 'ancien.example.test', 'confirmed': False}, lan=True)
    st = _k292_state(c)
    c.eq([st['off'], st['need'], norm(st['needText']), st['said']], [True, 'elsewhere', norm(_K292_PAIRED), ''],
         'a paired device: the field off, the frame\'s sentence under it (red before: the launcher\'s « lan » sentence)', what='paired')
    _k281_save(c, name='Compagnie renommée')
    c.eq([calls, asked], [[], []], 'nothing asked to the launcher, no call of the verb', what='calls')
    c.check_errors()


@case('K2994', 'Site, « to confirm » at 390 in the four languages: the button « Enregistrer et confirmer le site » (its exact label, the key saveConfirm that the frame cites) '
      'and the sentence under the field fit in the card, nothing cut', 'G',
      tags=('website',), designs=('standard',), screens=True, langs4=True,
      rule='The relay (24 Dec 2026): the button and the sentence must fit at 390 in the four languages; captures fr and es; a fake launcher, invented company')
def k2927(c):
    from lib import SHOTS
    _k292_open(c, {'host': 'ancien.example.test', 'confirmed': False}, viewport=390)
    st = _k292_state(c)
    c.eq([st['button'], norm(st['said'])], [_K292_CONFIRM[c.lang], norm(_K292_ASK[c.lang].format(site='ancien.example.test'))], 'the exact label and sentence', what='words')
    fit = c.js("""(() => { const card = document.querySelector('[data-module=website] .f-card:has([data-a="site"])').getBoundingClientRect(),
      b = document.querySelector('[data-do="airline"]'), p = document.querySelector('[data-site-confirm]'), rb = b.getBoundingClientRect(), rp = p.getBoundingClientRect();
      return { button: rb.left >= card.left && rb.right <= card.right + 0.5 && b.scrollWidth <= b.clientWidth + 1,
        said: rp.left >= card.left && rp.right <= card.right + 0.5 && p.scrollWidth <= p.clientWidth + 1, page: document.documentElement.scrollWidth <= innerWidth + 1 } })()""")
    c.eq(fit, {'button': True, 'said': True, 'page': True}, 'the button and the sentence fit at 390', what='fit')
    reach = c.js("""(() => { const b = document.querySelector('[data-do="airline"]'); b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(),
      hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return { top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight, hit: hit === b || b.contains(hit),
        on: hit ? hit.tagName + '.' + hit.className : '' } })()""")
    c.ok(reach['hit'], reach, 'the button can be brought into view and touched (nothing over it)', what='reach')
    if c.lang in ('fr', 'es'):
        SHOTS.mkdir(exist_ok=True)
        c.wait(300)                                              # the button brought into view above (reach): the sentence above it
        c.page.screenshot(path=str(SHOTS / f'K2994_390_{c.lang}.png'))
    c.check_errors()



# the files the Site writes, and some it must never write (the frame's guard, with the patterns of Frame 2d6ee1fea7)
_K2995_MINE = ['airline/settings.json', 'airline/fleet.json', 'airline/xa/settings.json', 'airline/xa/fleet.json', 'pilot/XXX/site_log.json',
               'pilot/XXX/airline/perso/settings.json', 'pilot/XXX/airline/perso/fleet.json']
_K2995_NOT = ['airline/index.json', 'airline/xa/logo.png', 'airline/xa/other.json', 'airline/xa/sub/settings.json', 'airline/../x/settings.json',
              'pilot/XXX/current_flight.json', 'pilot/XXX/airline/xa/settings.json', 'cache/x.json']
# an exact path is that path only (Frame 859876d809): neither a longer name nor a path below it
_K2995_LONGER = ['airline/settings.json.bak', 'airline/settings.jsonx', 'airline/fleet.json/x']


@case('K2995', 'Site, least privilege: the frame\'s guard takes, from the module\'s meta.writes, its own files only — the settings and the fleet of each airline '
      '(airline/ for the default one, airline/<code>/), my log and the two files of « Personnel » — and refuses any other path (the index of the airlines, a logo, '
      'another file, another pilot file)', 'G',
      tags=('website',), designs=('standard',), screens=False, langs4=False,
      rule='Sécurisation and the coordinator (24 Dec 2026): Frame 2d6ee1fea7 takes a pattern with a star (one path segment) in meta.writes; the module declares its '
      'files, never a folder; the guard of a FrameData adapter built from the module\'s own meta')
def k2995(c):
    c.open('website', trigram='XXX', docs=[['device/level.json', {'level': 3}, 'cache']])
    c.until("!!window.FrameData && !!FrameData.adapter", timeout=20000, what='the data layer')
    got = c.js("""async ([mine, not, longer]) => { const { meta } = await import(new URL('../modules/website/meta.js', location.href).href),
        a = FrameData.adapter({ id: 'website-probe', reads: meta.reads, writes: meta.writes }), out = {};
      for (const p of [...mine, ...not, ...longer]) { try { await a.put(p, { schema: 1, probe: true }); out[p] = 'taken' } catch (e) { out[p] = /may not write/.test(String(e?.message)) ? 'refused' : 'other: ' + e?.message } }
      return out }""", [_K2995_MINE, _K2995_NOT, _K2995_LONGER])
    c.eq({p: got.get(p) for p in _K2995_MINE}, {p: 'taken' for p in _K2995_MINE}, 'the module\'s own files are taken', what='mine')
    c.eq({p: got.get(p) for p in _K2995_NOT}, {p: 'refused' for p in _K2995_NOT}, 'every other path is refused by the guard (red before: the whole of airline/ and pilot/)', what='not')
    c.eq({p: got.get(p) for p in _K2995_LONGER}, {p: 'refused' for p in _K2995_LONGER},
         'an exact path is that file only: a longer name or a path below it is refused (red before Frame 859876d809: a prefix by its letters)', what='longer')


# ---------------------------------------------------------------- « Activité » (l'ergonome, 30 déc. 2026, maquette validée)
# INVENTED flights only (reports of the pilot ABC, LFXC -> LFXD, F-XQ12, F-XQ34, F-XQ56), an invented day (14 Jun 2031); one calculation: F.totals
_ACT_DAY = datetime.datetime(2031, 6, 14, 9, 0, tzinfo=datetime.timezone.utc)
_ACT = [('2031-06-12', '08:10', 'F-XQ12', 'BE20', 95), ('2031-06-03', '14:20', 'F-XQ12', 'BE20', 80), ('2031-05-28', '09:00', 'F-XQ34', 'DHC6', 110),
        ('2031-05-21', '07:45', 'F-XQ12', 'BE20', 75), ('2031-05-14', '10:30', 'F-XQ12', 'BE20', 90), ('2031-05-09', '13:05', 'F-XQ56', 'BE20', 85),
        ('2031-05-02', '08:40', 'F-XQ12', 'BE20', 100), ('2031-04-25', '09:15', 'F-XQ34', 'DHC6', 120), ('2031-04-18', '15:00', 'F-XQ12', 'BE20', 70),
        ('2031-04-11', '08:20', 'F-XQ12', 'BE20', 95), ('2031-04-04', '11:10', 'F-XQ34', 'DHC6', 105), ('2031-03-28', '09:30', 'F-XQ12', 'BE20', 90),
        ('2031-03-21', '10:00', 'F-XQ12', 'BE20', 85), ('2031-03-17', '14:45', 'F-XQ56', 'BE20', 80)]
_ACT_SAY = {'fr': 'Surtout sur F-XQ12\u202f: 9 vols sur 14. Ce mois-ci\u202f: 2 vols\u202f; le mois dernier\u202f: 5.',
            'en': 'Mostly on F-XQ12: 9 flights out of 14. This month: 2 flights; last month: 5.',
            'de': 'Meist auf F-XQ12: 9 von 14 Flügen. Diesen Monat: 2 Flüge; letzten Monat: 5.',
            'es': 'Sobre todo en F-XQ12: 9 vuelos de 14. Este mes: 2 vuelos; el mes pasado: 5.'}


def _act_open(c, flights=_ACT, days=365):
    """Mes vols with the reports `flights` ((date, time, registration, type, block minutes)), the period `days`; returns nothing."""
    docs = [['cache/flightlog/view.json', {'days': days, 'find': '', 'noReport': False}, 'cache']]
    for i, (d, t, reg, typ, blk) in enumerate(flights):
        n = f'X-{900 + i}A'
        docs.append([f'cr/reports/{d[:4]}/{n}.json', {'schema': 1, 'updated_at': f'{d}T18:00:00Z', 'by': 'ABC', 'family': 'HEMS',
                     'metadata': {'date': d, 'missionId': n}, 'aircraft': [{'registration': reg, 'type': typ, 'callsign': f'SAMU {31 + i}'}],
                     'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}, 'timeline': {'offBlock': t}, 'statistics': {'blockMinutes': blk}}, 'document'])
    c.page.clock.install(time=_ACT_DAY)
    c.open('flightlog', docs=docs)
    c.until(f"document.querySelectorAll('{_FL} .f-list > [data-key]').length === {min(len(flights), 99)} || {len(flights)} < 2", timeout=15000, what='Mes vols and its flights')
    c.wait(500)


def _act_state(c):
    return c.js(f"""() => {{ const b = document.querySelector('{_FL} [data-activity]'), n = s => (s || '').replace(/[\\s\\u202f\\u00a0]+/g, ' ').trim();
      return {{ shown: !!b, open: !!b?.open, say: n(b?.querySelector('.fl-act-say')?.textContent), heads: [...(b?.querySelectorAll('h3') || [])].map(h => n(h.textContent)),
        rows: [...(b?.querySelectorAll('.fl-act-row') || [])].map(r => [r.dataset.act, n([...r.children].map(x => x.textContent).join(' ')), r.getAttribute('aria-pressed')]),
        tiles: [...document.querySelectorAll('{_FL} .f-tiles b')].map(x => n(x.textContent)), list: document.querySelectorAll('{_FL} .f-list > [data-key]').length,
        chip: n(document.querySelector('{_FL} [data-actchip] .fl-chip')?.textContent),
        pad: b ? (() => {{ const r = b.getBoundingClientRect(), g = document.createRange(), t = b.querySelector('summary > span'), y = b.querySelector('.fl-act-say');
          g.selectNodeContents(t); const top = g.getBoundingClientRect().top - r.top; g.selectNodeContents(y);
          return [Math.round(top), b.open ? 99 : Math.round(r.bottom - g.getBoundingClientRect().bottom)] }})() : null,
        gapChip: (() => {{ const ch = document.querySelector('{_FL} [data-actchip]'), f = document.querySelector('{_FL} .f-list > [data-key]');
          return ch && f ? Math.round(f.getBoundingClientRect().top - ch.getBoundingClientRect().bottom) : null }})(),
        split: /\\d[ \\u202f]+(vols?|flights?|Fl\u00fcge|Fl\u00fcgen|Flug|vuelos?)\\b/u.test([b?.querySelector('.fl-act-say'), ...(b?.querySelectorAll('.fl-act-row .f-num') || [])].map(x => x?.textContent || '').join('|')),
        edges: [...(b?.querySelectorAll('.fl-act-row') || [])].filter(r => r.offsetParent).map(r => {{ const s = r.querySelectorAll('.f-num'), rg = x => {{ const g = document.createRange(); g.selectNodeContents(x); return Math.round(g.getBoundingClientRect().right) }};
          return [rg(s[0]), rg(s[1]), Math.round(r.getBoundingClientRect().right)] }}), types: n(document.querySelector('{_FL} .f-tiles + p.f-muted')?.textContent) }} }}""")


@case('K3466', 'Mes vols, « Activité »: under the tiles, folded, a conclusion the tiles do not say (the aircraft most flown; on 1 year and All, this month and '
      'last month); unfolded, one line per month and per aircraft; hidden under two flights; « Toujours sur … » for a single aircraft', 'G',
      tags=('flightlog',), designs=('standard',), screens=True, langs4=True,
      rule='the ergonomist, 30 Dec 2026 (the mock-up « Activité », the capacities « summarise the flights by period and by fleet » and « follow my activity », '
           'absent from V3; the user, 10 Dec: « qu\'est-ce qui peut aider un pilote à s\'améliorer ? »): one calculation, F.totals (byMonth, byAircraft); red '
           'before: no block; invented reports only')
def k3466(c):
    lang = c.lang
    _act_open(c)
    st = _act_state(c)
    c.eq([st['shown'], st['open'], st['say']], [True, False, norm(_ACT_SAY[lang])], 'folded, its conclusion under its title (red before: no block)', what='folded')
    c.eq(st['tiles'][:2], ['14', '21:20'], 'the tiles do not change', what='tiles')
    c.ok(min(st['pad']) >= 12, st['pad'], 'folded, the title and the sentence keep their distance from the edges of the card (the relay, 30 Dec 2026)')
    c.page.mouse.move(2, 2)
    c.shot(f'K3466_{c.design}_{c.width}_{lang}_replie.png')
    c.tap(f'{_FL} [data-activity] summary')
    c.wait(300)
    st = _act_state(c)
    c.eq([r[0] for r in st['rows']], ['m:2031-06', 'm:2031-05', 'm:2031-04', 'm:2031-03', 'a:F-XQ12', 'a:F-XQ34', 'a:F-XQ56', 't:BE20', 't:DHC6'],
         'by month (the most recent first), then by aircraft (the most flown first), then by type (SOG-1023)', what='rows')
    if lang == 'fr':
        c.eq(st['heads'], ['Heures par mois', 'Par mois', 'Par aéronef', 'Par type'], 'its headings (SOG-1023: the hours by month first)', what='heads')
        c.eq([st['rows'][1][1], st['rows'][4][1]], ['mai 2031 5 7:40', 'F-XQ12 · BE20 9 13:00'],
             'a line: the month or the aircraft, its flights, its hours, under the heading of the columns (SOG-1023, the mock-up)', what='line')
    c.eq(st['split'], False, 'a number and its noun never part (no-break space, the ergonomist, 30 Dec 2026)', what='no-break')
    e = st['edges']
    c.ok(len({x[2] - x[0] for x in e}) == 1 and len({x[2] - x[1] for x in e}) == 1 and e[0][2] - e[0][1] <= 12, e,
         'the flights and the hours end at the same place, the hours at the right edge of the line')
    c.js("() => window.scrollTo(0, 0)")
    c.page.mouse.move(2, 2)
    c.shot(f'K3466_{c.design}_{c.width}_{lang}_deplie.png')
    # 31 days: only the first sentence
    c.page.select_option(f'{_FL} [data-k=days]', '31')
    c.wait(500)
    st = _act_state(c)
    if lang == 'fr':
        c.eq(st['say'], norm('Surtout sur F-XQ12\u202f: 4 vols sur 5.'), '31 days: the aircraft alone (this month and last month only on 1 year and All)', what='31 days')
    c.ok(st['open'], st, 'the block keeps its unfolded state')
    # 7 days: one flight, the block is hidden (the list says it)
    c.page.select_option(f'{_FL} [data-k=days]', '7')
    c.wait(500)
    c.eq(_act_state(c)['shown'], False, 'under two flights the block is hidden', what='7 days')
    # a single aircraft
    c.page.select_option(f'{_FL} [data-k=days]', '365')
    c.page.fill(f'{_FL} [data-k=find]', 'F-XQ12')
    c.page.press(f'{_FL} [data-k=find]', 'Tab')
    c.wait(600)
    if lang == 'fr':
        c.eq(_act_state(c)['say'], norm('Toujours sur F-XQ12. Ce mois-ci\u202f: 2 vols\u202f; le mois dernier\u202f: 3.'), 'one aircraft: « Toujours sur … »', what='only')
    c.check_errors()


@case('K3467', 'Mes vols, « Activité »: a tap on a line limits the list of flights below (its chip « F-XQ34 ✕ » above the list, the page scrolled just enough '
      'to show it with the first flight); the tiles and the block keep following the period and the search; another line replaces it, the same line '
      'or the chip removes it; the block never folds by itself', 'G', tags=('flightlog',), designs=('standard',), screens=True,
      rule='the ergonomist, 30 Dec 2026 (the mock-up, points 3 and 4): one filter of the activity at a time, the list only; red before: no block; invented reports only')
def k3467(c):
    _act_open(c)
    c.tap(f'{_FL} [data-activity] summary')
    c.wait(300)
    c.tap(f'{_FL} [data-act="a:F-XQ34"]')
    c.wait(500)
    st = _act_state(c)
    c.eq([st['list'], st['chip'], st['tiles'][:2], st['open']], [3, 'F-XQ34 ✕', ['14', '21:20'], True],
         'the list keeps the 3 flights of F-XQ34, its chip above it; the tiles and the block unchanged; the block stays unfolded (red before: no block)', what='aircraft')
    c.ok(any(r[0] == 'a:F-XQ34' and r[2] == 'true' for r in st['rows']), st['rows'], 'its line is pressed')
    c.ok((st['gapChip'] or 0) >= 8, st['gapChip'], 'the chip keeps the space between blocks before the first flight (the relay, 30 Dec 2026)')
    seen = c.js(f"""() => {{ const ch = document.querySelector('{_FL} [data-actchip]').getBoundingClientRect(), f = document.querySelector('{_FL} .f-list > [data-key]').getBoundingClientRect(),
      bar = document.querySelector('.f-tabbar')?.getBoundingClientRect(), lo = bar && bar.height ? Math.min(innerHeight, bar.top) : innerHeight;
      return ch.top >= 0 && f.bottom <= lo + 1 }}""")
    c.ok(seen, None, 'the chip and the first flight are in view after the tap')
    c.page.mouse.move(2, 2)
    c.shot(f'K3467_{c.design}_{c.width}_ligne.png')
    c.tap(f'{_FL} [data-act="m:2031-05"]')
    c.wait(500)
    st = _act_state(c)
    c.eq([st['list'], st['chip']], [5, 'mai 2031 ✕'], 'another line replaces the filter: the 5 flights of May', what='month')
    c.tap(f'{_FL} [data-act="m:2031-05"]')
    c.wait(400)
    c.eq([_act_state(c)['list'], _act_state(c)['chip']], [14, ''], 'the same line again removes it', what='again')
    c.tap(f'{_FL} [data-act="a:F-XQ56"]')
    c.wait(400)
    c.tap(f'{_FL} [data-actchip] .fl-chip')
    c.wait(400)
    c.eq([_act_state(c)['list'], _act_state(c)['chip']], [14, ''], 'the chip removes it', what='chip')
    c.check_errors()


@case('K3468', 'Mes vols, « Activité »: on All, flights over more than 12 months are listed by year; months without a flight are never listed; this month and last '
      'month both empty: « Dernier vol : avril 2031. »', 'G', tags=('flightlog',), designs=('standard',), screens=False,
      rule='the ergonomist, 30 Dec 2026 (the mock-up, points 1 and 6); red before: no block; invented reports only')
def k3468(c):
    old = [('2031-04-25', '09:15', 'F-XQ34', 'DHC6', 120), ('2031-04-11', '08:20', 'F-XQ12', 'BE20', 95), ('2030-02-10', '10:00', 'F-XQ12', 'BE20', 60),
           ('2029-11-05', '11:00', 'F-XQ56', 'BE20', 70)]
    _act_open(c, old, days=0)
    c.tap(f'{_FL} [data-activity] summary')
    c.wait(300)
    st = _act_state(c)
    c.eq([st['say'], st['heads'][1], [r[0] for r in st['rows'] if r[0][:2] in ('m:', 'y:')]],
         [norm('Surtout sur F-XQ12\u202f: 2 vols sur 4. Dernier vol\u202f: avril 2031.'), 'Par année', ['y:2031', 'y:2030', 'y:2029']],
         'All over 19 months: by year; the two months empty: the month of the last flight (red before: no block)', what='all')
    c.page.select_option(f'{_FL} [data-k=days]', '365')
    c.wait(500)
    st = _act_state(c)
    c.eq([r[0] for r in st['rows'] if r[0][:2] in ('m:', 'y:')], ['m:2031-04'], '1 year: the months with a flight only', what='months')
    c.check_errors()


# ---------------------------------------------------------------- SOG-1023 : « Activité » étendu (maquette validée le 1er janv. 2027, ses six changements)
# INVENTED flights (_ACT, at their UTC hour) and an INVENTED landing file (the V2 rich format, its times those of the WORKSTATION): three
# exercises of F-XQ12 (5, 4 and 3 touches before the full stop), three single landings; the calculation is BUGS' (modules/stats/activity.js)
_ACT_TOUCH = [('2031-06-12T09:10', 'BE20'), ('2031-06-12T09:17', 'BE20'), ('2031-06-12T09:24', 'BE20'), ('2031-06-12T09:31', 'BE20'),
              ('2031-06-12T09:38', 'BE20'), ('2031-06-12T09:45', 'BE20'), ('2031-06-03T15:35', 'BE20'), ('2031-05-28T10:45', 'DHC6'),
              ('2031-05-21T08:30', 'BE20'), ('2031-05-21T08:37', 'BE20'), ('2031-05-21T08:44', 'BE20'), ('2031-05-21T08:51', 'BE20'),
              ('2031-05-21T08:58', 'BE20'), ('2031-05-09T14:25', 'BE20'), ('2031-04-18T15:40', 'BE20'), ('2031-04-18T15:47', 'BE20'),
              ('2031-04-18T15:54', 'BE20'), ('2031-04-18T16:01', 'BE20')]
_ACT_SAY_EX = {'fr': '3 exercices\u202f: 12 touchers.', 'en': '3 exercises: 12 touches.', 'de': '3 Übungen: 12 Aufsetzer.', 'es': '3 ejercicios: 12 tomas.'}


def _act_csv(touches=_ACT_TOUCH):
    H = 'Timestamp,Aircraft,Class,Score,Rating,TouchdownFPM,PeakG,FloatSeconds,NoseRateDegSec,Flare,PitchDeg,BankDeg,GroundspeedKts,Source,EstimatedFields'
    loc = lambda iso: datetime.datetime.fromisoformat(iso + ':00+00:00').astimezone().strftime('%Y-%m-%d %H:%M:%S')
    return chr(10).join([H] + [','.join(str(x) for x in (loc(t), k, 'GA', 80, 'GOOD', -200, 1.3, 2.5, 3.1, 'Good flare', 3, 1, 90, 'CSV+LOG', ''))
                               for t, k in touches])


def _act_utc_open(c, flights=_ACT, days=365, land=True, utc=True, shown=None):
    """Mes vols with `flights` at their UTC hour (without any time: `utc` false, or a sixth element False), the landing file chosen by hand when `land`."""
    docs = [['cache/flightlog/view.json', {'days': days, 'find': '', 'noReport': False}, 'cache']]
    for i, (d, t, reg, typ, blk, *zone) in enumerate(flights):
        n = f'X-{900 + i}A'
        docs.append([f'cr/reports/{d[:4]}/{n}.json', {'schema': 1, 'updated_at': f'{d}T18:00:00Z', 'by': 'ABC', 'family': 'HEMS',
                     'metadata': {'date': d, 'missionId': n}, 'aircraft': [{'registration': reg, 'type': typ, 'callsign': f'SAMU {31 + i}'}],
                     'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}, 'timeline': {'tz': 'Z', 'offBlock': t} if (zone or [utc])[0] else {},
                     'statistics': {'blockMinutes': blk}}, 'document'])
    c.page.clock.install(time=_ACT_DAY)
    c.open('flightlog', docs=docs)
    c.until(f"document.querySelectorAll('{_FL} .f-list > [data-key]').length === {shown or len(flights)}", timeout=15000, what='Mes vols and its flights')
    if land is True:
        land = _act_csv()
    if land:
        c.page.set_input_files(f'{_FL} input[data-landfile]', files=[{'name': 'landings.csv', 'mimeType': 'text/csv', 'buffer': land.encode('utf-8')}])
    c.wait(600)


def _act_more(c):
    return c.js(f"""() => {{ const b = document.querySelector('{_FL} [data-activity]'), n = s => (s || '').replace(/[\\s\\u202f\\u00a0]+/g, ' ').trim(), q = s => b?.querySelector(s);
      return {{ hd: [...(b?.querySelectorAll('.fl-act-hd') || [])].map(h => n([...h.children].map(x => x.textContent).join(' '))),
        cells: [...(b?.querySelectorAll('.fl-act-row') || [])].map(r => [r.dataset.act, r.querySelectorAll('.f-num').length, n(r.querySelectorAll('.f-num')[2]?.textContent)]),
        bars: [...(b?.querySelectorAll('.fl-act-bar') || [])].map(x => [n(x.querySelector('.fl-act-m')?.textContent), x.querySelector('.fl-act-v') ? n(x.querySelector('.fl-act-v').textContent) : null,
          Math.round(x.querySelector('.fl-act-b').getBoundingClientRect().height), x.classList.contains('fl-act-cur')]),
        lead: n(q('[data-actbars] .fl-act-lead')?.textContent), chart: q('.fl-act-chart')?.getAttribute('aria-label') || '',
        exSay: n(q('[data-actex] .fl-act-lead')?.textContent), ex: [...(b?.querySelectorAll('.fl-act-ex') || [])].map(x => [...x.children].map(y => n(y.textContent))),
        exLabel: q('.fl-act-ex')?.getAttribute('aria-label') || '', foot: n(q('.fl-act-foot')?.textContent), unread: n(q('[data-actunread]')?.textContent),
        text: n(b?.textContent), types: !!document.querySelector('{_FL} .f-tiles + p.f-muted'),
        over: [...(b?.querySelectorAll('.fl-act-row, .fl-act-ex, .fl-act-chart, .fl-act-m') || [])].filter(x => x.offsetParent && x.scrollWidth > x.clientWidth + 1).length }} }}""")


_K3811_READ = r"""async () => {
  const M = await import('/modules/flightlog/model.js');
  const of = (st, tl = {}) => M.fromReport({ metadata: { date: '2031-05-02' }, aircraft: [{ registration: 'F-XQ12' }], timeline: tl, statistics: st }).block;
  const trap = { toString: 1 };
  const list = [of({ blockMinutes: trap }), of({ blockMinutes: trap, flightMinutes: 50 }), of({ blockMinutes: '95' }), of({ blockMinutes: -5, flightMinutes: 40 }),
    of({ blockMinutes: 'x', flightMinutes: [1] }, { offBlock: '08:00', onBlock: '09:10' }), of({ blockMinutes: Infinity }), of({ blockMinutes: 30 })];
  let tot = null, err = '';
  try { tot = M.totals(list.map(block => ({ block }))).blockMinutes } catch (e) { err = String(e) }
  return { list, tot, err };
}"""


@case('K3811', 'Mes vols: the block minutes of a report are a finite number or nothing — a trapped field (an object, a text, a negative) never reaches the totals, '
      'and the next candidate is taken (flight minutes, then the hours)', 'K', tags=('flightlog', 'security'), screens=False, designs=('standard',), night=False,
      rule='Sécurisation, 2 Jan 2027: « statistics.blockMinutes: {"toString":1} fait lever F.totals, donc tout Mes vols » (already there on 270b232be8); red before: '
           'totals raise, and « 95 » is added as a text; invented reports only')
def k3811(c):
    c.open('flightlog', docs=[['cr/reports/2031/X-900A.json', {'schema': 1, 'updated_at': '2031-05-02T18:00:00Z', 'by': 'ABC', 'family': 'HEMS',
           'metadata': {'date': '2031-05-02', 'missionId': 'X-900A'}, 'aircraft': [{'registration': 'F-XQ12', 'type': 'BE20'}],
           'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}, 'timeline': {'tz': 'Z', 'offBlock': '08:00'},
           'statistics': {'blockMinutes': {'toString': 1}, 'flightMinutes': 50}}, 'document']])
    r = c.js(_K3811_READ)
    c.eq(r['list'], [None, 50, 95, 40, 70, None, 30], 'each trapped field is dropped, the next valid candidate is taken', what='block')
    c.eq([r['tot'], r['err']], [285, ''], 'the totals add numbers and never raise (red before: they raised)', what='totals')
    c.until(f"document.querySelectorAll('{_FL} .f-list > [data-key]').length === 1", timeout=15000, what='Mes vols shows the trapped report')
    c.eq(c.js(f"() => (document.querySelector('{_FL} .f-tiles > div:nth-child(2) b') || {{}}).textContent || ''"), '0:50',
         'the hours tile counts the flight minutes of the trapped report', what='tile')
    c.check_errors()


@case('K3798', 'Mes vols, « Activité » (SOG-1023): the touches are found in the landing files; folded, « 3 exercices : 12 touchers » after the aircraft most '
      'flown; unfolded, a column « touchers » under a heading (vols, heures, touchers) that counts only the touches, never the full stop, and is silent on zero',
      'G', tags=('flightlog',), designs=('standard',), screens=True, langs4=True,
      rule='the ergonomist, 1 Jan 2027 (the mock-up validated with six changes, change 1: « le dernier est un complet, l\'ensemble constitue un exercice », '
           'the user, 10 Dec); red before: no column; invented reports and landing file only')
def k3798(c):
    lang = c.lang
    _act_utc_open(c)
    st = _act_state(c)
    want = _ACT_SAY[lang].replace('. ', '. ' + _ACT_SAY_EX[lang] + ' ', 1)
    c.eq(st['say'], norm(want), 'folded: the exercises and their touches after the aircraft most flown (red before: no exercise)', what='folded')
    c.page.mouse.move(2, 2)
    c.shot(f'K3798_{c.design}_{c.width}_{lang}_replie.png')
    c.tap(f'{_FL} [data-activity] summary')
    c.wait(300)
    m = _act_more(c)
    c.eq(len(m['hd']), 3, 'one heading per list: by month, by aircraft, by type', what='headings')
    if lang == 'fr':
        c.eq(m['hd'][0], 'vols heures touchers', 'the heading of the columns (the mock-up)', what='heading')
    c.eq([[r[0], r[1], r[2]] for r in m['cells']],
         [['m:2031-06', 3, '5'], ['m:2031-05', 3, '4'], ['m:2031-04', 3, '3'], ['m:2031-03', 3, ''], ['a:F-XQ12', 3, '12'], ['a:F-XQ34', 3, ''],
          ['a:F-XQ56', 3, ''], ['t:BE20', 3, '12'], ['t:DHC6', 3, '']],
         'the touches only (5 + 4 + 3, the full stops and the single landings never counted), an empty cell for none (red before: two columns)', what='touches')
    c.eq(m['over'], 0, 'no line goes out of its place', what='overflow')
    c.js("() => window.scrollTo(0, 0)")
    c.page.mouse.move(2, 2)
    c.shot(f'K3798_{c.design}_{c.width}_{lang}_deplie.png')
    if c.width == 1280:  # the ergonomist, 2 Jan 2027 (the condition for v3): the capture at 1440, written by the case
        c.page.set_viewport_size({'width': 1440, 'height': 900})
        c.settle()
        c.js("() => window.scrollTo(0, 0)")
        c.page.mouse.move(2, 2)
        c.shot(f'K3798_{c.design}_1440_{lang}_deplie.png')
    c.check_errors()


@case('K3799', 'Mes vols, « Activité » (SOG-1023): « Par type » replaces the line « Types : … » under the tiles (one place); a type line limits the list of '
      'flights like the other lines', 'G', tags=('flightlog',), designs=('standard',), screens=False,
      rule='the ergonomist, 1 Jan 2027 (change 2: « une seule place, et les heures par type sont ce qu\'un pilote cite »); red before: the line « Types » '
           'and no « Par type »; invented reports only')
def k3799(c):
    _act_open(c)
    c.tap(f'{_FL} [data-activity] summary')
    c.wait(300)
    st, m = _act_state(c), _act_more(c)
    c.eq([m['types'], 'Par type' in st['heads']], [False, True], 'no line « Types » under the tiles; « Par type » in the block (red before: the line)', what='one place')
    c.eq([r[1] for r in st['rows'] if r[0].startswith('t:')], ['BE20 11 15:45', 'DHC6 3 5:35'], 'a type: its flights and its hours', what='types')
    c.tap(f'{_FL} [data-act="t:DHC6"]')
    c.wait(500)
    st = _act_state(c)
    c.eq([st['list'], st['chip']], [3, 'DHC6 ✕'], 'a type line limits the list to its 3 flights, its chip above it', what='filter')
    c.check_errors()


@case('K3800', 'Mes vols, « Activité » (SOG-1023): on 1 year and All, « Heures par mois »: a sentence before the bars (the month most flown, the month '
      'under way), then the bars up to this month, twelve at most, months without a flight at zero, this month hatched; beyond six bars no value above '
      'them, and « Les douze derniers mois. » when older flights are left out; none on 31 days', 'G', tags=('flightlog',), designs=('standard',), screens=True,
      rule='the ergonomist, 1 Jan 2027 (change 3; her rule: a sentence of conclusion before any curve, no extra tab on the phone); red before: no bars; '
           'invented reports only')
def k3800(c):
    old = [('2030-09-03', '10:00', 'F-XQ12', 'BE20', 60), ('2029-11-05', '11:00', 'F-XQ56', 'BE20', 70)]
    _act_utc_open(c, _ACT + old, land=None, shown=15)
    c.tap(f'{_FL} [data-activity] summary')
    c.wait(300)
    m = _act_more(c)
    c.eq(m['lead'], norm('Mai est le mois le plus volé\u202f: 7:40 en 5\u00a0vols. Juin est en cours.'), 'its sentence before the bars (red before: no bars)', what='sentence')
    c.eq([[b[0], b[1], b[3]] for b in m['bars']][:2] + [[b[0], b[1], b[3]] for b in m['bars']][-3:],
         [['S', None, False], ['O', None, False], ['A', None, False], ['M', None, False], ['J', None, True]],
         '1 year: ten bars, September to this month, the months without a flight at zero, beyond six no value above them and the month in one letter, '
         'this month hatched', what='ten bars')
    c.eq([len(m['bars']), m['bars'][1][2], m['bars'][-2][2]], [10, 1, 90], 'an empty month keeps a line at zero, the month most flown the tallest', what='heights')
    c.eq(m['chart'], 'Heures par mois, de septembre 2030 à juin 2031', 'the chart is named for the screen reader', what='label')
    c.eq(m['over'], 0, 'the bars keep their place', what='overflow')
    c.js("() => window.scrollTo(0, 0)")
    c.page.mouse.move(2, 2)
    c.shot(f'K3800_{c.design}_{c.width}_10mois.png')
    c.page.select_option(f'{_FL} [data-k=days]', '0')
    c.wait(500)
    m = _act_more(c)
    c.eq([m['lead'], len(m['bars']), m['bars'][0][0]], [norm('Les douze derniers mois. Mai est le mois le plus volé\u202f: 7:40 en 5\u00a0vols. Juin est en cours.'), 12, 'J'],
         'All over 20 months: twelve bars, July to June, and the sentence says so', what='twelve')
    c.page.fill(f'{_FL} [data-k=find]', 'F-XQ34')
    c.page.press(f'{_FL} [data-k=find]', 'Tab')
    c.page.select_option(f'{_FL} [data-k=days]', '365')
    c.wait(600)
    m = _act_more(c)
    c.eq([m['lead'], [[b[0], b[1]] for b in m['bars']], [b[2] for b in m['bars']]],
         [norm('Avril est le mois le plus volé\u202f: 3:45 en 2\u00a0vols. Juin est en cours.'), [['avr.', '3:45'], ['mai', '1:50'], ['juin', '']], [90, 44, 1]],
         'three bars: a value above each, the short month', what='three bars')
    c.page.mouse.move(2, 2)
    c.shot(f'K3800_{c.design}_{c.width}_3mois.png')
    c.page.select_option(f'{_FL} [data-k=days]', '31')
    c.wait(500)
    c.eq(_act_more(c)['bars'], [], '31 days: no bars', what='31 days')
    c.check_errors()


@case('K3801', 'Mes vols, « Activité » (SOG-1023): « Exercices », a sentence then one line per exercise (the most recent first: its day, its aircraft, '
      '« 5 touchers et un complet ») with a chevron, for it leads elsewhere: a tap opens the debriefing of its flight; the note under the block names the '
      'source as the debriefing does, no verb beside the name', 'G', tags=('flightlog',), designs=('standard',), screens=True,
      rule='the ergonomist, 1 Jan 2027 (changes 4 and 5: the lines of months and aircraft limit the list, the exercise lines lead elsewhere: two effects, '
           'so a sign); red before: no exercise; invented reports and landing file only')
def k3801(c):
    _act_utc_open(c)
    c.tap(f'{_FL} [data-activity] summary')
    c.wait(300)
    m = _act_more(c)
    c.eq(m['exSay'], norm('3 exercices\u202f: 12 touchers. Tous sur F-XQ12.'), 'its sentence (red before: no exercise)', what='sentence')
    c.eq(m['ex'], [['12 juin', '5 touchers et un complet', '›'], ['21 mai', '4 touchers et un complet', '›'], ['18 avril', '3 touchers et un complet', '›']],
         'one line per exercise, the most recent first, a chevron; all on F-XQ12: the sentence names it, no column of aircraft', what='lines')
    c.eq(c.js(f"() => [...document.querySelectorAll('{_FL} .fl-act-ex > span:nth-last-child(2)')].map(x => Math.round(x.getBoundingClientRect().height / parseFloat(getComputedStyle(x).lineHeight)))"),
         [1, 1, 1], 'each on one line at 390 as at 1280', what='one line')
    c.eq(norm(m['exLabel']), norm('12 juin, F-XQ12\u202f: débriefing du vol'), 'its name says where it leads', what='name')
    c.eq(m['foot'], norm('Touchers retrouvés par l’heure et l’aéronef.'), 'the note of the debriefing, word for word', what='note')
    c.ok('ouvre le débriefing' not in m['text'], m['text'], 'no « Toucher un exercice ouvre le débriefing de son vol » (change 5)')
    c.page.mouse.move(2, 2)
    c.js(f"() => document.querySelector('{_FL} [data-actex]').scrollIntoView({{block: 'center'}})")
    c.shot(f'K3801_{c.design}_{c.width}_exercices.png')
    c.tap(f'{_FL} .fl-act-ex')
    c.until(f"!!document.querySelector('{_FL} [data-debrief]')", timeout=5000, what='the debriefing of the flight')
    c.eq(norm(c.text(f'{_FL} [data-dbland] h2')), 'Exercice : 5 touchers et un complet', 'the debriefing of the flight of 12 June', what='debriefing')
    c.check_errors()


@case('K3802', 'Mes vols, « Activité » (SOG-1023): without any landing file on the device, neither a column « touchers » nor « Exercices » nor a note; '
      'landings that cannot be read are said in ONE line (a file unreadable, flights without a UTC time), never a silence', 'G',
      tags=('flightlog',), designs=('standard',), screens=False,
      rule='the ergonomist, 1 Jan 2027 (change 6: « jamais un silence sur un échec »); red before: no line; invented reports and files only')
def k3802(c):
    _act_utc_open(c, _ACT + [('2031-06-10', '10:00', 'F-XQ56', 'BE20', 60, False), ('2031-06-08', '10:00', 'F-XQ56', 'BE20', 60, False)], land=None)
    c.tap(f'{_FL} [data-activity] summary')
    c.wait(300)
    m = _act_more(c)
    c.eq([m['hd'][0] if m['hd'] else '', m['cells'][0][1], m['ex'], m['foot'], m['unread']], ['vols heures', 2, [], '', ''],
         'no landing file: two columns, no exercise, no note, no line (two flights without a UTC time say nothing then)', what='none')
    c.page.set_input_files(f'{_FL} input[data-landfile]', files=[{'name': 'broken.csv', 'mimeType': 'text/csv', 'buffer': b'Timestamp,Aircraft\n"2031-06-12'}])
    c.wait(600)
    c.eq(_act_more(c)['unread'], norm('1\u00a0fichier d’atterrissage illisible\u202f: leurs touchers ne sont pas comptés.'),
         'an unreadable file: one line (red before: none)', what='unreadable')
    c.page.set_input_files(f'{_FL} input[data-landfile]', files=[{'name': 'landings.csv', 'mimeType': 'text/csv', 'buffer': _act_csv().encode('utf-8')}])
    c.wait(600)
    m = _act_more(c)
    c.eq([m['unread'], len(m['ex'])], [norm('1\u00a0fichier d’atterrissage illisible et 2\u00a0vols sans heure UTC\u202f: leurs touchers ne sont pas comptés.'), 3],
         'a file read too: still ONE line, the flights without a UTC time added to it', what='one line')
    c.check_errors()



# ---------------------------------------------------------------- SOG-0869: « Phases et carburant » in the debriefing (invented flight LFXC → LFXD)
def _ph_track():
    """A kept track (measured.track, stats/tracks.js keepTrack's shape): LFXC → LFXD, a climb to 9 500 ft, a cruise, a descent."""
    pts, n = [], 40
    for i in range(n):
        x = i / (n - 1)
        alt = 400 + int(9100 * min(1, x / 0.2, (1 - x) / 0.25))
        pts.append([round(46.40 + 0.95 * x, 4), round(-0.70 + 1.10 * x, 4), alt])
    return [pts]


_PH_MEASURED = {'source': 'fpm', 'flightId': 'ph1', 'registration': 'F-XQPH', 'startUtc': '2031-06-10T08:00:00Z', 'endUtc': '2031-06-10T09:47:00Z',
                'fuelKg': 298.0, 'fuelUnknownMin': 3, 'minutes': 107, 'cruise': {'rpm': 1700, 'altFt': 9500, 'flowKgH': 178.0},
                'phases': {'TAXI': {'minutes': 6, 'fuelKg': 7.0, 'unknownMin': 0}, 'TAKEOFF': {'minutes': 1, 'fuelKg': 3.0, 'unknownMin': 0},
                           'CLIMB': {'minutes': 14, 'fuelKg': 48.0, 'unknownMin': 0}, 'CRUISE': {'minutes': 58, 'fuelKg': 172.0, 'unknownMin': 3},
                           'DESCENT': {'minutes': 17, 'fuelKg': 38.0, 'unknownMin': 0}, 'APPROACH': {'minutes': 9, 'fuelKg': 24.0, 'unknownMin': 0},
                           'LANDING': {'minutes': 2, 'fuelKg': 4.0, 'unknownMin': 0}, 'PARKED': {'minutes': 4, 'fuelKg': 2.0},
                           'GROUND': {'minutes': 0, 'fuelKg': 0.0}},
                'track': _ph_track()}


def _ph_report(mid, measured):
    return {'schema': 1, 'metadata': {'date': '2031-06-10', 'missionId': mid}, 'family': 'TRAINING',
            'aircraft': [{'callsign': mid, 'type': 'PC12', 'registration': 'F-XQPH'}], 'timeline': {'tz': 'Z', 'offBlock': '08:00', 'onBlock': '09:47'},
            'navigation': {'dep': 'LFXC', 'arr': 'LFXD'}, 'measured': measured}


_PH_READ = r"""() => { const s = document.querySelector('[data-module=flightlog] [data-dbphases]'), t = e => (e?.textContent || '').replace(/[\s\u00a0\u202f]+/g, ' ').trim();
  if (!s) return null;
  const fold = s.querySelector('details[data-fold=dbphases]');
  return { title: t(s.querySelector('h3')), band: [...s.querySelectorAll('[data-dbband] > span')].map(t),
    rows: [...s.querySelectorAll('[data-dbphtable] tbody tr')].map(r => [...r.cells].map(t)), gap: t(s.querySelector('[data-dbphgap]')),
    folded: fold ? !fold.open : null, prof: !!s.querySelector('[data-dbprof]'),
    order: [...s.children].map(e => e.matches('h3') ? 'title' : e.matches('[data-dbband]') ? 'band' : e.matches('details,table') ? 'table'
      : e.matches('[data-dbprofbox]') ? 'profile:' + t(e.querySelector('p')) : e.matches('p') ? 'say:' + t(e) : e.tagName),
    tableW: Math.round(s.querySelector('[data-dbphtable]').getBoundingClientRect().width), boxW: Math.round(s.getBoundingClientRect().width),
    under: !!s.closest('[data-dbfuel]') && s.previousElementSibling?.matches('dl') } }"""


def _ph_open(c, cs):
    view = c.js(f"() => document.querySelector('{_FL} select[data-k=days]').value")
    if view != '0':
        c.js(f"() => {{ const s = document.querySelector('{_FL} select[data-k=days]'); s.value = '0'; s.dispatchEvent(new Event('change', {{bubbles: true}})) }}")
    _db_open_row(c, cs)
    c.tap(f'{_FL} .fl-detail [data-do=debrief]')
    c.until(f"!!document.querySelector('{_FL} [data-debrief]')", timeout=8000, what='the debriefing')


@case('K3550', 'Mes vols, SOG-0869 (the ergonomist, 30 Dec 2026; mock-up on the real screen): in the Debriefing of a flight, under its fuel line, a '
      'section « Phases et carburant » from the report\'s kept measures alone — the band of the phases (their times), the altitude profile of the kept '
      'track (the drawing of the tracks of Mes vols), the table Phase · Durée · Carburant folded on a phone beyond four lines, « au moins » on a phase with '
      'minutes without a flow and the cause said by « Brûlé » alone; « Autres phases » when the total keeps fuel outside the seven; the profile LAST under its label; a phase of zero minute is no line; a report kept before '
      'this lot (no phases): no section', 'K', tags=('flightlog',), designs=('standard',), screens=True, night=False,
      rule='invented report LFXC → LFXD, PC12 F-XQPH; nothing of the workstation')
def k3550(c):
    if c.lang != 'fr':
        return
    old = {k: v for k, v in _PH_MEASURED.items() if k not in ('phases', 'track')}
    docs = [['cr/reports/2031/2031-06-10_XQPH1.json', _ph_report('XQPH1', _PH_MEASURED), 'document'],
            ['cr/reports/2031/2031-06-09_XQPH0.json', dict(_ph_report('XQPH0', old), metadata={'date': '2031-06-09', 'missionId': 'XQPH0'}), 'document']]
    c.open('flightlog', docs=docs)
    _ph_open(c, 'XQPH1')
    c.until(f"!!document.querySelector('{_FL} [data-dbphases]')", what='the section « Phases et carburant »')
    c.wait(1200)
    r = c.js(_PH_READ)
    rows = [['Roulage', '6 min', '7 kg'], ['Décollage', '1 min', '3 kg'], ['Montée', '14 min', '48 kg'], ['Croisière', '58 min', 'au moins 172 kg'],
            ['Descente', '17 min', '38 kg'], ['Approche', '9 min', '24 kg'], ['Atterrissage', '2 min', '4 kg'], ['Autres phases', '', '2 kg']]
    c.eq([r['title'], r['band'], r['rows'], r['gap'], r['under'], r['order']],
         ['Phases et carburant', ['Roul.6 min', 'Déc.1 min', 'Mont.14 min', 'Croi.58 min', 'Desc.17 min', 'Appr.9 min', 'Att.2 min'], rows, '', True,
          ['title', 'band', 'say:Phases : celles du fichier de mesures.', 'table', 'profile:Altitude le long du trajet']],
         'the seven phases in the order of the flight (GROUND at 0 min: no line, no box); the 2 kg of PARKED in « Autres phases », the table makes the '
         'total (298 kg); « au moins » on the cruise alone, the cause said by « Brûlé » only; the profile LAST under its label (the ergonomist)', what='section')
    burnt = c.js(f"() => document.querySelector('{_FL} [data-dbkg]')?.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim()")
    c.ok('3 min sans débit connu' in (burnt or ''), burnt, 'the cause in the line « Brûlé »')
    c.ok(r['prof'], r, 'the profile drawn (the canvas kept)')
    if c.width >= 980:
        c.ok(r['tableW'] < r['boxW'] * 0.75, r, 'wide screen: the table does not stretch over the whole card')
    c.eq(r['folded'], True if c.width < 980 else None, 'seven lines: folded on a phone, no fold on a wide screen (the table shown)', what='fold')
    if c.width in (390, 1280):
        c.page.locator(f'{_FL} [data-dbfuel]').scroll_into_view_if_needed()
        c.shot(f'K3550_phases_{c.width}.png')
        if c.width == 390:
            c.tap(f'{_FL} details[data-fold=dbphases] > summary')
            c.wait(300)
            c.page.locator(f'{_FL} [data-dbprofbox]').scroll_into_view_if_needed()
            c.shot('K3550_phases_tableau_390.png')
    c.check_errors()
    # a report kept before this lot: its fuel says what it said, no section
    c.tap(f'{_FL} [data-do=dbback]')
    _ph_open(c, 'XQPH0')
    c.eq(c.count(f'{_FL} [data-dbphases]'), 0, 'no phases kept: no section, nothing empty', what='old report')
    c.check_errors()


# K2851: the bench's clock runs from an invented day (12 June 2027, 10:00 UTC), never frozen, so the period of the list
# (one year by default) holds the invented flights whatever the real day.
def _k285_clock(c):
    import datetime
    c.page.clock.install(time=datetime.datetime(2027, 6, 12, 10, 0, 0, tzinfo=datetime.timezone.utc))
    c.page.clock.resume()


def _k285_cr(date, mid, typ, dep='LFXC', arr='LFXD', cs='XXX123', tl=None, utc=''):
    meta = {'date': date, 'missionId': mid, **({'timeUtc': utc} if utc else {})}
    return [f'cr/reports/{date[:4]}/{date}_{mid}.json',
            {'metadata': meta, 'family': 'AIRLIFT', 'aircraft': [{'callsign': cs, 'type': typ, 'registration': 'F-GXXX'}],
             'timeline': tl or {}, 'navigation': {'dep': dep, 'arr': arr}}, 'document']


# K2851: each flight row says its departure in UTC under the day in words (« 09:30Z ») when the row knows
# it in UTC — a report with UTC times, or with the UTC time of its plan —, and nothing when it does not (a report without times,
# a website-log line whose hour has no known zone); the long callsign of the first row stays whole at 390.
@case('K2851', 'Mes vols: the departure time in UTC on each flight row that knows it, nothing on the others; a long callsign stays whole', 'K',
      tags=('flightlog',), designs=('standard',), langs4=False,
      rule='ergonomist 23/12: two flights of one day are told apart by their hour; a time is never invented')
def k2851(c):
    _k285_clock(c)
    docs = [_k285_cr('2027-06-11', 'XC1', 'XTA1', cs='XXXLONG 4321', tl={'tz': 'Z', 'offBlock': '09:30', 'onBlock': '11:00'}),
            _k285_cr('2027-06-10', 'XC2', 'XTA1', cs='XXX124'),
            _k285_cr('2027-06-09', 'XC3', 'XTA1', cs='XXX125', utc='07:15'),
            ['pilot/ABC/site_log.json', {'entries': [{'date': '2027-06-08', 'time': '18:00', 'callsign': 'XXX126', 'registration': 'F-GXXX',
                                                     'dep': 'LFXD', 'arr': 'LFXC', 'durationMin': 50}]}, 'document']]
    c.open('flightlog', docs=docs)
    c.until("!!document.querySelector('[data-module=flightlog] .f-item')", timeout=10000, what='the list')
    c.wait(800)
    w = c.js("window.innerWidth")
    c.shot(f'K2851_rows_{w}.png')
    c.eq(c.count('[data-module=flightlog] .f-item'), 4, 'four flights', what='lines of the list')
    first = c.js("[...document.querySelectorAll('[data-module=flightlog] .f-item')].map(b => b.firstElementChild.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim())")
    want = ['11 juin 09:30Z', '10 juin', '9 juin 07:15Z', '8 juin']
    c.eq(first, want, 'UTC departure on the rows that know it (UTC times, UTC time of the plan); the date alone on the others', what='first cell of each row')
    # the callsign of the first row is laid out whole inside its cell: its last letter ends before the cell's edge (an ellipsis would
    # cover the end of a text that overflows: one em is kept for it)
    cut = c.js("""() => { const b = document.querySelector('[data-module=flightlog] .f-item');
      const cell = [...b.children].find(e => e.textContent.includes('XXXLONG 4321')); if (!cell) return 'no cell';
      const walk = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT); let n; while ((n = walk.nextNode()) && !n.data.includes('XXXLONG 4321'));
      if (!n) return 'no text'; const r = document.createRange(), i = n.data.indexOf('XXXLONG 4321'); r.setStart(n, i); r.setEnd(n, i + 12);
      const em = parseFloat(getComputedStyle(cell).fontSize), over = cell.scrollWidth > cell.clientWidth + 1;
      return r.getBoundingClientRect().right <= cell.getBoundingClientRect().right - (over ? em : 0) + 0.5 }""")
    c.eq(cut, True, 'the long callsign XXXLONG 4321 is whole on its row', what='callsign not cut')
    c.eq(c.js("document.documentElement.scrollWidth <= window.innerWidth"), True, 'no horizontal scroll', what='page fits the window')


# K2850: the types are never cut without saying so — since SOG-1023 the line « Types : … et 2 autres » under the tiles is gone and
# « Par type » in « Activité » lists every type flown, with its flights and hours (one place, the ergonomist, 1 Jan 2027).
@case('K2850', 'Mes vols: no types line cut under the tiles; « Par type » in « Activité » lists every type flown, five of five', 'K',
      tags=('flightlog',), designs=('standard',), langs4=False,
      rule='ergonomist 23/12: a line that cuts without saying so tells a wrong count of the types flown; 1 Jan 2027 (SOG-1023, change 2): « Par type » '
           'replaces the line')
def k2850(c):
    _k285_clock(c)
    types = ['XTA1'] * 4 + ['XTB2'] * 3 + ['XTC3'] * 2 + ['XTD4']
    docs = [_k285_cr(f'2027-06-{1 + i:02d}', f'XT{i}', t, 'LFXC', 'LFXC', tl={'tz': 'Z', 'offBlock': '08:00', 'onBlock': '09:00'}) for i, t in enumerate(types)]
    docs.append(_k285_cr('2027-06-11', 'XT10', 'XTE5', 'LFXD', 'LFXD', tl={'tz': 'Z', 'offBlock': '08:00', 'onBlock': '09:00'}))
    c.open('flightlog', docs=docs)
    c.until("!!document.querySelector('[data-module=flightlog] .f-item')", timeout=10000, what='the list')
    c.wait(800)
    c.eq(c.count('[data-module=flightlog] .f-item'), 11, 'eleven flights of five types', what='lines of the list')
    c.eq(c.count('[data-module=flightlog] .f-tiles + p.f-muted'), 0, 'no types line under the tiles (red before: « Types : … et 2 autres »)', what='no line')
    c.tap('[data-module=flightlog] [data-activity] summary')
    c.wait(300)
    got = c.js("() => [...document.querySelectorAll('[data-module=flightlog] [data-act^=\"t:\"]')].map(b => [b.dataset.act, b.querySelector('.f-num').textContent])")
    c.eq(got, [['t:XTA1', '4'], ['t:XTB2', '3'], ['t:XTC3', '2'], ['t:XTD4', '1'], ['t:XTE5', '1']], 'five types of five, the most flown first, nothing cut', what='by type')
    c.shot(f'K2850_types_{c.js("window.innerWidth")}.png')


@case('K3719', 'Mes vols: the search acts when the field is left or on Enter, never on a key — typing « F-XQ34 » changes neither the list nor the tiles '
      'and the field keeps its focus; Enter limits them; emptied and left, all the flights come back', 'K',
      tags=('flightlog',), designs=('standard',), screens=True,
      rule='the user, 24 Dec 2026: « Jamais rien « pendant la frappe » !!! En sortant du champ. » (a list and tiles recomputed and the view written at '
           'each key were not the autocompletion exception); red before: 3 flights after the first keys; invented reports only')
def k3718(c):
    _act_open(c)
    f = f'{_FL} [data-k=find]'
    state = lambda: c.js(f"""() => ({{ list: document.querySelectorAll('{_FL} .f-list > [data-key]').length,
      tiles: document.querySelector('{_FL} .f-tiles b')?.textContent, focus: document.activeElement?.matches?.('{f}') || false,
      value: document.querySelector('{f}')?.value }})""")
    c.page.click(f)
    c.page.keyboard.type('F-XQ34', delay=40)
    c.wait(600)
    c.eq(state(), {'list': 14, 'tiles': '14', 'focus': True, 'value': 'F-XQ34'},
         'typed, not left: the list and the tiles unchanged, the field keeps its focus and its text (red before: 3 flights at the first keys)', what='typing')
    c.page.keyboard.press('Enter')
    c.wait(500)
    st = state()
    c.eq([st['list'], st['tiles'], st['value']], [3, '3', 'F-XQ34'], 'Enter: the 3 flights of F-XQ34, the tiles follow', what='enter')
    c.page.fill(f, '')
    c.wait(300)
    c.eq(state()['list'], 3, 'emptied but not left: still the search', what='emptied')
    c.page.press(f, 'Tab')
    c.wait(500)
    st = state()
    c.eq([st['list'], st['tiles']], [14, '14'], 'left: all the flights again', what='left')
    c.check_errors()
