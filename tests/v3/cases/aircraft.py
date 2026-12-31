"""Area M - the aircraft module of the Maintenance application (modules/aircraft/SPEC.md; V3_SPECIFICATION section 10.34, lot A2).

The fleet (airline/fleet.json): list and search, add, edit (the changed fields said before writing), retire (a question), every write
reading the file just before. Invented aircraft only."""
import json
import re
from pathlib import Path

from lib import ROOT, case, norm, tx, tx_row
RA = 'modules/aircraft/registry_ask.js'  # the words of the French register, shared by the Fleet and the common aircraft field

M = '[data-module="aircraft"]'
AC = 'modules/aircraft/module.js'
LEVEL3 = [['device/level.json', {'level': 3}, 'cache']]


def row(c, key):
    """A translation row of the aircraft module."""
    return tx(AC, key, c.lang)


def fleet_doc(n=3):
    """airline/fleet.json with `n` invented aircraft (F-TST1, F-TST2…), the first out of service, the second with a location from the site."""
    ac = []
    for i in range(1, n + 1):
        a = {'operator': 'ESCADRON TEST', 'type': 'C30J' if i % 2 else 'A400', 'variant': '', 'registration': f'F-TST{i}', 'tacticalNumber': f'6{i}-T{i}',
             'number': str(i), 'callsigns': [f'TEST{i:02d}'], 'base': 'Testville', 'operational': i != 1}
        if i == 2:
            a.update(location='Testville-Nord', locationAt='2026-10-20T10:00:00Z')
        ac.append(a)
    return {'schema': 1, 'updated_at': '2026-10-28T09:00:00Z', 'by': 'website', 'aircraft': ac}


def help_placed(c):
    """Waits for the frame's « Comment s'en servir » panel above the module: the frame inserts it after the module is drawn, and under
    the load of a full pass it came late — the whole screen moved down between the locating of a control and the tap, which then hit
    the row below (M3 edited another aircraft) or nothing (M2's « Ajouter »)."""
    c.until(f"() => {{ const m = document.querySelector('{M}'); return !!m && !!m.parentElement?.querySelector(':scope > .f-help') }}", timeout=15000,
            what='the help panel of the module is placed (no more layout shift)')
    c.settle()


def open_fleet(c, n=3):
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(n), 'document']], wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what='the fleet list is drawn')
    help_placed(c)


def regs(c):
    return c.js(f"[...document.querySelectorAll('{M} [data-reg]')].map(b => b.dataset.reg)")


def to_editor(c, reg):
    """SOG-0635: a tap on an aircraft opens its sheet (read only); « Modifier » in the sheet opens the editor."""
    c.tap(f'{M} [data-reg="{reg}"]')
    c.until(f"!!document.querySelector('{M} [data-pane=sheet] [data-do=modify]')", what=f'the sheet of {reg}, « Modifier » in it')
    c.tap(f'{M} [data-pane=sheet] [data-do="modify"]')


def fleet_of(c, pred, what):
    return c.until_doc('airline/fleet.json', pred, what, timeout=8000)


@case('M1', 'Fleet: the list of the company\'s aircraft, searched', 'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='modules/aircraft SPEC 2-3: one row per aircraft (registration, type, callsigns, base, « hors service »), a search, seven rows then « N autres »')
def m1(c):
    open_fleet(c, 9)
    c.eq(regs(c), [f'F-TST{i}' for i in range(1, 8)], 'seven rows, by registration', what='rows')
    more = norm(c.text(f'{M} [data-do="more"]') or '')
    c.eq(more, norm(row(c, 'more').replace('{n}', '2')), 'then « 2 autres »', what='more')
    c.ok(norm(row(c, 'out')) in norm(c.text(f'{M} [data-reg="F-TST1"]') or ''), c.text(f'{M} [data-reg="F-TST1"]'), 'an aircraft out of service says so')
    c.page.fill(f'{M} [data-k="q"]', 'test04')
    c.until(f"document.querySelectorAll('{M} [data-reg]').length === 1", what='the search by callsign keeps one row')
    c.eq(regs(c), ['F-TST4'], 'the aircraft whose callsign is TEST04', what='search')


@case('M2', 'Fleet: add an aircraft; a type absent from the base is kept, said; the registration is unique', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=True, rule='modules/aircraft SPEC 3: add, free type said never refused, registration unique, the file read just before')
def m2(c):
    open_fleet(c)
    c.tap(f'{M} [data-do="add"]')
    c.until(f"!!document.querySelector('{M} [data-pane=edit]')", what='the editor opens')
    c.page.fill(f'{M} [data-f="registration"]', 'f-tst2')
    c.page.fill(f'{M} [data-f="type"]', 'ZZ99')
    c.until(f"(w) => (document.querySelector('{M} [data-typeinfo]') || {{}}).textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() === w", norm(row(c, 'typeFree')),
            what='a type the base does not know: said, kept')
    c.tap(f'{M} [data-do="save"]')
    c.until("(w) => (window.__notes || []).some(n => n.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() === w)", norm(row(c, 'dupReg').replace('{r}', 'F-TST2')),
            what='an existing registration is refused, said')
    # the notification closed by its ✕ (on a phone it lies over the buttons until it fades)
    c.tap('#fNotes .f-note [data-x]')
    c.until("!document.querySelector('#fNotes .f-note')", what='the notification is closed')
    c.page.fill(f'{M} [data-f="registration"]', 'F-NEW1')
    c.page.fill(f'{M} [data-f="callsigns"]', 'cotam1, cotam1 cotam2')
    c.tap(f'{M} [data-do="save"]')
    d = fleet_of(c, lambda d: any(a.get('registration') == 'F-NEW1' for a in (d or {}).get('aircraft') or []), 'the new aircraft is written')
    a = next(a for a in d['aircraft'] if a['registration'] == 'F-NEW1')
    c.eq((a['type'], a['callsigns'], a['operational']), ('ZZ99', ['COTAM1', 'COTAM2'], True), 'type kept as typed, callsigns cleaned, in service', what='new aircraft')
    c.eq(len(d['aircraft']), 4, 'the other aircraft are kept', what='fleet size')
    c.ok(d.get('updated_at', '') > '2026-10-28T09:00:00Z' and d.get('schema') == 1, f"{d.get('updated_at')}", 'the file is stamped, schema 1')
    c.until(f"!!document.querySelector('{M} [data-reg=\"F-NEW1\"]')", what='back on the list, the new aircraft is there')


@case('M3', 'Fleet: edit an aircraft; the changed fields are said before writing; what the editor does not carry is kept', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=True, rule='modules/aircraft SPEC 3: changed fields listed; location / number kept; one aircraft changed')
def m3(c):
    open_fleet(c)
    to_editor(c, 'F-TST2')
    c.until(f"!!document.querySelector('{M} [data-pane=edit]')", what='the editor of F-TST2')
    c.eq(norm(c.text(f'{M} [data-changes]') or ''), norm(row(c, 'noChange')), 'nothing changed yet', what='changes line')
    c.page.fill(f'{M} [data-f="base"]', 'Autreville')
    c.page.fill(f'{M} [data-f="callsigns"]', 'TEST02, TEST22')
    want = norm(row(c, 'changes').replace('{n}', '2').split(':')[0])
    c.until(f"(w) => (document.querySelector('{M} [data-changes]').textContent || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim().startsWith(w)", want,
            what='« 2 champs changés : … » before writing')
    c.tap(f'{M} [data-do="save"]')
    # la fin de l'écriture, pas un délai : le module notifie « F-TST2 enregistré… » une fois ctx.data.put résolu, le fichier est lu
    # ensuite (sous la charge d'une passe complète, le fichier n'avait pas l'édition au bout des 8 s de fleet_of une fois sur dix-huit ;
    # une écriture lente attend ici, une écriture sans l'édition échoue ensuite sur fleet_of)
    c.until("(w) => (window.__notes || []).some(n => n.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() === w)", norm(row(c, 'saved').replace('{r}', 'F-TST2')),
            timeout=20000, what='the end of the write (« F-TST2 enregistré… »)')
    d = fleet_of(c, lambda d: any(a.get('registration') == 'F-TST2' and a.get('base') == 'Autreville' for a in (d or {}).get('aircraft') or []), 'the edit is written')
    a = next(a for a in d['aircraft'] if a['registration'] == 'F-TST2')
    c.eq((a['callsigns'], a.get('location'), a.get('number')), (['TEST02', 'TEST22'], 'Testville-Nord', '2'),
         'the new callsigns; the location and the number the editor does not carry are kept', what='edited aircraft')
    c.eq([x['base'] for x in d['aircraft'] if x['registration'] != 'F-TST2'], ['Testville', 'Testville'], 'the other aircraft are untouched', what='others')


@case('M4', 'Fleet: retire an aircraft after a question; its sheet is not touched', 'M', tags=('aircraft',), designs=('standard',), screens=False,
      langs4=True, rule='modules/aircraft SPEC 3 and frame INTEGRATION: ctx.ask for every removal; the aircraft leaves the file, nothing else')
def m4(c):
    open_fleet(c)
    to_editor(c, 'F-TST3')
    c.until(f"!!document.querySelector('{M} [data-do=retire]')", what='the editor offers « Retirer »')
    c.tap(f'{M} [data-do="retire"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='a question is asked')
    c.ok('F-TST3' in (c.text('.f-modal p') or ''), c.text('.f-modal p'), 'the question names the aircraft')
    c.tap('.f-modal [data-no]')
    c.until(f"!document.querySelector('.f-modal')", what='« Annuler » closes the question')
    fleet_of(c, lambda d: any(a.get('registration') == 'F-TST3' for a in (d or {}).get('aircraft') or []), 'nothing written: F-TST3 is still there')
    c.tap(f'{M} [data-do="retire"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='asked again')
    c.tap('.f-modal [data-ok]')
    d = fleet_of(c, lambda d: d and not any(a.get('registration') == 'F-TST3' for a in d.get('aircraft') or []), 'the aircraft leaves the file')
    c.eq(sorted(a['registration'] for a in d['aircraft']), ['F-TST1', 'F-TST2'], 'the others stay', what='fleet')


@case('M5', 'Fleet and sheet editor at 390 px: no overflow, 44 px rows, few controls at a time, two columns of fields at most, no stretched field',
      'M', tags=('aircraft', 'layout'), designs=('standard', 'cupertino'), screens=False,
      rule='frame rules: seven elements at most per screen, 44 px targets, no horizontal overflow on a phone; the sheet form readable on a phone '
      '(user, 30 Oct: « bug d\'affichage sur les fiches, sur téléphone »: three columns of 96 px, labels on three lines, empty fields stretched; '
      'in the list the text of a row takes the width and its actions go under it)')
def m5(c):
    c.page.set_viewport_size({'width': 390, 'height': c.height})
    open_fleet(c, 12)
    r = c.js(f"""(() => {{ const shown = e => {{ const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 }};
        return {{ over: document.documentElement.scrollWidth - innerWidth, rows: [...document.querySelectorAll('{M} [data-reg]')].map(b => Math.round(b.getBoundingClientRect().height)),
                  controls: [...document.querySelectorAll('{M} [data-pane] button, {M} [data-pane] input')].filter(shown).length }} }})()""")
    c.ok(r['over'] <= 0, f"{r['over']} px", 'no horizontal overflow at 390 px')
    c.ok(all(h >= 44 for h in r['rows']), f"{r['rows']}", 'every row is a 44 px target')
    c.ok(r['controls'] <= 10, f"{r['controls']}", 'the list shows its seven rows plus search, « Ajouter » and « N autres », nothing else')
    # the list of the sheets: the text of a row takes the width, its actions under it
    open_sheets(c)
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id] [data-do=edit]')", what='the sheets are listed')
    lay = c.js(f"""(() => [...document.querySelectorAll('{M} {SHEETS} .f-list .f-item')].map(r => {{ const b = r.getBoundingClientRect(),
        t = r.firstElementChild.getBoundingClientRect(), a = r.querySelector('.f-row')?.getBoundingClientRect();
        return [r.dataset.id || r.dataset.type, Math.round(100 * t.width / b.width), !a || a.top >= t.bottom - 1] }}))()""")
    # since SOG-0190 the name is the row's button: no action row is left; one that came back would still go under the text
    c.ok(all(w >= 80 and under for _, w, under in lay), f'{lay}', 'at 390 px the text of a row takes the width (80 % or more), no action beside it')
    # the sheet editor, every group open: two columns at most, each field at its own height (an empty input never grows to the row)
    edit_sheet(c, 'EC25')
    c.js(f"document.querySelectorAll('{M} {SHEETS} details').forEach(d => d.open = true)")
    c.wait(300)
    e = c.js(f"""(() => {{ const grids = [...document.querySelectorAll('{M} {SHEETS} .ac-g3')];
        return {{ over: document.documentElement.scrollWidth - innerWidth,
                  cols: Math.max(...grids.map(g => new Set([...g.children].map(f => Math.round(f.getBoundingClientRect().left))).size)),
                  tall: [...document.querySelectorAll('{M} {SHEETS} .ac-g3 input:not([type=checkbox]), {M} {SHEETS} .ac-g3 select')]
                    .map(i => Math.round(i.getBoundingClientRect().height)).filter(h => h > 60),
                  boxes: [...document.querySelectorAll('{M} {SHEETS} .ac-g3 input[type=checkbox]')].map(i => Math.round(i.getBoundingClientRect().width))
                    .filter(w => w > 40) }} }})()""")
    c.ok(e['over'] <= 0, f"{e['over']} px", 'the sheet editor does not overflow at 390 px')
    c.ok(e['cols'] <= 2, f"{e['cols']} columns", 'two columns of fields at most on a phone (labels with their unit stay readable)')
    c.ok(not e['tall'], f"{e['tall']}", 'no input or list stretched to the height of its row')
    c.ok(not e['boxes'], f"{e['boxes']} px", 'a checkbox keeps its size: its label is not squeezed onto three lines')


# ---------------------------------------------------------------- the Fiches view (SPEC 4; the editor moved here from Fuel)
SX = 'modules/aircraft/sheets_texts.js'
SHEETS = '[data-sheets]'
LANGS = ['fr', 'en', 'de', 'es']
EC25 = {'id': 'EC25', 'name': 'EC25', 'icao': 'EC25', 'usableFuel': 2000, 'maxCrosswindKt': 17, 'updated_at': '2026-10-28T10:00:00Z',
        'cruise': {'tasKt': 141, 'fuelFlowPerHour': 650},
        '_fields': {'cruise.tasKt': {'at': '2026-10-28T10:00:00Z', 'source': 'lnmperf'}, 'usableFuel': {'at': '2026-10-28T10:00:00Z', 'source': 'edit'}}}
C30J = {'id': 'C30J', 'name': 'C-130J', 'icao': 'C30J', 'usableFuel': 20000, 'updated_at': '2026-10-27T10:00:00Z', 'cruise': {'tasKt': 330, 'fuelFlowPerHour': 2000}}
A320 = {'id': 'A320', 'name': 'A320', 'icao': 'A320', 'usableFuel': 18000, 'updated_at': '2026-10-26T10:00:00Z', 'cruise': {'tasKt': 450, 'fuelFlowPerHour': 2400}}
SHEET_DOCS = [[f'aircraft/sheets/{s["id"]}.json', s, 'document'] for s in (EC25, C30J, A320)]
# the base of the types (the published AircraftDB/): a helicopter, a turboprop and a jet, so the list has three families
TYPES = ['AircraftDB/aircraft_db.json', {'EC25': {'description': 'H2T', 'model': 'EC225'}, 'C30J': {'description': 'L4T', 'model': 'C-130J'},
                                         'A320': {'description': 'L2J', 'model': 'A320'}}, 'document']
STATUS = 'cache/aircraft/status.json'


def src_name(c, key):
    """The translated name of a source of a field (edit, lnmperf…)."""
    return norm(tx_row(SX, key, after='export const SRC_TX')[LANGS.index(c.lang)])


def no_examples(c):
    """The example sheets shipped with the suite (frame/aerodb/demo_sheets.json) cut: these benches count the sheets they seed; the examples have their own
    cases (K2369, AeroDB's K2296)."""
    c.context.route('**/frame/aerodb/demo_sheets.json', lambda r: r.fulfill(status=404, body=''))


def open_sheets(c, view='sheets', target='aircraft', n=3):
    """The Maintenance application on the aircraft module with three invented sheets, the Fiches view kept as the last one (`view`)."""
    ui = [['cache/aircraft/ui.json', {'view': view}, 'cache']] if view else []
    no_examples(c)   # the three invented sheets only
    c.open(target, docs=LEVEL3 + [['airline/fleet.json', fleet_doc(n), 'document']] + SHEET_DOCS + [TYPES] + ui, wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id], {M} [data-pane=fleet], {M} {SHEETS} [data-do=save]')", timeout=15000,
            what='the Fiches list, the fleet list or the editor is drawn')
    help_placed(c)


def sheet_ids(c):
    return c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-id]')].map(b => b.dataset.id)")


def pressed(c):
    return c.js(f"[...document.querySelectorAll('{M} .f-tabs [data-view]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.view)")


def sheet_of(c, id):
    return c.until_doc(f'aircraft/sheets/{id}.json', lambda d: d is not None, f'the sheet {id} exists')


def open_group(c, path):
    """Opens the group (a <details>) that holds the field `path`, so that it can be typed in."""
    c.js(f"(() => {{ const d = document.querySelector('{M} {SHEETS} [data-path=\"{path}\"]').closest('details'); if (d) d.open = true }})()")


def clear_notes(c):
    """Closes the notifications (on a phone they lie over the buttons until they fade)."""
    for _ in range(12):     # one note at a time on a phone (SOG-0131): closing the shown one shows the next, until the queue is empty
        c.js("document.querySelectorAll('#fNotes .f-note [data-x]').forEach(b => b.click())")
        if not c.js("!!document.querySelector('#fNotes .f-note')"):
            break
        c.wait(100)
    c.until("!document.querySelector('#fNotes .f-note')", what='the notifications are closed')


def edit_sheet(c, id):
    """Opens the editor of sheet `id` from the Fiches list."""
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id=\"{id}\"] [data-do=edit]')", what=f'the sheet {id} is listed')
    c.tap(f'{M} {SHEETS} [data-id="{id}"] [data-do="edit"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-do=save]')", what=f'the editor of {id} is drawn')


@case('M6', 'Sheets: the Fiches tab lists the sheets by family, keeps the tab on reload and publishes the status line', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=True,
      rule='modules/aircraft SPEC 2, 4, 6: tabs Flotte / Fiches (the last kept in cache/aircraft/ui.json), the sheets by family, a status line « N appareils, M fiches »')
def m6(c):
    open_sheets(c, view=None)
    c.eq(pressed(c), ['fleet'], 'the fleet is the first view', what='pressed tab')
    c.tap(f'{M} .f-tabs [data-view="sheets"]')
    c.until(f"document.querySelectorAll('{M} {SHEETS} [data-id]').length === 3", what='the three sheets are listed')
    c.eq(pressed(c), ['sheets'], 'the Fiches tab is pressed', what='pressed tab')
    heads = c.js(f"[...document.querySelectorAll('{M} {SHEETS} h3')].map(h => h.textContent.trim())")
    c.ok(len(heads) >= 2 and len(set(heads)) == len(heads), f'{heads}', 'the sheets are listed under one heading per family')
    c.eq(sorted(sheet_ids(c)), ['A320', 'C30J', 'EC25'], 'every seeded sheet is a row', what='rows')
    helico = tx_row(SX, 'helico', after='sheetCats')[LANGS.index(c.lang)]
    first = c.js(f"(document.querySelector('{M} {SHEETS} h3.ac-cat + .f-item') || {{}}).dataset?.id")
    c.ok(helico in heads and first == 'EC25', f'{heads} / {first}', 'EC25 sits alone under « Hélicoptères », the first family')
    todo = c.js(f"document.querySelectorAll('{M} {SHEETS} [data-type]').length")
    # the tab is kept on this device
    c.until_doc('cache/aircraft/ui.json', lambda d: (d or {}).get('view') == 'sheets', 'the chosen view is kept')
    c.page.reload(wait_until='load')
    c.until(f"document.querySelectorAll('{M} {SHEETS} [data-id]').length === 3", timeout=15000, what='after a reload the Fiches list is back')
    c.eq(pressed(c), ['sheets'], 'the reload keeps the Fiches tab', what='pressed tab')
    # the status line: aircraft, sheets, and the fleet types without a sheet
    want = row(c, 'statusCount').replace('{n}', '3').replace('{m}', '3')
    if todo:
        want += ', ' + row(c, 'statusTodo').replace('{k}', str(todo))
    st = c.until_doc(STATUS, lambda d: d and d.get('lines') and d['lines'][0]['text'][LANGS.index(c.lang)] == want, f'the status line says « {want} »')
    c.eq((st['schema'], st['lines'][0]['go']), (1, '#aircraft'), 'schema 1, the line opens the module', what='status record')
    c.tap(f'{M} .f-tabs [data-view="fleet"]')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", what='back on the fleet')
    c.eq(pressed(c), ['fleet'], 'the Flotte tab is pressed', what='pressed tab')


@case('M7', 'Sheets: the editor shows every field of the schema with its value and, on a filled field, a mark that gives its origin and date', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=True,
      rule='modules/aircraft SPEC 4: the form follows PROFILE_FIELDS (maxCrosswindKt included); origin and date per field from sheets.origins')
def m7(c):
    open_sheets(c)
    edit_sheet(c, 'EC25')
    paths = c.js("window.AeroDBSheets.PROFILE_FIELDS.map(f => f[2])")
    have = c.js(f"[...document.querySelectorAll('{M} {SHEETS} input[data-path], {M} {SHEETS} select[data-path], {M} {SHEETS} textarea[data-path]')].map(i => i.dataset.path)")
    c.ok('maxCrosswindKt' in paths, f'{len(paths)} paths', 'the schema carries maxCrosswindKt')
    c.eq([p for p in paths if p not in have], [], 'every path of PROFILE_FIELDS has a field in the editor', what='missing fields')
    vals = c.js(f"""(() => {{ const v = p => (document.querySelector('{M} {SHEETS} [data-path="' + p + '"]') || {{}}).value;
        return [v('maxCrosswindKt'), v('usableFuel'), v('cruise.tasKt'), v('cruise.fuelFlowPerHour')] }})()""")
    c.eq(vals, ['17', '2000', '141', '650'], 'the fields show the sheet\'s values', what='values')
    o = c.js(f"""(() => {{ const t = p => ((document.querySelector('{M} {SHEETS} [data-origin="' + p + '"]') || {{ getAttribute: () => '' }}).getAttribute('title') || '').trim();
        return {{ lnm: t('cruise.tasKt'), edit: t('usableFuel'), none: t('descent.tasKt'), count: document.querySelectorAll('{M} {SHEETS} .ac-mark[data-origin]').length }} }})()""")
    c.ok(o['lnm'].startswith('lnmperf') and '28' in o['lnm'], o['lnm'], 'cruise.tasKt: « lnmperf · 28/10 »')
    c.ok(norm(o['edit']).startswith(src_name(c, 'edit')) and '28' in o['edit'], o['edit'], 'usableFuel: « édité · 28/10 » in the language of the run')
    c.eq(o['none'], '', 'a field without a value has no origin line', what='empty field')
    c.ok(o['count'] >= 4, f"{o['count']}", 'one origin mark on each filled field')
    lab = c.js(f"((document.querySelector('{M} {SHEETS} input[data-path=\"maxCrosswindKt\"]') || {{}}).closest('label') || {{}}).textContent || ''")
    want = c.pick({'fr': 'Vent de travers max', 'en': 'Max crosswind', 'de': 'Max. Seitenwind', 'es': 'Viento cruzado máx.'})
    c.ok(want in lab, lab, 'the crosswind field is labelled in the language of the run')


@case('M8', 'Sheets: an edit shows the review; « Appliquer » writes the file with the stamp of the edit', 'M', tags=('aircraft',), designs=('standard',),
      screens=False, langs4=True, rule='modules/aircraft SPEC 4: every write goes through aerodb sheets.put, the changed field stamped { source: edit } and the old value kept')
def m8(c):
    open_sheets(c)
    edit_sheet(c, 'EC25')
    open_group(c, 'cruise.tasKt')
    c.page.fill(f'{M} {SHEETS} input[data-path="cruise.tasKt"]', '150')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    paths = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] input[data-path]')].map(i => [i.dataset.path, i.checked])")
    c.eq(paths, [['cruise.tasKt', True]], 'one changed field, ticked', what='review rows')
    c.eq(sheet_of(c, 'EC25')['cruise']['tasKt'], 141, 'nothing is written before « Appliquer »', what='file before apply')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/EC25.json', lambda d: d and d['cruise']['tasKt'] == 150, 'the new value is written')
    c.eq(d['_fields']['cruise.tasKt']['source'], 'edit', 'the changed field carries the stamp of an edit', what='_fields')
    c.eq([k['value'] for k in d['_kept']['cruise.tasKt']][:1], [141], 'the old value is kept', what='_kept')
    c.until(f"((document.querySelector('{M} {SHEETS} [data-origin=\"cruise.tasKt\"]')?.getAttribute('title')) || '').trim().startsWith('{src_name(c, 'edit')}')",
            what='the editor is drawn again and the origin of the field now says it was edited')


@case('M9', 'Sheets: a pasted JSON sheet is previewed field by field; an unticked field is not written', 'M', tags=('aircraft',), designs=('standard',),
      screens=False, rule='modules/aircraft SPEC 4: imports are a preview; nothing is written before « Enregistrer / Appliquer »; an unticked field keeps its value')
def m9(c):
    reply = {'sheets': [{'id': 'EC25', 'engineType': 'turboprop', 'pressurized': False, 'jetFuel': True, 'usableFuel': 2277,
                         'cruise': {'tasKt': 150, 'fuelFlowPerHour': 650, 'ceilingFt': 19135, 'rpmNominal': 265},
                         'climb': {'tasKt': 80, 'rateFpm': 1362, 'rpmNominal': 265}}]}
    open_sheets(c)
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-do=paste]')", what='the Fiches list is drawn')
    c.tap(f'{M} {SHEETS} [data-do="paste"]')
    c.page.fill(f'{M} {SHEETS} textarea[data-k="pastetext"]', json.dumps(reply))
    c.tap(f'{M} {SHEETS} [data-do="pasteread"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review of the pasted sheet')
    paths = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] input[data-path]')].map(i => i.dataset.path)")
    c.ok(not any(p == 'sheets' or p.startswith('sheets.') for p in paths), f'{paths}', 'no "sheets" field is proposed')
    c.ok({'cruise.tasKt', 'usableFuel', 'climb.tasKt'} <= set(paths), f'{paths}', 'the fields of the sheet inside are proposed one by one')
    c.eq(sheet_of(c, 'EC25')['usableFuel'], 2000, 'nothing is written before « Appliquer »', what='file before apply')
    c.page.uncheck(f'{M} {SHEETS} [data-review] input[data-path="usableFuel"]')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/EC25.json', lambda d: d and d['cruise']['tasKt'] == 150, 'the ticked fields are written')
    c.eq(d['usableFuel'], 2000, 'the unticked field keeps its value', what='usableFuel')
    c.eq(d['climb']['tasKt'], 80, 'a ticked field is written', what='climb.tasKt')
    c.eq(d['_fields']['cruise.tasKt']['source'], 'import', 'the stamp names the import', what='_fields')


@case('M10', 'Sheets: #aircraft?sheet=<id> opens the Fiches view on the editor of that sheet', 'M', tags=('aircraft',), designs=('standard',), screens=False,
      rule='modules/aircraft INTEGRATION: the address Fuel\'s list gives for any change; taken once (ctx.consume) and removed from the address')
def m10(c):
    open_sheets(c, view=None, target='aircraft?sheet=EC25')
    c.until(f"!!document.querySelector('{M} {SHEETS} input[data-path=\"usableFuel\"]')", timeout=15000, what='the editor of EC25 is drawn')
    c.eq(c.js(f"document.querySelector('{M} {SHEETS} input[data-path=\"usableFuel\"]').value"), '2000', 'it is the sheet EC25', what='usableFuel')
    c.eq(pressed(c), ['sheets'], 'the Fiches tab is pressed', what='pressed tab')
    c.until("!/sheet=/.test(location.hash)", what='the request is taken once: removed from the address')
    c.tap(f'{M} {SHEETS} [data-do="back"]')
    c.until(f"document.querySelectorAll('{M} {SHEETS} [data-id]').length === 3", what='« ← Fiches » goes back to the list')



@case('M54', 'SOG-0872: the address of Fuel’s « Compléter la fiche » / « Créer la fiche » — #aircraft?sheet=<id>&field=<path> opens the editor '
      'with that field in view and focused; #aircraft?new=<type>&field=<path> opens the creation prefilled from the type, then « Appliquer » '
      'opens its editor with the same field in view', 'M', tags=('aircraft',), designs=('standard',), screens=False,
      rule='SOG-0872 (the user, 9 Dec: « « compléter la fiche » pointe… sur tout, sauf la fiche, si la fiche n’est pas crée. »; the ergonomist: the '
      'link ALWAYS leads to the sheet of the type, on the field « longueur de piste minimale »; never a list to search in); invented sheets')
def m54(c):
    c.page.set_viewport_size({'width': 390, 'height': 844})
    seen = "() => { const i = document.querySelector('[data-module=\"aircraft\"] input[data-path=\"minRunwayLengthFt\"]'); if (!i) return null; " \
           "const r = i.getBoundingClientRect(); return [document.activeElement === i, r.top >= 0 && r.bottom <= innerHeight, !!i.closest('details')?.open] }"
    # (1) a sheet that does not exist yet: the creation prefilled from the type (ZZ77, unknown to the base: a sheet of that id), then its editor
    # (open_sheets waits for a list or an editor: here the review of the creation comes first)
    c.open('aircraft?new=zz77&field=minRunwayLengthFt', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + SHEET_DOCS + [TYPES], wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", timeout=15000,
            what='the creation of ZZ77 is shown for review (red before: the list or the fleet)')
    c.eq(c.count('.f-modal'), 0, 'no question: the address gives the type', what='question')
    c.eq(c.doc('aircraft/sheets/ZZ77.json'), None, 'nothing is written before « Appliquer »', what='file before apply')
    c.until("!/new=|field=/.test(location.hash)", what='the request is taken once: removed from the address')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/ZZ77.json', lambda d: d is not None, 'the new sheet is written')
    c.eq((d.get('id'), d.get('icao')), ('ZZ77', 'ZZ77'), 'the sheet of the type asked', what='new sheet')
    c.until(f"!!document.querySelector('{M} {SHEETS} input[data-path=\"minRunwayLengthFt\"]')", timeout=10000, what='its editor opens after « Appliquer »')
    c.wait(400)
    c.eq(c.js(seen), [True, True, True], 'the field « Longueur de piste mini (ft) » in view, its group open, focused', what='new: field')
    c.shot('M54_standard_390_fr_creee_champ.png')
    # (2) an existing sheet: its editor, the field in view
    open_sheets(c, view=None, target='aircraft?sheet=EC25&field=minRunwayLengthFt')
    c.until(f"!!document.querySelector('{M} {SHEETS} input[data-path=\"minRunwayLengthFt\"]')", timeout=15000, what='the editor of EC25')
    c.wait(400)
    c.eq(c.js(f"document.querySelector('{M} {SHEETS} input[data-path=\"usableFuel\"]').value"), '2000', 'it is the sheet EC25', what='usableFuel')
    c.eq(c.js(seen), [True, True, True], 'the field « Longueur de piste mini (ft) » in view, its group open, focused (red before: the top of the editor)',
         what='existing: field')
    c.check_errors()


@case('M11', 'Sheets: remove a sheet after the question', 'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='modules/aircraft SPEC 4 and frame INTEGRATION: ctx.ask for every removal (never a native dialog); sheets.remove writes nothing else')
def m11(c):
    open_sheets(c)
    edit_sheet(c, 'A320')
    c.tap(f'{M} {SHEETS} [data-do="del"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='a question is asked')
    c.ok('A320' in (c.text('.f-modal p') or ''), c.text('.f-modal p'), 'the question names the sheet')
    c.tap('.f-modal [data-no]')
    c.until("!document.querySelector('.f-modal')", what='« Annuler » closes the question')
    c.eq(sheet_of(c, 'A320')['usableFuel'], 18000, 'nothing is removed', what='file after cancel')
    c.tap(f'{M} {SHEETS} [data-do="del"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='asked again')
    c.tap('.f-modal [data-ok]')
    c.until_doc('aircraft/sheets/A320.json', lambda d: d is None, 'the sheet file is removed')
    c.until(f"document.querySelectorAll('{M} {SHEETS} [data-id]').length === 2", what='back on the list without it')
    c.eq(sorted(sheet_ids(c)), ['C30J', 'EC25'], 'the other sheets stay', what='rows')
    c.eq(sheet_of(c, 'C30J')['usableFuel'], 20000, 'the other files are untouched', what='C30J')


# ---------------------------------------------------------------- the writes of the Fiches view that had no case (SPEC as a state, 30 Oct 2026)
@case('M12', 'Sheets: a new sheet for a type the base does not know, and « Créer la fiche » for a company type; both through the review', 'M',
      tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='modules/aircraft SPEC 4: a new sheet takes the code typed in the common aircraft field (« Nouvelle fiche », 21 Dec 2026: no bare box) or the '
      'company type, a type unknown to the base is a sheet of that id and nothing more; nothing is written before « Appliquer »')
def m12(c):
    open_sheets(c)
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-do=new]')", what='« Nouvelle fiche » is offered')
    c.tap(f'{M} {SHEETS} [data-do="new"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} input[data-k=\"newac\"]')", what='the code is asked in the aircraft field')
    c.page.fill(f'{M} {SHEETS} input[data-k="newac"]', 'zz99')
    c.until(f"document.querySelector('{M} {SHEETS} [data-do=newgo]').disabled === false", what='a code absent from the list is taken')
    c.tap(f'{M} {SHEETS} [data-do="newgo"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the new sheet is shown for review')
    c.eq(c.doc('aircraft/sheets/ZZ99.json'), None, 'nothing is written before « Appliquer »', what='file before apply')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/ZZ99.json', lambda d: d is not None, 'the new sheet is written')
    c.eq((d.get('id'), d.get('icao')), ('ZZ99', 'ZZ99'), 'the code typed, in capitals, is its id and its type', what='new sheet')
    # a company type without a sheet (the fleet has A400, no sheet): « Créer la fiche » takes its code without asking
    open_sheets(c)
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-type=\"A400\"] [data-do=newfor]')", what='the company type A400 offers « Créer la fiche »')
    c.tap(f'{M} {SHEETS} [data-type="A400"] [data-do="newfor"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the sheet of A400 is shown for review')
    c.eq(c.count('.f-modal'), 0, 'no question: the company type gives the code', what='question')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    c.until_doc('aircraft/sheets/A400.json', lambda d: d is not None and d.get('id') == 'A400', 'the sheet of the company type is written')


@case('M13', 'Sheets: a file imported is previewed field by field; only the ticked fields are written, stamped as an import', 'M', tags=('aircraft',),
      designs=('standard',), screens=False,
      rule='modules/aircraft SPEC 4: « Importer » takes a file (.csv, .json, .lnmperf, .xml); the result is a preview; an unticked field keeps its value; '
      'the write goes through sheets.put with the source of the import (the formats themselves: the sheets bench, F10)')
def m13(c):
    open_sheets(c)
    body = json.dumps({'sheets': [{'id': 'EC25', 'usableFuel': 2311, 'cruise': {'tasKt': 152, 'fuelFlowPerHour': 650}}]})
    c.page.set_input_files(f'{M} {SHEETS} input[data-file]', files=[{'name': 'ec25.json', 'mimeType': 'application/json', 'buffer': body.encode()}])
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review of the imported file')
    paths = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] input[data-path]')].map(i => i.dataset.path)")
    c.ok({'usableFuel', 'cruise.tasKt'} <= set(paths), f'{paths}', 'the changed fields are proposed one by one')
    c.eq(sheet_of(c, 'EC25')['cruise']['tasKt'], 141, 'nothing is written before « Appliquer »', what='file before apply')
    c.page.uncheck(f'{M} {SHEETS} [data-review] input[data-path="usableFuel"]')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/EC25.json', lambda d: d and d['cruise']['tasKt'] == 152, 'the ticked field is written')
    c.eq(d['usableFuel'], 2000, 'the unticked field keeps its value', what='usableFuel')
    c.eq(d['_fields']['cruise.tasKt']['source'], 'import', 'the stamp names the import', what='_fields')


@case('M14', 'Sheets: « Compléter depuis une autre fiche » fills only the empty fields, through the review', 'M', tags=('aircraft',),
      designs=('standard',), screens=False,
      rule='modules/aircraft SPEC 4 (aerodb lib, fillProfileGaps): only the empty fields are taken from the other sheet, fuel in the sheet\'s unit; '
      'nothing is written before « Appliquer »; a filled field is never replaced')
def m14(c):
    open_sheets(c)
    edit_sheet(c, 'C30J')
    c.tap(f'{M} {SHEETS} [data-do="fillopen"]')
    c.page.fill(f'{M} {SHEETS} input[data-k="fillq"]', 'EC25')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-fillres] [data-do=fill][data-id=EC25]')", what='EC25 found by the search')
    c.tap(f'{M} {SHEETS} [data-fillres] [data-do="fill"][data-id="EC25"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review of the completion')
    paths = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] input[data-path]')].map(i => i.dataset.path)")
    c.ok('maxCrosswindKt' in paths and 'usableFuel' not in paths and 'cruise.tasKt' not in paths, f'{paths}',
         'the field C30J lacks (maxCrosswindKt) is proposed; its filled fields are not')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/C30J.json', lambda d: d and d.get('maxCrosswindKt') == 17, 'the empty field is filled')
    c.eq((d['usableFuel'], d['cruise']['tasKt']), (20000, 330), 'the filled fields keep their values', what='C30J')


@case('M19', 'Sheets: a paste of several sheets names each review and its rank, passes the unchanged ones, can skip one, ends with a summary',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='the user, 1 Nov (thirteen sheets pasted, a review without the sheet\'s name): each review of an existing sheet says « Changements '
      'proposés : <sheet> » and its rank i / n; an existing sheet without change is passed without a click; « Passer cette fiche » goes to the '
      'next one, writing nothing; an existing note is replaced only when ticked by hand; the end says written, unchanged, skipped; '
      '« Annuler » drops the rest of the queue')
def m19(c):
    ec25 = dict(EC25, notes='Note gardée.')
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (ec25, C30J, A320)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-do=paste]')", timeout=15000, what='the Fiches list is drawn')
    help_placed(c)
    reply = {'sheets': [{'id': 'A320', 'usableFuel': 18000}, {'id': 'EC25', 'cruise': {'tasKt': 150}, 'notes': 'Réponse de ChatGPT.'},
                        {'id': 'C30J', 'usableFuel': 21000}, {'id': 'XNEW', 'name': 'XNEW', 'icao': 'XNEW', 'usableFuel': 500}]}
    c.tap(f'{M} {SHEETS} [data-do="paste"]')
    c.page.fill(f'{M} {SHEETS} textarea[data-k="pastetext"]', json.dumps(reply))
    c.tap(f'{M} {SHEETS} [data-do="pasteread"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the first review')
    head = norm(c.text(f'{M} {SHEETS} [data-review] h2') or '')
    c.ok(norm(tx(SX, 'reviewOf', c.lang).replace('{n}', 'EC25')) in head and '2 / 4' in head, head,
         'the unchanged A320 is passed; the review names EC25 and its rank 2 / 4')
    boxes = dict(c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] input[data-path]')].map(i => [i.dataset.path, i.checked])"))
    c.eq([boxes.get('cruise.tasKt'), boxes.get('notes')], [True, False], 'a changed value is ticked, the replaced note is not', what='ticks')
    label = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] tr')].find(r => r.querySelector('input[data-path=notes]'))?.children[1].textContent.trim()")
    c.eq(label, tx(SX, 'notes', c.lang, after='PATH_TX'), 'the field « notes » is named in the language of the screen', what='label')
    c.tap(f'{M} {SHEETS} [data-do="skipsheet"]')
    c.until(f"(document.querySelector('{M} {SHEETS} [data-review] h2')?.textContent || '').includes('C-130J · ')", what='« Passer cette fiche » goes to C30J (named C-130J)')
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    c.until(f"(document.querySelector('{M} {SHEETS} [data-review] h2')?.textContent || '').includes('XNEW')", what='then the new sheet XNEW, 4 / 4')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    # the frame agrees the « (s) » marks with the number before them (frame/lib/plural.js, d64fc9d8c): the expected text goes through the same agree()
    tpl = c.js("async ([t, l]) => (await import('/frame/lib/plural.js')).agree(t, { a: 2, s: 1, k: 1 }, l)", [tx(SX, 'batchDone', c.lang), c.lang])
    want = norm(tpl.replace('{a}', '2').replace('{s}', '1').replace('{k}', '1'))
    c.until("(w) => (window.__notes || []).some(n => n.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() === w)", want, what='the end says 2 written, 1 unchanged, 1 skipped')
    c.eq(sheet_of(c, 'C30J')['usableFuel'], 21000, 'the applied sheet is written', what='C30J')
    c.eq(sheet_of(c, 'EC25')['cruise']['tasKt'], 141, 'the skipped sheet is untouched', what='EC25')
    c.ok(sheet_of(c, 'XNEW') is not None, '', 'the new sheet is created')
    # « Annuler » drops the queue: a second paste cancelled on its first review, then nothing comes back
    c.tap(f'{M} {SHEETS} [data-do="paste"]')
    c.page.fill(f'{M} {SHEETS} textarea[data-k="pastetext"]', json.dumps({'sheets': [{'id': 'C30J', 'usableFuel': 22000}, {'id': 'A320', 'usableFuel': 19000}]}))
    c.tap(f'{M} {SHEETS} [data-do="pasteread"]')
    c.until(f"(document.querySelector('{M} {SHEETS} [data-review] h2')?.textContent || '').includes('C-130J')", what='the review of the second paste')
    c.tap(f'{M} {SHEETS} [data-do="cancel"]')
    c.until(f"!document.querySelector('{M} {SHEETS} [data-review]')", what='« Annuler » closes the review and the queue')
    c.eq([sheet_of(c, 'C30J')['usableFuel'], sheet_of(c, 'A320')['usableFuel']], [21000, 18000], 'nothing of the cancelled paste is written', what='cancel')


@case('M20', 'Fleet: the type field suggests the types of the base and the sheets; a choice writes the type code', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=True,
      rule='Simplification 1 Nov (the user: « aucune complétion sur le type », adding an H145): typed in part and in lower case, the type '
           'field lists the types of the base (code, name, « fiche <id> » when a sheet has that type) and the sheets whose id, name or type '
           'contains the text, seven at most; a choice writes the code, the rest of the form unchanged; the fleet keeps the type only '
           '(schema 1, no sheet field)')
def m20(c):
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + SHEET_DOCS + [TYPES], wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what='the fleet list is drawn')
    help_placed(c)
    c.tap(f'{M} [data-do="add"]')
    c.until(f"!!document.querySelector('{M} [data-pane=edit]')", what='the editor opens')
    c.page.fill(f'{M} [data-f="registration"]', 'F-TST9')
    c.page.click(f'{M} [data-f="type"]')
    c.page.keyboard.type('ec2')
    c.until(f"!!document.querySelector('{M} [data-typesug]:not([hidden]) [data-code=\"EC25\"]')", timeout=8000,
            what='« ec2 » typed in lower case: EC25 is proposed')
    item = norm(c.text(f'{M} [data-typesug] [data-code="EC25"]') or '')
    c.ok(norm(tx(AC, 'typeSheet', c.lang).replace('{id}', 'EC25')) in item, item, 'the proposal says the sheet of that type')
    c.tap(f'{M} [data-typesug] [data-code="EC25"]')
    c.until(f"document.querySelector('{M} [data-f=type]').value === 'EC25'", what='the choice writes the type code')
    c.ok(c.js(f"document.querySelector('{M} [data-typesug]').hidden"), '', 'the list is closed')
    c.until(f"(w) => (document.querySelector('{M} [data-typeinfo]') || {{}}).textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() !== w",
            norm(tx(AC, 'typeFree', c.lang)), what='a type of the base: not said « absent »')
    # a sheet found by its name (« C-130J »): its type proposed
    c.page.fill(f'{M} [data-f="type"]', '')
    c.page.click(f'{M} [data-f="type"]')
    c.page.keyboard.type('c-1')
    c.until(f"!!document.querySelector('{M} [data-typesug]:not([hidden]) [data-code=\"C30J\"]')", timeout=8000,
            what='the sheet named C-130J proposes its type C30J')
    c.page.keyboard.press('ArrowDown')
    c.page.keyboard.press('Enter')
    c.until(f"document.querySelector('{M} [data-f=type]').value === 'C30J'", what='↓ then Entrée choose it')
    c.page.fill(f'{M} [data-f="callsigns"]', 'dragon35')
    clear_notes(c)
    c.tap(f'{M} [data-do="save"]')
    d = c.until_doc('airline/fleet.json', lambda d: d and any(a['registration'] == 'F-TST9' for a in d['aircraft']), 'the aircraft is added')
    a = next(a for a in d['aircraft'] if a['registration'] == 'F-TST9')
    c.eq([a['type'], a['callsigns'], 'sheetId' in a], ['C30J', ['DRAGON35'], False], 'the type code, the callsign; no sheet field (schema 1)',
         what='written')


@case('M21', 'Site: a page address of airline/settings.json is used only when it reads as an http(s) URL', 'M', tags=('aircraft',),
      designs=('standard',), screens=False,
      rule='security audit line 157 (any pilot writes airline/settings.json since § 10.36): pageUrl gives a link or a reading only for an '
      'http or https URL without credentials; « javascript: », « data: », credentials or an unreadable address give nothing')
def m21(c):
    c.page.goto(f'{c.base}/frame/manifest.webmanifest')
    got = c.js("""async () => { const W = await import('/modules/website/model.js');
      const at = (site, log) => W.pageUrl(W.airlineSettings({ site, pages: { log } }), 'log');
      return [at('https://site.test', '/log'), at('javascript:alert(1)', '/log'), at('https://site.test', 'javascript:alert(1)'),
        at('', 'data:text/html,x'), at('https://u:p@site.test', '/log'), at('https://site.test', ''), at('http://site.test', 'https://other.test/log')] }""")
    c.eq(got, ['https://site.test/log', '', 'https://site.test/javascript:alert(1)', '', '', '', 'https://other.test/log'],
         'an http(s) address is kept; javascript:, data:, credentials, nothing give no address', what='pageUrl')


@case('M22', 'Sheets: « Compléter avec ChatGPT » copies the request and opens ChatGPT in one gesture', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=True,
      rule='SOG-0014 (regression of 4044dc8ba: the V2 gesture copied the prompt and opened ChatGPT): in the sheet editor, the button '
      'puts the request in its box (copied) and opens chatgpt.com in a new tab; the answer comes back by paste (M15)')
def m22(c):
    open_sheets(c)
    edit_sheet(c, 'EC25')
    c.js("(() => { window.__opened = []; window.open = (u, t, f) => { window.__opened.push([u, t, f]); return null } })()")
    c.js(f"(() => {{ const d = document.querySelector('{M} {SHEETS} [data-do=gpt]').closest('details'); if (d) d.open = true }})()")
    c.eq(norm(c.text(f'{M} {SHEETS} [data-do="gpt"]') or ''), norm(tx(SX, 'gptPrompt', c.lang)), 'the button says « Compléter avec ChatGPT »',
         what='label')
    c.tap(f'{M} {SHEETS} [data-do="gpt"]')
    c.until("(window.__opened || []).length === 1", what='ChatGPT is opened')
    url, target, feat = c.js('window.__opened[0]')
    prompt = c.js(f"document.querySelector('{M} {SHEETS} textarea[data-k=gptprompt]').value")
    c.ok(url.startswith('https://chatgpt.com/') and target == '_blank' and 'noopener' in (feat or ''), url[:80], 'chatgpt.com, a new tab, no opener')
    c.ok(len(prompt) > 200 and 'EC25' in prompt, prompt[:80], 'the request is in its box, naming the sheet')
    c.ok(url == 'https://chatgpt.com/' if len(prompt) >= 7000 else '?q=' in url, url[:80], 'the request in the address when it is short enough')


@case('M23', 'Sheets: « Carburant en volume » and « Densité » say what they are; a density out of 0.5–1.0 is refused, said', 'M',
      tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0011: a help line under each of the two fields (volume = litres or gallons as the simulator shows them; density = kg per litre '
      'of the fuel, Jet A-1 0.80, Avgas 0.72, the airline\'s value when empty); a density outside 0.5–1.0 is refused with the message, '
      'nothing written')
def m23(c):
    open_sheets(c)
    edit_sheet(c, 'EC25')
    for path in ('fuelAsVolume', 'fuelDensityKgPerL'):
        got = norm(c.text(f'{M} {SHEETS} [data-help="{path}"]') or '')
        c.eq(got, norm(tx(SX, 'text', c.lang, after=f'{path}: {{') + ' ?'), f'the short line of {path} and its « ? »', what=path)
    c.page.fill(f'{M} {SHEETS} input[data-path="fuelDensityKgPerL"]', '8')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until("(w) => (window.__notes || []).some(n => n.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim().includes(w))",
            norm(tx(SX, 'outOfRange', c.lang).split('{v}')[1].split('{min}')[0]), what='a density of 8 is refused, said')
    c.eq(c.count(f'{M} {SHEETS} [data-review]'), 0, 'no review: nothing to write', what='refused')


@case('M24', 'Sheets: an RPM curve whose flow goes down while the RPM goes up is said, its row marked, never corrected', 'M', tags=('aircraft',),
      designs=('standard',), screens=True, phone=False, langs4=True,
      rule='SOG-0015 (the S210: 11 500 lb/h at 6 700 rpm, above the cruise 7 300 lb/h at 7 250 rpm): « Débit à 6700 rpm supérieur à celui '
      'de 7250 rpm : fourchette mal lue ? », the row in orange; nothing written')
def m24(c):
    bad = dict(EC25, id='XRPM', name='XRPM', icao='XRPM', unit='lb', cruise={'tasKt': 300, 'fuelFlowPerHour': 7300, 'rpmNominal': 7250},
               rpmFuelCurve=[{'rpm': 6700, 'altFt': None, 'fuelFlowPerHour': 11500}, {'rpm': 4500, 'altFt': None, 'fuelFlowPerHour': 2000}])
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, bad)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    help_placed(c)
    edit_sheet(c, 'XRPM')
    want = norm(tx(SX, 'rpmNotMonotone', c.lang).replace('{a}', '6700').replace('{b}', '7250'))
    c.until("(w) => (document.querySelector('[data-module=aircraft] [data-rpmwarn]')?.textContent || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() === w",
            want, what='the curve going down is said')
    c.eq(c.count(f'{M} {SHEETS} tr[data-rpmwarn-row]'), 1, 'the row of 6700 rpm is marked', what='row')
    c.eq(sheet_of(c, 'XRPM')['rpmFuelCurve'][0]['fuelFlowPerHour'], 11500, 'nothing is corrected', what='kept')


@case('M26', 'Sheets: each altitude of the RPM table is its own curve; one going down is said with its altitude, its row marked; altitudes never mixed',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=False, langs4=True,
      rule='SOG-0028, V3 spec 10.37 C (curves per altitude: the rows of rpmFuelCurve sharing altFt, the reading of FlightPerfModel.mapAt): the '
      'rule of SOG-0015 applies to each altitude apart: « Débit à 2300 rpm supérieur à celui de 2500 rpm à 8000 ft »; a lower flow at a '
      'higher altitude is no fault; nothing written')
def m26(c):
    alt = dict(EC25, id='XALT', name='XALT', icao='XALT', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
               rpmFuelCurve=[{'rpm': 2300, 'altFt': 4000, 'fuelFlowPerHour': 38}, {'rpm': 2500, 'altFt': 4000, 'fuelFlowPerHour': 46},
                             {'rpm': 2300, 'altFt': 8000, 'fuelFlowPerHour': 36}, {'rpm': 2500, 'altFt': 8000, 'fuelFlowPerHour': 33}])
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, alt)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XALT')
    want = norm(tx(SX, 'rpmNotMonotoneAt', c.lang).replace('{a}', '2300').replace('{b}', '2500').replace('{h}', '8000'))
    c.until("(w) => (document.querySelector('[data-module=aircraft] [data-rpmwarn]')?.textContent || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() === w",
            want, what='the 8000 ft curve going down is said with its altitude')
    c.eq(c.count(f'{M} {SHEETS} tr[data-rpmwarn-row]'), 1, 'one row marked: 2300 rpm of the 8000 ft curve, not the one of 4000 ft', what='rows')
    c.eq(sheet_of(c, 'XALT')['rpmFuelCurve'][3]['fuelFlowPerHour'], 33, 'nothing is corrected', what='kept')


def _journal(path):
    """An invented Fuel Phase Monitor journal (never a measurement of the user): XMES at 4000 ft / 2300 rpm (38 kg/h, 120 s) and
    8000 ft / 2500 rpm (40 kg/h, 120 s), plus a window of another type."""
    head = ['schema_version', 'aircraft_icao', 'aircraft_file', 'registration', 'flight_id', 'phase', 'duration_sec', 'mean_fuel_flow_kg_h',
            'fuel_coverage_pct', 'engine_count', 'engine_fuel_flow_kg_h', 'mean_pressure_altitude_ft', 'mean_ias_kt', 'mean_tas_kt',
            'mean_vertical_speed_fpm', 'mean_engine_rpm', 'quality_flags']
    rows = []
    for alt, rpm, ff in [(4000, 2300, 38)] * 8 + [(8000, 2500, 40)] * 8:
        rows.append(['0.4.1', 'XMES', 'x.acf', 'F-TEST', 'A', 'CRUISE', 15, ff, 100, 1, ff, alt, 150, 170, 0, rpm, ''])
    rows.append(['0.4.1', 'ZZZZ', 'z.acf', 'F-ZZZZ', 'B', 'CRUISE', 15, 90, 100, 1, 90, 6000, 150, 170, 0, 2400, ''])
    Path(path).write_text('\n'.join(','.join(str(x) for x in r) for r in [head] + rows), encoding='utf-8')


@case('M27', 'Sheets: « Proposer depuis les mesures » reads Fuel Phase Monitor journals, lists the level points with their deviation from the curve of the same altitude; the ticked ones go to the draft, nothing written',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=False, langs4=True,
      rule='SOG-0052, V3 spec 10.37 C (« Proposer depuis les mesures », step 1): journals chosen with the file picker, read in the page '
      '(modules/stats/phases.js), only the type of the sheet; each point accepted one by one into the draft; never written alone (JSON one source)')
def m27(c):
    import tempfile
    sheet = dict(EC25, id='XMES', name='XMES', icao='XMES', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
                 rpmFuelCurve=[{'rpm': 2200, 'altFt': 4000, 'fuelFlowPerHour': 35}, {'rpm': 2400, 'altFt': 4000, 'fuelFlowPerHour': 45}])
    sheet.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, sheet)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XMES')
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_test.csv'
        _journal(f)
        c.page.set_input_files(f'{M} {SHEETS} input[data-measfile]', str(f))
        c.until(f"document.querySelectorAll('{M} {SHEETS} [data-measrow]').length === 2", what='two level points of XMES (the other type left out)')
    rows = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-measrow]')].map(l => [l.dataset.measrow, l.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim()])")
    c.eq([r[0] for r in rows], ['4000|2300', '10000|2500'], 'per level of the ladder (8000 ft → FL100, SOG-0075) and rpm', what='points')
    delta = norm(tx(SX, 'measDelta', c.lang).replace('{v}', '40').replace('{d}', '-5'))
    c.ok(delta in rows[0][1], rows[0][1], 'the 4000 ft point against the 4000 ft curve of the sheet (40 kg/h at 2300 rpm): -5 %')
    c.ok(norm(tx(SX, 'measNew', c.lang)) in rows[1][1], rows[1][1], 'no FL100 curve in the sheet: a new row')
    c.page.check(f'{M} {SHEETS} [data-measrow="10000|2500"] input')
    c.tap(f'{M} {SHEETS} [data-do="measadd"]')
    c.until(f"""[...document.querySelectorAll('{M} {SHEETS} input[data-rpm][data-rk=rpm]')].map(i => i.value).join(',') === '2200,2400,2500'""",
            what='the ticked point is a row of the draft')
    c.eq(c.js(f"[...document.querySelectorAll('{M} {SHEETS} input[data-rpm][data-rk=altFt]')].map(i => i.value)"), ['4000', '4000', '10000'],
         'the new row at FL100', what='altitudes')
    c.eq(len(sheet_of(c, 'XMES')['rpmFuelCurve']), 2, 'nothing written before « Enregistrer » and « Appliquer »', what='stored rows')


@case('M28', 'Sheets: the RPM table is one folding group per altitude (« 8000 ft · 2 régimes »), a TAS column per row; a group keeps its state when the editor is drawn again',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=False, langs4=True,
      rule='SOG-0028 (3) and (4), V3 spec 10.37 C as amended (the curve of an altitude = the rows sharing altFt): more than two curves → '
      'folded groups, the rows without altitude first; one curve → the flat table as before; tasKt optional per row')
def m28(c):
    sheet = dict(EC25, id='XGRP', name='XGRP', icao='XGRP', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
                 rpmFuelCurve=[{'rpm': 2300, 'altFt': 4000, 'fuelFlowPerHour': 38, 'tasKt': 150}, {'rpm': 2500, 'altFt': 4000, 'fuelFlowPerHour': 46},
                               {'rpm': 2300, 'altFt': 8000, 'fuelFlowPerHour': 34}, {'rpm': 2500, 'altFt': 8000, 'fuelFlowPerHour': 40},
                               {'rpm': 2000, 'altFt': None, 'fuelFlowPerHour': 30}])
    sheet.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, sheet)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XGRP')
    groups = "[...document.querySelectorAll('[data-module=aircraft] details[data-rpmgroup]')].map(d => [d.dataset.rpmgroup, d.open, d.querySelector('summary').textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim()])"
    g = c.js(groups)
    n2 = tx(SX, 'rpmN', c.lang).replace('{n}', '2')
    c.eq(g, [['', False, norm(f"{tx(SX, 'rpmNoAlt', c.lang)} · {tx(SX, 'rpmN1', c.lang)}")], ['4000', False, norm(f'4000 ft · {n2}')], ['8000', False, norm(f'8000 ft · {n2}')]],
         'three curves: three folded groups, the rows without altitude first', what='groups')
    c.eq(c.js(f"document.querySelector('{M} {SHEETS} input[data-rpm=\"0\"][data-rk=tasKt]')?.value"), '150', 'the TAS of a row, in its column', what='tasKt')
    c.js("document.querySelector('[data-module=aircraft] details[data-rpmgroup=\"8000\"]').open = true")
    c.tap(f'{M} {SHEETS} [data-do="rpmaddalt"]')   # « + Altitude » (the ergonomist, 23 Dec 2026: the « + Ligne » of the bottom of the card)
    c.until(f"document.querySelectorAll('{M} {SHEETS} input[data-rpm][data-rk=rpm]').length === 6", what='a row is added')
    g = c.js(groups)
    # the row of « + Altitude » stays under the last group until its altitude is typed (the ergonomist, 23 Dec 2026; K2710): no group opens for it
    c.eq([x[:2] for x in g], [['', False], ['4000', False], ['8000', True]], 'the 8000 ft group stays open; the others keep their state', what='after redraw')
    c.eq(c.count(f'{M} {SHEETS} [data-rpmfresh] input[data-rk=rpm]'), 1, 'the new empty row under the last group', what='new row')


_LAUNCHER_STATUS = {'server': True, 'root': '', 'git': True, 'data': False, 'dataGit': False, 'dataRepo': '', 'lfs': False, 'csp': True,
                    'relaxNav': False, 'host': 'TEST', 'lan': False}


def _output_launcher(c, status, text):
    """A FAKE launcher (c.context.route on /__setup/, never a real one) that knows the job stats/output: `status` is what action
    status answers, `text` the journal action read gives; the posted bodies are recorded in st['posts']."""
    import urllib.parse
    st = {'posts': []}

    def handler(route):
        req = route.request
        u = urllib.parse.urlparse(req.url)
        code, body = 200, {}
        if u.path.endswith('/__setup/status'):
            body = _LAUNCHER_STATUS
        elif u.path.endswith('/__setup/regen/job') and req.method == 'POST':
            st['posts'].append(json.loads(req.post_data or '{}'))
            body = {'job': f"j{len(st['posts'])}"}
        elif u.path.endswith('/__setup/regen/job'):
            a = (st['posts'][-1].get('args') or {}) if st['posts'] else {}
            res = (status if a.get('action') == 'status' else {'ok': True, 'name': a.get('name'), 'size': len(text), '_text': text} if a.get('action') == 'read'
                   else {'ok': True, 'set': True} if a.get('action') == 'set' else {'ok': False, 'reason': 'unknown'})
            body = {'id': f"j{len(st['posts'])}", 'state': 'done', 'step': '', 'done': 1, 'total': 1, 'unit': '', 'log': [], 'result': res}
        route.fulfill(status=code, content_type='application/json', body=json.dumps(body))
    c.context.route(re.compile(r'/__setup/'), handler)
    return st


@case('M29', 'Sheets: « Depuis le dossier Output » lists the journals of the workstation\'s X-Plane Output folder through the launcher, reads the ticked ones into the same proposals; without a folder, « Régler le dossier d’X-Plane » leads to the field of Données',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=False, langs4=True,
      rule='SOG-0052 step 2 (AeroDB 5f03149b8: the launcher job stats/output, status / set / read; the path never given whole, label = two last names): '
      'the button only when the job answers and the folder exists; a fake launcher, never a real one')
def m29(c):
    import tempfile
    sheet = dict(EC25, id='XMES', name='XMES', icao='XMES', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
                 rpmFuelCurve=[{'rpm': 2200, 'altFt': 4000, 'fuelFlowPerHour': 35}, {'rpm': 2400, 'altFt': 4000, 'fuelFlowPerHour': 45}])
    sheet.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, sheet)]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'j.csv'
        _journal(f)
        text = f.read_text(encoding='utf-8')
    status = {'ok': True, 'set': True, 'exists': True, 'label': 'X-Plane 12/Output', 'files': [{'name': 'FuelPhaseMonitor_1.csv', 'size': 2048, 'mtime': 1762600000}]}
    st = _output_launcher(c, status, text)
    open_at = lambda: c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
                             wait=False, app='maintenance')
    open_at()
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XMES')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-do=outopen]')", what='« Depuis le dossier Output » (the job answers, the folder exists)')
    c.tap(f'{M} {SHEETS} [data-do="outopen"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-outfile]')", what='the journals of the folder')
    c.ok('X-Plane 12/Output' in (c.text(f'{M} {SHEETS} [data-outlist]') or ''), c.text(f'{M} {SHEETS} [data-outlist]'), 'the folder said by its two last names')
    c.page.check(f'{M} {SHEETS} [data-outfile="0"]')
    c.tap(f'{M} {SHEETS} [data-do="outread"]')
    c.until(f"document.querySelectorAll('{M} {SHEETS} [data-measrow]').length === 2", what='the same proposals as a chosen file')
    reads = [x['args'] for x in st['posts'] if (x.get('args') or {}).get('action') == 'read']
    c.eq([st['posts'][0].get('set'), st['posts'][0].get('verb'), reads], ['stats', 'output', [{'action': 'read', 'name': 'FuelPhaseMonitor_1.csv'}]],
         'the job stats/output asked, the ticked journal read', what='posts')
    # no Output on the workstation: ONE setting, the X-Plane folder of Données (SOG-0521 (1)): « Régler le dossier d'X-Plane » is a link to the field, there is no second field here and nothing is sent
    status.update({'set': False, 'exists': False, 'label': '', 'files': []})
    open_at()
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list again')
    edit_sheet(c, 'XMES')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-outset]')", what='the button « Régler le dossier d’X-Plane »')
    c.eq([c.count(f'{M} {SHEETS} [data-do=outopen]'), c.count(f'{M} {SHEETS} input[data-k=outfolder]'), c.attr(f'{M} {SHEETS} [data-outset]', 'href')],
         [0, 0, '?app=maintenance#data?xplane=1'], 'no folder: no list button, no field of its own, the button leads to the X-Plane folder field of Données', what='outset link')
    c.eq([x['args'] for x in st['posts'] if (x.get('args') or {}).get('action') == 'set'], [], 'and nothing is sent to the launcher from here', what='no set')
    c.check_errors()


@case('M30', 'Sheets: « Courbes » draws the flow against the rpm, one colour per altitude, a legend, and the measured points of « Proposer depuis les mesures » over it',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=False, langs4=True,
      rule='SOG-0055 (decision: the drawing lives in Appareils, the flight tool adjusts the flight, not the data): one curve per altFt of rpmFuelCurve, '
      'the frame chart colours, the legend naming each altitude; the measured level points as squares, a curve\'s colour when at its altitude')
def m30(c):
    import tempfile
    sheet = dict(EC25, id='XMES', name='XMES', icao='XMES', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
                 rpmFuelCurve=[{'rpm': 2200, 'altFt': 4000, 'fuelFlowPerHour': 35}, {'rpm': 2400, 'altFt': 4000, 'fuelFlowPerHour': 45},
                               {'rpm': 2200, 'altFt': 9000, 'fuelFlowPerHour': 30}, {'rpm': 2600, 'altFt': 9000, 'fuelFlowPerHour': 41}])
    sheet.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, sheet)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XMES')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-curves]')", what='the « Courbes » fold')
    r = c.js(f"""() => {{ const d = document.querySelector('{M} {SHEETS} [data-curves]');
        return {{ curves: [...d.querySelectorAll('[data-curve]')].map(g => [g.dataset.curve, g.querySelectorAll('circle').length, g.querySelector('path').getAttribute('stroke')]),
                  legend: [...d.querySelectorAll('[data-legend] span')].map(s => s.textContent.trim()), title: d.querySelector('summary').textContent.trim() }} }}""")
    c.eq([r['title'], r['curves'], r['legend']], [norm(tx(SX, 'curves', c.lang)), [['4000', 2, 'var(--sog-chart-1)'], ['9000', 2, 'var(--sog-chart-2)']], ['4000 ft', '9000 ft']],
         'one curve per altitude, its colour, the legend', what='curves')
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_test.csv'
        _journal(f)
        c.page.set_input_files(f'{M} {SHEETS} input[data-measfile]', str(f))
        c.until(f"document.querySelectorAll('{M} {SHEETS} [data-curves] [data-measmark]').length === 2", what='the two measured points over the curves')
    strokes = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-curves] [data-measmark]')].map(m => m.getAttribute('stroke'))")
    c.eq(strokes, ['var(--sog-chart-1)', 'var(--sog-muted)'], 'the 4000 ft point in the 4000 ft colour; FL100, no curve there: muted', what='marks')


@case('M31', 'Sheets: « Proposer depuis les mesures » also proposes the measured climb (rpm, flow, rate, IAS, throttle said); ticked, it fills the climb of the draft',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=False, langs4=True,
      rule='SOG-0052 suite and SOG-0061 (user, 9 Nov: « les gaz impliquent directement les RPMs […] le throttle est probablement récupérable depuis '
      'les csv »): climb windows (vario ≥ 400 ft/min, 300 s and 20 windows at least) give the climb rpm, flow, rate and IAS; the throttle is said, '
      'never written (no field for it); nothing written before « Enregistrer » and « Appliquer »')
def m31(c):
    import tempfile
    sheet = dict(EC25, id='XMES', name='XMES', icao='XMES', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
                 climb={'rpmNominal': 7100, 'fuelFlowPerHour': 100, 'rateFpm': 1000, 'iasKt': 150},
                 rpmFuelCurve=[{'rpm': 2200, 'altFt': 4000, 'fuelFlowPerHour': 35}, {'rpm': 2400, 'altFt': 4000, 'fuelFlowPerHour': 45}])
    sheet.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, sheet)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XMES')
    head = ['schema_version', 'aircraft_icao', 'aircraft_file', 'registration', 'flight_id', 'phase', 'duration_sec', 'mean_fuel_flow_kg_h',
            'fuel_coverage_pct', 'engine_count', 'engine_fuel_flow_kg_h', 'mean_pressure_altitude_ft', 'mean_ias_kt', 'mean_tas_kt',
            'mean_vertical_speed_fpm', 'mean_engine_rpm', 'mean_throttle_pct', 'quality_flags']
    rows = [['0.4.1', 'XMES', 'x.acf', 'F-TEST', 'A', 'CLIMB', 15, 120, 100, 1, 120, 3000 + i * 300, 160, 175, 1500, 8000, 95, ''] for i in range(24)]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_climb.csv'
        f.write_text('\n'.join(','.join(str(x) for x in r) for r in [head] + rows), encoding='utf-8')
        c.page.set_input_files(f'{M} {SHEETS} input[data-measfile]', str(f))
        c.until(f"!!document.querySelector('{M} {SHEETS} [data-measphase=climb]')", what='the measured climb proposed')
    line = norm(c.text(f'{M} {SHEETS} [data-measphase=climb]'))
    for want in ('8000 rpm', '120 kg/h', '1500 ft/min', 'IAS 160 kt', norm(tx(SX, 'measThrottle', c.lang).replace('{p}', '95')), '7100 rpm'):
        c.ok(want in line, line, f'the climb line says « {want} »')
    c.page.check(f'{M} {SHEETS} [data-measph=climb]')
    c.tap(f'{M} {SHEETS} [data-do="measadd"]')
    c.until(f"document.querySelector('{M} {SHEETS} input[data-path=\"climb.rpmNominal\"]')?.value === '8000'", what='the climb of the draft takes the measured rpm')
    c.eq([c.js(f"document.querySelector('{M} {SHEETS} input[data-path=\"climb.{k}\"]')?.value") for k in ('rateFpm', 'iasKt')], ['1500', '160'],
         'rate and IAS of the measured climb in the draft', what='climb fields')
    c.eq(sheet_of(c, 'XMES')['climb']['rpmNominal'], 7100, 'nothing written before « Enregistrer » and « Appliquer »', what='stored')


# § 10.38 step 1: two invented airlines of one repository (aaa: an EC25, bbb: a C-130J), the index the migration writes
def airline_docs(index=True):
    """The documents of two airlines (never the user's): index, settings and fleet of aaa and bbb; index=False: the airline of today only."""
    if not index:
        return []
    return [['airline/index.json', {'schema': 1, 'airlines': [{'code': 'aaa', 'name': 'Alpha Air'}, {'code': 'bbb', 'name': 'Bravo Air'}]}, 'document'],
            ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air'}, 'document'],
            ['airline/aaa/fleet.json', {'schema': 1, 'aircraft': [{'registration': 'F-AAAA', 'type': 'EC25'}]}, 'document'],
            ['airline/bbb/settings.json', {'schema': 1, 'name': 'Bravo Air'}, 'document'],
            ['airline/bbb/fleet.json', {'schema': 1, 'aircraft': [{'registration': 'F-BBBB', 'type': 'C30J'}]}, 'document']]


def set_airline(c, code):
    """Chooses the current airline as Réglages › Compagnie does (FrameData.setAirline: the event frame-data-airline)."""
    c.eq(c.js("(code) => window.FrameData.setAirline(code)", code), True, f'the airline {code} is chosen', what='setAirline')


@case('M32', 'Fleet: the fleet of the current airline (airline/<code>/fleet.json), followed when the airline changes, added to in its own file; without an index, airline/fleet.json',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='V3 spec 10.38 step 1: the fleet screen reads and writes the fleet of FrameData.airline() (root + fleet.json); frame-data-airline redraws; no index: as before')
def m32(c):
    c.open('aircraft', docs=LEVEL3 + airline_docs(), wait=False, app='maintenance')
    c.until(f"document.querySelectorAll('{M} [data-reg]').length === 1", timeout=15000, what='the fleet of Alpha Air')
    c.eq(regs(c), ['F-AAAA'], 'Alpha Air: F-AAAA', what='aaa')
    set_airline(c, 'bbb')
    c.until(f"(document.querySelector('{M} [data-reg]')?.dataset.reg) === 'F-BBBB'", what='Bravo Air: F-BBBB')
    c.tap(f'{M} [data-do="add"]')
    c.until(f"!!document.querySelector('{M} [data-pane=edit]')", what='the editor opens')
    c.page.fill(f'{M} [data-f="registration"]', 'F-BNEW')
    c.page.fill(f'{M} [data-f="type"]', 'C30J')
    c.tap(f'{M} [data-do="save"]')
    d = c.until_doc('airline/bbb/fleet.json', lambda d: any(a.get('registration') == 'F-BNEW' for a in (d or {}).get('aircraft') or []), 'written in Bravo Air\'s fleet',
                    timeout=8000)
    c.eq(sorted(a['registration'] for a in d['aircraft']), ['F-BBBB', 'F-BNEW'], 'Bravo Air\'s fleet, nothing else', what='bbb fleet')
    c.eq(sorted(a['registration'] for a in c.doc('airline/aaa/fleet.json')['aircraft']), ['F-AAAA'], 'Alpha Air\'s fleet untouched', what='aaa fleet')


@case('M33', 'Sheets: the provenance is a mark at the end of a label (its title says it), each card says its distinct sources once; the long explanations are in the help',
      'M', tags=('aircraft',), designs=('standard',), screens=True, langs4=True,
      rule='SOG-0057, V3 spec 10.43: no provenance line under a field; a mark whose title says the source and the date; a « Sources » line per card '
      '(distinct sources); « Carburant en volume » and « Densité » keep a line of sixty signs at most and a « ? » to their anchor of the help ×4')
def m33(c):
    open_sheets(c)
    edit_sheet(c, 'EC25')
    r = c.js(f"""(() => {{ const root = document.querySelector('{M} {SHEETS}');
        const marks = [...root.querySelectorAll('[data-origin]')];
        const card = root.querySelector('[data-origin="cruise.tasKt"]').closest('details');
        const src = (card.querySelector('[data-sources]')?.textContent || '').trim();
        return {{ small: root.querySelectorAll('small.ac-origin').length, kinds: [...new Set(marks.map(m => m.tagName + '.' + m.className + ':' + m.textContent))],
                  title: root.querySelector('[data-origin="cruise.tasKt"]').getAttribute('title'), src,
                  hints: ['fuelAsVolume', 'fuelDensityKgPerL'].map(p => {{ const h = root.querySelector('[data-help="' + p + '"]');
                    return [h.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim().length, h.querySelector('a[data-helplink]')?.getAttribute('href')] }}) }} }})()""")
    c.eq([r['small'], r['kinds']], [0, ['SPAN.ac-mark:•']], 'no provenance line under a field: a mark « • » at the end of the label', what='marks')
    c.ok(r['title'].startswith('lnmperf') and '28' in r['title'], r['title'], 'the mark\'s title says the source and the date')
    parts = [x.strip() for x in r['src'].split(':', 1)[-1].split(',')]
    c.ok(parts and len(parts) == len(set(parts)) and any(x.startswith('lnmperf') for x in parts), r['src'], 'the card\'s « Sources » line: its distinct sources, once each')
    c.eq([h[1] for h in r['hints']], ['#help?m=aircraft&a=aircraft-fuel-volume', '#help?m=aircraft&a=aircraft-fuel-density'], 'a « ? » to the anchor of each notion', what='links')
    c.ok(all(h[0] <= 62 for h in r['hints']), r['hints'], 'a line of sixty signs at most (and the « ? »)')
    for lang in ('fr', 'en', 'de', 'es'):
        text = (ROOT / 'modules' / 'aircraft' / 'help' / f'{lang}.md').read_text(encoding='utf-8')
        c.ok('<a id="aircraft-fuel-volume"></a>' in text and '<a id="aircraft-fuel-density"></a>' in text, lang, f'the two explanations in the help ({lang}) with their anchors')


@case('M34', 'Sheets: « Compléter depuis une autre fiche… » shows no other sheet until asked (no select pre-chosen); a search, then the review',
      'M', tags=('aircraft',), designs=('standard',), screens=True, langs4=True,
      rule='SOG-0073 (user, 9 Nov: « on choisit de modifier la caravelle, et c\'est « douglas dc-3 » qui apparaît […] très perturbant »): a button, one '
      'line; the aircraft search of aerodb (the Flight step\'s) lists the other sheets, the open one never; a tap → the review of the completion')
def m34(c):
    open_sheets(c)
    edit_sheet(c, 'C30J')
    bar = c.js(f"(() => {{ const b = document.querySelector('{M} {SHEETS} [data-do=fillopen]'); return {{ select: document.querySelectorAll('{M} {SHEETS} select[data-k=fillfrom]').length, "
               f"card: b ? b.closest('.f-card').textContent : '', box: document.querySelectorAll('{M} {SHEETS} [data-fillbox]').length }} }})()")
    c.eq([bar['select'], bar['box'], 'EC25' in bar['card']], [0, 0, False], 'no select, no list, no other sheet named before it is asked', what='closed')
    c.tap(f'{M} {SHEETS} [data-do="fillopen"]')
    c.until(f"document.activeElement === document.querySelector('{M} {SHEETS} input[data-k=fillq]')", what='the search opens, focused')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-fillres] [data-id=EC25]')", what='the other sheets listed')
    c.eq(c.count(f'{M} {SHEETS} [data-fillres] [data-id=C30J]'), 0, 'the open sheet is never offered', what='self')
    c.tap(f'{M} {SHEETS} [data-fillres] [data-do="fill"][data-id="EC25"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review of the completion')


@case('M35', 'Sheets: a sticky line heads the editor, the sheet\'s name and its unit of reading; the unit leads to its choice',
      'M', tags=('aircraft',), designs=('standard',), screens=True, langs4=True,
      rule='SOG-0074 (the unit is the module\'s): the editor\'s head stays at the top while scrolling (position sticky), « lb · lb/h » for an lb sheet; '
      'a tap focuses « Carburant lu et saisi en »')
def m35(c):
    lb = dict(EC25, id='XLBS', name='XLBS', icao='XLBS', unit='lb', usableFuel=4000, cruise={'tasKt': 141, 'fuelFlowPerHour': 1000})
    lb.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, lb)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XLBS')
    h = c.js(f"(() => {{ const e = document.querySelector('{M} {SHEETS} [data-edithead]'); return {{ pos: getComputedStyle(e).position, "
             f"name: e.querySelector('b').textContent, unit: e.querySelector('[data-do=unitgo]').textContent.trim() }} }})()")
    c.eq(h, {'pos': 'sticky', 'name': 'XLBS', 'unit': 'lb · lb/h'}, 'a sticky head: the name and the unit', what='head')
    c.tap(f'{M} {SHEETS} [data-do="unitgo"]')
    c.until(f"document.activeElement === document.querySelector('{M} {SHEETS} select[data-k=vunit]')", what='the unit choice has the focus')


@case('M36', 'Sheets: measured levels on the ladder of significant levels (FL181 → FL200), an interpolated level greyed « extrapolé », accepted windows kept on the device',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=False, langs4=True,
      rule='SOG-0075 (user, 9 Nov: « FL181, c\'est très étrange comme niveau. « < 5000, FL100 FL150 FL200 FL300 FL450 » […] conserver les données brutes »): '
      'ground to 5000 by 1000 then FL100 … FL450 by 50; a level between two measured ones at the same rpm interpolated in pressure, said; the accepted '
      'raw windows in cache/aircraft/raw/<sheet>.json (device, never published); the sheet stays the source')
def m36(c):
    import tempfile
    sheet = dict(EC25, id='XMES', name='XMES', icao='XMES', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
                 rpmFuelCurve=[{'rpm': 2200, 'altFt': 4000, 'fuelFlowPerHour': 35}, {'rpm': 2400, 'altFt': 4000, 'fuelFlowPerHour': 45}])
    sheet.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, sheet)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XMES')
    head = ['schema_version', 'aircraft_icao', 'aircraft_file', 'registration', 'flight_id', 'phase', 'duration_sec', 'mean_fuel_flow_kg_h',
            'fuel_coverage_pct', 'engine_count', 'engine_fuel_flow_kg_h', 'mean_pressure_altitude_ft', 'mean_ias_kt', 'mean_tas_kt',
            'mean_vertical_speed_fpm', 'mean_engine_rpm', 'quality_flags', 'start_utc']
    rows = [['0.4.1', 'XMES', 'x.acf', 'F-TEST', 'A', 'CRUISE', 15, 50, 100, 1, 50, 18100, 150, 200, 0, 2500, '', f'2026-11-09T08:{i:02d}:00Z'] for i in range(8)]
    rows += [['0.4.1', 'XMES', 'x.acf', 'F-TEST', 'B', 'CRUISE', 15, 60, 100, 1, 60, 5000, 150, 170, 0, 2500, '', f'2026-11-09T09:{i:02d}:00Z'] for i in range(8)]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'FuelPhaseMonitor_ladder.csv'
        f.write_text('\n'.join(','.join(str(x) for x in r) for r in [head] + rows), encoding='utf-8')
        c.page.set_input_files(f'{M} {SHEETS} input[data-measfile]', str(f))
        c.until(f"document.querySelectorAll('{M} {SHEETS} [data-measrow]').length === 4", what='FL050, FL100 and FL150 interpolated, FL200 measured')
    got = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-measrow]')].map(l => [l.dataset.measrow, l.hasAttribute('data-extrapolated'), l.classList.contains('f-muted')])")
    c.eq(got, [['5000|2500', False, False], ['10000|2500', True, True], ['15000|2500', True, True], ['20000|2500', False, False]],
         'FL181 → FL200 (the ladder); FL100 and FL150 between, interpolated in pressure, greyed', what='ladder')
    c.ok(norm(tx(SX, 'measExtrap', c.lang)) in norm(c.text(f'{M} {SHEETS} [data-measrow="10000|2500"]') or ''), 'no word', 'an interpolated level is said « extrapolé »')
    c.page.check(f'{M} {SHEETS} [data-measrow="20000|2500"] input')
    c.tap(f'{M} {SHEETS} [data-do="measadd"]')
    d = c.until_doc('cache/aircraft/raw/XMES.json', lambda d: d and len(d.get('windows') or []) == 8, 'the eight accepted windows kept on the device')
    c.eq(sorted({w['flight_id'] for w in d['windows']}), ['A'], 'the windows of the accepted point only (flight A, FL200)', what='raw')


@case('M25', 'Sheets: the fuel is read and typed in the unit chosen (kg, lb, l, US gal); the sheet keeps its stored unit, an untouched value unchanged',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0032 (« toujours pas de possibilité de lire / écrire en kg ou lb/h ? »): the editor reads and writes in the unit chosen, by '
      'the frame rules (frame/lib/fuel_units.js), the unit beside each field; the JSON keeps its unit; a sheet typed in lb/h read in kg/h '
      'gives the same curve')
def m25(c):
    lb = dict(EC25, id='XLBS', name='XLBS', icao='XLBS', unit='lb', usableFuel=4000, cruise={'tasKt': 141, 'fuelFlowPerHour': 1000},
              rpmFuelCurve=[{'rpm': 2000, 'altFt': None, 'fuelFlowPerHour': 800}, {'rpm': 2400, 'altFt': None, 'fuelFlowPerHour': 1000}])
    lb.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, lb)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XLBS')
    ff = f'{M} {SHEETS} input[data-path="cruise.fuelFlowPerHour"]'
    c.eq(c.js(f"document.querySelector('{ff}').value"), '1000', 'read in its own unit first (lb/h)', what='lb/h')
    c.page.select_option(f'{M} {SHEETS} select[data-k="vunit"]', 'kg')
    c.until(f"document.querySelector('{ff}')?.value === '454'", what='read in kg/h: 1000 lb/h = 453.6 kg/h, shown « 454 » (SOG-0220: four significant digits, no decimal from three digits)')
    lab = c.js(f"document.querySelector('{ff}').closest('label').textContent")
    c.ok('(kg/h)' in lab, lab, 'the unit is written beside the field')
    # the RPM table: inputs on a computer screen, its rows read only otherwise (RPM, flow, TAS: no « ft » column since afa4bd409f)
    curve = c.js(f"""(() => {{ const i = [...document.querySelectorAll('{M} {SHEETS} input[data-rpm][data-rk=fuelFlowPerHour]')].map(i => i.value);
        return i.length ? i : [...document.querySelectorAll('{M} {SHEETS} details.f-card table tbody tr td:nth-child(2)')].map(td => td.textContent.trim()) }})()""")
    c.eq(curve, ['363', '454'], 'the curve read in kg/h, by the rule of SOG-0220', what='curve kg/h')
    c.ok(c.count(f'{M} {SHEETS} [data-vunitnote]') == 1, 'no note', 'the conversion is said')
    # a value typed in kg/h is stored in lb/h; the untouched ones stay exactly as they were
    open_group(c, 'cruise.fuelFlowPerHour')
    c.page.fill(ff, '500')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    paths = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] input[data-path]')].map(i => i.dataset.path)")
    c.eq(paths, ['cruise.fuelFlowPerHour'], 'only the typed field changes (no rounding of the others)', what='review rows')
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/XLBS.json', lambda d: d and d['cruise']['fuelFlowPerHour'] != 1000, 'the typed value is written')
    c.eq([d['unit'], round(d['cruise']['fuelFlowPerHour'], 1), d['usableFuel'], [r['fuelFlowPerHour'] for r in d['rpmFuelCurve']]],
         ['lb', 1102.3, 4000, [800, 1000]], 'stored in lb: 500 kg/h = 1102.3 lb/h; the rest unchanged', what='stored')


@case('M15', 'Sheets: a ChatGPT reply is read into the review; « Appliquer » writes it stamped « chatgpt »', 'M', tags=('aircraft',), designs=('standard',),
      screens=False,
      rule='modules/aircraft SPEC 4: the ChatGPT reply (any shape: the aerodb reader) is a source like the others; preview, then a write through '
      'sheets.put with the source chatgpt')
def m15(c):
    open_sheets(c)
    edit_sheet(c, 'EC25')
    reply = 'Voici la fiche :\n```json\n{"id": "EC25", "cruise": {"tasKt": 148, "ceilingFt": 19000}}\n```'
    c.js(f"(() => {{ const d = document.querySelector('{M} {SHEETS} textarea[data-k=gptreply]').closest('details'); if (d) d.open = true }})()")
    c.page.fill(f'{M} {SHEETS} textarea[data-k="gptreply"]', reply)
    c.tap(f'{M} {SHEETS} [data-do="gptread"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review of the reply')
    c.eq(sheet_of(c, 'EC25')['cruise']['tasKt'], 141, 'nothing is written before « Appliquer »', what='file before apply')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/EC25.json', lambda d: d and d['cruise']['tasKt'] == 148, 'the reply is written')
    c.eq(d['_fields']['cruise.tasKt']['source'], 'chatgpt', 'the stamp names ChatGPT', what='_fields')



_KIND_JS = """async (lang) => { const M = await import('/frame/lib/mission_categories.js'), i = Math.max(0, M.LANGS.indexOf(lang)); return M.KIND_NAMES.sog[i] }"""


@case('M37', 'Fleet says whose fleet it is — « Flotte de Alpha Air · Escadrille SO » —; in Sheets the name of a sheet is the button that opens it (the whole line too), no lone button on the right',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0190 (user: « dans la page de flotte, on ne sait pas de quelle compagnie on parle. … pourquoi un clic sur « caravelle III » si on a '
      'cherché, ne permet pas directement de modifier ? le bouton est à droite, la souris est à gauche… un simple titre cliquable suffirait »): '
      'the airline and its kind from the source of SOG-0181 (mission_categories airlineText); captures 390 and 1 280')
def m37(c):
    docs = [d if d[0] != 'airline/aaa/settings.json' else ['airline/aaa/settings.json', {'schema': 1, 'name': 'Alpha Air', 'kind': 'sog'}, 'document'] for d in airline_docs()]
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        c.open('aircraft', docs=LEVEL3 + docs + [['cache/aircraft/ui.json', {'view': 'fleet'}, 'cache']], wait=False, app='maintenance')
        c.until(f"document.querySelectorAll('{M} [data-reg]').length === 1", timeout=15000, what='the fleet of Alpha Air')
        set_airline(c, 'aaa')
        kind = c.js(_KIND_JS, c.lang)
        c.until(f"(w) => (document.querySelector('{M} [data-fleetof]')?.textContent || '').includes(w)", f'Alpha Air · {kind}', timeout=8000,
                what='the head says whose fleet it is')
        one = {'fr': '1 aéronef', 'en': '1 aircraft', 'de': '1 Luftfahrzeug', 'es': '1 aeronave'}[c.lang]
        c.eq(c.js(f"(document.querySelector('{M} [data-count]')?.textContent || '').trim()"), one, f'{w} px: one aircraft said in the singular', what='count')
        c.shot(f'M37_fleet_{c.design}_{w}_{c.lang}.png')
        # Sheets: the name is the button, no lone button at the end of the line
        open_sheets(c)
        c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=10000, what='the sheets are listed')
        rows = c.js(f"""[...document.querySelectorAll('{M} {SHEETS} .f-item[data-id]')].map(r => {{ const b = r.querySelectorAll('button');
            return {{ n: b.length, name: b[0]?.classList.contains('ac-sheetname') && b[0].dataset.do === 'edit', lone: !!r.querySelector(':scope > .f-row > button') }} }})""")
        c.ok(rows and all(r['n'] == 1 and r['name'] and not r['lone'] for r in rows), rows, f'{w} px: one button per line, the name, none alone on the right')
        c.shot(f'M37_sheets_{c.design}_{w}_{c.lang}.png')
        # a tap on the line, away from the name, opens the sheet
        first = c.js(f"document.querySelector('{M} {SHEETS} .f-item[data-id]').dataset.id")
        c.js(f"(() => {{ const r = document.querySelector('{M} {SHEETS} .f-item[data-id]'), m = r.querySelector('.f-muted:last-child') || r; m.click(); return true }})()")
        c.until(f"!!document.querySelector('{M} {SHEETS} [data-do=save]')", timeout=8000, what=f'a tap on the line of {first} opens it')



# SOG-0220: an invented sheet kept in lb with what an import's conversion left (more than three decimals), and one value typed by hand
_S220 = {'id': 'XT220', 'name': 'XT220', 'icao': 'XT22', 'unit': 'lb', 'usableFuel': 2400, 'updated_at': '2026-10-28T10:00:00Z',
         'cruise': {'tasKt': 280, 'fuelFlowPerHour': 12407.61611576491, 'rpmNominal': 1900}, 'climb': {'fuelFlowPerHour': 429.9014112605113}}


@case('M38', 'Sheets: a converted fuel value is shown with four significant digits at most (« 12407.61611576491 lb/h » → « 12410 »); a typed value stays as typed; the sheet keeps its value until the field is edited',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0220 (user, 10 Nov: « la conversion des unités ne garde que 2 chiffres significatifs (à l\'affichage). si l\'utilisateur change les données, '
      'on prend ce qu\'il a saisi »; refused on 13 Nov, 16 h 59: « trois ou 4 chiffres avant la virgule, max 2 après si moins de 3 chiffres '
      'avant. au total, max 4 chiffres significatifs »); captures 390 and 1 280')
def m38(c):
    fu = lambda path: c.js(f"(document.querySelector('{M} {SHEETS} input[data-fu][data-path=\"{path}\"]') || {{}}).value")
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        sid = f'XT{w}{c.lang.upper()}'  # an id of its own per run: AeroDB keeps the sheets written by an earlier run of this browser
        sheet = dict(_S220, id=sid, name=sid)
        c.open('aircraft', docs=LEVEL3 + [[f'aircraft/sheets/{sid}.json', sheet, 'document'], TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
               wait=False, app='maintenance')
        edit_sheet(c, sid)
        c.eq(fu('cruise.fuelFlowPerHour'), '12410', f'{w} px: what a conversion left, at four significant digits', what='kept artefact')
        c.eq(fu('usableFuel'), '2400', 'a value as typed stays as typed', what='typed')
        c.js(f"document.querySelector('{M} {SHEETS} input[data-fu][data-path=\"cruise.fuelFlowPerHour\"]')?.closest('details')?.setAttribute('open', '')")
        c.js(f"document.querySelector('{M} {SHEETS} input[data-fu][data-path=\"cruise.fuelFlowPerHour\"]').scrollIntoView({{block: 'center'}})")
        c.shot(f'M38_{c.design}_{w}_{c.lang}.png')
        # read in kg: every value converted, at four significant digits, no decimal from three digits before the point
        c.page.select_option(f'{M} {SHEETS} select[data-k="vunit"]', 'kg')
        c.until(f"(document.querySelector('{M} {SHEETS} input[data-fu][data-path=\"usableFuel\"]') || {{}}).value === '1089'", what=f'{w} px: 2 400 lb → « 1089 » kg')
        c.eq(fu('cruise.fuelFlowPerHour'), '5628', '12 407.6 lb/h → « 5628 » kg/h', what='converted')
        # saved without touching the field: the sheet keeps its value; a value typed is taken as typed
        c.page.select_option(f'{M} {SHEETS} select[data-k="vunit"]', 'lb')
        c.until(f"(document.querySelector('{M} {SHEETS} input[data-fu][data-path=\"usableFuel\"]') || {{}}).value === '2400'", what='back in lb')
        open_group(c, 'cruise.fuelFlowPerHour')
        c.page.fill(f'{M} {SHEETS} input[data-fu][data-path="cruise.fuelFlowPerHour"]', '12500.5')
        c.tap(f'{M} {SHEETS} [data-do="save"]')
        c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
        c.eq(c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] input[data-path]')].map(i => i.dataset.path)"), ['cruise.fuelFlowPerHour'],
             f'{w} px: only the edited field is proposed — the value shown rounded is not « changed »', what='review rows')
        clear_notes(c)
        c.tap(f'{M} {SHEETS} [data-do="apply"]')
        d = c.until_doc(f'aircraft/sheets/{sid}.json', lambda d: d and (d.get('cruise') or {}).get('fuelFlowPerHour') == 12500.5, 'the typed value written', timeout=8000)
        c.eq([d['cruise']['fuelFlowPerHour'], d['climb']['fuelFlowPerHour']], [12500.5, 429.9014112605113], f'{w} px: the untouched value kept, the typed one taken as typed', what='saved')



@case('M39', 'Aircraft: one view per entry — from Compagnie (#aircraft?view=fleet) the Fleet only, from Maintenance (#aircraft?view=sheets) the Sheets only, titled with its name, no bar of two views; an old address keeps both',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0231 (user, 10 Nov: « 2 entrées » of Compagnie, not a fourth application; V3 Frame adds the entries in frame/app.js APPS); captures 390 and 1 280')
def m39(c):
    docs = LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + SHEET_DOCS + [TYPES]
    title = "(document.querySelector('[data-module=aircraft] > h1')?.textContent || '').trim()"
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        # the module's side (the entry of Compagnie is V3 Frame's, frame/app.js APPS: its case opens it from there)
        c.open('aircraft?view=fleet', docs=docs, wait=False, app='maintenance')
        c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what=f'{w} px: the Fleet asked by the address')
        c.eq([c.count(f'{M} [data-view]'), c.js(title)], [0, tx(AC, 'fleet', c.lang)], 'the Fleet only, titled « Flotte », no bar of two views', what='company')
        c.shot(f'M39_{c.design}_{w}_{c.lang}_delivered.png')
        c.open('aircraft?view=sheets', docs=docs, wait=False, app='maintenance')
        c.until(f"!!document.querySelector('{M} {SHEETS}')", timeout=15000, what=f'{w} px: the Sheets, from Maintenance')
        c.eq([c.count(f'{M} [data-view]'), c.js(title)], [0, tx(AC, 'sheets', c.lang)], 'the Sheets only, titled « Fiches »', what='maintenance')
    c.open('aircraft', docs=docs, wait=False, app='maintenance')
    c.until(f"document.querySelectorAll('{M} [data-view]').length === 2", timeout=15000, what='an old address: both views, as before')



@case('M41', 'Vocabulary: in French, the texts of the fleet, the sheets and the choice of the aircraft say « aéronef », never « appareil »', 'M',
      static=True, rule='SOG-0242 (user, 11 Nov: « aéronefs »): « appareil » stays the phone, tablet or workstation; an aeroplane or a helicopter is an '
      '« aéronef » (French only; en / de / es unchanged)')
def m41(c):
    import re
    from lib import tx_row
    keys = {'modules/fuel/module.js': ['aircraft', 'acChange', 'loadingRefs', 'acNone', 'noSheet', 'sumAircraft', 'coType', 'sheetsIntro',
                                       'newFlightDone', 'levelAutoNoSheet'],
            'modules/aircraft/meta.js': ['title'],  # SOG-0728 T1: the meta of the module (its title) moved word for word into meta.js
            'modules/aircraft/module.js': ['none', 'noHit', 'count', 'count1', 'statusCount'],
            'modules/aircraft/sheets_texts.js': ['coType'],
            'modules/missions/module.js': ['secPayload', 'searchHint', 'aircraft'],
            'modules/flightlog/module.js': ['aircraft']}
    bad = []
    for path, ks in keys.items():
        for k in ks:
            fr = tx_row(path, k)[0]
            if re.search(r'\bappareils?\b', fr, re.I):
                bad.append(f'{path} {k}: {fr[:80]}')
    c.ok(not bad, bad, 'no « appareil » for an aircraft in these French texts')
    c.ok(re.search(r'\baéronefs?\b', tx_row('modules/fuel/module.js', 'acNone')[0]) is not None, tx_row('modules/fuel/module.js', 'acNone')[0],
         '« Aucun aéronef : cherchez-le. »')



@case('M42', 'Aircraft sheet: « Propriétaire ou exploitant » with one line that says what is expected, « En vol » instead of « Exploitation », the callsigns said with an example',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0268 (user: « « exploitant » et « exploitation ». qu\'est-ce à dire ? »): two near words for two different things, neither saying what is '
      'expected; captures 390 and 1 280')
def m42(c):
    A = 'modules/aircraft/module.js'
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        c.open('aircraft', app='maintenance')
        c.until(f"!!document.querySelector('{M} [data-do=add]')", timeout=15000, what='the fleet')
        c.tap(f'{M} [data-do="add"]')
        c.until(f"!!document.querySelector('{M} [data-pane=edit]')", timeout=8000, what='a new aircraft')
        legends = [norm(x) for x in c.js(f"[...document.querySelectorAll('{M} [data-pane=edit] legend')].map(l => l.textContent)")]
        c.ok(norm(tx(A, 'operation', c.lang)) in legends and 'Exploitation' not in legends, legends, f'{w} px: « En vol », never « Exploitation »')
        lab = norm(c.js(f"document.querySelector('{M} [data-f=operator]').closest('label').textContent"))
        c.ok(norm(tx(A, 'operator', c.lang)) in lab, lab, 'the field says « Propriétaire ou exploitant »')
        c.eq(norm(c.text(f'{M} [data-hint="operator"]') or ''), norm(tx(A, 'operatorHint', c.lang)), 'one line says what is expected', what='operator hint')
        c.ok('SAMU66' in (c.text(f'{M} [data-hint="callsigns"]') or ''), c.text(f'{M} [data-hint="callsigns"]'), 'the callsigns said with an example')
        c.js(f"document.querySelector('{M} [data-f=operator]').scrollIntoView({{block: 'center'}})")
        c.shot(f'M42_{c.design}_{w}_{c.lang}_delivered.png')



@case('M43', 'Fleet: « Aucun aéronef ne correspond » offers « Créer F-BHHH » (what was typed, as a registration) and « Rechercher sur rzjets.net », a link to a new tab',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0269 (user: « je tape « fbhhh » « aucun aéronef ne correspond ». on devrait aussi avoir un lien « créer » ») and SOG-0271 (a link that '
      'opens rzjets.net in a new tab at the registration; the suite never reads that site); captures 390 and 1 280')
def m43(c):
    A = 'modules/aircraft/module.js'
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        c.open('aircraft', app='maintenance')
        c.until(f"!!document.querySelector('{M} input[data-k=q]')", timeout=15000, what='the fleet and its search')
        c.page.fill(f'{M} input[data-k="q"]', 'fbhhh')
        c.until(f"!!document.querySelector('{M} [data-do=addq]')", timeout=5000, what=f'{w} px: « Créer » under « Aucun aéronef ne correspond »')
        c.eq(norm(c.text(f'{M} [data-do="addq"]') or ''), norm(tx(RA, 'createReg', c.lang).replace('{reg}', 'F-BHHH')), 'what was typed, as a registration',
             what='create')
        link = c.js(f"(() => {{ const a = document.querySelector('{M} a[data-rzjets]'); return a && [a.getAttribute('href'), a.target, a.rel] }})()")
        c.eq(link, ['https://rzjets.net/aircraft/?registry=FBHHH', '_blank', 'noopener noreferrer'], 'a link to a new tab at the registration, never read by the suite',
             what='rzjets link')
        c.js(f"document.querySelector('{M} [data-do=addq]').scrollIntoView({{block: 'center'}})")
        c.shot(f'M43_{c.design}_{w}_{c.lang}_delivered.png')
        c.tap(f'{M} [data-do="addq"]')
        c.until(f"!!document.querySelector('{M} [data-pane=edit]')", timeout=5000, what='the new aircraft')
        c.eq(c.js(f"document.querySelector('{M} [data-f=registration]').value"), 'F-BHHH', 'the registration filled', what='registration')



@case('M44', 'Fleet count: « 0 aéronef », « 1 aéronef », « 2 aéronefs » in French; « 0 aircraft », « 1 aircraft » elsewhere by each language\'s rule',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='the user\'s recette of 12 Nov (« 0 aéronefs » seen on the Fleet; the ergonomist: 0 and 1 singular in French, check the rule in the four '
      'languages)')
def m44(c):
    c.open('aircraft', app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-count]')", timeout=15000, what='the fleet count')
    got = norm(c.text(f'{M} [data-count]') or '')
    want = {'fr': '0 aéronef', 'en': '0 aircraft', 'de': '0 Luftfahrzeuge', 'es': '0 aeronaves'}[c.lang]
    c.eq(got, want, 'an empty fleet said by the rule of the language (French: 0 is singular)', what='count')



# SOG-0270: an INVENTED register in the shape of the contract of aircraft/registry (frame/aerodb/INTEGRATION.md « French aircraft
# registry »): registration, maker, model, serial, home aerodrome; no person anywhere (the verb has none)
_REG_ROWS = [{'reg': 'F-BHHH', 'maker': 'CESSNA', 'model': '172 S', 'serial': '17299901', 'base': 'LFPN'},
             {'reg': 'F-GXYZ', 'maker': 'ROBIN', 'model': 'DR 400-120', 'serial': '9901', 'base': ''},
             {'reg': 'F-PXYZ', 'maker': '', 'model': 'RV-7', 'serial': '70001', 'base': ''},
             *[{'reg': f'F-GC{c}{d}', 'maker': 'CESSNA', 'model': '172 N', 'serial': f'1729{i:04d}', 'base': ''}
               for i, (c, d) in enumerate([('A', 'A'), ('A', 'B'), ('A', 'C'), ('A', 'D'), ('A', 'E'), ('A', 'F'), ('A', 'G'), ('A', 'H')])]]
_REG_TYPES = ['AircraftDB/aircraft_db.json', {'C172': {'description': 'L1P', 'model': 'Cessna 172'}, 'SR2T': {'description': 'L1P', 'model': 'Cirrus SR22T'},
                                              'EC25': {'description': 'H2T', 'model': 'EC225'}}, 'document']


def _registry_launcher(c, absent=False):
    """A FAKE launcher (c.context.route on /__setup/, never a real one) answering the job aircraft/registry by the contract; the posted
    bodies are recorded in st['posts']."""
    import urllib.parse
    st = {'posts': []}

    def answer(a):
        if absent:
            return {'ok': True, 'rows': [], 'count': 0, 'absent': True}
        want = str(a.get('reg') or '').replace('-', '').upper()
        words = str(a.get('type') or '').lower().split()
        rows = [r for r in _REG_ROWS if (not want or r['reg'].replace('-', '') == want) and all(w in f"{r['maker']} {r['model']}".lower() for w in words)]
        lim = a.get('limit', 50)
        return {'ok': True, 'source': 'Registre français des immatriculations, DGAC', 'date': '2026-10-01', 'rows': rows[:lim], 'count': min(len(rows), lim),
                'truncated': len(rows) > lim}

    def handler(route):
        req = route.request
        u = urllib.parse.urlparse(req.url)
        body = {}
        if u.path.endswith('/__setup/status'):
            body = _LAUNCHER_STATUS
        elif u.path.endswith('/__setup/regen/job') and req.method == 'POST':
            st['posts'].append(json.loads(req.post_data or '{}'))
            body = {'job': f"j{len(st['posts'])}"}
        elif u.path.endswith('/__setup/regen/job'):
            post = st['posts'][-1] if st['posts'] else {}
            res = answer(post.get('args') or {}) if (post.get('set'), post.get('verb')) == ('aircraft', 'registry') else {'ok': False}
            body = {'id': f"j{len(st['posts'])}", 'state': 'done', 'step': '', 'done': 1, 'total': 1, 'unit': '', 'log': [], 'result': res}
        route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    c.context.route(re.compile(r'/__setup/'), handler)
    return st


@case('M45', 'Fleet and the French register: under « Aucun aéronef ne correspond » the register line (type, source and date, home aerodrome when it '
      'is there, the type proposed as a SUGGESTION or « non reconnu ») and « Créer à l\'identique »; in a new aircraft, the registrations of a type '
      '(seven, then « n autres »); « registre non déposé » with the Data link',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0270 (user, three uses; AeroDB 7c6ec44ae, verb aircraft/registry): the register model is a LABEL, matched to our types by the local '
      'type base and said « suggestion », never guessed; no person\'s name shown nor asked; a fake launcher in the shape of the contract; captures 390 and 1 280')
def m45(c):
    A = 'modules/aircraft/module.js'
    docs = [_REG_TYPES]
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        st = _registry_launcher(c)
        c.open('aircraft', docs=docs, app='maintenance')
        c.until(f"!!document.querySelector('{M} input[data-k=q]')", timeout=15000, what='the fleet and its search')
        # (1) + (3): a registration the register knows, with its home aerodrome; the type proposed as a suggestion
        c.page.fill(f'{M} input[data-k="q"]', 'fbhhh')
        c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
        c.until(f"!!document.querySelector('{M} [data-regline] [data-regsays]')", timeout=10000, what=f'{w} px: the register line under « Aucun aéronef »')
        says = norm(c.text(f'{M} [data-regsays]') or '')
        c.ok(says.startswith('F-BHHH') and 'CESSNA 172 S' in says and norm(tx(RA, 'regLine', c.lang).split('{type}')[1].split('{date}')[0]) in says
             and '2026' in says and norm(tx(A, 'regBase', c.lang).replace('{b}', 'LFPN')) in says, says,
             'the registration, the register label as it is, the source and its date, the home aerodrome (it is in the register)')
        c.eq(norm(c.text(f'{M} [data-regsug]') or ''), norm(tx(A, 'regSug', c.lang).replace('{t}', 'C172')), 'C172 proposed, said a suggestion', what='suggestion')
        c.ok(all(set(p.get('args', {})) <= {'reg', 'type', 'limit'} for p in st['posts']), st['posts'], 'the verb is asked a registration or a type, nothing else')
        c.js(f"document.querySelector('{M} [data-regline]').scrollIntoView({{block: 'center'}})")
        c.shot(f'M45_{c.design}_{w}_{c.lang}_delivered.png')
        c.tap(f'{M} [data-do="addreg"]')
        c.until(f"!!document.querySelector('{M} [data-pane=edit]')", timeout=5000, what='« Créer à l\'identique »: the new aircraft')
        got = c.js(f"['registration', 'type', 'base', 'operator'].map(k => document.querySelector('{M} [data-f=' + k + ']').value)")
        c.eq(got, ['F-BHHH', 'C172', 'LFPN', ''], 'registration, proposed type and home aerodrome filled; the operator never (no person in the register)', what='filled')
        c.ok(norm(tx(A, 'regFrom', c.lang).replace('{label}', 'CESSNA 172 S')) in norm(c.text(f'{M} [data-regnote]') or ''), c.text(f'{M} [data-regnote]'),
             'the sheet says where the type comes from')
        c.tap(f'{M} [data-do="back"]')
        # a type the base does not know: shown as it is, never guessed; no home aerodrome said when the register has none
        c.page.fill(f'{M} input[data-k="q"]', 'fgxyz')
        c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
        c.until(f"!!document.querySelector('{M} [data-regline] [data-regsays]')", timeout=10000, what='the register line of F-GXYZ')
        says = norm(c.text(f'{M} [data-regsays]') or '')
        c.ok('ROBIN DR 400-120' in says and norm(tx(A, 'regBase', c.lang).split('{b}')[0]) not in says, says, 'the label as it is, no « attaché à »')
        c.eq(norm(c.text(f'{M} [data-regsug]') or ''), norm(tx(A, 'regNoType', c.lang)), 'an unknown type said « non reconnu », never guessed', what='no type')
        # a maker the reader emptied (fewer than ten aircraft: a homebuilder is a person): « constructeur non précisé », the line said by its model
        c.page.fill(f'{M} input[data-k="q"]', 'fpxyz')
        c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
        c.until(f"(document.querySelector('{M} [data-regline] [data-regsays]')?.textContent || '').includes('RV-7')", timeout=10000, what='the register line of F-PXYZ')
        c.ok(norm(tx(RA, 'regNoMaker', c.lang).replace('{model}', 'RV-7')) in norm(c.text(f'{M} [data-regsays]') or ''), c.text(f'{M} [data-regsays]'),
             'the model and « constructeur non précisé »')
        # (2): in a new aircraft, the registrations of a type, seven then « n autres »; one chosen fills the sheet
        c.page.fill(f'{M} input[data-k="q"]', '')
        c.tap(f'{M} [data-do="add"]')
        c.until(f"!!document.querySelector('{M} [data-regsearch] input[data-k=rq]')", timeout=5000, what='the register search in a new aircraft')
        c.page.fill(f'{M} input[data-k="rq"]', 'cessna 172')
        c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
        c.until(f"document.querySelectorAll('{M} [data-regpick]').length === 7", timeout=10000, what='seven registrations of the type')
        c.eq(norm(c.text(f'{M} [data-do=regmore]') or ''), norm(tx(A, 'regMore', c.lang).replace('{n}', '2')), 'then « 2 autres »', what='more')
        c.ok('2026' in (c.text(f'{M} [data-regsource]') or '') and 'DGAC' in (c.text(f'{M} [data-regsource]') or ''), c.text(f'{M} [data-regsource]'), 'the source and its date cited')
        c.js(f"document.querySelector('{M} [data-regsearch]').scrollIntoView({{block: 'start'}})")
        c.shot(f'M45_{c.design}_{w}_{c.lang}_type_delivered.png')
        c.tap(f'{M} [data-do="regmore"]')
        c.until(f"document.querySelectorAll('{M} [data-regpick]').length === 9", timeout=5000, what='all nine')
        c.tap(f'{M} [data-regpick="1"]')
        c.until(f"document.querySelector('{M} [data-f=registration]')?.value === 'F-GCAA'", timeout=5000, what='the chosen registration fills the sheet')
        c.eq(c.js(f"document.querySelector('{M} [data-f=type]').value"), 'C172', 'its type proposed from the local type base', what='type')
        c.context.unroute(re.compile(r'/__setup/'))
    # without the register on the workstation: one line, not an error, and the way to the Data screen
    _registry_launcher(c, absent=True)
    c.open('aircraft', docs=docs, app='maintenance')
    c.until(f"!!document.querySelector('{M} input[data-k=q]')", timeout=15000, what='the fleet and its search')
    c.page.fill(f'{M} input[data-k="q"]', 'fbhhh')
    c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
    c.until(f"!!document.querySelector('{M} [data-regline][data-absent]')", timeout=10000, what='« registre non déposé sur ce poste »')
    # SOG-0315 (Réglages, 13 Nov): « Le déposer dans Données » leads to the Data screen of the MAINTENANCE application, its register fold
    # open (#data alone fell back on the first screen of the application the link was in: Company has no Data module)
    href = c.js(f"document.querySelector('{M} [data-regline] a').getAttribute('href')") or ''
    c.ok(norm(tx(RA, 'regAbsent', c.lang)) in norm(c.text(f'{M} [data-regline]') or '') and 'app=maintenance' in href and href.endswith('#data?registry=1'),
         [c.text(f'{M} [data-regline]'), href], 'the line and its link to Data › French register, in Maintenance')



@case('M46', 'Fleet: an aircraft created from the search (« fnewa » → « Créer F-NEWA ») is in the list at once on return, the search finding it '
      'without its hyphen; the type suggestions, closed, leave no box nor shadow on the ICAO type field', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=False,
      rule='SOG-0313 (user, 13 Nov: « à la création d\'un aéronef, pas de refresh au retour à la liste des aéronefs. il n\'apparaît qu\'avec un '
      'aller retour sur une autre page » ; « rémanence d\'un ombrage sur la saisie du type oaci ») — the search kept « fnewa », which did not '
      'match « F-NEWA »; .ac-sug { display: grid } beat its hidden attribute')
def m46(c):
    c.page.set_viewport_size({'width': 390, 'height': c.height})
    open_fleet(c)
    c.page.fill(f'{M} [data-k="q"]', 'fnewa')
    c.until(f"!!document.querySelector('{M} [data-do=addq]')", timeout=10000, what='« Créer F-NEWA » under « Aucun aéronef ne correspond »')
    c.tap(f'{M} [data-do="addq"]')
    c.until(f"!!document.querySelector('{M} [data-pane=edit]')", what='the editor')
    shown = c.js(f"""(() => {{ const e = document.querySelector('{M} [data-typesug]'); const r = e.getBoundingClientRect();
      return {{ hidden: e.hidden, display: getComputedStyle(e).display, h: Math.round(r.height) }} }})()""")
    c.ok(shown['hidden'] and shown['display'] == 'none', shown, 'the closed suggestion list takes no room and casts no shadow')
    c.page.fill(f'{M} [data-f="type"]', 'C172')
    c.page.keyboard.press('Escape')
    c.tap(f'{M} [data-f="variant"]')
    c.wait(300)
    c.ok(c.js(f"getComputedStyle(document.querySelector('{M} [data-typesug]')).display") == 'none', 'shown', 'left, the suggestions are gone')
    c.tap(f'{M} [data-do="save"]')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", what='back on the list')
    c.until(f"!!document.querySelector('{M} [data-reg=\"F-NEWA\"]')", timeout=5000, what='the new aircraft is in the list at once, without another page')



@case('M47', 'Sheets: the rule of a converted value, on the user\'s five examples — four significant digits at most, no decimal from three '
      'digits before the point, two decimals at most below', 'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=False,
      rule='SOG-0220 refused on 13 Nov, 16 h 59 (« trois ou 4 chiffres avant la virgule, max 2 après si moins de 3 chiffres avant. au total, '
      'max 4 chiffres significatifs »); the five examples written by the ergonomist in the fiche')
def m47(c):
    c.open('aircraft', docs=LEVEL3, wait=False, app='maintenance')
    got = c.js("""async () => { const m = await import('/modules/aircraft/sheets.js');
        return typeof m.convShown === 'function' ? [12407.616, 847.36, 84.736, 8.4736, 0.84736, NaN].map(m.convShown) : null }""")
    c.eq(got, ['12410', '847', '84.74', '8.47', '0.85', ''], '12 407,616 → 12 410 ; 847,36 → 847 ; 84,736 → 84,74 ; 8,4736 → 8,47 ; '
         '0,84736 → 0,85', what='convShown')



@case('M48', 'Fleet: the search is the sheets\' search plus the fleet — « carav » finds the aircraft of a Caravelle type and offers « Caravelle — '
      'S210: add an aircraft of this type », never « Créer C-ARAV »; « Créer » only when nothing answers', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=False,
      rule='SOG-0270 refused on 13 Nov, 17 h 00 (« recherche « caravelle », qui fonctionne partout ailleurs, ne donne rien […] cette recherche '
      'est une évolution de la recherche des fiches, en ajoutant le critère flotte »); the ergonomist\'s order: the fleet\'s aircraft, then the '
      'types, then « Créer » only when the entry has the shape of a registration and nothing answers')
def m48(c):
    fleet = fleet_doc(2)
    fleet['aircraft'].append({'operator': 'ESCADRON TEST', 'type': 'S210', 'variant': '', 'registration': 'F-TCRV', 'callsigns': [], 'base': 'Testville', 'operational': True})
    types = ['AircraftDB/aircraft_db.json', dict(TYPES[1], S210={'description': 'L2J', 'model': 'Caravelle'}), 'document']
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet, 'document'], types], wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what='the fleet list is drawn')
    c.page.fill(f'{M} [data-k="q"]', 'carav')
    c.until(f"!!document.querySelector('{M} [data-do=addtype][data-type=S210]')", timeout=10000, what='the type S210 (Caravelle) offered')
    c.eq(regs(c), ['F-TCRV'], 'the aircraft of the Caravelle type is found', what='fleet hits')
    c.eq(c.count(f'{M} [data-do="addq"]'), 0, 'no « Créer C-ARAV » when a type answers', what='create')
    c.page.fill(f'{M} [data-k="q"]', 'zqxwv')
    c.until(f"!!document.querySelector('{M} [data-do=addq]')", timeout=10000, what='nothing answers: « Créer Z-QXWV »')
    c.page.fill(f'{M} [data-k="q"]', 'carav')
    c.until(f"!!document.querySelector('{M} [data-do=addtype][data-type=S210]')", timeout=10000, what='the type again')
    c.tap(f'{M} [data-do="addtype"][data-type="S210"]')
    c.until(f"(document.querySelector('{M} [data-f=type]') || {{}}).value === 'S210'", what='a new aircraft of this type: the editor, type filled')


def _reg_published(rows=None, **over):
    """registry/fr_immat.json as the launcher publishes it (SOG-0341: five columns, the date of the export), from _REG_ROWS plus a tenth
    CESSNA (the maker kept: ten aircraft) and a homebuilder's name on one aircraft (emptied by the reader: fewer than ten); invented."""
    base = [[r['reg'], r['maker'], r['model'], r['serial'], r['base']] for r in _REG_ROWS if r['reg'] != 'F-PXYZ']
    base += [['F-GCZZ', 'CESSNA', '152', '15299901', 'LFPT'], ['F-PXYZ', 'DUPONT JEAN', 'RV-7', '70001', '']]
    doc = {'schema': 1, 'source': 'Registre français des immatriculations, DGAC', 'date': '2026-10-01',
           'columns': ['IMMATRICULATION', 'CONSTRUCTEUR', 'MODELE', 'NUMERO_SERIE', 'AERODROME_ATTACHE'], 'rows': rows if rows is not None else base}
    doc.update(over)
    return ['registry/fr_immat.json', doc, 'reference']


@case('M49', 'Fleet without the workstation\'s launcher (the phone): the French register PUBLISHED in the data repository answers the search — '
      'the register line and « Créer à l\'identique », the registrations of a type; read as an untrusted input (five named columns, five texts '
      'per row, a maker on fewer than ten aircraft emptied, markup never drawn, a file of another form ignored)',
      'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=False,
      rule='SOG-0341 (the user: « comment le téléphone appairé peut-il avoir les infos ? »; Q-0060: the reduced file in the private repository; '
      'AeroDB c790bf7d6, frame/aerodb/INTEGRATION.md: read it as an UNTRUSTED input, policy reference); the same reconstruction as the '
      'launcher (registry_fr.rebuild) and the same search (lookup); invented rows')
def m49(c):
    A = 'modules/aircraft/module.js'
    c.page.set_viewport_size({'width': 390, 'height': 667})
    trap = [['F-GTRP', 'CESSNA', '<img src=x onerror="window.__pwn=1">', '1', ''], ['F-GBAD', 'CESSNA'], 'F-GSTR',
            ['F-GNUM', 'CESSNA', 172, '1', ''], ['NOT A REG', 'CESSNA', '172', '1', '']]
    pub = _reg_published()
    pub[1]['rows'] = pub[1]['rows'] + trap
    pub[1]['owner'] = 'DUPONT'   # another key: ignored
    c.open('aircraft', docs=[_REG_TYPES, pub], app='maintenance')
    c.until(f"!!document.querySelector('{M} input[data-k=q]')", timeout=15000, what='the fleet and its search')
    # a registration of the published register: its line, as with the launcher
    c.page.fill(f'{M} input[data-k="q"]', 'fbhhh')
    c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
    c.until(f"!!document.querySelector('{M} [data-regline] [data-regsays]')", timeout=10000, what='the register line, from the published file')
    says = norm(c.text(f'{M} [data-regsays]') or '')
    c.ok(says.startswith('F-BHHH') and 'CESSNA 172 S' in says and norm(tx(RA, 'regLine', c.lang).split('{type}')[1].split('{date}')[0]) in says and '2026' in says
         and norm(tx(A, 'regBase', c.lang).replace('{b}', 'LFPN')) in says, says, 'the registration, the label, the source and its date, the home aerodrome')
    c.eq(norm(c.text(f'{M} [data-regsug]') or ''), norm(tx(A, 'regSug', c.lang).replace('{t}', 'C172')), 'C172 proposed, said a suggestion', what='suggestion')
    c.shot(f'M49_{c.design}_390_{c.lang}_line.png')
    # the homebuilder's name: emptied (one aircraft), « constructeur non précisé »
    c.page.fill(f'{M} input[data-k="q"]', 'fpxyz')
    c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
    c.until(f"(document.querySelector('{M} [data-regline] [data-regsays]')?.textContent || '').includes('RV-7')", timeout=10000, what='the register line of F-PXYZ')
    said = c.text(f'{M} [data-regsays]') or ''
    c.ok('DUPONT' not in said and norm(tx(RA, 'regNoMaker', c.lang).replace('{model}', 'RV-7')) in norm(said), said, 'never the name: « constructeur non précisé »')
    # markup in a cell: text, never drawn
    c.page.fill(f'{M} input[data-k="q"]', 'fgtrp')
    c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
    c.until(f"!!document.querySelector('{M} [data-regline] [data-regsays]')", timeout=10000, what='the line of the trapped row')
    c.eq(c.js(f"document.querySelectorAll('{M} [data-regline] img').length + (window.__pwn ? 100 : 0)"), 0, 'markup shown as text, never run', what='escaped')
    # rows of another form are dropped (four cells, a number, not a list, not a registration)
    for q in ('fgbad', 'fgnum'):
        c.page.fill(f'{M} input[data-k="q"]', q)
        c.wait(1200)
        c.eq(c.count(f'{M} [data-regline] [data-regsays]'), 0, f'{q}: a row of another form is not read', what=q)
    # the registrations of a type, in a new aircraft
    c.page.fill(f'{M} input[data-k="q"]', '')
    c.tap(f'{M} [data-do="add"]')
    c.until(f"!!document.querySelector('{M} [data-regsearch] input[data-k=rq]')", timeout=5000, what='the register search in a new aircraft')
    c.page.fill(f'{M} input[data-k="rq"]', 'cessna 172')
    c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
    c.until(f"document.querySelectorAll('{M} [data-regpick]').length === 7", timeout=10000, what='seven registrations of the type')
    c.ok('2026' in (c.text(f'{M} [data-regsource]') or '') and 'DGAC' in (c.text(f'{M} [data-regsource]') or ''), c.text(f'{M} [data-regsource]'), 'the source and its date')
    # a file of another form (columns renamed): nothing read, nothing said
    c.open('aircraft', docs=[_REG_TYPES, _reg_published(columns=['IMMATRICULATION', 'PROPRIETAIRE', 'MODELE', 'NUMERO_SERIE', 'AERODROME_ATTACHE'])],
           app='maintenance')
    c.until(f"!!document.querySelector('{M} input[data-k=q]')", timeout=15000, what='the fleet and its search')
    c.page.fill(f'{M} input[data-k="q"]', 'fbhhh')
    c.key('Enter')  # the register is asked when the field is left (31 Dec 2026), never while typing
    c.wait(1500)
    c.eq(c.count(f'{M} [data-regline] [data-regsays]'), 0, 'a file of another form is not read', what='columns')


# SOG-0385: a sheet read from the V2 base (no stamps: « base V2 »), in lb, without engine map; invented values, not the user's sheet
_TWIN = {'id': 'XTWN', 'name': 'Twin test', 'icao': 'XTWN', 'unit': 'lb', 'usableFuel': 1500, 'reserveFuel': 200, 'updated_at': '2026-11-16T08:00:00Z',
         'cruise': {'tasKt': 210, 'fuelFlowPerHour': 400, 'rpmNominal': 1800}, 'climb': {'iasKt': 140}}
# the reply in the form the prompt asks (perf_prompt.js): the whole schema, units imposed in kg and kg/h, the map of three rows
_TWIN_REPLY = """```json
{"name": "Twin test", "icao": "XTWN", "unit": "kg", "airframe": "aeroplane", "propulsion": "turboprop", "pressurized": true, "jetFuel": true,
 "usableFuel": null, "taxiFuel": 25, "reserveFuel": null, "minRunwayLengthFt": null, "runwayType": "HARD", "engineCriticalAltFt": null,
 "taxi": {"fuelFlowPerHour": null, "rpmNominal": null},
 "climb": {"iasKt": 140, "tasKt": null, "rateFpm": 1800, "fuelFlowPerHour": 220, "rpmNominal": 1900},
 "cruise": {"iasKt": null, "tasKt": 210, "fuelFlowPerHour": null, "ceilingFt": 28000, "refAltFt": 21000, "rpmNominal": 1800},
 "descent": {"iasKt": null, "tasKt": null, "rateFpm": 1500, "fuelFlowPerHour": 120, "rpmNominal": 1700},
 "rpmPowerReference": "Propeller RPM (Np); fuel flow for both engines in kg/h.",
 "rpmFuelCurve": [
  {"rpm": 1900, "altFt": 0, "fuelFlowMin": 230, "fuelFlowPerHour": 240, "fuelFlowMax": 250, "phaseLabel": "climb", "comment": "invented"},
  {"rpm": 1800, "altFt": 21000, "fuelFlowMin": 170, "fuelFlowPerHour": 180, "fuelFlowMax": 190, "phaseLabel": "cruise", "comment": "invented"},
  {"rpm": 1700, "altFt": 10000, "fuelFlowMin": 110, "fuelFlowPerHour": 120, "fuelFlowMax": 130, "phaseLabel": "descent", "comment": "invented"}],
 "estimated": ["cruise.ceilingFt"], "sources": [{"title": "invented", "publisher": "", "url": ""}], "notes": ""}
```"""


@case('M50', 'Sheets, a ChatGPT reply in the form of the prompt applied to a sheet of the V2 base: its engine map (rpm / fuel flow / altitude) '
      'enters the sheet and is SHOWN in « Table régime / débit » with its source; a value ChatGPT gave says « ChatGPT », even when the V2 had '
      'the same', 'M', tags=('aircraft',), designs=('standard',), screens=False, langs4=False,
      rule='SOG-0385 (the user, 16 h 37: « après une requête chatgpt, il manque le tableau rpms / fuel flow / altitude. les champs trouvés par '
      'chatgpt après requête manuelle sont identifiés comme issus de la v2 »); the ergonomist: the table enters or the preview says why, never '
      'silent; the source of a field is that of the LAST import that wrote it; an invented sheet and reply')
def m50(c):
    c.page.set_viewport_size({'width': 1280, 'height': c.height})
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + SHEET_DOCS + [['aircraft/sheets/XTWN.json', _TWIN, 'document'], TYPES,
           ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']], wait=False, app='maintenance')
    edit_sheet(c, 'XTWN')
    c.js(f"(() => {{ const d = document.querySelector('{M} {SHEETS} textarea[data-k=gptreply]').closest('details'); if (d) d.open = true }})()")
    c.page.fill(f'{M} {SHEETS} textarea[data-k="gptreply"]', _TWIN_REPLY)
    c.tap(f'{M} {SHEETS} [data-do="gptread"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review of the reply')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/XTWN.json', lambda d: d and (d.get('_fields') or {}).get('climb.rateFpm'), 'the reply is written', timeout=8000)
    c.eq(len(d.get('rpmFuelCurve') or []), 3, 'the three rows of the map in the sheet', what='rows stored')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-do=save]')", what='the editor again')
    shown = c.js(f"[...document.querySelectorAll('{M} {SHEETS} input[data-rk=rpm]')].map(i => i.value)")
    c.eq(sorted(shown), ['1700', '1800', '1900'], 'the three rows shown in « Table régime / débit »', what='rows shown')
    stamps = {k: (d['_fields'].get(k) or {}).get('source') for k in ('cruise.rpmNominal', 'cruise.tasKt', 'climb.iasKt', 'climb.rateFpm', 'rpmFuelCurve')}
    c.eq(stamps, {k: 'chatgpt' for k in stamps}, 'every value ChatGPT gave is stamped « chatgpt », the same as the V2 or not', what='stamps')
    src = c.js(f"(document.querySelector('{M} {SHEETS} [data-rpmsources]')?.textContent || '')")
    c.ok('ChatGPT' in src, src, 'the table says its source')
    # a reply with no row of the map (ChatGPT says in its notes it found no usable table): said in the preview, never silent
    T = 'modules/aircraft/sheets_texts.js'
    for reply, want in (('```json\n{"cruise": {"ceilingFt": 29000}, "rpmFuelCurve": [], "notes": "no usable table"}\n```', [tx(T, 'gptNoTable', c.lang)]),
                        ('```json\n{"rpmFuelCurve": [{"rpm": null, "altFt": 0, "fuelFlowPerHour": 150, "phaseLabel": "cruise", "comment": "torque"}]}\n```',
                         [tx(T, 'gptNoTable', c.lang), tx(T, 'gptRowRefused', c.lang).replace('{i}', '1').replace('{v}', '—')])):
        c.js(f"(() => {{ const d = document.querySelector('{M} {SHEETS} textarea[data-k=gptreply]').closest('details'); if (d) d.open = true }})()")
        c.page.fill(f'{M} {SHEETS} textarea[data-k="gptreply"]', reply)
        c.tap(f'{M} {SHEETS} [data-do="gptread"]')
        c.until(f"!!document.querySelector('{M} {SHEETS} [data-review]')", what='the review of the reply')
        got = c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] [data-reviewnote]')].map(e => e.textContent)")
        c.eq([norm(x) for x in got], [norm(x) for x in want], 'the preview says what the reply carries for the table', what='notes')
        c.shot(f'M50_{c.design}_1280_{c.lang}_notes.png')
        c.tap(f'{M} {SHEETS} [data-do="cancel"]')
        c.until(f"!!document.querySelector('{M} {SHEETS} [data-do=save]')", what='the editor again')


@case('M51', 'Sheets: the two flat allowances of the alternate (go-around, approach, in minutes) are fields of the editor, labelled in the '
      'language of the run, bounded 0 to 60 min; a value out of range is refused and nothing is written; a value in range is written',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=False, langs4=True,
      rule='SOG-0399 (the ergonomist, 17/11 at 10 h 00: two lines of the schema, « Dégagement · remise des gaz (min) » and « Dégagement · '
      'approche (min) », optional numbers bounded 0 to 60, four languages); Fuel reads alternate.goAroundMin / approachMin (F246)')
def m51(c):
    open_sheets(c)
    edit_sheet(c, 'EC25')
    paths = c.js("window.AeroDBSheets.PROFILE_FIELDS.map(f => f[2])")
    c.ok('alternate.goAroundMin' in paths and 'alternate.approachMin' in paths, f'{len(paths)} paths', 'the schema carries the two allowances')
    want = c.pick({'fr': ['remise des gaz (min)', 'approche (min)'], 'en': ['go-around (min)', 'approach (min)'],
                   'de': ['Durchstarten (min)', 'Anflug (min)'], 'es': ['motor y al aire (min)', 'aproximación (min)']})
    alt = c.pick({'fr': 'Dégagement', 'en': 'Alternate', 'de': 'Ausweich', 'es': 'Alternativo'})
    for path, w in zip(('alternate.goAroundMin', 'alternate.approachMin'), want):
        lab = c.js(f"((document.querySelector('{M} {SHEETS} input[data-path=\"{path}\"]') || {{}}).closest('label') || {{}}).textContent || ''")
        c.ok(alt in lab and w in lab, lab, f'« {alt} · {w} » in the language of the run')
    # out of range: refused, nothing written
    open_group(c, 'alternate.approachMin')
    c.page.fill(f'{M} {SHEETS} input[data-path="alternate.approachMin"]', '90')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.wait(400)
    c.eq(c.count(f'{M} {SHEETS} [data-review] [data-do=apply]'), 0, '90 min is out of 0–60: no review, nothing written', what='refused')
    c.ok('approachMin' not in ((sheet_of(c, 'EC25') or {}).get('alternate') or {}), sheet_of(c, 'EC25').get('alternate'), 'the file unchanged')
    # in range: written
    c.page.fill(f'{M} {SHEETS} input[data-path="alternate.approachMin"]', '12')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    c.until_doc('aircraft/sheets/EC25.json', lambda d: d and (d.get('alternate') or {}).get('approachMin') == 12, '12 min written')


# SOG-0490: invented aerodromes (three sharing the prefix XQB) and a helipad under its list code, in the published base
_BASE_AD = [{'icao': f'XQB{i}', 'name': f'Base Field {i}', 'lat': 44.0 + i / 10, 'lon': 2.0, 'elev': 100} for i in range(1, 4)]
_BASE_HELI = {'icao': 'XQ418', 'name': 'Base Helistation', 'lat': 45.6, 'lon': 3.1, 'elev': 200, 'type': 'HP'}


@case('M52', 'Fleet editor: the Base field of an aircraft is the shared aerodrome field — completion by code or name, the name under the field, '
      'a helipad\'s list code; what is saved is the code picked or the text typed', 'M', tags=('aircraft', 'aerodb'), designs=('standard',),
      screens=False,
      rule='SOG-0490 (the ergonomist: the base of an aircraft takes the common aerodrome field of SOG-0465, completion and helipads included, nothing '
      'else changes in the sheet); red before: a plain input, no list, no name line')
def m52(c):
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']], aero_extra={'aerodromes': _BASE_AD + [_BASE_HELI]},
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what='the fleet list is drawn')
    help_placed(c)
    to_editor(c, 'F-TST2')
    c.until(f"!!document.querySelector('{M} [data-pane=edit]')", what='the editor of F-TST2')
    sel = f'{M} input[data-f="base"]'
    opts = f"[...document.querySelectorAll('{M} [data-adsug] [role=option]')].map(o => o.dataset.code)"
    # the published base read before typing (Essais, 18/11: unstable when « XQB » was typed while aerodb was still loading — the field
    # asks once per keystroke; F45 waits the same way, through its name lines)
    c.until("Promise.resolve(window.SogFrame?.aerodb?.coords?.('XQB1')).then(x => !!x, () => false)", timeout=15000,
            what='the published base is read')
    c.page.fill(sel, '')
    c.page.locator(sel).click()
    c.page.keyboard.type('XQB')
    c.until(f"(() => {{ const o = {opts}; return o.length === 3 && o.every(x => x.startsWith('XQB')) }})()", timeout=8000, what='« XQB » proposes the three aerodromes')
    c.tap(f'{M} [data-adsug] [data-code="XQB2"]')
    c.until(f"document.querySelector('{sel}').value === 'XQB2'", what='a tap on a proposal writes the code in the field')
    c.until(f"(document.querySelector('{M} [data-adline=base]')?.textContent || '').includes('Base Field 2')", what='the name line shows the aerodrome')
    # a helipad's list code is a full code: proposed, named
    c.page.fill(sel, '')
    c.page.locator(sel).click()
    c.page.keyboard.type('XQ41')
    c.until(f"{opts}.includes('XQ418')", timeout=8000, what='the helipad is proposed by its list code')
    c.key('ArrowDown')
    c.key('Enter')
    c.until(f"document.querySelector('{sel}').value === 'XQ418'", what='Enter picks the helipad')
    c.until(f"(document.querySelector('{M} [data-adline=base]')?.textContent || '').includes('Base Helistation')", what='the helipad is named under the field')
    c.page.fill(sel, 'XQB3')
    c.tap(f'{M} [data-do="save"]')
    d = fleet_of(c, lambda d: any(a.get('registration') == 'F-TST2' and a.get('base') == 'XQB3' for a in (d or {}).get('aircraft') or []),
                 'the saved aircraft carries the base')
    c.eq([x['base'] for x in d['aircraft'] if x['registration'] != 'F-TST2'], ['Testville', 'Testville'], 'the other aircraft are untouched', what='others')


@case('M53', 'Fleet: a tap on an aircraft opens its SHEET, read only — « Modifier » is in it; its title is the readable name (the model of the '
      'types catalogue, else the type code) with the registration, the code second and smaller; a registration written with or without a dash '
      'is ONE aircraft: one row, the form with the dash shown, the second record said and its removal proposed; the input is lax', 'M',
      tags=('aircraft',), designs=('standard',), screens=True, langs4=True,
      rule='SOG-0635 lot 1 (the user, 25 Nov: « un clic modifie. on voudrait avoir les détails d\'un appareil », « S210 n\'est pas un titre '
      'humain », « F-… et F…, c\'est le même ») — decision (2) of SOG-0190 withdrawn; the identity is modules/aircraft/registry_read.js normReg '
      '(capitals, no dash nor space), no table of national marks; SOG-0314: nothing removed without the screen saying and proposing it; '
      'invented aircraft')
def m53(c):
    words = {'fr': ('2 fiches pour la même immatriculation : F-TST2, FTST2.', 'Garder F-TST2, retirer FTST2', 'Modifier', 'F-TST2 est déjà dans la flotte.',
                    'Base : Autreville'),
             'en': ('2 records for the same registration: F-TST2, FTST2.', 'Keep F-TST2, retire FTST2', 'Edit', 'F-TST2 is already in the fleet.',
                    'Base: Autreville'),
             'de': ('2 Einträge für dasselbe Kennzeichen: F-TST2, FTST2.', 'F-TST2 behalten, FTST2 ausmustern', 'Bearbeiten', 'F-TST2 ist bereits in der Flotte.',
                    'Basis: Autreville'),
             'es': ('2 fichas para la misma matrícula: F-TST2, FTST2.', 'Conservar F-TST2, retirar FTST2', 'Editar', 'F-TST2 ya está en la flota.',
                    'Base: Autreville')}[c.lang]
    doc = fleet_doc(3)
    doc['aircraft'].append({**doc['aircraft'][1], 'registration': 'FTST2', 'base': 'Autreville'})  # the same aircraft, written without the dash
    for w in (390, 1280):
        c.page.set_viewport_size({'width': w, 'height': c.height})
        # the base of the types of the bench (TYPES: C30J has a model, A400 has none)
        c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', doc, 'document'], TYPES], wait=False, app='maintenance')
        c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what=f'{w} px: the fleet list is drawn')
        help_placed(c)
        c.eq(regs(c), ['F-TST1', 'F-TST2', 'F-TST3'], f'{w} px: ONE row per registration, the form with the dash (red before: FTST2 a row of its own)',
             what='rows')
        # the readable name: the model the types catalogue gives for A400, else its code — never the registration first and the code
        model = c.js("""async () => { const A = await window.SogFrame?.aerodb?.aircraft?.(); const l = String(A?.label?.('A400') ?? '');
          const m = /^(.*\\S)\\s+\\([A-Z0-9]{2,8}\\)$/.exec(l); return m ? m[1] : '' }""")
        c.until(f"(n) => document.querySelector('{M} [data-reg=\"F-TST2\"] [data-acname]')?.textContent.trim() === n", model or 'A400', timeout=8000,
                what=f'{w} px: the row of F-TST2 opens with its readable name ({model or "A400"})')
        c.tap(f'{M} [data-reg="F-TST2"]')
        c.until(f"!!document.querySelector('{M} [data-pane=sheet]')", timeout=8000, what=f'{w} px: a tap opens the SHEET (red before: the editor)')
        c.eq(c.count(f'{M} [data-pane=edit]'), 0, f'{w} px: read only, no editor', what='no editor')
        got = c.js(f"""(() => {{ const q = s => document.querySelector('{M} [data-pane=sheet] ' + s); return [q('[data-actitle] [data-acname]')?.textContent.trim(),
          q('[data-sf=registration] dd')?.textContent.trim(), q('[data-sf=base] dd')?.textContent.trim(), q('[data-do=modify]')?.textContent.trim(),
          q('[data-dup] p')?.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim(), q('[data-do=dupkeep]')?.textContent.trim()] }})()""")
        c.eq(got, [model or 'A400', 'F-TST2', 'Testville', words[2], norm(words[0]), words[1]],
             f'{w} px: the title, what the form knows, « Modifier »; the two records of F-TST2 said, the gesture that keeps one', what='sheet')
        if model:
            c.eq(c.text(f'{M} [data-pane=sheet] [data-actitle] [data-actype]'), 'A400', f'{w} px: the type code second, smaller', what='code')
        c.shot(f'M53_{c.design}_{w}_{c.lang}.png')
        # the question before removing FTST2 SHOWS what leaves with it: the fields where it differs from F-TST2, « label : value » (here its base)
        c.tap(f'{M} [data-do="dupkeep"]')
        c.until("!!document.querySelector('.f-modal [data-ok]')", what=f'{w} px: a question before removing FTST2')
        lines = c.js("[...document.querySelectorAll('.f-modal [data-ask-section] li')].map(l => l.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim())")
        c.eq(lines, [norm(words[4])], f'{w} px: the question lists the field where FTST2 differs, its value (red before: nothing shown)', what='differences')
        c.shot(f'M53_{c.design}_{w}_{c.lang}_ask.png')
        c.tap('.f-modal [data-no]')
        c.until("!document.querySelector('.f-modal')", what=f'{w} px: « Annuler » closes the question')
        c.ok(any(a.get('registration') == 'FTST2' for a in (c.doc('airline/fleet.json') or {}).get('aircraft') or []), '',
             f'{w} px: « Annuler » writes nothing: FTST2 is still there')
        # a type WITH a model in the catalogue (C30J): the title is the name of the model with the registration, the code second, smaller
        named = c.js("""async () => { const A = await window.SogFrame?.aerodb?.aircraft?.(); const l = String(A?.label?.('C30J') ?? '');
          const m = /^(.*\\S)\\s+\\([A-Z0-9]{2,8}\\)$/.exec(l); return m ? m[1] : '' }""")
        c.ok(bool(named), named, f'{w} px: the bench catalogue gives a model for C30J')
        c.tap(f'{M} [data-pane=sheet] [data-do="sheetback"]')
        c.until(f"!!document.querySelector('{M} [data-reg=\"F-TST1\"]')", what=f'{w} px: back to the list')
        c.until(f"(n) => document.querySelector('{M} [data-reg=\"F-TST1\"] [data-acname]')?.textContent.trim() === n", named, timeout=8000,
                what=f'{w} px: the row of F-TST1 opens with the name of its model')
        c.tap(f'{M} [data-reg="F-TST1"]')
        c.until(f"!!document.querySelector('{M} [data-pane=sheet] [data-actitle]')", what=f'{w} px: the sheet of F-TST1')
        t = c.js(f"""(() => {{ const h = document.querySelector('{M} [data-pane=sheet] [data-actitle]'); return [h.querySelector('[data-acname]')?.textContent.trim(),
          h.textContent.includes('F-TST1'), h.querySelector('[data-actype]')?.textContent.trim(),
          parseFloat(getComputedStyle(h.querySelector('[data-actype]')).fontSize) < parseFloat(getComputedStyle(h.querySelector('[data-acname]')).fontSize)] }})()""")
        c.eq(t, [named, True, 'C30J', True], f'{w} px: the title is the model\'s name with the registration, the code C30J second and smaller',
             what='title with a model')
        c.shot(f'M53_{c.design}_{w}_{c.lang}_model.png')
        c.tap(f'{M} [data-pane=sheet] [data-do="sheetback"]')
        c.tap(f'{M} [data-reg="F-TST2"]')
        c.until(f"!!document.querySelector('{M} [data-pane=sheet] [data-dup]')", what=f'{w} px: the sheet of F-TST2 again')
    # « Modifier »: the editor of F-TST2; « Retour »: the sheet again
    c.tap(f'{M} [data-pane=sheet] [data-do="modify"]')
    c.until(f"document.querySelector('{M} [data-pane=edit] [data-f=registration]')?.value === 'F-TST2'", what='« Modifier » opens the editor of F-TST2')
    c.tap(f'{M} [data-pane=edit] [data-do="back"]')
    c.until(f"!!document.querySelector('{M} [data-pane=sheet]')", what='« Retour » of the editor: back to the sheet')
    # the second record removed only after the question; F-TST2 kept with its own data
    c.tap(f'{M} [data-do="dupkeep"]')
    c.until("!!document.querySelector('.f-modal [data-ok]')", what='a question before removing FTST2')
    c.tap('.f-modal [data-ok]')
    d = fleet_of(c, lambda d: not any(a.get('registration') == 'FTST2' for a in (d or {}).get('aircraft') or []), 'FTST2 removed, after the question')
    c.eq([(a['registration'], a['base']) for a in d['aircraft'] if a['registration'] in ('F-TST2', 'FTST2')], [('F-TST2', 'Testville')],
         'F-TST2 kept, with its own data', what='kept')
    # lax input: « f tst2 » is F-TST2, already in the fleet; « f new 9 » is saved without its spaces
    c.tap(f'{M} [data-pane=sheet] [data-do="sheetback"]')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet] [data-do=add]')", what='back to the list')
    c.tap(f'{M} [data-do="add"]')
    c.page.fill(f'{M} [data-f="registration"]', 'f tst2')
    c.page.fill(f'{M} [data-f="type"]', 'C30J')
    c.tap(f'{M} [data-do="save"]')
    c.until("(w) => (window.__notes || []).some(n => n.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim() === w)", norm(words[3]), timeout=8000,
            what='« f tst2 » is F-TST2: already in the fleet')
    c.page.fill(f'{M} [data-f="registration"]', 'f new 9')
    c.tap(f'{M} [data-do="save"]')
    fleet_of(c, lambda d: any(a.get('registration') == 'FNEW9' for a in (d or {}).get('aircraft') or []), '« f new 9 » saved as FNEW9 (capitals, no space)')


@case('M56', 'Fleet: a redraw of the fleet in the background (the company read, the fleet read again, a synchronisation) does not take the search field from the pilot who is typing: the text, the cursor and the focus stay, the type offer stays', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=False,
      rule='Relais ergonomie, 13 Dec 2026 (M48 red once under load: the list was unfiltered, the offer of the type absent): draw(s) replaced the whole screen, the search field with it; the focus of the pilot was lost at the redraw and the next keys went nowhere. Red before: after the redraw the search field is no longer the active element')
def m56(c):
    fleet = fleet_doc(2)
    fleet['aircraft'].append({'operator': 'ESCADRON TEST', 'type': 'S210', 'variant': '', 'registration': 'F-TCRV', 'callsigns': [], 'base': 'Testville', 'operational': True})
    types = ['AircraftDB/aircraft_db.json', dict(TYPES[1], S210={'description': 'L2J', 'model': 'Caravelle'}), 'document']
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet, 'document'], types], wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what='the fleet list is drawn')
    c.page.fill(f'{M} [data-k="q"]', 'carav')
    c.until(f"!!document.querySelector('{M} [data-do=addtype][data-type=S210]')", timeout=10000, what='the type S210 (Caravelle) offered')
    c.js(f"() => {{ const f = document.querySelector('{M} [data-k=q]'); f.focus(); f.setSelectionRange(2, 4) }}")
    state = lambda: c.js(f"() => {{ const f = document.querySelector('{M} [data-k=q]'); return [f.value, f.selectionStart, f.selectionEnd, document.activeElement === f, document.querySelectorAll('{M} .ac-row').length, !!document.querySelector('{M} [data-do=addtype]')] }}")
    c.eq(state(), ['carav', 2, 4, True, 1, True], 'before the redraw: the text, the cursor, the focus, one aircraft, the type offered', what='before')
    c.js("window.dispatchEvent(new Event('frame-data-airline'))")      # what the frame says when the company is read again: the module redraws the fleet
    c.wait(1200)
    c.eq(state(), ['carav', 2, 4, True, 1, True], 'after the redraw: the same, the pilot keeps typing in the same field', what='after')


@case('M57', 'Fleet: the text typed after a redraw that came between the focus and the typing lands in the search field that is shown (the field is not replaced under the typing): the list is filtered and the type offered', 'M', tags=('aircraft',),
      designs=('standard',), screens=False, langs4=False,
      rule="Relais ergonomie, 13 Dec 2026 (M48 red once in the full pass: the search field EMPTY and the whole fleet listed, no offer): Playwright's fill() focuses the field then inserts the text into the FOCUSED element in a separate step; a draw(s) in between replaced the field and the text went nowhere. Red before: the field is empty after the typing")
def m57(c):
    fleet = fleet_doc(2)
    fleet['aircraft'].append({'operator': 'ESCADRON TEST', 'type': 'S210', 'variant': '', 'registration': 'F-TCRV', 'callsigns': [], 'base': 'Testville', 'operational': True})
    types = ['AircraftDB/aircraft_db.json', dict(TYPES[1], S210={'description': 'L2J', 'model': 'Caravelle'}), 'document']
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet, 'document'], types], wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what='the fleet list is drawn')
    c.js(f"() => {{ document.querySelector('{M} [data-k=q]').focus(); window.dispatchEvent(new Event('frame-data-airline')) }}")      # the focus of the pilot, then the redraw of the frame when the company is read
    c.wait(1200)
    c.page.keyboard.insert_text('carav')      # the typing that follows the focus (what fill() does in its second step)
    c.until(f"!!document.querySelector('{M} [data-do=addtype][data-type=S210]')", timeout=10000, what='the type S210 (Caravelle) offered after the typing')
    c.eq(c.js(f"() => [document.querySelector('{M} [data-k=q]').value, document.querySelectorAll('{M} .ac-row').length]"), ['carav', 1], 'the text is in the field that is shown and the list is filtered', what='typed')


_COLS_JS = """(root) => {
  const out = { tables: 0, cols: 0, inputs: 0, bad: [] };
  for (const t of document.querySelectorAll(root + ' table.f-table')) {
    const numCols = [...new Set([...t.querySelectorAll('tbody td.f-num')].map(td => td.cellIndex))];
    if (!numCols.length) continue;
    out.tables++;
    for (const ci of numCols) {
      out.cols++;
      const th = t.tHead?.rows[0]?.cells[ci], tds = [...t.querySelectorAll('tbody td.f-num')].filter(td => td.cellIndex === ci);
      if (th && getComputedStyle(th).textAlign !== getComputedStyle(tds[0]).textAlign) out.bad.push(['header', ci, th.textContent.trim().slice(0, 16), getComputedStyle(th).textAlign, getComputedStyle(tds[0]).textAlign]);
      for (const i of tds.flatMap(td => [...td.querySelectorAll('input, textarea')]).filter(i => !['checkbox', 'radio', 'hidden', 'file'].includes(i.type))) {
        out.inputs++;
        if (getComputedStyle(i).textAlign !== 'right') out.bad.push(['input', ci, i.dataset.rk || i.name || '', getComputedStyle(i).textAlign]);
      }
    }
  }
  return out;
}"""


@case('M55', 'Sheets: in the RPM / altitude / flow table, a column of numbers has its header and its input fields aligned to the right, like its numbers',
      'M', tags=('aircraft', 'design'), designs=('standard',), screens=True, phone=False, night=False,
      rule='frame/design/primitives.css `.f-table .f-num` (A596): the text-align of a td does not move the text of an input inside it, so the field of a td.f-num is right-aligned too, and the th of a column of numbers carries f-num; the RPM table of the sheet editor is edited on a computer screen only (rpmEditable, from 761 px)')
def m55(c):
    lb = dict(EC25, id='XLBS', name='XLBS', icao='XLBS', unit='lb', usableFuel=4000, cruise={'tasKt': 141, 'fuelFlowPerHour': 1000},
              rpmFuelCurve=[{'rpm': 2000, 'altFt': None, 'fuelFlowPerHour': 800}, {'rpm': 2400, 'altFt': None, 'fuelFlowPerHour': 1000}])
    lb.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, lb)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XLBS')
    c.until(f"!!document.querySelector('{M} {SHEETS} input[data-rpm]')", what='the RPM table is edited (input fields)')
    r = c.js(f"({_COLS_JS})('{M} {SHEETS}')")
    c.ok(r['tables'] >= 1 and r['cols'] >= 5 and r['inputs'] >= 8, r, 'the table of the editor is read: its columns of numbers and its input fields are found')
    c.eq(r['bad'], [], 'every header of a column of numbers and every input field of it is aligned like the numbers (right)')
    c.check_errors()


@case('K1866', 'The derived registry kept on this workstation is read bounded (SOG-0468, Sécurisation): too large, nested too deep, NaN or a truncated text gives nothing, never a traceback', 'K', static=True,
      rule='A file that is read is bounded')
def k1866(c):
    import os
    import shutil
    import sys
    import tempfile
    sys.path.insert(0, str(ROOT / 'tools'))
    import registry_fr as R
    folder = tempfile.mkdtemp()
    saved = R.MAX_BYTES
    try:
        path = os.path.join(folder, R.OUT_NAME)
        good = {'columns': list(R.WHITELIST), 'rows': [['F-ABCD', 'a', 'b', 'c', 'd']]}

        def put(text):
            R._cache.clear()
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
            return R.load(folder)
        c.eq(put(json.dumps(good)), good, 'a good file is read', what='good')
        c.eq([put(x) for x in ('[' * 200000 + ']' * 200000, '{"columns": NaN}', '{"columns": ', '[]')], [None] * 4, 'deep, NaN, truncated, not an object: nothing', what='hostile')
        R.MAX_BYTES = 10
        c.eq(put(json.dumps(good)), None, 'above the bound: nothing', what='size')
    finally:
        R.MAX_BYTES = saved
        R._cache.clear()
        shutil.rmtree(folder, ignore_errors=True)



@case('K2242', 'The aircraft module is at the Everyday level: the Fleet entry of Compagnie is in the menu at level 2, not at level 1', 'M',
      tags=('aircraft', 'frame'), designs=('standard',), screens=False,
      rule='The user (21 Dec 2026): « maintenance est au niveau 2 »; the ergonomist\'s yes to Features\' table: the Fleet and the Sheets move '
      'together to 2 (one meta.level per module); the « Créer F-XXXX » line of the aircraft field opens the Fleet, so the Fleet opens at 2')
def k2242(c):
    fleet = 'nav a[data-id="aircraft"][data-menu-view="fleet"]'
    # level 2 is the device's default: no level document seeded
    c.open('missions', app='company', wait=False)
    c.until(f"!!document.querySelector('nav a[data-id=\"missions\"]')", timeout=15000, what='the menu of Compagnie is drawn')
    # a module whose level is not read yet is shown (frame/app.js visibleModules): the menu is judged once the frame has settled
    c.settle(quiet=800)
    c.eq(c.count(fleet), 1, 'the Fleet entry is listed at the Everyday level', what='Fleet at level 2')
    # level 1: Compagnie itself is an application of the Everyday level (APPS.company.level 2, f4176b7e51, the ergonomist 21 Dec 2026); a device
    # at Découverte that opens it all the same gets its floor, the Everyday level — so the Fleet is listed (the level of the module, 2, is met)
    c.open('missions', app='company', wait=False, docs=[['device/level.json', {'level': 1}, 'cache']])
    c.until(f"!!document.querySelector('nav a[data-id=\"missions\"]')", timeout=15000, what='the menu of Compagnie is drawn')
    c.settle(quiet=800)
    c.eq(c.count(fleet), 1, 'Compagnie opened from Découverte is at its floor, the Everyday level: the Fleet is there (red before f4176b7e51 would '
         'have been 0: the case judged a level the application no longer has)', what='Fleet in Compagnie at its floor')


# ---- the RPM table: « + Ligne » per altitude group, « + Altitude », the read table on a phone (the ergonomist, 23 Dec 2026)
XRPM = dict(EC25, id='XRPM', name='XRPM', icao='XRPM', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
            rpmFuelCurve=[{'rpm': 2200, 'altFt': 4000, 'fuelFlowPerHour': 34, 'tasKt': 135}, {'rpm': 2400, 'altFt': 4000, 'fuelFlowMin': 38, 'fuelFlowPerHour': 40, 'fuelFlowMax': 42, 'tasKt': 142},
                          {'rpm': 2600, 'altFt': 4000, 'fuelFlowPerHour': 47, 'tasKt': 150}, {'rpm': 2200, 'altFt': 8000, 'fuelFlowPerHour': 31},
                          {'rpm': 2400, 'altFt': 8000, 'fuelFlowPerHour': 37}, {'rpm': 2600, 'altFt': 8000, 'fuelFlowPerHour': 43}])
XRPM.pop('_fields', None)
# one curve only, at 6000 ft
XONE = dict(XRPM, id='XONE', name='XONE', icao='XONE', rpmFuelCurve=[{'rpm': 2200, 'altFt': 6000, 'fuelFlowPerHour': 33}, {'rpm': 2500, 'altFt': 6000, 'fuelFlowPerHour': 41}])
# rows without nominal, as the user types them (the S210 sheet: « min » alone): min alone, min and max, max alone, and a nominal
XNOM = dict(XRPM, id='XNOM', name='XNOM', icao='XNOM', rpmFuelCurve=[{'rpm': 2200, 'altFt': 4000, 'fuelFlowMin': 30, 'tasKt': 135},
            {'rpm': 2400, 'altFt': 4000, 'fuelFlowMin': 38, 'fuelFlowMax': 42, 'tasKt': 142}, {'rpm': 2600, 'altFt': 4000, 'fuelFlowMax': 52, 'tasKt': 150},
            {'rpm': 2800, 'altFt': 4000, 'fuelFlowPerHour': 55}])


def _rpm_card(c):
    return (f"[...document.querySelectorAll('{M} {SHEETS} details.f-card')].find(d => d.querySelector('details.ac-rpmgroup, .f-table'))")


def _open_xrpm(c, width=None, sheet='XRPM'):
    """The Maintenance application, the editor of the invented sheet XRPM (two curves: 4000 ft and 8000 ft, three rows each)."""
    if width:
        c.page.set_viewport_size({'width': width, 'height': 844})
    no_examples(c)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, XRPM, XONE, XNOM)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    help_placed(c)
    edit_sheet(c, sheet)
    clear_notes(c)


_RPM_ROWS = (f"[...document.querySelectorAll('{M} {SHEETS} input[data-rpm][data-rk=altFt]')].map(i => "
             "[+i.dataset.rpm, i.closest('details[data-rpmgroup]')?.dataset.rpmgroup ?? null, i.value, "
             "document.querySelector(`[data-module=aircraft] [data-sheets] input[data-rpm=\"${i.dataset.rpm}\"][data-rk=rpm]`).value])")


@case('K2710', 'Sheets: « + Ligne » under each altitude group puts the new row IN that group (its altitude filled); « + Altitude », on its own line with '
      '« Proposer depuis les mesures », opens a row without altitude; the row typed reaches the sheet',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=False, langs4=False,
      rule='The ergonomist (23 Dec 2026, mockup 2 of the RPM table): « + Ligne » only under each group and it puts the row in its group, at both '
      'widths; the « + Ligne » of the bottom of the card becomes « + Altitude », on its line with « Proposer depuis les mesures » (it opens a new '
      'altitude: a row without group, the altitude to type). Before: one « + Ligne » at the bottom, a row without altitude, retyped « ft » each time')
def k2710(c):
    _open_xrpm(c)
    # the head of the computer table: the words of the box, read from the same keys (the ergonomist, 23 Dec 2026: one field, one name at both widths)
    c.eq(c.js(f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"4000\"] thead th')].map(h => h.textContent.trim())"),
         ['RPM', 'Altitude (ft)', 'Débit min', 'Débit (kg/h)', 'Débit max', 'TAS (kt)', ''], 'the head of the table', what='head at 1280')
    c.js(f"document.querySelector('{M} {SHEETS} details[data-rpmgroup]').scrollIntoView({{block: 'start'}}); scrollBy(0, -80)")
    c.settle(quiet=300)
    c.shot('K2710_head_1280_fr.png')
    c.until(f"!!document.querySelector('{M} {SHEETS} details[data-rpmgroup=\"8000\"] [data-do=rpmadd]')", timeout=3000,
            what='a « + Ligne » under the 8000 ft group')
    c.eq(c.text(f'{M} {SHEETS} details[data-rpmgroup="8000"] [data-do=rpmadd]').strip(), '+ Ligne', 'the word that exists', what='the button of the group')
    c.tap(f'{M} {SHEETS} details[data-rpmgroup="8000"] [data-do=rpmadd]')
    c.until(f"document.querySelectorAll('{M} {SHEETS} input[data-rpm][data-rk=rpm]').length === 7", what='a row is added')
    rows = c.js(_RPM_ROWS)
    c.eq(rows[6], [6, '8000', '8000', ''], 'the new row is in the 8000 ft group, its altitude 8000, its RPM to type', what='new row')
    c.eq([r[1] for r in rows], ['4000', '4000', '4000', '8000', '8000', '8000', '8000'], 'no group of its own for the new row', what='groups')
    new = rows[6][0]
    c.page.fill(f'{M} {SHEETS} input[data-rpm="{new}"][data-rk="rpm"]', '2800')
    c.page.fill(f'{M} {SHEETS} input[data-rpm="{new}"][data-rk="fuelFlowPerHour"]', '49')
    # « + Altitude »: on the line of « Proposer depuis les mesures », outside every group; a row without altitude
    alt = f'{M} {SHEETS} [data-do=rpmaddalt]'
    c.eq(c.js(f"(() => {{ const b = document.querySelector('{alt}'); return b ? [b.textContent.trim(), !b.closest('details[data-rpmgroup]'), "
              f"!!b.parentElement.querySelector('[data-do=measure]')] : null }})()"), ['+ Altitude', True, True],
         '« + Altitude », outside the groups, beside « Proposer depuis les mesures »', what='+ Altitude')
    c.tap(alt)
    c.until(f"document.querySelectorAll('{M} {SHEETS} input[data-rpm][data-rk=rpm]').length === 8", what='a row is added')
    rows = c.js(_RPM_ROWS)   # [index, group, altitude, rpm] in the order of the screen
    c.eq(sorted(r[1:] for r in rows if r[1] is not None), [['4000', '4000', '2200'], ['4000', '4000', '2400'], ['4000', '4000', '2600'], ['8000', '8000', '2200'],
                                                     ['8000', '8000', '2400'], ['8000', '8000', '2600'], ['8000', '8000', '2800']],
         'the row typed before is kept in its group', what='rows in groups')
    # the ergonomist (23 Dec 2026): the row born of « + Altitude » is UNDER THE LAST GROUP, where the button is, the cursor in its
    # « Altitude » field; it joins its rank only once the altitude is typed and the field left (nothing jumps while typing)
    c.eq(rows[-1][1:], [None, '', ''], 'the new row: last on the screen, under the last group, in no group, its altitude to type', what='new altitude row')
    c.eq(c.js("[document.activeElement?.dataset?.rk, document.activeElement?.dataset?.rpm]"), ['altFt', str(rows[-1][0])], 'the cursor in its « Altitude » field',
         what='focus after + Altitude')
    c.js(f"document.querySelector('{M} {SHEETS} [data-rpmfresh]').scrollIntoView({{block: 'center'}})")
    c.settle(quiet=300)
    c.shot('K2710_new_altitude_1280_fr.png')
    c.page.keyboard.type('6000')
    c.eq(c.js(_RPM_ROWS)[-1][1:], [None, '6000', ''], 'while typing, the row stays where it is', what='row while typing')
    c.page.keyboard.press('Tab')
    c.until(f"!!document.querySelector('{M} {SHEETS} details[data-rpmgroup=\"6000\"]')", what='the field left: the row joins its rank, a group 6000 ft')
    c.eq([r[1] for r in c.js(_RPM_ROWS)], ['4000', '4000', '4000', '6000', '8000', '8000', '8000', '8000'], 'the groups in the order of the altitudes', what='groups after')
    c.eq(c.js("[document.activeElement?.dataset?.rk, document.activeElement?.closest('details[data-rpmgroup]')?.dataset.rpmgroup]"), ['fuelFlowMin', '6000'],
         'the cursor goes on to the next field of the same row', what='focus after the field is left')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/XRPM.json', lambda d: d and len(d['rpmFuelCurve']) == 7, 'the sheet is written with its seventh row')
    got = [[r['rpm'], r.get('altFt'), r.get('fuelFlowPerHour')] for r in d['rpmFuelCurve'] if r.get('altFt') == 8000]
    c.eq(sorted(got), [[2200, 8000, 31], [2400, 8000, 37], [2600, 8000, 43], [2800, 8000, 49]], 'the 8000 ft curve has its fourth row; the empty row is dropped', what='stored 8000 ft curve')


def _read_heads(c):
    """The read table of each altitude group on a phone: [group, [header texts], [left of each header]]."""
    c.js(f"(() => {{ const d = [...document.querySelectorAll('{M} {SHEETS} details.f-card')].find(d => d.querySelector('details.ac-rpmgroup')); d.open = true }})()")
    return c.js(f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup]')].map(g => [g.dataset.rpmgroup, "
                "[...g.querySelectorAll('thead th')].map(h => h.textContent.trim()), [...g.querySelectorAll('thead th')].map(h => Math.round(h.getBoundingClientRect().left))])")


@case('K2711', 'Sheets on a phone: the columns of the RPM table are the same in every altitude group (fixed widths), « kg/h » at the same place',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026, on the capture of the day at 390): « kg/h » on the right in the 4000 ft group, in the middle in the 8000 ft one; '
      'fixed widths, the same for every group')
def k2711(c):
    _open_xrpm(c, 390)
    h = _read_heads(c)
    c.eq(len(h), 2, 'two groups', what='groups')
    c.eq(h[0][2], h[1][2], 'the headers of the 8000 ft group start where those of the 4000 ft group do', what='columns 4000 / 8000')
    c.eq(c.js('document.documentElement.scrollWidth'), 390, 'no horizontal overflow', what='page width')


@case('K2712', 'Sheets on a phone: the read RPM table has no « ft » column (the group says « 4000 ft »): RPM, flow, TAS',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026): at 390 « ft » leaves the reading, the group already says the altitude; it stays in the computer table '
      'and in the pane of a row')
def k2712(c):
    _open_xrpm(c, 390)
    h = _read_heads(c)
    c.eq([[g, t] for g, t, _ in h], [['4000', ['RPM', 'Débit (kg/h)', 'TAS (kt)']], ['8000', ['RPM', 'Débit (kg/h)', 'TAS (kt)']]], 'three columns, no « ft »', what='headers')
    c.eq(c.js(f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr')].map(r => [...r.cells].map(t => t.textContent.trim()))"),
         [['2200', '34', '135'], ['2400', '40 (38–42)', '142'], ['2600', '47', '150']], 'the rows of 4000 ft: rpm, flow (the nominal, then its range in brackets), TAS', what='rows')
    c.eq(c.js(f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup] tbody td')].filter(t => t.scrollWidth > t.clientWidth + 1).length"), 0,
         'every cell holds its text at 390 (the flow column too)', what='cells overflowing')
    # one curve with an altitude: no « ft » column either, so its group says it (the flat table said it in its column)
    c.tap(f'{M} {SHEETS} [data-do="back"]')
    edit_sheet(c, 'XONE')
    h = _read_heads(c)
    c.eq([[g, t] for g, t, _ in h], [['6000', ['RPM', 'Débit (kg/h)', 'TAS (kt)']]], 'one curve at 6000 ft: one group, « 6000 ft · 2 régimes »', what='one curve')
    c.ok(norm(c.text(f'{M} {SHEETS} details[data-rpmgroup="6000"] > summary') or '').startswith('6000 ft'), c.text(f'{M} {SHEETS} details[data-rpmgroup="6000"] > summary'),
         'the altitude is said by the group')


_DLG = '.f-modal.ac-rpmdlg [role=dialog]'
_DLG_STATE = ("(() => { const d = document.querySelector('.f-modal.ac-rpmdlg [role=dialog]'); if (!d) return null; "
              "return { title: (d.querySelector('#ac-rpmdlg-t')?.textContent || '').replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim(), modal: d.getAttribute('aria-modal'), "
              "fields: [...d.querySelectorAll('label.f-field')].map(l => [l.querySelector('span').textContent.trim(), l.querySelector('input').value]), "
              "focus: document.activeElement?.dataset?.rk || null } })()")


@case('K2713', 'Sheets on a phone: a row of the read RPM table opens in the frame\'s box (.f-modal), labelled fields; « Fermer » writes it through the same '
      'reader (data-rpm); « + Ligne » of a group opens the box on a new row of that group; saved, the sheet carries the rows and Fuel\'s quote reads them',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026, mockup 2, the box of the frame confirmed by Frame): read in a table, typed row by row on a phone; labels « RPM », '
      '« Altitude (ft) », « Débit (<unit>) », « TAS (kt) », « Débit min », « Débit max » (no « (facultatif) » since K2856: at least one of the three '
      'flows); « Fermer » and « Supprimer cette ligne » at the bottom; '
      'the title « 4000 ft · 2400 RPM »; Escape closes; the focus goes to the first field and comes back to the opener. Before: the table was read only '
      'under 761 px (the debt « RPM table read-only on a phone » of DECISIONS 30 Oct)')
def k2713(c):
    from lib import flight_docs
    _open_xrpm(c, 390)
    _read_heads(c)   # the card of the table opened
    row = f"{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr:nth-child(2)"
    c.until(f"document.querySelector('{row}')?.dataset.do === 'rpmrow'", timeout=3000, what='a row of the read table is a gesture (it opens its box)')
    c.tap(row)
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row is open')
    st = c.js(_DLG_STATE)
    c.eq(st, {'title': '4000 ft · 2400 RPM', 'modal': 'true', 'focus': 'rpm',
              'fields': [['RPM', '2400'], ['Altitude (ft)', '4000'], ['Débit (kg/h)', '40'], ['TAS (kt)', '142'], ['Débit min', '38'],
                         ['Débit max', '42']]}, 'the row 2400 / 4000 in its box: labelled fields, the focus in « RPM »', what='box')
    c.shot('K2713_box_390_fr.png')
    c.page.fill(f'{_DLG} input[data-rk="rpm"]', '2450')
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowPerHour"]', '41')   # inside 38–42 (a nominal out of its range: K2795)
    c.tap(f'{_DLG} [data-rpmdlg=close]')
    c.until(f"!document.querySelector('{_DLG}')", what='« Fermer » closes the box')
    c.eq(c.js(f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr')].map(r => [...r.cells].map(t => t.textContent.trim()))"),
         [['2200', '34', '135'], ['2450', '41 (38–42)', '142'], ['2600', '47', '150']], 'the row read again with what was typed', what='4000 ft rows')
    c.eq(c.js("[document.activeElement?.dataset?.do, document.activeElement?.cells?.[0]?.textContent.trim()]"), ['rpmrow', '2450'],
         'the focus is back on the row', what='focus after close')
    # « + Ligne » of the 8000 ft group: the box on a new row of that group
    c.tap(f'{M} {SHEETS} details[data-rpmgroup="8000"] [data-do=rpmadd]')
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of a new row')
    st = c.js(_DLG_STATE)
    c.eq([st['title'], st['fields'][:3], st['focus']], ['8000 ft', [['RPM', ''], ['Altitude (ft)', '8000'], ['Débit (kg/h)', '']], 'rpm'],
         'a new row of the 8000 ft group: its altitude filled, the RPM to type', what='new row box')
    c.page.fill(f'{_DLG} input[data-rk="rpm"]', '2800')
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowPerHour"]', '49')
    c.shot('K2713_390_fr.png')
    # the keyboard of a phone of 844 px leaves about 420 px (the ergonomist's condition before f-form, 23 Dec 2026): (1) the field with the
    # cursor is seen, (2) the rest, « Fermer » included, is reached by scrolling INSIDE the box, (3) a tap on the veil or Escape closes
    # without loss (the value is kept as typed; « Fermer » is no « Enregistrer »)
    c.page.set_viewport_size({'width': 390, 'height': 420})
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowMax"]', '52')
    c.settle(quiet=400)
    inside = ("(sel) => { const e = document.querySelector(sel), r = e.getBoundingClientRect(), d = e.closest('[role=dialog]').getBoundingClientRect(); "
              "return r.top >= Math.max(0, d.top) - 1 && r.bottom <= Math.min(innerHeight, d.bottom) + 1 }")
    c.eq([c.js("document.activeElement?.dataset?.rk"), c.page.evaluate(inside, f'{_DLG} input[data-rk="fuelFlowMax"]')], ['fuelFlowMax', True],
         '(1) with the keyboard (390 × 420), the field with the cursor, « Débit max », is in view', what='keyboard: focused field')
    c.shot('K2713_keyboard_390_fr.png')
    c.js(f"(() => {{ const d = document.querySelector('{_DLG}'); d.scrollTop = d.scrollHeight }})()")
    c.settle(quiet=300)
    c.eq(c.page.evaluate(inside, f'{_DLG} [data-rpmdlg=close]'), True, '(2) « Fermer » is reached by scrolling inside the box', what='keyboard: Fermer')
    c.shot('K2713_keyboard_fermer_390_fr.png')
    c.page.mouse.click(195, 12)   # the veil, above the box
    c.until(f"!document.querySelector('{_DLG}')", timeout=2000, what='(3) a tap on the veil closes the box')
    c.page.set_viewport_size({'width': 390, 'height': 844})
    c.eq(c.js(f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"8000\"] tbody tr')].map(r => [...r.cells].map(t => t.textContent.trim()))"),
         [['2200', '31', ''], ['2400', '37', ''], ['2600', '43', ''], ['2800', '49 (max 52)', '']], '(3) closed by the veil, nothing lost: the new row in the 8000 ft group, with its max', what='8000 ft rows')
    # Escape closes without loss too
    c.tap(f"{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr:nth-child(1)")
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row 2200 / 4000')
    c.page.fill(f'{_DLG} input[data-rk="tasKt"]', '136')
    c.page.keyboard.press('Escape')
    c.until(f"!document.querySelector('{_DLG}')", what='Escape closes the box')
    c.eq(c.js(f"document.querySelector('{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr').cells[2].textContent.trim()"), '136', 'Escape keeps the value typed', what='TAS after Escape')
    # « Proposer depuis les mesures » stays at 390, on the line of « + Altitude »
    c.eq(c.js(f"(() => {{ const b = document.querySelector('{M} {SHEETS} [data-do=rpmaddalt]'); return b ? [b.textContent.trim(), !!b.parentElement.querySelector('[data-do=measure]')] : null }})()"),
         ['+ Altitude', True], '« + Altitude » and « Proposer depuis les mesures » on one line at 390', what='foot line')
    c.js(f"document.querySelector('{M} {SHEETS} details[data-rpmgroup]').scrollIntoView({{block: 'start'}}); scrollBy(0, -120)")
    c.settle(quiet=300)
    c.shot('K2713_table_390_fr_v2.png')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/XRPM.json', lambda d: d and len(d['rpmFuelCurve']) == 7, 'the sheet is written with its seventh row')
    got = sorted([r['rpm'], r.get('altFt'), r.get('fuelFlowPerHour')] for r in d['rpmFuelCurve'])
    c.eq(got, [[2200, 4000, 34], [2200, 8000, 31], [2400, 8000, 37], [2450, 4000, 41], [2600, 4000, 47], [2600, 8000, 43], [2800, 8000, 49]],
         'the sheet carries the typed rows', what='stored table')
    c.eq([[r['rpm'], r.get('altFt'), r.get('fuelFlowMax'), r.get('tasKt')] for r in d['rpmFuelCurve'] if (r['rpm'], r.get('altFt')) in ((2200, 4000), (2800, 8000))],
         [[2200, 4000, None, 136], [2800, 8000, 52, None]], 'the values kept by Escape and by the veil are written', what='stored max and TAS')
    # Fuel's quote reads the table typed on the phone: 2400 rpm (the cruise) between 2200 and 2450 rpm on the 4000 ft curve
    docs = flight_docs()
    for x in docs:
        if x[0].endswith('current_flight.json'):
            x[1]['level'] = {'ft': 4000}
            x[1]['aircraft']['sheetId'] = 'XRPM'
    c.open('fuel', docs=docs + [['aircraft/sheets/XRPM.json', d, 'document']])
    c.until("!!document.querySelector('[data-module=fuel] .fu-result .f-tiles b')", timeout=15000, what='the quote is computed')
    c.settle()
    src = norm(c.js("document.querySelector('[data-module=fuel] [data-src]')?.textContent || ''"))
    c.ok('2400 rpm entre 2200 et 2450 rpm' in src, src, 'the quote reads the row typed on the phone (2450 rpm)')


_ROWS_4000 = f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr')].map(r => [...r.cells].map(t => t.textContent.trim()))"
_FAULTS = ("[...document.querySelectorAll('.f-modal.ac-rpmdlg [role=dialog] input[data-rk]')].map(i => [i.dataset.rk, i.getAttribute('aria-invalid'), "
           "(document.getElementById(i.getAttribute('aria-describedby') || '-')?.textContent || '').trim()]).filter(x => x[1] || x[2])")


@case('K2795', 'Sheets on a phone: a flow range out of its nominal (min > nominal, max < nominal) never enters the sheet: the box keeps what was typed, marks the '
      'field (aria-invalid) and says why under it; the read table keeps the old row; the box reopens on what was typed; corrected, the row enters',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026, on K2713): the 2450 row holds nominal 44 with min 38 and max 42, accepted silently; these bounds make the range of '
      'Fuel\'s quote, so an inconsistent range gives a wrong quote. The rule: min ≤ nominal ≤ max, when each is given')
def k2795(c):
    _open_xrpm(c, 390)
    _read_heads(c)   # the card of the table opened
    row = f"{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr:nth-child(2)"
    c.until(f"document.querySelector('{row}')?.dataset.do === 'rpmrow'", timeout=3000, what='a row of the read table opens its box')
    c.tap(row)
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row 2400 / 4000')
    c.eq(c.js(_FAULTS), [], 'the range 38 / 40 / 42 holds: no field marked', what='faults on opening')
    c.page.fill(f'{_DLG} input[data-rk="rpm"]', '2450')
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowPerHour"]', '44')
    c.eq(c.js(_FAULTS), [['fuelFlowMax', 'true', 'au-dessous du débit nominal']], 'nominal 44 over max 42: « Débit max » marked, its sentence under it', what='faults 38 / 44 / 42')
    c.eq(c.js(f"document.querySelector('{_DLG} input[data-rk=fuelFlowMax]').nextElementSibling?.id"), 'ac-rpmdlg-e-fuelFlowMax', 'the sentence right under the field',
         what='sentence place')
    # the ergonomist (23 Dec 2026): only the field carries the mark; the sentence is in ordinary ink, the ink of its label (no red text in the page)
    c.eq(c.js(f"(() => {{ const e = document.getElementById('ac-rpmdlg-e-fuelFlowMax'), l = e.closest('label').querySelector('span'); "
              "return getComputedStyle(e).color === getComputedStyle(l).color })()"), True, 'the sentence in ordinary ink, as its label', what='sentence ink')
    c.js(f"document.querySelector('{_DLG} input[data-rk=fuelFlowMax]').scrollIntoView({{block: 'center'}})")
    c.settle(quiet=300)
    c.shot('K2795_incoherent_390_fr.png')
    c.tap(f'{_DLG} [data-rpmdlg=close]')
    c.until(f"!document.querySelector('{_DLG}')", what='« Fermer » closes the box')
    c.eq(c.js(_ROWS_4000), [['2200', '34', '135'], ['2400', 'à corriger', '142'], ['2600', '47', '150']], 'the row did not enter the sheet: the read table keeps 2400, its flow « à corriger » (K2852)',
         what='4000 ft rows after Fermer')
    # the box reopens on what was typed, the fault said again
    c.tap(row)
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row, again')
    c.eq([c.js(_DLG_STATE)['fields'][:3], c.js(_FAULTS)], [[['RPM', '2450'], ['Altitude (ft)', '4000'], ['Débit (kg/h)', '44']], [['fuelFlowMax', 'true', 'au-dessous du débit nominal']]],
         'the box kept what was typed, the fault marked again', what='box reopened')
    # a min over the nominal: the other sentence; Escape closes, nothing enters
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowMax"]', '46')
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowMin"]', '45')
    c.eq(c.js(_FAULTS), [['fuelFlowMin', 'true', 'au-dessus du débit nominal']], 'min 45 over nominal 44: « Débit min » marked, max no longer', what='faults 45 / 44 / 46')
    c.page.keyboard.press('Escape')
    c.until(f"!document.querySelector('{_DLG}')", what='Escape closes the box')
    c.eq(c.js(_ROWS_4000)[1], ['2400', 'à corriger', '142'], 'Escape: the row still out of the sheet', what='row after Escape')
    # corrected, the row enters
    c.tap(row)
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row, a third time')
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowMin"]', '39')
    c.eq(c.js(_FAULTS), [], '39 / 44 / 46 holds: no field marked', what='faults corrected')
    c.tap(f'{_DLG} [data-rpmdlg=close]')
    c.until(f"!document.querySelector('{_DLG}')", what='« Fermer » closes the box')
    c.eq(c.js(_ROWS_4000)[1], ['2450', '44 (39–46)', '142'], 'the row corrected enters the sheet', what='row corrected')


_REVIEW_FLOWS = (f"[...document.querySelectorAll('{M} {SHEETS} [data-review] tr')].filter(r => r.querySelector('[data-curve], [data-gone]'))"
                 ".map(r => [...r.cells].slice(1).map(t => t.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim()))")


@case('K2796', 'Sheets: the review before « Appliquer » writes the flow of an RPM row as the read table does, the nominal first and its range in brackets '
      '(« 40 (38–42) », « 31 (max 33) », « 47 (min 45) »), for a row removed and for a row changed',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026): the read table says « 40 (38–42) » (K2712) but the review still wrote « 38 / 40 / 42 » for a removed row and '
      'only the nominal for a changed one (a changed max did not show); one function for both')
def k2796(c):
    _open_xrpm(c, 390)
    _read_heads(c)   # the card of the table opened

    def box(group, n):
        row = f"{M} {SHEETS} details[data-rpmgroup=\"{group}\"] tbody tr:nth-child({n})"
        c.until(f"document.querySelector('{row}')?.dataset.do === 'rpmrow'", timeout=3000, what=f'the row {n} of {group} ft is a gesture')
        c.tap(row)
        c.until(f"!!document.querySelector('{_DLG}')", what=f'the box of the row {n} of {group} ft')

    box('8000', 1)   # 2200 / 8000: a max is given
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowMax"]', '33')
    c.tap(f'{_DLG} [data-rpmdlg=close]')
    c.until(f"!document.querySelector('{_DLG}')", what='the box closed')
    box('4000', 3)   # 2600 / 4000: a min is given
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowMin"]', '45')
    c.tap(f'{_DLG} [data-rpmdlg=close]')
    c.until(f"!document.querySelector('{_DLG}')", what='the box closed')
    box('4000', 2)   # 2400 / 4000 (38 / 40 / 42): removed
    c.tap(f'{_DLG} [data-rpmdlg=remove]')
    c.until(f"!document.querySelector('{_DLG}')", what='the row removed')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    clear_notes(c)
    got = sorted(c.js(_REVIEW_FLOWS))
    c.eq(got, sorted([['RPM 2600 @ 4000 ft (remplacée)', '47', '47 (min 45)'], ['RPM 2200 @ 8000 ft (remplacée)', '31', '31 (max 33)'],
                      ['RPM 2400 @ 4000 ft (retirée)', '40 (38–42)', '—']]),
         'the review writes each flow as the read table: the nominal, then its range in brackets', what='review flows')
    c.js(f"document.querySelector('{M} {SHEETS} [data-review]').scrollIntoView({{block: 'start'}})")
    c.settle(quiet=300)
    c.shot('K2796_review_390_fr.png')


def _row_faults(c, i):
    """The flow fields of row i of the computer table that are marked: [rk, aria-invalid, the sentence said under it]."""
    return c.js(f"[...document.querySelectorAll('{M} {SHEETS} input[data-rpm=\"{i}\"]')].map(i => [i.dataset.rk, i.getAttribute('aria-invalid'), "
                "(document.getElementById(i.getAttribute('aria-describedby') || '-')?.textContent || '').trim()]).filter(x => x[1] || x[2])")


@case('K2819', 'Sheets on a computer: in the RPM table typed as fields, a flow range out of its nominal is marked (aria-invalid, its sentence under the field) '
      'and never enters the sheet at « Enregistrer »: the review says so, the valid rows of the same save enter, the faulty row comes back as typed, still marked',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=True, phone=False, langs4=False,
      rule='The coordinator (23 Dec 2026), after K2795: the computer table (from 761 px) still accepted 38 / 44 / 42 at the save; the same wrong range of '
      'Fuel\'s quote, so the same rule (min ≤ nominal ≤ max, when each is given) and the same sentences')
def k2819(c):
    _open_xrpm(c)
    rows = c.js(_RPM_ROWS)
    a = next(r[0] for r in rows if r[1:] == ['4000', '4000', '2400'])
    b = next(r[0] for r in rows if r[1:] == ['8000', '8000', '2200'])
    c.eq(_row_faults(c, a), [], 'the range 38 / 40 / 42 holds: nothing marked', what='faults on opening')
    c.page.fill(f'{M} {SHEETS} input[data-rpm="{a}"][data-rk="fuelFlowPerHour"]', '44')
    c.eq(_row_faults(c, a), [['fuelFlowMax', 'true', 'au-dessous du débit nominal']], 'nominal 44 over max 42: « kg/h max » marked, its sentence under it',
         what='faults 38 / 44 / 42')
    c.page.fill(f'{M} {SHEETS} input[data-rpm="{b}"][data-rk="fuelFlowPerHour"]', '32')   # a valid change in the same save
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{_ASK}')", what='the question of a row not saved (K2853)')
    c.tap(f'{_ASK} [data-no]')   # « Enregistrer sans elle »
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    clear_notes(c)
    c.eq([norm(t) for t in c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] [data-reviewnote]')].map(e => e.textContent)")],
         ['RPM 2400 @ 4000 ft : plage de débit incohérente avec le nominal, ligne non enregistrée'], 'the review says the row stays out', what='review note')
    c.eq(c.js(_REVIEW_FLOWS), [['RPM 2200 @ 8000 ft (remplacée)', '31', '32']], 'only the valid row is proposed', what='review rows')
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/XRPM.json', lambda d: d and any(r['rpm'] == 2200 and r.get('altFt') == 8000 and r.get('fuelFlowPerHour') == 32
                                                                   for r in d['rpmFuelCurve']), 'the valid row is written')
    c.eq([[r.get('fuelFlowMin'), r.get('fuelFlowPerHour'), r.get('fuelFlowMax')] for r in d['rpmFuelCurve'] if r['rpm'] == 2400 and r.get('altFt') == 4000],
         [[38, 40, 42]], 'the faulty row did not enter: 38 / 40 / 42 stored', what='stored 2400 @ 4000')
    c.until(f"[...document.querySelectorAll('{M} {SHEETS} input[data-rk=fuelFlowPerHour]')].some(i => i.value === '44')", timeout=5000,
            what='the editor drawn again')
    rows = c.js(_RPM_ROWS)
    a = next(r[0] for r in rows if r[1:] == ['4000', '4000', '2400'])
    c.eq([c.js(f"document.querySelector('{M} {SHEETS} input[data-rpm=\"{a}\"][data-rk=fuelFlowPerHour]').value"), _row_faults(c, a)],
         ['44', [['fuelFlowMax', 'true', 'au-dessous du débit nominal']]], 'after « Appliquer » the faulty row is back as typed, still marked', what='row after apply')
    c.js(f"document.querySelector('{M} {SHEETS} input[data-rpm=\"{a}\"][data-rk=fuelFlowMax]').scrollIntoView({{block: 'center'}})")
    c.settle(quiet=300)
    c.shot('K2819_incoherent_1280_fr.png')


_ASK = '.f-modal:not(.ac-rpmdlg) [role=dialog]'
_ASK_STATE = ("(() => { const d = document.querySelector('.f-modal:not(.ac-rpmdlg) [role=dialog]'); if (!d) return null; "
              "return { text: [...d.querySelectorAll('p')].map(p => p.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim()).join(' | ') || "
              "d.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim(), ok: d.querySelector('[data-ok]')?.textContent.trim(), "
              "okPrimary: !!d.querySelector('[data-ok]')?.classList.contains('primary'), no: d.querySelector('[data-no]')?.textContent.trim() } })()")
_PENDING_Q = {'text': 'Une ligne de la table n’est pas enregistrée : sa saisie est à corriger.', 'ok': 'Corriger la ligne', 'okPrimary': True,
              'no': 'Enregistrer sans elle'}


@case('K2852', 'Sheets on a phone: a row closed with an inconsistent range is never lost in silence: the read table says « à corriger » in its flow cell '
      '(ordinary ink, the row does not move) as long as its entry is out; « Enregistrer » asks « Corriger la ligne » (it reopens the box on what was typed) '
      'or « Enregistrer sans elle » (the sheet saved without it, the entry kept, still « à corriger »)',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026, on K2795): never a silent loss; the table marks a row whose entry is not in the sheet, and saving the sheet '
      'with such a row asks the frame\'s question')
def k2852(c):
    _open_xrpm(c, 390)
    _read_heads(c)
    row = f"{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr:nth-child(2)"
    tops = f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr')].map(r => Math.round(r.getBoundingClientRect().height))"
    c.until(f"document.querySelector('{row}')?.dataset.do === 'rpmrow'", timeout=3000, what='a row of the read table opens its box')
    before = c.js(tops)
    c.tap(row)
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row 2400 / 4000')
    c.page.fill(f'{_DLG} input[data-rk="rpm"]', '2450')
    c.page.fill(f'{_DLG} input[data-rk="fuelFlowPerHour"]', '44')
    c.tap(f'{_DLG} [data-rpmdlg=close]')
    c.until(f"!document.querySelector('{_DLG}')", what='« Fermer » closes the box')
    c.eq(c.js(_ROWS_4000), [['2200', '34', '135'], ['2400', 'à corriger', '142'], ['2600', '47', '150']], 'the row whose entry is out says « à corriger » in its flow cell',
         what='4000 ft rows')
    c.eq(c.js(tops), before, 'the rows keep their height: nothing moves', what='row heights')
    c.eq(c.js(f"(() => {{ const t = document.querySelector('{row}').cells[1], s = getComputedStyle(t.querySelector('[data-rpmpend]') || t), "
              f"b = getComputedStyle(document.querySelector('{row}').cells[0]); return s.color === b.color }})()"), True, '« à corriger » in ordinary ink', what='ink')
    c.js(f"document.querySelector('{row}').scrollIntoView({{block: 'center'}})")
    c.settle(quiet=300)
    c.shot('K2852_a_corriger_390_fr.png')
    # « Enregistrer »: the question of the frame
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{_ASK}')", what='the question is asked')
    c.eq(c.js(_ASK_STATE), _PENDING_Q, 'the question: its sentence, « Corriger la ligne » (full) and « Enregistrer sans elle »', what='question')
    c.shot('K2852_question_390_fr.png')
    c.tap(f'{_ASK} [data-ok]')
    c.until(f"!!document.querySelector('{_DLG}')", what='« Corriger la ligne » opens the box of the row')
    c.eq(c.js(_DLG_STATE)['fields'][:3], [['RPM', '2450'], ['Altitude (ft)', '4000'], ['Débit (kg/h)', '44']], 'the box on what was typed', what='box to fix')
    c.eq(c.count(f'{M} {SHEETS} [data-review]'), 0, 'no review behind it', what='review')
    c.page.keyboard.press('Escape')
    c.until(f"!document.querySelector('{_DLG}')", what='Escape closes the box')
    # « Enregistrer sans elle »: the sheet saved without the row, the entry kept
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{_ASK}')", what='the question again')
    c.tap(f'{_ASK} [data-no]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/XRPM.json', lambda d: d and len(d['rpmFuelCurve']) == 6, 'the sheet is written')
    c.eq([[r.get('fuelFlowMin'), r.get('fuelFlowPerHour'), r.get('fuelFlowMax')] for r in d['rpmFuelCurve'] if r['rpm'] == 2400 and r.get('altFt') == 4000],
         [[38, 40, 42]], 'the row did not enter: 38 / 40 / 42 stored', what='stored 2400 @ 4000')
    _read_heads(c)
    c.until(f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr')].some(r => r.cells[1]?.textContent.trim() === 'à corriger')",
            timeout=5000, what='after « Appliquer », the row still says « à corriger »')
    c.tap(row)
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row after the save')
    c.eq(c.js(_DLG_STATE)['fields'][:3], [['RPM', '2450'], ['Altitude (ft)', '4000'], ['Débit (kg/h)', '44']], 'the entry kept through the save', what='box after save')


@case('K2853', 'Sheets on a computer: « Enregistrer » with a row of the RPM table whose range is inconsistent asks the frame\'s question: « Corriger la ligne » '
      'puts the cursor in the marked field, nothing saved; « Enregistrer sans elle » saves the other rows, the row stays as typed, marked',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=True, phone=False, langs4=False,
      rule='The ergonomist (23 Dec 2026): never a silent loss, the same rule for the computer table as for the box of a phone')
def k2853(c):
    _open_xrpm(c)
    rows = c.js(_RPM_ROWS)
    a = next(r[0] for r in rows if r[1:] == ['4000', '4000', '2400'])
    c.page.fill(f'{M} {SHEETS} input[data-rpm="{a}"][data-rk="fuelFlowPerHour"]', '44')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{_ASK}')", what='the question is asked')
    c.eq(c.js(_ASK_STATE), _PENDING_Q, 'the question: its sentence, « Corriger la ligne » (full) and « Enregistrer sans elle »', what='question')
    c.shot('K2853_question_1280_fr.png')
    c.tap(f'{_ASK} [data-ok]')
    c.until(f"!document.querySelector('{_ASK}')", what='the question closed')
    c.eq([c.js("[document.activeElement?.dataset?.rpm, document.activeElement?.dataset?.rk]"), c.count(f'{M} {SHEETS} [data-review]')], [[str(a), 'fuelFlowMax'], 0],
         '« Corriger la ligne »: the cursor in the marked field, no review', what='after Corriger')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{_ASK}')", what='the question again')
    c.tap(f'{_ASK} [data-no]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    clear_notes(c)
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    c.until(f"[...document.querySelectorAll('{M} {SHEETS} input[data-rk=fuelFlowPerHour]')].some(i => i.value === '44')", timeout=5000,
            what='the editor drawn again, the row as typed')
    rows = c.js(_RPM_ROWS)
    a = next(r[0] for r in rows if r[1:] == ['4000', '4000', '2400'])
    c.eq(_row_faults(c, a), [['fuelFlowMax', 'true', 'au-dessous du débit nominal']], 'the row still marked', what='row after the save')
    c.eq(c.js(f"(() => {{ const i = document.querySelector('{M} {SHEETS} input[data-rpm=\"{a}\"][data-rk=fuelFlowMax]'), "
              "s = document.getElementById(i.getAttribute('aria-describedby')), a = i.getBoundingClientRect(), b = s.getBoundingClientRect(); "
              "return [Math.abs(a.left - b.left) <= 1, b.width <= a.width + 1, b.top >= a.bottom - 1] })()"), [True, True, True],
         'the sentence under the field starts at its left edge, within its width', what='sentence aligned on the field')


@case('K2882', 'Fuel: a row of the RPM table without nominal flow gives the SAME flow by the three paths of the quote (FuelModel.interpRange, '
      'FuelLevels.rpmRows, FlightPerfModel.mapAt): the middle of its range, (min + max) / 2; one bound alone stands for the nominal',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=False, langs4=False,
      rule='The ergonomist (23 Dec 2026), on the finding of K2795: one fallback rule in one function of the performance model; model.js took the min, '
      'levels.js and performance_model.js the middle')
def k2882(c):
    from lib import flight_docs
    c.open('fuel', docs=flight_docs())
    c.until("!!(window.FlightPerfModel && window.FuelModel && window.FuelLevels)", timeout=15000, what='the three libraries of the quote')
    got = c.js("""(() => {
      const one = [{ rpm: 2400, fuelFlowMin: 38, fuelFlowMax: 42 }, { rpm: 2600, fuelFlowMax: 50 }],
        two = [{ rpm: 2400, altFt: 4000, fuelFlowMin: 38, fuelFlowMax: 42 }, { rpm: 2600, altFt: 4000, fuelFlowMax: 50 },
               { rpm: 2400, altFt: 8000, fuelFlowMin: 30, fuelFlowMax: 34 }, { rpm: 2600, altFt: 8000, fuelFlowMax: 44 }];
      return { model: [FuelModel.interpRange(one, 2400).nominal, FuelModel.interpRange(one, 2600).nominal],
               levels: FuelLevels.rpmRows(one).map(r => r.ff),
               perf: FlightPerfModel.mapAt(two, 4000).map(r => r.fuelFlowPerHour) } })()""")
    c.eq(got, {'model': [40, 50], 'levels': [40, 50], 'perf': [40, 50]},
         '38–42 without nominal: 40 by the three paths; « max 50 » alone: 50', what='flow of a row without nominal')


# the permanent help line under the three flows of the box (K2856): its text, in the ink of the labels
_HELP = ("(() => { const h = document.querySelector('.f-modal.ac-rpmdlg [data-rpmhelp]'), l = document.querySelector('.f-modal.ac-rpmdlg label span'); "
         "return [h?.textContent.trim(), !!h && getComputedStyle(h).color === getComputedStyle(l).color, "
         "!!h && Math.abs(parseFloat(getComputedStyle(h).fontSize) - 0.9 * parseFloat(getComputedStyle(document.body).fontSize)) < 0.2] })()")
# the read row that says « à corriger » in the 4000 ft group (1-based, for nth-child)
_TO_FIX_ROW = (f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr')]"
               ".findIndex(r => r.cells[1]?.textContent.trim() === 'à corriger') + 1")


def _reopen_to_fix(c):
    """Opens the box of the read row « à corriger » of the 4000 ft group (phone)."""
    n = c.js(_TO_FIX_ROW)
    c.ok(n > 0, n, 'a row says « à corriger »')
    c.tap(f"{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr:nth-child({n})")
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row « à corriger »')
_NO_FLOW_BOX = [[k, 'true', 'Au moins une des trois valeurs.'] for k in ('fuelFlowPerHour', 'fuelFlowMin', 'fuelFlowMax')]
_ROWS_NOM = f"[...document.querySelectorAll('{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr')].map(r => [...r.cells].map(t => t.textContent.trim()))"


@case('K2890', 'Sheets on a phone: a row without nominal flow says what it is, by the existing forms — « (min 30) », « (38–42) », « (max 52) », never a bare '
      'number read as a nominal — in the read table and in the review; a row typed without any flow is refused (its three flow fields marked, the '
      'permanent line « Au moins une des trois valeurs. » under them as their sentence)',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026), after reading the source of the S210 sheet (rows « min » alone, typed by the user): at least one of the three '
      'flows (min, nominal, max) at edition; a bound alone written « (min 2080) » or « (max 52) », a range without nominal « (38–42) »')
def k2890(c):
    _open_xrpm(c, 390, 'XNOM')
    _read_heads(c)
    c.eq(c.js(_ROWS_NOM), [['2200', '(min 30)', '135'], ['2400', '(38–42)', '142'], ['2600', '(max 52)', '150'], ['2800', '55', '']],
         'the rows without nominal in their forms, never a bare number', what='read rows')
    # a new row without any flow: refused
    c.tap(f'{M} {SHEETS} details[data-rpmgroup="4000"] [data-do=rpmadd]')
    c.until(f"!!document.querySelector('{_DLG}')", what='the box of a new row')
    c.eq(c.js(_HELP), ['Au moins une des trois valeurs.', True, True], 'the permanent help line under the flows, ordinary ink and size, before anything typed',
         what='help line')
    c.page.fill(f'{_DLG} input[data-rk="rpm"]', '3000')
    c.eq(c.js(_FAULTS), [], 'an rpm typed, no flow yet: nothing marked before a gesture leaves the row (K2925)', what='faults while typing')
    c.tap(f'{_DLG} [data-rpmdlg=close]')
    c.until(f"!document.querySelector('{_DLG}')", what='« Fermer » closes the box')
    _reopen_to_fix(c)
    c.eq(c.js(_FAULTS), _NO_FLOW_BOX, 'the row left without any flow, reopened: the three flow fields marked, the help line as their sentence',
         what='faults of a row without flow')
    c.eq(c.count(f'{_DLG} small[data-rpmfault]'), 0, 'no sentence of its own under a field', what='no « à remplir »')
    c.shot('K2890_au_moins_un_390_fr.png')
    c.tap(f'{_DLG} [data-rpmdlg=close]')
    c.until(f"!document.querySelector('{_DLG}')", what='« Fermer » closes the box again')
    # the review writes the same forms: two rows removed
    for n in (3, 1):   # 2600 then 2200
        c.tap(f"{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr:nth-child({n})")
        c.until(f"!!document.querySelector('{_DLG}')", what=f'the box of the row {n}')
        c.tap(f'{_DLG} [data-rpmdlg=remove]')
        c.until(f"!document.querySelector('{_DLG}')", what='the row removed')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{_ASK}')", what='the question of the row left without flow')
    c.tap(f'{_ASK} [data-no]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    clear_notes(c)
    c.eq(sorted(c.js(_REVIEW_FLOWS)), [['RPM 2200 @ 4000 ft (retirée)', '(min 30)', '—'], ['RPM 2600 @ 4000 ft (retirée)', '(max 52)', '—']],
         'the review writes the same forms', what='review rows')
    c.eq([norm(t) for t in c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] [data-reviewnote]')].map(e => e.textContent)")],
         ['RPM 3000 @ 4000 ft : à corriger, ligne non enregistrée'], 'the review says the row without flow stays out, in the words of the table',
         what='review note')
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/XNOM.json', lambda d: d and len(d['rpmFuelCurve']) == 2, 'the sheet is written')
    c.eq(sorted([r['rpm'], r.get('fuelFlowMin'), r.get('fuelFlowPerHour'), r.get('fuelFlowMax')] for r in d['rpmFuelCurve']),
         [[2400, 38, None, 42], [2800, None, 55, None]], 'the row without any flow did not enter; the range without nominal stays as it is', what='stored rows')


@case('K2856', 'Sheets: a row whose three flows are emptied does not enter the sheet — its three flow fields marked, the permanent line « Au moins une '
      'des trois valeurs. » under them as their sentence (the box on a phone, the fields on a computer); a row of the sheet with one flow, nominal or not, '
      'is read and saved as it is, never marked',
      'M', tags=('aircraft', 'fuel'), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026): at least one of the three flows at edition; the rows « min » alone of the user stay valid')
def k2856(c):
    _open_xrpm(c, None, 'XNOM')
    wide = c.page.viewport_size['width'] > 760
    if not wide:
        _read_heads(c)
        c.tap(f"{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr:nth-child(1)")   # 2200, min 30 alone
        c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row « (min 30) »')
        c.eq(c.js(_FAULTS), [], 'a min alone is a flow: nothing marked', what='faults of « (min 30) »')
        c.tap(f'{_DLG} [data-rpmdlg=close]')
        c.until(f"!document.querySelector('{_DLG}')", what='the box closed')
        c.tap(f"{M} {SHEETS} details[data-rpmgroup=\"4000\"] tbody tr:nth-child(4)")   # 2800, 55
        c.until(f"!!document.querySelector('{_DLG}')", what='the box of the row 2800')
        c.page.fill(f'{_DLG} input[data-rk="fuelFlowPerHour"]', '')
        c.eq(c.js(_FAULTS), [], 'no flow left, the box still open: nothing marked before « Fermer » (K2925)', what='faults emptied')
        c.tap(f'{_DLG} [data-rpmdlg=close]')
        c.until(f"!document.querySelector('{_DLG}')", what='the box closed')
        _reopen_to_fix(c)
        c.eq(c.js(_FAULTS), _NO_FLOW_BOX, 'reopened: the three flow fields marked, the help line as their sentence', what='faults after « Fermer »')
        c.shot('K2856_a_remplir_390_fr.png')
        c.tap(f'{_DLG} [data-rpmdlg=close]')
        c.until(f"!document.querySelector('{_DLG}')", what='the box closed again')
        c.eq(c.js(_ROWS_NOM), [['2200', '(min 30)', '135'], ['2400', '(38–42)', '142'], ['2600', '(max 52)', '150'], ['2800', 'à corriger', '']],
             'the emptied row stays out, « à corriger »; the others as they are', what='read rows')
        return
    rows = c.js(_RPM_ROWS)
    idx = {r[3]: r[0] for r in rows}
    c.eq([_row_faults(c, idx[k]) for k in ('2200', '2400', '2600')], [[], [], []], 'the rows of the sheet without nominal are not marked', what='faults on drawing')
    c.page.fill(f'{M} {SHEETS} input[data-rpm="{idx["2800"]}"][data-rk="fuelFlowPerHour"]', '')
    c.eq(_row_faults(c, idx['2800']), [], 'no flow left, the cursor still in the row: nothing marked yet (K2925)', what='faults while in the row')
    c.page.focus(f'{M} {SHEETS} input[data-rpm="{idx["2200"]}"][data-rk="rpm"]')
    c.eq(_row_faults(c, idx['2800']), [[k, 'true', 'Au moins une des trois valeurs.'] for k in ('fuelFlowMin', 'fuelFlowPerHour', 'fuelFlowMax')],
         'the row left: the three flow fields marked, the help line under them as their sentence', what='faults emptied')
    c.eq(c.js(f"(() => {{ const i = document.querySelector('{M} {SHEETS} input[data-rpm=\"{idx['2800']}\"][data-rk=fuelFlowMin]'), "
              "h = i.closest('table').querySelector('tfoot [data-rpmhelp]'), a = i.getBoundingClientRect(), b = h.getBoundingClientRect(); "
              "return [Math.abs(a.left - b.left) <= 1, Math.abs(parseFloat(getComputedStyle(h).fontSize) - 0.9 * parseFloat(getComputedStyle(document.body).fontSize)) < 0.2] })()"),
         [True, True], 'the help line starts under the first flow field, in the size of the box of a phone', what='help line place and size')
    c.eq([c.count(f'{M} {SHEETS} small[data-rpmfault]'), c.js(f"document.querySelector('{M} {SHEETS} input[data-rpm=\"{idx['2800']}\"]')"
          ".closest('table').querySelector('tfoot [data-rpmhelp]')?.textContent.trim()")], [0, 'Au moins une des trois valeurs.'],
         'no sentence of its own under a field; the help line under the three flow columns', what='help line')
    c.js(f"document.querySelector('{M} {SHEETS} input[data-rpm=\"{idx['2800']}\"]').scrollIntoView({{block: 'center'}})")
    c.settle(quiet=300)
    c.shot('K2856_a_remplir_1280_fr.png')
    c.tap(f'{M} {SHEETS} [data-do="save"]')
    c.until(f"!!document.querySelector('{_ASK}')", what='the question of a row not saved')
    c.tap(f'{_ASK} [data-no]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", what='the review is shown')
    clear_notes(c)
    c.eq([norm(t) for t in c.js(f"[...document.querySelectorAll('{M} {SHEETS} [data-review] [data-reviewnote]')].map(e => e.textContent)")],
         ['RPM 2800 @ 4000 ft : à corriger, ligne non enregistrée'], 'the review says the row stays out, in the words of the table', what='review note')


@case('K2925', 'Sheets: a NEW row of the RPM table shows no marked field when it opens, nor while it is typed; the help line « Au moins une des trois valeurs. » '
      'is there; the mark of a row without flow comes with the first gesture that leaves it — « Fermer » of the box on a phone (the row then says '
      '« à corriger », its box reopens marked), the cursor going to another row on a computer',
      'M', tags=('aircraft',), designs=('standard',), screens=True, phone=True, langs4=False,
      rule='The ergonomist (23 Dec 2026, OUI DE POSE of C6): no field marked at the opening of the box of a new row; the mark comes with the first '
      'gesture that would leave the row without flow: « Fermer », « Enregistrer », or leaving the row on a computer')
def k2925(c):
    _open_xrpm(c)
    if c.page.viewport_size['width'] <= 760:
        _read_heads(c)
        c.tap(f'{M} {SHEETS} details[data-rpmgroup="4000"] [data-do=rpmadd]')
        c.until(f"!!document.querySelector('{_DLG}')", what='the box of a new row')
        c.eq([c.js(_FAULTS), c.count(f'{_DLG} input[aria-invalid]'), c.js(_HELP)[0]], [[], 0, 'Au moins une des trois valeurs.'],
             'the box of a new row: no field marked, the help line there', what='box opened')
        c.page.fill(f'{_DLG} input[data-rk="rpm"]', '3000')
        c.eq(c.count(f'{_DLG} input[aria-invalid]'), 0, 'an rpm typed, no flow: still nothing marked, the row is not left', what='box typed')
        c.tap(f'{_DLG} [data-rpmdlg=close]')
        c.until(f"!document.querySelector('{_DLG}')", what='« Fermer » closes the box')
        _reopen_to_fix(c)
        c.eq(c.js(_FAULTS), _NO_FLOW_BOX, 'after « Fermer », its box reopens marked', what='box reopened')
        return
    c.tap(f'{M} {SHEETS} details[data-rpmgroup="4000"] [data-do=rpmadd]')
    c.until("document.activeElement?.dataset?.rk === 'rpm'", what='the cursor in the new row')
    k = c.js('document.activeElement.dataset.rpm')
    c.eq(_row_faults(c, k), [], 'a new row: no field marked', what='new row')
    c.page.keyboard.type('3000')
    c.page.keyboard.press('Tab')
    c.eq([c.js('document.activeElement?.dataset?.rpm'), _row_faults(c, k)], [k, []], 'an rpm typed, the cursor on in the row: still nothing marked',
         what='row typed')
    c.page.focus(f'{M} {SHEETS} input[data-rpm="0"][data-rk="rpm"]')
    c.eq(_row_faults(c, k), [[x, 'true', 'Au moins une des trois valeurs.'] for x in ('fuelFlowMin', 'fuelFlowPerHour', 'fuelFlowMax')],
         'the row left without flow: its three flow fields marked, the help line as their sentence', what='row left')

# K3369: the windows « Proposer depuis les mesures » sets aside are counted and said by their true cause (never a silent loss); invented journals, sheet XTST
_K3369_HEAD = ['schema_version', 'aircraft_icao', 'aircraft_file', 'registration', 'flight_id', 'phase', 'duration_sec', 'mean_fuel_flow_kg_h',
               'fuel_coverage_pct', 'engine_count', 'engine_fuel_flow_kg_h', 'mean_pressure_altitude_ft', 'mean_ias_kt', 'mean_tas_kt',
               'mean_vertical_speed_fpm', 'mean_engine_rpm', 'quality_flags']


def _k3369_rows(icao, n, flags=''):
    """`n` level windows of `icao` at 4000 ft / 2300 rpm (38 kg/h, 15 s each: eight make a point), `flags` their quality flags."""
    return [['0.4.1', icao, 'x.acf', 'F-GXXX', 'A', 'CRUISE', 15, 38, 100, 1, 38, 4000, 150, 170, 0, 2300, flags] for _ in range(n)]


# the expected words, written here (the change IS the text): per case, per language
_K3369_SAY = {
    'markup': {'fr': 'Aucune fenêtre de XTST dans ces fichiers. Hors de cette fiche : 1 fenêtre d’un autre type (<B>X</B><IMG).',
                'en': 'No window of XTST in these files. Outside this sheet: 1 window of another type (<B>X</B><IMG).',
                'de': 'Kein Fenster von XTST in diesen Dateien. Außerhalb dieses Datenblatts: 1 Fenster eines anderen Typs (<B>X</B><IMG).',
                'es': 'Ninguna ventana de XTST en estos archivos. Fuera de esta ficha: 1 ventana de otro tipo (<B>X</B><IMG).'},
    'unknown': {'fr': 'Aucune fenêtre de XTST dans ces fichiers. Hors de cette fiche : 3 fenêtres sans type d’aéronef.',
                'en': 'No window of XTST in these files. Outside this sheet: 3 windows without an aircraft type.',
                'de': 'Kein Fenster von XTST in diesen Dateien. Außerhalb dieses Datenblatts: 3 Fenster ohne Luftfahrzeugtyp.',
                'es': 'Ninguna ventana de XTST en estos archivos. Fuera de esta ficha: 3 ventanas sin tipo de aeronave.'},
    'unknown1': {'fr': 'Aucune fenêtre de XTST dans ces fichiers. Hors de cette fiche : 1 fenêtre sans type d’aéronef.',
                'en': 'No window of XTST in these files. Outside this sheet: 1 window without an aircraft type.',
                'de': 'Kein Fenster von XTST in diesen Dateien. Außerhalb dieses Datenblatts: 1 Fenster ohne Luftfahrzeugtyp.',
                'es': 'Ninguna ventana de XTST en estos archivos. Fuera de esta ficha: 1 ventana sin tipo de aeronave.'},
    'other1': {'fr': 'Aucune fenêtre de XTST dans ces fichiers. Hors de cette fiche : 1 fenêtre d’un autre type (XAAA).',
                'en': 'No window of XTST in these files. Outside this sheet: 1 window of another type (XAAA).',
                'de': 'Kein Fenster von XTST in diesen Dateien. Außerhalb dieses Datenblatts: 1 Fenster eines anderen Typs (XAAA).',
                'es': 'Ninguna ventana de XTST en estos archivos. Fuera de esta ficha: 1 ventana de otro tipo (XAAA).'},
    'otherN': {'fr': 'Aucune fenêtre de XTST dans ces fichiers. Hors de cette fiche : 2 fenêtres d’un autre type (XAAA).',
                'en': 'No window of XTST in these files. Outside this sheet: 2 windows of another type (XAAA).',
                'de': 'Kein Fenster von XTST in diesen Dateien. Außerhalb dieses Datenblatts: 2 Fenster eines anderen Typs (XAAA).',
                'es': 'Ninguna ventana de XTST en estos archivos. Fuera de esta ficha: 2 ventanas de otro tipo (XAAA).'},
    'several': {'fr': 'Aucune fenêtre de XTST dans ces fichiers. Hors de cette fiche : 2 fenêtres d’autres types (XAAA, XBBB).',
                'en': 'No window of XTST in these files. Outside this sheet: 2 windows of other types (XAAA, XBBB).',
                'de': 'Kein Fenster von XTST in diesen Dateien. Außerhalb dieses Datenblatts: 2 Fenster anderer Typen (XAAA, XBBB).',
                'es': 'Ninguna ventana de XTST en estos archivos. Fuera de esta ficha: 2 ventanas de otros tipos (XAAA, XBBB).'},
    'other': {'fr': 'Aucune fenêtre de XTST dans ces fichiers. Hors de cette fiche : 5 fenêtres d’autres types (XAAA, XBBB, XCCC, …).',
                'en': 'No window of XTST in these files. Outside this sheet: 5 windows of other types (XAAA, XBBB, XCCC, …).',
                'de': 'Kein Fenster von XTST in diesen Dateien. Außerhalb dieses Datenblatts: 5 Fenster anderer Typen (XAAA, XBBB, XCCC, …).',
                'es': 'Ninguna ventana de XTST en estos archivos. Fuera de esta ficha: 5 ventanas de otros tipos (XAAA, XBBB, XCCC, …).'},
    'empty': {'fr': 'Aucune fenêtre lue dans ces fichiers.',
                'en': 'No window read in these files.',
                'de': 'Kein Fenster in diesen Dateien gelesen.',
                'es': 'Ninguna ventana leída en estos archivos.'},
    'flagged': {'fr': 'Aucune fenêtre de palier exploitable de XTST dans ces fichiers.',
                'en': 'No usable level window of XTST in these files.',
                'de': 'Kein verwertbares Reiseflugfenster von XTST in diesen Dateien.',
                'es': 'Ninguna ventana de crucero utilizable de XTST en estos archivos.'},
    'aside': {'fr': 'Hors de cette fiche : 2 fenêtres sans type d’aéronef.',
                'en': 'Outside this sheet: 2 windows without an aircraft type.',
                'de': 'Außerhalb dieses Datenblatts: 2 Fenster ohne Luftfahrzeugtyp.',
                'es': 'Fuera de esta ficha: 2 ventanas sin tipo de aeronave.'},
}


@case('K3369', 'Sheets, « Proposer depuis les mesures »: the windows set aside are counted by closed cause — no aircraft type (empty or UNKNOWN, as FuelPhaseMonitor '
      'writes it), another type (its codes, three at most) — and the sentence says the true cause: no window read, no window of the type with what was set aside, or '
      '« no usable level window » only when windows of the type exist; points found with windows set aside: one line says them', 'K', tags=('aircraft',),
      designs=('standard',), night=False,
      rule='The ergonomist\'s condition: never a silent loss — a journal marked UNKNOWN was dropped without a word and measNone gave a false cause. Invented '
           'journals and codes (XTST, XAAA…)')
def k3369(c):
    import tempfile
    sheet = dict(EC25, id='XTST', name='XTST', icao='XTST', unit='kg', cruise={'tasKt': 140, 'fuelFlowPerHour': 40, 'rpmNominal': 2400},
                 rpmFuelCurve=[{'rpm': 2200, 'altFt': 4000, 'fuelFlowPerHour': 35}, {'rpm': 2400, 'altFt': 4000, 'fuelFlowPerHour': 45}])
    sheet.pop('_fields', None)
    docs = [[f'aircraft/sheets/{x["id"]}.json', x, 'document'] for x in (EC25, C30J, sheet)]
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document']] + docs + [TYPES, ['cache/aircraft/ui.json', {'view': 'sheets'}, 'cache']],
           wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-id]')", timeout=15000, what='the Fiches list')
    edit_sheet(c, 'XTST')

    def feed(name, rows):
        """One journal given to « Proposer depuis les mesures »: the notifications it adds."""
        n = len(c.note_log())
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / f'FuelPhaseMonitor_{name}.csv'
            f.write_text('\n'.join(','.join(str(x) for x in r) for r in [_K3369_HEAD] + rows), encoding='utf-8')
            c.page.set_input_files(f'{M} {SHEETS} input[data-measfile]', str(f))
            for _ in range(40):
                if len(c.note_log()) > n:
                    break
                c.wait(100)
        c.wait(300)
        return [norm(x) for x in c.note_log()[n:]]

    # (0) a code of another type written as markup (Sécurisation): named as plain TEXT — upper-cased, cut to 12 characters — never drawn as elements.
    # First, so its note is the one on screen (a phone shows one note at a time); the expected words written here, never computed from the code
    got = feed('markup', _k3369_rows('<b>x</b><img src=x onerror=1>', 1))
    c.eq(got, [norm(c.pick(_K3369_SAY['markup']))], 'the code in the sentence as text, « <B>X</B><IMG »', what='markup said')
    c.until("(w) => (document.querySelector('#fNotes')?.textContent || '').includes(w)", '<B>X</B><IMG', timeout=8000,
            what='the note on screen holds the code as plain text')
    c.eq(c.js("() => [!!document.querySelector('#fNotes b'), !!document.querySelector('#fNotes img')]"), [False, False],
         'no <b> and no <img> element in the notes: the code is never markup', what='no element')
    # (1) only windows with no aircraft type (UNKNOWN, unknown, empty): their count, never « palier exploitable »
    got = feed('unknown', _k3369_rows('UNKNOWN', 1) + _k3369_rows('unknown', 1) + _k3369_rows('', 1))
    c.eq(got, [norm(c.pick(_K3369_SAY['unknown']))], 'UNKNOWN windows only: the count without a type (red before: « palier exploitable de XTST », a false cause)',
         what='unknown')
    c.ok(not any('exploitable' in x or 'usable' in x for x in got), got, 'never « no usable level window » for windows of no type')
    # (1b) the singular and the plural, never a plural in brackets: one window of no type; one of one other type, two of one other type, two of two types
    for key, rows in (('unknown1', _k3369_rows('UNKNOWN', 1)), ('other1', _k3369_rows('XAAA', 1)), ('otherN', _k3369_rows('XAAA', 2)),
                      ('several', _k3369_rows('XAAA', 1) + _k3369_rows('XBBB', 1))):
        got = feed(key, rows)
        c.eq(got, [norm(c.pick(_K3369_SAY[key]))], f'{key}: its own form for the count (red before: « fenêtre(s) », « d’un autre type » for two types)', what=key)
    # (2) only other types: they are named, three at most
    got = feed('other', _k3369_rows('XAAA', 2) + _k3369_rows('XBBB', 1) + _k3369_rows('XCCC', 1) + _k3369_rows('XDDD', 1))
    c.eq(got, [norm(c.pick(_K3369_SAY['other']))], 'other types only: their count and codes, three at most then « … »', what='other')
    # (3) a journal with no window at all
    c.eq(feed('empty', []), [norm(c.pick(_K3369_SAY['empty']))], 'no window read: « Aucune fenêtre lue… »', what='empty')
    # (4) windows of XTST, all flagged: today's sentence, the only true use of it
    c.eq(feed('flagged', _k3369_rows('XTST', 8, 'gap')), [norm(c.pick(_K3369_SAY['flagged']))], 'XTST windows, none usable: « palier exploitable » kept',
         what='flagged')
    # (5) points of XTST and two windows with no type: the list drawn, and one line says what was set aside
    got = feed('mixed', _k3369_rows('XTST', 8) + _k3369_rows('UNKNOWN', 2))
    c.until(f"document.querySelectorAll('{M} {SHEETS} [data-measrow]').length === 1", what='the point of XTST listed')
    c.eq(got, [norm(c.pick(_K3369_SAY['aside']))], 'points found: the windows set aside are said too (red before: nothing)', what='aside')
    c.ok(not any('(s)' in norm(x) or 'appareil' in norm(x) for x in c.note_log()), c.note_log(), 'no plural in brackets and never « appareil » for an aircraft')


@case('K3393', 'Fleet: an aircraft saved whose TYPE has no performance sheet in the registry: at the head of the Fleet, « Créer la fiche XQ12 — Maintenance › Fiches » (the '
      'words and the rule of the aircraft field of Fuel), its link opens the creation of that sheet prefilled; a type that has a sheet: no line; another gesture: the line '
      'leaves', 'M', tags=('aircraft',), designs=('standard',), screens=True, langs4=False,
      rule='The ergonomist, 29 Dec 2026 (night, choice 2: the chain Fleet → sheet); Frame\'s written agreement (frame/lib/aircraft_field.js createSheetLine, called by the '
           'field of Fuel and by the Fleet); invented types XQ12 (no sheet) and XQ13 (a sheet)')
def k3393(c):
    sheet = {'id': 'XQ13', 'name': 'XQ13 essai', 'icao': 'XQ13', 'type': 'XQ13', 'usableFuel': 1000, 'cruise': {'tasKt': 150, 'fuelFlowPerHour': 200}}
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(3), 'document'], ['aircraft/sheets/XQ13.json', sheet, 'document']], wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", timeout=15000, what='the fleet list is drawn')

    def add(reg, typ):
        c.tap(f'{M} [data-do="add"]')
        c.until(f"!!document.querySelector('{M} [data-pane=edit]')", what='the editor opens')
        c.page.fill(f'{M} [data-f="registration"]', reg)
        c.page.fill(f'{M} [data-f="type"]', typ)
        c.page.locator(f'{M} [data-f="type"]').blur()
        c.tap(f'{M} [data-do="save"]')
        c.until(f"!!document.querySelector('{M} [data-reg=\"{reg}\"]')", timeout=8000, what=f'{reg} saved, back on the list')
    # ONE new aircraft, its type without a sheet (XQ12): the line names it, its words, its gesture
    add('F-XQ12', 'XQ12')
    c.until(f"!!document.querySelector('{M} [data-needsheet] [data-do=newsheet]')", timeout=8000, what='the line « Créer la fiche XQ12 » (red before: none)')
    g = c.js(f"(e => [e.querySelector('[data-do=newsheet]').textContent.trim(), e.querySelector('[data-do=newsheet]').dataset.code, e.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim()])"
             f"(document.querySelector('{M} [data-needsheet]'))")
    c.eq(g, ['Créer la fiche XQ12', 'XQ12', 'Créer la fiche XQ12 — Maintenance › Fiches'], 'the words of the field of Fuel, one gesture to the creation of the sheet',
         what='line')
    c.ok(any('F-XQ12' in n for n in c.note_log()), c.note_log(), 'the note says the aircraft just saved, F-XQ12', what='note')
    if c.width == 390:
        c.js(f"() => {{ document.querySelector('{M} [data-needsheet]').scrollIntoView({{ block: 'center' }}); return true }}")
        c.wait(300)
        c.shot('K3393_flotte_fiche_390.png')
    # the shared rule (frame/lib/aircraft_field.js createSheetLine), pure: off with its reason below « Courant », null for what is not a type code
    r = c.js("async () => { const M = await import('/frame/lib/aircraft_field.js'), tr = row => row[0], a = M.createSheetLine(' xq12 ', { level: 1, tr }),"
             " b = M.createSheetLine('xq12', { level: 2, tr }); return [a && [a.code, a.on, a.why], b && [b.on, b.why], M.createSheetLine('F-XQ12', { level: 3, tr }),"
             " M.createSheetLine('12345', { level: 3, tr }),"
             " (l => l && [l.text, l.where, l.on])(M.createSheetLine('c30j', { level: 2, tr }))] }")
    c.eq(r, [['XQ12', False, 'Au niveau Courant (Réglages)'], [True, ''], None, None, ['Créer la fiche C30J', 'Maintenance › Fiches', True]],
         'below « Courant »: off, its reason; a registration or a number: no line; C30J at « Courant »: on (Frame\'s checks)',
         what='createSheetLine')
    # the gesture: the creation of the sheet of XQ12, in the Sheets view, prefilled with its type
    c.tap(f'{M} [data-needsheet] [data-do=newsheet]')
    c.until(f"!!document.querySelector('{M} {SHEETS} [data-review] [data-do=apply]')", timeout=10000, what='the gesture opens the creation of the sheet, for review')
    c.eq(c.count('.f-modal'), 0, 'no question: the line gives the type', what='question')
    c.tap(f'{M} {SHEETS} [data-do="apply"]')
    d = c.until_doc('aircraft/sheets/XQ12.json', lambda d: d is not None, 'the new sheet is written')
    c.eq((d.get('id'), d.get('icao')), ('XQ12', 'XQ12'), 'the sheet of the type of the aircraft saved', what='new sheet')
    # then a type that has a sheet (XQ13), from the Fleet: no line
    c.tap(f'{M} [data-view="fleet"]')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet]')", what='the Fleet again')
    add('F-XQ13', 'XQ13')
    c.wait(1500)
    c.eq(c.count(f'{M} [data-needsheet]'), 0, 'the type XQ13 has a sheet in the registry: no line', what='with a sheet')
    c.check_errors()


# ---------------------------------------------------------------- SOG-0988 : l'état des aéronefs (position, carburant, heures, révision)
# Flotte inventée F-XQ…, terrains inventés LFXC et LFXD, horloge inventée : aucune donnée du poste.
import datetime as _dt  # noqa: E402

_FS_TODAY = _dt.datetime(2031, 6, 14, 9, 0, tzinfo=_dt.timezone.utc)
_FS_AERO = {'aerodromes': [{'icao': 'LFXC', 'name': 'TERRAIN INVENTÉ C', 'lat': 46.40, 'lon': -0.70, 'elev': 120, 'hardLen': 1800, 'public': True},
                           {'icao': 'LFXD', 'name': 'TERRAIN INVENTÉ D', 'lat': 45.60, 'lon': 0.60, 'elev': 90, 'hardLen': 1600, 'public': True}],
            'cells': {'46': [[-1, 0]]}}
_FS_TYPES = ['AircraftDB/aircraft_db.json', {'BE20': {'description': 'L2T', 'model': 'King Air 200'}, 'DHC6': {'description': 'L2T', 'model': 'DHC-6 Twin Otter'},
                                             'EC45': {'description': 'H2T', 'model': 'EC145'}}, 'document']
_FS_SHEETS = [[f'aircraft/sheets/{s["id"]}.json', s, 'document'] for s in (
    {'id': 'BE20', 'name': 'King Air 200', 'icao': 'BE20', 'usableFuel': 1500, 'updated_at': '2031-01-10T10:00:00Z', 'cruise': {'tasKt': 260, 'fuelFlowPerHour': 300},
     'maintenance': {'checkEveryH': 50}},
    {'id': 'DHC6', 'name': 'Twin Otter', 'icao': 'DHC6', 'usableFuel': 1100, 'updated_at': '2031-01-10T10:00:00Z', 'cruise': {'tasKt': 150, 'fuelFlowPerHour': 250},
     'maintenance': {'checkEveryH': 3}})]
_FS_FLEET = {'schema': 2, 'updated_at': '2031-06-02T10:00:00Z', 'by': 'website', 'aircraft': [
    {'registration': 'F-XQ12', 'type': 'BE20', 'sheetId': 'BE20', 'callsigns': ['SAMU31'], 'base': 'LFXC', 'state': 'service'},
    # le site le montre sur le terrain de son dernier CR, à une date plus récente : le CR vaut, son carburant se montre
    {'registration': 'F-XQ34', 'type': 'DHC6', 'sheetId': 'DHC6', 'callsigns': ['SAMU32'], 'base': 'LFXC', 'state': 'service',
     'location': 'LFXD', 'locationAt': '2031-06-01T10:00:00Z'},
    # le site le montre sur un AUTRE terrain, plus tard que son dernier CR : le site vaut, aucun carburant
    {'registration': 'F-XQ56', 'type': 'BE20', 'sheetId': 'BE20', 'callsigns': ['SAMU33'], 'base': 'LFXC', 'state': 'service',
     'location': 'LFXC', 'locationAt': '2031-06-02T10:00:00Z'},
    # le site le montre ailleurs, mais son dernier CR est plus récent : le CR vaut
    # hors service : le mot de Flotte, aux deux endroits
    {'registration': 'F-XQ78', 'type': 'EC45', 'callsigns': ['SAMU34'], 'base': 'LFXC', 'state': 'maintenance', 'location': 'LFXC', 'locationAt': '2031-06-02T10:00:00Z'},
    {'registration': 'F-XQ90', 'type': 'BE20', 'sheetId': 'BE20', 'base': 'LFXC', 'state': 'retired'}]}
# (fichier, jour, cales, immatriculation, type, bloc, arrivée réelle, carburant à l'atterrissage, compagnie)
_FS_FLIGHTS = [('X-900A', '2031-06-12', '08:10', 'F-XQ12', 'BE20', 95, 'LFXD', 640, ''), ('X-900B', '2031-06-12', '08:10', 'F-XQ12', 'BE20', 95, 'LFXD', 640, ''),
               ('X-901A', '2031-06-03', '14:20', 'F-XQ12', 'BE20', 80, 'LFXC', None, ''), ('X-902A', '2031-05-28', '09:00', 'F-XQ34', 'DHC6', 110, 'LFXD', 410, ''),
               ('X-903A', '2031-05-21', '07:45', 'F-XQ12', 'BE20', 75, 'LFXD', None, ''), ('X-904A', '2031-05-09', '13:05', 'F-XQ56', 'BE20', 85, 'LFXD', 500, ''),
               ('X-905A', '2031-04-25', '09:15', 'F-XQ34', 'DHC6', 120, 'LFXC', None, ''), ('X-906A', '2031-06-10', '09:00', 'F-XQ78', 'EC45', 60, 'LFXD', 300, ''),
               ('X-907A', '2031-05-15', '10:00', 'F-XQ56', 'BE20', 300, 'LFXD', 200, 'zz')]


def _fs_report(n, d, t, reg, typ, blk, arr, fuel, airline):
    r = {'schema': 1, 'updated_at': f'{d}T18:00:00Z', 'by': 'ABC', 'family': 'HEMS', 'metadata': {'date': d, 'missionId': n},
         'aircraft': [{'registration': reg, 'type': typ, 'callsign': 'SAMU 31', 'landingAd': arr}], 'navigation': {'dep': 'LFXC', 'arr': arr},
         'timeline': {'offBlock': t, 'tz': 'Z'}, 'statistics': {'blockMinutes': blk}}
    if fuel is not None:
        r['fuel'] = {'unit': 'kg', 'start': fuel + 400, 'landing': fuel}
    if airline:
        r['airline'] = airline
    return [f'cr/reports/{d[:4]}/{n}.json', r, 'document']


def _fs_docs(fleet=_FS_FLEET, flights=_FS_FLIGHTS):
    return ([['device/level.json', {'level': 3}, 'cache'], ['airline/fleet.json', fleet, 'document'], _FS_TYPES] + _FS_SHEETS +
            [_fs_report(*f) for f in flights])


_FS_MODEL = r"""async () => {
  const M = await import('/modules/aircraft/fleet_state.js');
  const fl = (reg, date, time, block, arr, extra = {}) => ({ reg, date, time, whenZ: `${date} ${time}Z`, block, arr, by: 'ABC', airline: '', fuelLeft: null, fuelUnit: '', ...extra });
  const out = {};
  // position, carburant, doublon, autre compagnie, retiré
  let st = M.fleetState({
    aircraft: [{ registration: 'F-XQ12' }, { registration: 'F-XQ34', location: 'LFXD', locationAt: '2031-06-01T10:00:00Z' },
      { registration: 'F-XQ56', location: 'LFXC', locationAt: '2031-06-02T10:00:00Z' }, { registration: 'F-XQ78', location: 'LFXC', locationAt: '2031-06-02T10:00:00Z' },
      { registration: 'F-XQ90', state: 'retired' }, { registration: 'F-XQ11', location: 'Testville-Nord', locationAt: '2031-06-02T10:00:00Z' }],
    flights: [fl('F-XQ12', '2031-06-12', '08:10', 95, 'LFXD', { fuelLeft: 640, fuelUnit: 'kg' }), fl('F-XQ12', '2031-06-12', '08:10', 95, 'LFXD'),
      fl('F-XQ34', '2031-05-28', '09:00', 110, 'LFXD', { fuelLeft: 410, fuelUnit: 'kg' }), fl('F-XQ56', '2031-05-09', '13:05', 85, 'LFXD', { fuelLeft: 500, fuelUnit: 'kg' }),
      fl('F-XQ56', '2031-05-15', '10:00', 300, 'LFXA', { airline: 'zz' }), fl('F-XQ78', '2031-06-10', '09:00', 60, 'LFXD', { fuelLeft: 300, fuelUnit: 'kg' }),
      fl('F-XQ90', '2031-06-01', '09:00', 60, 'LFXD')],
    airline: 'default'
  });
  out.rows = st.rows.map(r => [r.reg, r.at && [r.at.ad, r.at.date, r.at.site], r.fuel && [r.fuel.value, r.fuel.unit], r.minutes, r.counted]);
  out.ads = st.ads.map(a => [a.ad, a.regs]);
  out.only = st.fromReportsOnly;
  // révision : sous le seuil, au-delà sans compteur, au-delà avec compteur, défauts de la compagnie, aucun seuil, grande révision plus proche
  const due = (a, flights, sheet, defaults) => M.fleetState({ aircraft: [a], flights, sheetOf: () => sheet, defaults }).rows[0].due;
  const f4 = [fl('F-XQ12', '2031-06-01', '08:00', 240, 'LFXD')];
  out.dueIn = due({ registration: 'F-XQ12' }, f4, { maintenance: { checkEveryH: 50 } }, null);
  out.dueNone = due({ registration: 'F-XQ12' }, f4, { maintenance: { checkEveryH: 3 } }, null);
  out.dueLate = due({ registration: 'F-XQ12', events: [{ kind: 'acquisition', date: '2031-01-01', hours: 1000 }, { kind: 'check', date: '2031-02-01', hours: 1000 }] }, f4,
    { maintenance: { checkEveryH: 3 } }, null);
  out.dueDefault = due({ registration: 'F-XQ12' }, f4, null, { checkEveryH: 10 });
  out.dueNull = due({ registration: 'F-XQ12' }, f4, { maintenance: { checkEveryH: 0 } }, { checkEveryH: 'x' });
  out.dueOverhaul = due({ registration: 'F-XQ12', events: [{ kind: 'overhaul', date: '2031-02-01', hours: 0 }] }, f4, { maintenance: { checkEveryH: 50, overhaulEveryH: 6 } }, null);
  // heures : acquisition + vols d'après sa date ; flotte personnelle : mes vols seuls
  st = M.fleetState({ aircraft: [{ registration: 'F-XQ12', events: [{ kind: 'acquisition', date: '2031-05-01', hours: 100 }] }],
    flights: [fl('F-XQ12', '2031-04-01', '08:00', 600, 'LFXC'), fl('F-XQ12', '2031-05-02', '08:00', 90, 'LFXD'), fl('F-XQ12', '2031-05-03', '08:00', 30, 'LFXC', { by: 'XYZ' })] });
  out.acq = [st.rows[0].minutes, st.rows[0].acquired, st.fromReportsOnly, st.rows[0].at.ad];
  st = M.fleetState({ aircraft: [{ registration: 'F-XQ12' }], personal: true, me: 'abc',
    flights: [fl('F-XQ12', '2031-05-02', '08:00', 90, 'LFXD'), fl('F-XQ12', '2031-05-03', '08:00', 30, 'LFXC', { by: 'XYZ' })] });
  out.perso = [st.rows[0].minutes, st.rows[0].at.ad];
  out.paths = [M.fleetFileOf('airline/'), M.fleetFileOf('airline/abc/'), M.fleetFileOf('pilot/ABC/airline/perso/'), M.fleetFileOf('../etc/'), M.fleetFileOf(undefined)];
  return out;
}"""


@case('K3470', 'SOG-0988 the state of the aircraft, the pure model (modules/aircraft/fleet_state.js): the position is the arrival aerodrome of the LAST report of the aircraft '
      '(the same chain as Mes vols: actual landing aerodrome, else the navigation arrival), unless the website shows it on ANOTHER aerodrome at a later date (the website '
      'wins and the fuel of that report, stale, is not shown); the website on the SAME aerodrome keeps the report and its fuel; a report later than the website wins; a '
      'free-text location is never placed; the fuel is fuel.block, else fuel.landing, with its unit; a flight counts once per (registration, day, off-block time); a '
      'report of another airline does not count, one without airline does; a retired aircraft is not listed; hours = the acquisition counter + the block minutes of the '
      'flights after its date (L5), a personal fleet counts only my reports; the next check: under the threshold « in n h », beyond it WITHOUT a counter of check « no '
      'check recorded » (never an overdue we make up), beyond it with a counter « overdue », the sheet first, else the company defaults, no threshold: nothing',
      'K', tags=('aircraft',), designs=('standard',), screens=False, night=False)
def k3470(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.open('flightlog', docs=[['device/level.json', {'level': 3}, 'cache']])
    r = c.js(_FS_MODEL)
    c.eq(r['rows'], [['F-XQ12', ['LFXD', '2031-06-12', False], [640, 'kg'], 95, 1],
                     ['F-XQ34', ['LFXD', '2031-05-28', False], [410, 'kg'], 110, 1],
                     ['F-XQ56', ['LFXC', '2031-06-02', True], None, 85, 1],
                     ['F-XQ78', ['LFXD', '2031-06-10', False], [300, 'kg'], 60, 1],
                     ['F-XQ11', None, None, 0, 0]],
         'site same aerodrome → report and fuel; site other aerodrome later → site, no fuel; report later → report; duplicate once; other airline out; retired out; free text never placed',
         what='rows')
    c.eq(r['ads'], [['LFXD', ['F-XQ12', 'F-XQ34', 'F-XQ78']], ['LFXC', ['F-XQ56']]], 'one mark per aerodrome with its aircraft', what='aerodromes')
    c.eq(r['only'], True, 'no acquisition anywhere: the hours come from the reports only (said once)', what='from reports only')
    c.eq(r['dueIn'], {'kind': 'check', 'inH': 46}, 'under the threshold: in n h', what='due in')
    c.eq(r['dueNone'], {'none': True}, 'beyond the threshold without any check counter: « aucune révision enregistrée », never an overdue', what='no counter')
    c.eq(r['dueLate'], {'kind': 'check', 'inH': -1}, 'beyond the threshold with a check counter: overdue by 1 h', what='overdue')
    c.eq(r['dueDefault'], {'kind': 'check', 'inH': 6}, 'no threshold on the sheet: the company default', what='default')
    c.eq(r['dueNull'], None, 'no valid threshold anywhere: nothing (no threshold made up)', what='no threshold')
    c.eq(r['dueOverhaul'], {'kind': 'overhaul', 'inH': 2}, 'the nearer of check and overhaul; an overhaul also counts as a check', what='overhaul')
    c.eq(r['acq'], [100 * 60 + 90 + 30, True, False, 'LFXC'], 'acquisition counter + flights after its date (the one before is not counted)', what='acquisition')
    c.eq(r['perso'], [90, 'LFXD'], 'a personal fleet: my reports only', what='personal')
    c.eq(r['paths'], ['airline/fleet.json', 'airline/abc/fleet.json', 'pilot/ABC/airline/perso/fleet.json', 'airline/fleet.json', 'airline/fleet.json'],
         'the fleet file of an airline folder; another shape never makes a path', what='paths')
    c.check_errors()


# les lignes d'état : celles du bloc de Mes vols (li), ou celles de la liste de Flotte (la ligne de chaque aéronef) ; [immatriculation, terrain, morceaux, révision]
_FS_ROWS = """sel => [...document.querySelectorAll(sel)].map(li => [li.dataset.reg, li.dataset.fsAd || '',
  [...li.querySelectorAll('.fs-say > span')].map(s => s.textContent.replace(/[\\s\\u00a0\\u202f]+/g, ' ').trim()), li.querySelector('[data-due]')?.dataset.due || '',
  !!li.querySelector('.f-badge[data-kind=warn]')])"""
_FS_BLOCK, _FS_LIST = '[data-fleet-state] .fs-list > li', '[data-module=aircraft] [data-pane=fleet] .ac-row[data-reg]'


def _fs_expect(width):
    """Les lignes attendues, dans l'ordre de la flotte ; le jour comme Mes vols l'écrit, en toutes lettres à toutes les largeurs (« 12 juin »)."""
    d = {'2031-06-12': '12 juin', '2031-05-28': '28 mai', '2031-06-02': '2 juin', '2031-06-10': '10 juin'}.get
    return [['F-XQ12', 'LFXD', [f'LFXD, {d("2031-06-12")}', '640 kg à bord', '4 h 10 de vol', 'révision dans 46 h'], 'in', False],
            ['F-XQ34', 'LFXD', [f'LFXD, {d("2031-05-28")}', '410 kg à bord', '3 h 50 de vol', 'aucune révision enregistrée'], 'none', False],
            ['F-XQ56', 'LFXC', [f'LFXC, {d("2031-06-02")} (site)', 'carburant inconnu', '1 h 25 de vol', 'révision dans 49 h'], 'in', False],
            ['F-XQ78', 'LFXD', [f'LFXD, {d("2031-06-10")}', '300 kg à bord', '1 h de vol'], '', True]]


def _fs_marks(c):
    c.until("document.querySelectorAll('[data-fleet-state] .fs-mark').length === 2", timeout=15000, what='the two marks of the map')
    return c.js("""() => [...document.querySelectorAll('[data-fleet-state] .fs-mark')].map(b => { const r = b.getBoundingClientRect(), m = b.closest('[data-fs-map]').getBoundingClientRect();
      return [b.dataset.fsPick, b.querySelector('.fs-n')?.textContent || '', b.querySelector('svg')?.dataset.i || '', r.left >= m.left - 1 && r.right <= m.right + 1 && r.top >= m.top - 1 && r.bottom <= m.bottom + 1] })
      .sort((a, b) => a[0].localeCompare(b[0]))""")


# les phrases de la vue dans chaque langue (les mots de fleet_state_view.js TX) : carte, heures, sans intervalle, l'inconnu discret, la phrase repliée
_FS_WORDS = {'fr': ['Carte · 2 terrains', 'Heures comptées sur les comptes rendus seuls.', 'Sans intervalle de révision : F-XQ78.',
                    ['aucune révision enregistrée', 'carburant inconnu'], '4 aéronefs sur 2 terrains'],
             'en': ['Map · 2 aerodromes', 'Hours counted from reports only.', 'No check interval: F-XQ78.', ['no check recorded', 'fuel unknown'],
                    '4 aircraft at 2 aerodromes'],
             'de': ['Karte · 2 Flugplätze', 'Stunden nur aus den Berichten gezählt.', 'Ohne Inspektionsintervall: F-XQ78.', ['keine Inspektion erfasst', 'Kraftstoff unbekannt'],
                    '4 Luftfahrzeuge auf 2 Flugplätzen'],
             'es': ['Mapa · 2 aeródromos', 'Horas contadas solo a partir de los informes.', 'Sin intervalo de revisión: F-XQ78.',
                    ['ninguna revisión registrada', 'combustible desconocido'], '4 aeronaves en 2 aeródromos']}
_FS_FRENCH = ('à bord', 'de vol', 'révision', 'aucun', 'inconnu', 'terrain', 'comptées', 'Sans intervalle')


def _fs_langs(c, scope):
    """Dans chaque langue : aucun morceau vide, rien resté en français (hors fr), rien qui déborde de sa ligne ni de l'écran."""
    r = c.js("""sc => { const root = document.querySelector(sc), say = [...root.querySelectorAll('.fs-say > span, .fs-how')];
      const out = [...root.querySelectorAll('.fs-say > span')].filter(e => { const b = e.getBoundingClientRect(), p = (e.closest('li, .ac-row')).getBoundingClientRect();
        return b.right > p.right + 1 || b.left < p.left - 1 }).map(e => e.textContent);
      return [say.filter(e => !e.textContent.trim()).length, say.map(e => e.textContent).join(' | '), out, document.documentElement.scrollWidth > innerWidth] }""", scope)
    c.eq(r[0], 0, 'no empty piece of a line or sentence', what=f'empty ({c.lang})')
    if c.lang != 'fr':
        c.eq([w for w in _FS_FRENCH if w in r[1]], [], f'nothing left in French: {r[1][:300]}', what=f'French left ({c.lang})')
    c.eq([r[2], r[3]], [[], False], 'nothing overflows its line nor the screen', what=f'overflow ({c.lang})')


@case('K3471', 'SOG-0988 Compagnie › Flotte, ONE list (the ergonomist, 30 Dec 2026): the line of state of each aircraft enters its line of the list, under its callsign '
      'and base — its aerodrome and the day as Mes vols writes it (« (site) » when the website placed it), the fuel on board with its unit, the hours flown, the next check '
      '(« révision dans 46 h », « aucune révision enregistrée » quiet, nothing without a threshold); « Heures comptées sur les comptes rendus seuls. » once, under the '
      'list, with « Sans intervalle de révision : F-XQ78. » (no sheet, no default: nothing on its line); the fuel unknown said « carburant inconnu », quiet; the card « État '
      'des aéronefs » above the list keeps only the map, OPEN at both widths (at 390 foldable under « Carte · 2 terrains », the fold kept on the device): the plain background of the Map '
      'at once, the tiles only when shown, one mark per aerodrome — one family: its sign (one aircraft: the sign without « 1 »); families mixed: the count alone, no sign; '
      'a tap on a mark highlights the mark and the lines of that aerodrome (the same highlight) and brings them to the head of the list, even out of the search; a '
      'second tap gives them back their place and unmarks the mark. In the four languages: no empty piece, nothing left in French, nothing overflowing at 390',
      'K', tags=('aircraft',), designs=('standard',), screens=True, langs4=True, night=False)
def k3471(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    c.open('aircraft?view=fleet', docs=_fs_docs(), wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due=in]')", timeout=20000, what='the state of the aircraft is drawn in the list')
    rows = [r for r in c.js(_FS_ROWS, _FS_LIST) if r[2]]
    if c.lang == 'fr':
        c.eq(rows, _fs_expect(c.width), 'what each line of the list says, nothing unknown said, a zero silent; « hors service » kept', what='lines')
        c.eq(norm(c.text('[data-pane=fleet] .fs-how')), 'Heures comptées sur les comptes rendus seuls.', 'once, under the list', what='hours sentence')
        c.eq(norm(c.text('[data-pane=fleet] [data-fs-nointerval]')), 'Sans intervalle de révision : F-XQ78.', 'one line under the list for the aircraft without interval',
             what='no interval')
    W = _FS_WORDS[c.lang]
    c.eq([norm(c.text('[data-pane=fleet] .fs-how')), norm(c.text('[data-pane=fleet] [data-fs-nointerval]')),
          c.js("() => [...document.querySelectorAll('[data-pane=fleet] .fs-say .fs-quiet')].map(e => e.textContent)")], [W[1], W[2], W[3]],
         'the sentences under the list and the unknown said quietly, in the language of the screen', what='words')
    _fs_langs(c, '[data-module=aircraft] [data-pane=fleet]')
    pos = c.js("""() => { const b = document.querySelector('[data-fleet-block]'), l = document.querySelector('[data-module=aircraft] [data-pane=fleet]');
      return [!!b && !!l && b.getBoundingClientRect().bottom <= l.getBoundingClientRect().top + 1, !!b && !b.querySelector('.fs-list'), document.documentElement.scrollWidth > innerWidth] }""")
    c.eq(pos, [True, True, False], 'the map card above the list, no second list of the aircraft, no horizontal scroll', what='place')
    marks = _fs_marks(c)
    if c.width < 1000:
        c.eq(c.js("() => { const m = document.querySelector('[data-fleet-state] [data-fs-map]').getBoundingClientRect().height; return [!!document.querySelector('[data-fleet-state] details.fs-mapfold[open]'), m > 100 && m <= innerHeight * 0.36] }"),
             [True, True], 'at 390 the map is open at once, about a third of the screen high', what='open')
        c.eq(norm(c.text('[data-fleet-state] details.fs-mapfold > summary')), W[0], 'its line', what='map line')
    c.eq(marks, [['LFXC', '', 'ac-plane', True], ['LFXD', '3', '', True]], 'one aircraft: its sign without « 1 »; planes and a helicopter: the count alone',
         what='marks')
    c.shot(f'K3471_flotte_{c.width}_{c.lang}.png')
    # la recherche n'en montre qu'un ; le toucher de LFXD ramène les trois de ce terrain en tête, surlignés
    c.page.fill('[data-module=aircraft] [data-k=q]', 'SAMU33')
    c.page.locator('[data-module=aircraft] [data-k=q]').blur()
    c.until("document.querySelectorAll('[data-pane=fleet] .ac-row[data-reg]').length === 1", what='the search')
    c.page.click('[data-fleet-state] .fs-mark[data-fs-pick=LFXD]')
    c.until("document.querySelectorAll('[data-pane=fleet] .ac-row[data-fs-hit]').length === 3", what='the lines of LFXD')
    c.eq(c.js("() => [...document.querySelectorAll('[data-pane=fleet] .ac-row[data-reg]')].map(b => [b.dataset.reg, b.hasAttribute('data-fs-hit')])"),
         [['F-XQ12', True], ['F-XQ34', True], ['F-XQ78', True], ['F-XQ56', False]], 'the lines of the aerodrome brought to the head, highlighted, the search kept below',
         what='pick')
    hl = "() => [...document.querySelectorAll('[data-fleet-state] .fs-mark')].map(b => [b.dataset.fsPick, b.hasAttribute('data-fs-hit'), getComputedStyle(b).backgroundColor === getComputedStyle(document.querySelector('[data-pane=fleet] .ac-row[data-fs-hit]') || b).backgroundColor]).sort()"
    c.eq(c.js(hl), [['LFXC', False, False], ['LFXD', True, True]], 'the chosen mark takes the highlight of its lines (the map says why they are marked)', what='chosen mark')
    c.shot(f'K3471_toucher_{c.width}_{c.lang}.png')
    c.page.click('[data-fleet-state] .fs-mark[data-fs-pick=LFXD]')
    c.until("!document.querySelector('[data-pane=fleet] .ac-row[data-fs-hit]')", what='the second tap')
    c.eq([c.count('[data-pane=fleet] .ac-row[data-reg]'), c.count('[data-fleet-state] .fs-mark[data-fs-hit]')], [1, 0],
         'a second tap gives the lines back their place (the search alone) and unmarks the mark', what='unpick')
    if c.width < 1000:
        # replier : retenu sur l'appareil, et une visite qui le trouve replié ne monte pas la carte (aucune tuile)
        c.js("() => { document.querySelector('[data-fleet-state] details.fs-mapfold > summary').click() }")
        c.until_doc('cache/aircraft/ui.json', lambda d: (d or {}).get('mapFolded') is True, 'the fold is kept on the device')
        c.check_errors()
        c.open('aircraft?view=fleet', docs=_fs_docs() + [['cache/aircraft/ui.json', {'view': 'fleet', 'mapFolded': True}, 'cache']], wait=False, app='company',
               aero_extra=_FS_AERO)
        c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due=in]')", timeout=20000, what='the list')
        c.wait(500)
        c.eq(c.js("() => [!!document.querySelector('[data-fleet-state] details.fs-mapfold:not([open])'), !document.querySelector('[data-fleet-state] .fs-mark')]"), [True, True],
             'folded on the last visit: folded again, nothing drawn', what='kept fold')
        c.shot(f'K3471_replie_{c.width}_{c.lang}.png')
    c.check_errors()


def _fl_long_day_fits(c):
    """Le jour le plus long de la langue (septembre, avec l'année) tient dans sa colonne de la liste de Mes vols : il passe à la ligne, ne déborde
    pas et ne chevauche pas la cellule voisine."""
    c.until("!!document.querySelector('[data-module=flightlog] .f-list .fl-day')", what='the list of flights')
    r = c.js("""lang => { const t = row => row[['fr', 'en', 'de', 'es'].indexOf(lang)], cell = document.querySelector('[data-module=flightlog] .f-list .fl-day');
      if (!cell) return null; const was = cell.textContent; cell.textContent = FrameDayText.long('2030-09-28', t);
      const a = cell.getBoundingClientRect(), b = cell.nextElementSibling.getBoundingClientRect(), out = [cell.textContent, cell.scrollWidth <= cell.clientWidth + 1, a.right <= b.left + 1];
      cell.textContent = was; return out }""", c.lang)
    c.ok(r and r[1] and r[2], f'{r}', 'the longest day of the language fits its column of the list of My flights', what='long day fits')


@case('K3472', 'SOG-0988 Mes vols: the same view, folded under « Activité », after the list of flights is read (never before it): its sentence « 4 aéronefs sur 2 '
      'terrains »; opened, the same lines as Flotte, its map open; a tap on a mark highlights it and its lines, a second tap unmarks both; folded and opened again it '
      'keeps its state; a fleet without aircraft: no block. In the four languages: no empty piece, nothing left in French, nothing overflowing at 390',
      'K', tags=('flightlog',), designs=('standard',), screens=True, langs4=True, night=False)
def k3472(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    c.open('flightlog', docs=_fs_docs(), aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block]')", timeout=20000, what='the block of the state of the aircraft')
    order = c.js("""() => { const a = document.querySelector('[data-activity]'), b = document.querySelector('[data-fleet-block]');
      return [!!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING), b.open] }""")
    c.eq(order, [True, False], 'after « Activité », folded', what='place')
    W = _FS_WORDS[c.lang]
    c.eq(norm(c.text('[data-fleet-block] .fl-act-say')), W[4], 'its sentence, read folded: nothing to report, nothing more', what='sentence')
    c.shot(f'K3472_replie_{c.width}_{c.lang}.png')
    _fl_long_day_fits(c)
    c.js("() => { document.querySelector('[data-fleet-block] > summary').click() }")
    c.until("document.querySelectorAll('[data-fleet-block] .fs-list > li').length === 4", what='opened')
    if c.lang == 'fr':
        e = {r[0]: r for r in _fs_expect(c.width)}
        c.eq(c.js(_FS_ROWS, _FS_BLOCK), [e['F-XQ56'], e['F-XQ12'], e['F-XQ34'], e['F-XQ78']],
             'the same line of state as Flotte (one rendering), by aerodrome then registration (the map and the lines answer each other)', what='lines')
    _fs_marks(c)  # déplié, la carte y est ouverte aussi (aux deux largeurs)
    c.eq(norm(c.text('[data-fleet-block] [data-fs-nointerval]')), W[2], 'the same line under the lines', what='no interval')
    _fs_langs(c, '[data-module=flightlog] [data-fleet-block]')
    c.wait(400)
    c.shot(f'K3472_deplie_{c.width}_{c.lang}.png')
    # un toucher : la marque et ses lignes surlignées ; un second : tout démarqué
    sel = "() => [[...document.querySelectorAll('[data-fleet-block] .fs-list > li[data-fs-hit]')].map(li => li.dataset.reg), [...document.querySelectorAll('[data-fleet-block] .fs-mark[data-fs-hit]')].map(b => b.dataset.fsPick)]"
    c.page.click('[data-fleet-block] .fs-mark[data-fs-pick=LFXD]')
    c.until("!!document.querySelector('[data-fleet-block] .fs-mark[data-fs-hit]')", what='the chosen mark')
    c.eq(c.js(sel), [['F-XQ12', 'F-XQ34', 'F-XQ78'], ['LFXD']], 'the mark and its lines highlighted', what='pick')
    c.page.click('[data-fleet-block] .fs-mark[data-fs-pick=LFXD]')
    c.until("!document.querySelector('[data-fleet-block] [data-fs-hit]')", what='the second tap')
    # un redessin (la période change) garde le bloc ouvert
    c.page.select_option('[data-module=flightlog] [data-k=days]', '0')
    c.wait(300)
    c.eq(c.js("() => document.querySelector('[data-fleet-block]').open"), True, 'a redraw keeps it open', what='kept')
    if c.lang == 'fr' and c.width < 1000:
        c.open('flightlog', docs=_fs_docs(fleet={'schema': 2, 'aircraft': []}), aero_extra=_FS_AERO)
        c.until("document.querySelectorAll('[data-module=flightlog] .f-list > [data-key]').length >= 1", timeout=15000, what='the flights')
        c.wait(1500)
        c.eq(c.count('[data-fleet-block]'), 0, 'a fleet without aircraft: no block', what='empty fleet')
        # une révision dépassée, comptée depuis une révision enregistrée : la phrase repliée la dit
        late = {**_FS_FLEET, 'aircraft': [dict(a, events=[{'kind': 'acquisition', 'date': '2031-05-01', 'hours': 100}, {'kind': 'check', 'date': '2031-05-01', 'hours': 96}])
                                          if a['registration'] == 'F-XQ34' else a for a in _FS_FLEET['aircraft']]}
        c.open('flightlog', docs=_fs_docs(fleet=late), aero_extra=_FS_AERO)
        c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block] .fl-act-say')", timeout=20000, what='the block')
        c.eq(norm(c.text('[data-fleet-block] .fl-act-say')), '4 aéronefs sur 2 terrains · F-XQ34 : révision dépassée de 3 h', 'an overdue check said folded', what='late sentence')
    c.check_errors()


_FS_CLOCK = """(() => { const t0 = performance.now(); window.__fsT = {}; const tick = () => {
  if (!window.__fsT.list && document.querySelector('[data-module=flightlog] .f-list > [data-key]')) window.__fsT.list = performance.now() - t0;
  if (!window.__fsT.block && document.querySelector('[data-module=flightlog] [data-fleet-block]')) window.__fsT.block = performance.now() - t0;
  if (!window.__fsT.block) requestAnimationFrame(tick) }; requestAnimationFrame(tick) })()"""


@case('K3473', 'SOG-0988 Mes vols with a repository of 400 invented reports (12 aircraft, LFXC and LFXD): the list of the flights is drawn BEFORE the block of the state '
      'of the aircraft (the reports are read once, for both); the delay between them is measured and said (the ergonomist, 30 Dec 2026: a wait that shows must never '
      'hold the list)', 'K', tags=('flightlog',), designs=('standard',), screens=False, night=False)
def k3473(c):
    if c.lang != 'fr':
        return
    c.page.clock.install(time=_FS_TODAY)
    regs = [f'F-XQ{10 + i}' for i in range(12)]
    fleet = {'schema': 2, 'updated_at': '2031-06-02T10:00:00Z', 'aircraft': [{'registration': r, 'type': 'BE20', 'sheetId': 'BE20'} for r in regs]}
    flights = []
    for i in range(400):
        d = (_FS_TODAY - _dt.timedelta(days=1 + i // 3)).strftime('%Y-%m-%d')
        flights.append((f'X-{1000 + i}A', d, f'{8 + i % 9:02d}:{(i * 7) % 60:02d}', regs[i % 12], 'BE20', 60 + i % 50, 'LFXD' if i % 2 else 'LFXC', 300 + i % 200, ''))
    c.page.add_init_script(_FS_CLOCK)
    c.open('flightlog', docs=_fs_docs(fleet=fleet, flights=flights), aero_extra=_FS_AERO, wait=False)
    c.until("!!(window.__fsT && window.__fsT.block)", timeout=60000, what='the block of the state of the aircraft')
    t = c.js("() => window.__fsT")
    c.ok(t['list'] <= t['block'], f"list {round(t['list'])} ms, block {round(t['block'])} ms (+{round(t['block'] - t['list'])} ms)",
         'the list first, the block after it', what='order')
    c.eq(c.js("() => document.querySelectorAll('[data-fleet-block] .fs-list > li').length"), 12, 'the twelve aircraft', what='rows')
    c.check_errors()


_FS_SLOW = """async () => { const orig = window.FrameData.airline.bind(window.FrameData), A = await orig();
  window.__fsB = { ...A, code: 'bb', root: 'airline/bb/', name: 'BB', settings: null };
  window.__fsMode = 'slowA'; window.__fsHeld = [];
  // l'ancienne compagnie : tout de suite pour son nom, retenue jusqu'au geste du cas pour la lecture de l'état et du dossier de la flotte — elles
  // finissent après la neuve (aucune minuterie : l'horloge du cas est installée)
  window.FrameData.airline = () => window.__fsMode !== 'slowA' ? Promise.resolve(window.__fsB) :
    /loadFleetState|fleetPathOf/.test(new Error().stack) ? new Promise(r => window.__fsHeld.push(() => r(A))) : Promise.resolve(A);
  return A.root }"""


@case('K3474', 'SOG-0988 (Sécurisation, 30 Dec 2026) the map of Flotte stays mounted from one reading to the next: a new reading (the airline re-read, a report '
      'written) asks nothing more of the tile host and keeps the same map, only the marks move, and nothing is redrawn when they did not change; and a reading started '
      'BEFORE an airline change that ends AFTER the new one never replaces it (a number per reading): the screen shows the fleet of the current airline, never the previous one; '
      'a chosen aerodrome stays chosen when a reading remakes its marks',
      'K', tags=('aircraft',), designs=('standard',), screens=True, night=False)
def k3474(c):
    if c.lang != 'fr' or c.width < 1000:
        return
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    asked = []
    c.page.on('request', lambda r: asked.append(r.url) if 'openfreemap' in r.url else None)
    bb = {'schema': 2, 'updated_at': '2031-06-02T10:00:00Z', 'aircraft': [{'registration': 'F-XQ12', 'type': 'BE20', 'sheetId': 'BE20', 'base': 'LFXC', 'state': 'service'}]}
    c.open('aircraft?view=fleet', docs=_fs_docs() + [['airline/bb/fleet.json', bb, 'document']], wait=False, app='company', aero_extra=_FS_AERO)
    _fs_marks(c)
    c.until("!!document.querySelector('[data-fleet-state] .fs-map.fs-tiles')", timeout=15000, what='the tiles took over')
    c.js("() => { window.__fsBox = document.querySelector('[data-fs-map]') }")
    n = len(asked)
    c.ok(n > 0, f'{n} request(s) to the tile host on opening', 'the tiles were asked once the map was on screen', what='first ask')
    # une relecture (la compagnie relue, même dossier) : la même carte, aucune demande de plus
    c.js("() => window.dispatchEvent(new Event('frame-data-airline'))")
    c.wait(1500)
    c.eq([len(asked) - n, c.js("() => document.querySelector('[data-fs-map]') === window.__fsBox && !!document.querySelector('[data-fleet-state] .fs-map.fs-tiles')")],
         [0, True], 'a new reading keeps the same map and asks nothing more of the tile host', what='kept map')
    # le terrain LFXD choisi : il le reste quand une relecture refait ses marques (la nouvelle compagnie n'y a qu'un aéronef)
    c.page.click('[data-fleet-state] .fs-mark[data-fs-pick=LFXD]')
    c.until("!!document.querySelector('[data-fleet-state] .fs-mark[data-fs-pick=LFXD][data-fs-hit]')", what='LFXD chosen')
    # une lecture lente commencée avant le changement de compagnie, finie après : elle ne remplace pas la neuve
    c.js(_FS_SLOW)
    c.js("() => window.dispatchEvent(new Event('frame-data-airline'))")
    c.wait(600)
    c.js("() => { window.__fsMode = 'B'; window.dispatchEvent(new Event('frame-data-airline')) }")
    c.wait(1500)
    c.eq(c.js("() => window.__fsHeld.length"), 2, 'the old reading of the state and of the folder are still waiting', what='held')
    c.js("() => window.__fsHeld.forEach(f => f())")  # l'ancienne compagnie répond, après la neuve
    c.wait(1500)
    got = c.js("""() => [[...document.querySelectorAll('[data-pane=fleet] .ac-row[data-reg]')].map(b => b.dataset.reg),
      [...document.querySelectorAll('[data-fleet-state] .fs-mark')].map(b => b.dataset.fsPick)]""")
    c.eq(got, [['F-XQ12'], ['LFXD']], 'the fleet and the map of the current airline, never those of the previous one', what='latest wins')
    c.eq(c.js("() => [...document.querySelectorAll('[data-fleet-state] [data-fs-hit]')].map(e => [e.dataset.fsPick || e.dataset.reg, e.querySelector('.fs-n')?.textContent || ''])"),
         [['LFXD', '']], 'the chosen aerodrome stays chosen when a reading remakes its marks (its mark now a single aircraft)', what='chosen kept')
    c.check_errors()


@case('K3475', 'SOG-0988 (Sécurisation, 30 Dec 2026) the background of the map of the state of the aircraft follows the frame\'s resolved theme (frame/lib/theme.js '
      'themeOf): the night style on every design at night — among them the five whose chart background (#1c2127, #1c2230, #3f4632, #26242b, #1e262f) a reading of '
      '--sog-chart-bg took for day —, the day style by day', 'K', tags=('aircraft',), designs=('standard',), screens=False, night=False)
def k3475(c):
    if c.lang != 'fr':
        return
    c.open('flightlog', docs=[['device/level.json', {'level': 3}, 'cache']])
    r = c.js("""async () => { const V = await import('/modules/aircraft/fleet_state_view.js'), B = await import('/modules/maps/lib/map_base.js'), h = document.documentElement,
      was = [h.dataset.design, h.dataset.tone], out = [];
      for (const d of ['standard', 'cabinet', 'field', 'material', 'aqua']) for (const t of ['night', 'day']) {
        h.dataset.design = d; h.dataset.tone = t;
        out.push([d, t, getComputedStyle(h).getPropertyValue('--sog-chart-bg').trim(), V.mapStyle() === (t === 'night' ? B.STYLE_NIGHT : B.STYLE_DAY)]) }
      [h.dataset.design, h.dataset.tone] = was; return out }""")
    night = [[d, bg, ok] for d, t, bg, ok in r if t == 'night']
    c.eq(night, [['standard', '#1c2127', True], ['cabinet', '#1c2230', True], ['field', '#3f4632', True], ['material', '#26242b', True], ['aqua', '#1e262f', True]],
         'the five dark chart backgrounds: the night style', what='night')
    c.eq([ok for d, t, bg, ok in r if t == 'day'], [True] * 5, 'by day: the day style', what='day')
    c.check_errors()


@case('K3476', 'SOG-0988 (Sécurisation, 30 Dec 2026) Mes vols at 390: an aerodrome chosen on the map of the block, then a flight touched lower in the list (the screen '
      'redrawn): the page does not move — a redraw keeps the highlight without scrolling; only the tap on the mark brings its lines to the screen',
      'K', tags=('flightlog',), designs=('standard',), screens=False, night=False)
def k3476(c):
    if c.lang != 'fr':
        return
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    c.open('flightlog', docs=_fs_docs(), aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block]')", timeout=20000, what='the block')
    c.js("() => { document.querySelector('[data-fleet-block] > summary').click() }")
    _fs_marks(c)
    c.page.click('[data-fleet-block] .fs-mark[data-fs-pick=LFXD]')
    c.until("!!document.querySelector('[data-fleet-block] .fs-mark[data-fs-hit]')", what='LFXD chosen')
    # un vol plus bas : amené à l'écran, touché (le détail s'ouvre, l'écran se redessine)
    c.js("() => document.querySelectorAll('[data-module=flightlog] .f-list > [data-key]')[7].scrollIntoView({ block: 'center' })")
    c.wait(300)
    before = c.js("() => scrollY")
    c.js("() => document.querySelectorAll('[data-module=flightlog] .f-list > [data-key]')[7].querySelector('button').click()")
    c.until("document.querySelectorAll('[data-module=flightlog] .f-list > [data-key]')[7].querySelector('[aria-expanded=true]') !== null", what='the flight opened')
    c.wait(400)
    after = c.js("() => [scrollY, !!document.querySelector('[data-fleet-block] .fs-mark[data-fs-hit]'), document.querySelectorAll('[data-fleet-block] .fs-list > li[data-fs-hit]').length]")
    c.ok(abs(after[0] - before) <= 2, f'scroll {before} → {after[0]}', 'the page does not move when a flight is touched', what='scroll kept')
    c.eq(after[1:], [True, 3], 'the highlight is kept by the redraw', what='kept highlight')
    c.check_errors()


_FS_READ = r"""async () => {
  const R = await import('/modules/aircraft/fleet_state_read.js');
  const docs = __DOCS__, asked = [];
  const ctx = { identity: { trigram: 'ABC' }, lang: () => 'fr', t: (row, v) => String(row[0]).replace(/\{(\w+)\}/g, (m, k) => v?.[k] ?? m),
    data: { get: async p => { asked.push(p); return docs[p] ?? null }, list: async p => { asked.push(p); return Object.keys(docs).filter(k => k.startsWith(p)) } },
    aerodb: { aircraft: async () => ({ resolve: async reg => ({ sheetId: { 'F-XQ12': 'BE20' }[reg] || '' }), sheets: { get: async id => docs[`aircraft/sheets/${id}.json`] },
      label: c => ({ BE20: 'King Air 200 (BE20)' }[c] || ''), classify: () => ({ family: 'L' }) }) } };
  // la compagnie courante sans réglages portés : ceux de son settings.json (rendus le temps de la mesure)
  const FD = window.FrameData, was = FD.airline;
  FD.airline = async () => ({ code: 'XQA', root: '', name: 'XQA', settings: null });
  const out = {};
  try {
  asked.length = 0;
  out.outside = [await R.stateOf(ctx, 'F-XZZZ'), asked.some(p => p.startsWith('cr/'))];
  asked.length = 0;
  out.retired = [await R.stateOf(ctx, 'F-XQ90'), asked.some(p => p.startsWith('cr/'))];
  out.inFleet = [await R.inFleet(ctx, 'fxq12'), await R.inFleet(ctx, 'F-XQ90'), await R.inFleet(ctx, 'F-XZZZ')];
  asked.length = 0;
  const s = await R.stateOf(ctx, 'F-XQ12');
  out.member = [s.row.reg, s.row.at.ad, s.row.fuel.value, s.row.label, asked.indexOf('airline/fleet.json') < asked.findIndex(p => p.startsWith('cr/')), s.settings?.currency];
  const div = document.createElement('div');
  div.innerHTML = R.sayHtml(ctx, s.row, { parts: ['at', 'fuel', 'due'] });
  out.parts = [...div.querySelectorAll('.fs-say > span')].map(e => e.textContent.replace(/[\s\u00a0\u202f]+/g, ' '));
  out.day = [R.dayOf(ctx, '2031-06-12'), R.dayOf(ctx, '2030-06-12')];
  } finally { FD.airline = was }
  return out;
}"""


@case('K3477', 'SOG-0992 the reading of the state of ONE aircraft without the map (modules/aircraft/fleet_state_read.js, for Fuel): stateOf reads the fleet FIRST and '
      'the reports (cr/) ONLY when the registration is in the current fleet — an aircraft out of the fleet or retired: null, nothing read in cr/ —; it gives the row of '
      'that aircraft and the settings of the current airline; inFleet answers without reading cr/; sayHtml says only the parts asked (Fuel: no hours flown); dayOf '
      'writes the day as the line writes it', 'K', tags=('aircraft', 'fuel'), designs=('standard',), screens=False, night=False)
def k3477(c):
    if c.lang != 'fr':
        return
    c.page.clock.install(time=_FS_TODAY)  # « 12 juin » sans année : le jour mesuré est à moins de six mois
    c.open('flightlog', docs=[['device/level.json', {'level': 3}, 'cache']])
    fleet = dict(_FS_FLEET)
    docs = {'airline/fleet.json': fleet, 'airline/settings.json': {'currency': 'EUR', 'maintenance': {'defaults': {'checkEveryH': 50}}},
            'aircraft/sheets/BE20.json': _FS_SHEETS[0][1]}
    for f in _FS_FLIGHTS:
        p, r, _ = _fs_report(*f)
        docs[p] = r
    r = c.js(_FS_READ.replace('__DOCS__', json.dumps(docs)))
    c.eq(r['outside'], [None, False], 'out of the fleet: null, nothing read in cr/', what='outside')
    c.eq(r['retired'], [None, False], 'retired: null, nothing read in cr/', what='retired')
    c.eq(r['inFleet'], [True, False, False], 'inFleet: the same registration written otherwise is in; retired and absent are not', what='inFleet')
    c.eq(r['member'], ['F-XQ12', 'LFXD', 640, 'King Air 200', True, 'EUR'], 'the row of the aircraft (the fleet read before cr/), with the settings of the airline',
         what='member')
    c.eq(r['parts'], ['LFXD, 12 juin', '640 kg à bord', 'révision dans 46 h'], 'only the parts asked: no hours flown', what='parts')
    c.eq(r['day'], ['12 juin', '12 juin 2030'], 'the day as the line writes it, the year beyond six months', what='dayOf')
    c.check_errors()


@case('K3479', 'Flotte: the header names the airline only by a name a pilot knows (the ergonomist, 30 Dec 2026): frame/lib/airline.js shownName gives the name, else '
      'a code a pilot chose, « Personnel » for the personal fleet, and nothing for a code the frame sets by itself (« default »): the airline without an index reads '
      '« Flotte », never « Flotte de default »', 'K', tags=('aircraft',), designs=('standard',), screens=False, night=False)
def k3479(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.open('aircraft', docs=LEVEL3 + [['airline/fleet.json', fleet_doc(2), 'document']], wait=False, app='maintenance')
    c.until(f"!!document.querySelector('{M} [data-pane=fleet] [data-fleetof]')", timeout=15000, what='the fleet list is drawn')
    c.wait(600)  # la compagnie est lue en arrière-plan
    c.eq(norm(c.text(f'{M} [data-fleetof]')), 'Flotte', 'the airline without an index (code « default », no name): « Flotte »', what='header')
    r = c.js("""async () => { const A = await import('/frame/lib/airline.js');
      return [A.shownName({ code: 'default', name: '' }, 'fr'), A.shownName({ code: 'default', name: 'SO Group' }, 'fr'), A.shownName({ code: 'rma', name: '' }, 'en'),
        A.shownName({ code: 'perso' }, 'de'), A.shownName({ code: 'rma', name: ' Rennes\\nAir ' }, 'fr'), A.shownName(null, 'fr')] }""")
    c.eq(r, ['', 'SO Group', 'rma', 'Persönlich', 'Rennes Air', ''], 'the name, else a chosen code, « Personnel », never « default »', what='shownName')
    c.check_errors()


_K3478 = r"""async () => {
  const V = await import('/modules/aircraft/fleet_state_view.js'), calls = { plain: 0, size: null, toC: false, tiles: 0, stop: 0 };
  let wide = false;
  const host = document.createElement('div');
  host.innerHTML = '<div class="fs-map" data-fs-map style="position:relative;width:320px;height:200px"></div>';
  document.body.append(host);
  const ctx = { t: (row, v) => String(row[0]).replace(/\{(\w+)\}/g, (m, k) => v?.[k] ?? m), aerodb: null };
  const st = { rows: [{ reg: 'F-XQ12', key: 'FXQ12', at: { ad: 'LFXD' }, sign: '' }], ads: [{ ad: 'LFXD', regs: ['F-XQ12'] }], coords: new Map([['LFXD', { lat: 45, lon: 1 }]]) };
  const overlay = {
    bounds: () => wide ? { s: 44, n: 50, w: 0, e: 8 } : { s: 44, n: 47, w: 0, e: 4 },
    plain(g, toC, size) { calls.plain += 1; calls.size = size; calls.toC = typeof toC === 'function' && Number.isFinite(toC(45, 1).x) },
    tiles(map) { calls.tiles += 1; window.__k3478map = map },
    stop() { calls.stop += 1 }
  };
  const h = V.mountMap(host, ctx, st, { overlay });
  const until = async (f, ms = 15000) => { const t0 = performance.now(); while (!f() && performance.now() - t0 < ms) await new Promise(r => requestAnimationFrame(r)); return f() };
  const out = {};
  out.plain = await until(() => calls.plain > 0) && [calls.toC, calls.size];
  out.tiles = await until(() => calls.tiles > 0);
  const has = (lat, lon) => window.__k3478map?.getBounds().contains([lon, lat]);
  out.fit = [has(46.9, 3.9), has(49.5, 7.5)];
  wide = true;
  h.redraw();
  out.redraw = [has(49.5, 7.5), calls.tiles];
  h.update({ ...st });
  out.same = calls.tiles;
  h.stop();
  out.stop = calls.stop;
  // un hôte qui échoue : la carte se monte quand même
  const host2 = document.createElement('div');
  host2.innerHTML = '<div class="fs-map" data-fs-map style="position:relative;width:320px;height:200px"></div>';
  document.body.append(host2);
  const h2 = V.mountMap(host2, ctx, st, { overlay: { bounds() { throw new Error('x') }, plain() { throw new Error('x') }, tiles() { throw new Error('x') } } });
  out.broken = await until(() => host2.querySelector('.fs-map').classList.contains('fs-tiles') && !!host2.querySelector('.fs-mark'));
  h2.stop();
  host.remove(); host2.remove();
  return out;
}"""


@case('K3478', 'SOG-0993 the map of the state of the aircraft takes a drawing of its host (overlay, for the tracks of My flights): its extent joined to the aerodromes '
      'frames the map, it draws on the plain background (with the projection and the size) and once on the tiles, redraw() frames again with its new extent, '
      'a new state does not draw it again on the tiles, stop() stops it; a host that throws never breaks the map',
      'K', tags=('aircraft', 'flightlog'), designs=('standard',), screens=False, night=False)
def k3478(c):
    if c.lang != 'fr' or c.width < 1000:
        return
    c.open('flightlog', docs=[['device/level.json', {'level': 3}, 'cache']])
    r = c.js(_K3478)
    c.eq(r['plain'], [True, {'w': 320, 'h': 200}], 'drawn on the plain background, with the projection and the size', what='plain')
    c.eq(r['tiles'], True, 'drawn on the tiles', what='tiles')
    c.eq(r['fit'], [True, False], 'the extent of the host joined to the aerodrome frames the map', what='fit')
    c.eq(r['redraw'], [True, 1], 'redraw(): framed again with the new extent, the tiles not drawn twice', what='redraw')
    c.eq(r['same'], 1, 'a new state: the host not called again on the tiles', what='update')
    c.eq(r['stop'], 1, 'stop() stops the host', what='stop')
    c.eq(r['broken'], True, 'a host that throws: the map and its mark are there', what='broken host')
    c.check_errors()


@case('K3483', 'Mes vols and Flotte with ONE malformed report among the others (its callsign an object whose conversion to text fails — any pilot of the shared repository '
      'can pose such a file): both screens open, the other flights are listed and counted, the malformed one alone is passed, no error (the relay of Création de '
      'missions, 30 Dec 2026: « Module « flightlog » impossible à charger »)', 'K', tags=('flightlog', 'aircraft'), designs=('standard',), screens=False, night=False)
def k3483(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.page.clock.install(time=_FS_TODAY)
    bad = _fs_report('X-999A', '2031-06-13', '10:00', 'F-XQ12', 'BE20', 60, 'LFXC', None, '')
    bad[1]['aircraft'][0]['callsign'] = {'toString': 1, 'valueOf': 1}
    docs = _fs_docs() + [bad]
    c.open('flightlog', docs=docs, wait=False)
    c.until("document.querySelectorAll('[data-module=flightlog] .f-list .fl-day').length > 0", timeout=20000, what='the list of the flights')
    c.ok('impossible à charger' not in norm(c.text('body')), norm(c.text('body'))[:300], 'Mes vols opens')
    c.check_errors()
    c.open('aircraft?view=fleet', docs=docs, wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due]')", timeout=20000, what='the state of the aircraft is drawn in the list')
    c.check_errors()


def _bad_docs(readable):
    """Les comptes rendus de l'état des aéronefs plus UN illisible, le plus récent de F-XQ12 : son indicatif est un objet (lu : l'immatriculation se lit),
    ou son immatriculation elle-même (pas lue)."""
    bad = _fs_report('X-999A', '2031-06-13', '10:00', 'F-XQ12', 'BE20', 60, 'LFXC', None, '')
    if readable:
        bad[1]['aircraft'][0]['callsign'] = {'toString': 1, 'valueOf': 1}
    else:
        bad[1]['aircraft'][0]['registration'] = {'toString': 1, 'valueOf': 1}
    return _fs_docs() + [bad]


_BAD_ROWS = r"""sc => [...document.querySelectorAll(sc)].map(li => [li.dataset.reg || li.closest('[data-reg]')?.dataset.reg,
  [...li.querySelectorAll('.fs-quiet')].map(e => e.textContent.replace(/[\s\u00a0\u202f]+/g, ' ').trim()).filter(t => /illisible|unreadable|unlesbar|ilegible/.test(t))])"""
_BAD_WORDS = {'fr': ['un compte rendu illisible : état peut-être ancien', "1 compte rendu illisible : l'état d'un aéronef peut être ancien."],
              'en': ['an unreadable report: state may be out of date', '1 unreadable report: the state of an aircraft may be out of date.'],
              'de': ['ein unlesbarer Bericht: Zustand vielleicht veraltet', '1 unlesbarer Bericht: der Zustand eines Luftfahrzeugs kann veraltet sein.'],
              'es': ['un informe ilegible: estado quizá desactualizado', '1 informe ilegible: el estado de una aeronave puede estar desactualizado.']}


def _bad_screens(c, readable):
    """Flotte puis Mes vols (le bloc déplié) avec un compte rendu illisible : les lignes marquées et la phrase sous la liste."""
    W = _BAD_WORDS[c.lang]
    out = []
    c.open('aircraft?view=fleet', docs=_bad_docs(readable), wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due]')", timeout=20000, what='Flotte drawn')
    rows = dict(c.js(_BAD_ROWS, '[data-pane=fleet] .ac-row[data-reg]'))
    out.append([rows, norm(c.text('[data-pane=fleet] [data-fs-bad]')) if c.count('[data-pane=fleet] [data-fs-bad]') else ''])
    c.ok('X-999A' not in norm(c.text('body')), '', 'never the name of the file on the screen')
    c.shot(f"K{'3485' if readable else '3486'}_flotte_{c.width}_{c.lang}.png")
    c.check_errors()
    c.open('flightlog', docs=_bad_docs(readable), aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block]')", timeout=20000, what='the block of the state of the aircraft')
    c.js("() => { document.querySelector('[data-fleet-block] > summary').click() }")
    c.until("document.querySelectorAll('[data-fleet-block] .fs-list > li').length === 4", what='opened')
    rows = dict(c.js(_BAD_ROWS, '[data-fleet-block] .fs-list > li'))
    out.append([rows, norm(c.text('[data-fleet-block] [data-fs-bad]')) if c.count('[data-fleet-block] [data-fs-bad]') else ''])
    c.ok('X-999A' not in norm(c.text('body')), '', 'never the name of the file on the screen (Mes vols)')
    c.wait(400)
    c.shot(f"K{'3485' if readable else '3486'}_mesvols_{c.width}_{c.lang}.png")
    c.check_errors()
    return W, out


@case('K3485', 'SOG-0988, a report unreadable among those of the state of the aircraft, its REGISTRATION READ (the ergonomist, 30 Dec 2026, « tout ou rien » per aircraft): '
      'in Flotte and in Mes vols the line of that aircraft alone is kept and says, quiet, « un compte rendu illisible : état peut-être ancien »; the other lines do not '
      'change; no sentence under the list; never the name of the file. In the four languages', 'K', tags=('aircraft', 'flightlog'), designs=('standard',),
      screens=True, langs4=True, night=False)
def k3485(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    W, out = _bad_screens(c, True)
    want = {'F-XQ12': [W[0]], 'F-XQ34': [], 'F-XQ56': [], 'F-XQ78': []}
    c.eq(out, [[{**want, 'F-XQ90': []}, ''], [want, '']], 'F-XQ12 alone marked, quiet; no sentence under the list (Flotte, Mes vols)', what='marked')


@case('K3486', 'SOG-0988, a report unreadable among those of the state of the aircraft, its registration NOT read (the ergonomist, 30 Dec 2026): no line is marked; '
      'once, under the list of Flotte and of Mes vols, « 1 compte rendu illisible : l\'état d\'un aéronef peut être ancien. »; never the name of the file. In the four '
      'languages', 'K', tags=('aircraft', 'flightlog'), designs=('standard',), screens=True, langs4=True, night=False)
def k3486(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    W, out = _bad_screens(c, False)
    want = {'F-XQ12': [], 'F-XQ34': [], 'F-XQ56': [], 'F-XQ78': []}
    c.eq(out, [[{**want, 'F-XQ90': []}, W[1]], [want, W[1]]], 'no line marked; the sentence once under the list (Flotte, Mes vols)', what='sentence')


@case('K3487', 'SOG-0992, Fuel and an unreadable report (the ergonomist, 30 Dec 2026, « tout ou rien » per aircraft): stateOf gives NOTHING for the aircraft of the '
      'unreadable report (no line, no « à ajouter » in Fuel) and the row of the others as before; the registration of the unreadable report not read: nothing for any '
      'aircraft (which one is touched is not known)', 'K', tags=('aircraft', 'fuel'), designs=('standard',), screens=False, night=False)
def k3487(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.page.clock.install(time=_FS_TODAY)
    c.open('flightlog', docs=[['device/level.json', {'level': 3}, 'cache']])
    res = []
    for readable in (True, False):
        docs = {'airline/fleet.json': dict(_FS_FLEET), 'airline/settings.json': {'maintenance': {'defaults': {'checkEveryH': 50}}},
                'aircraft/sheets/BE20.json': _FS_SHEETS[0][1]}
        for p, r, _ in _bad_docs(readable)[3 + len(_FS_SHEETS):]:
            docs[p] = r
        res.append(c.js(_K3487.replace('__DOCS__', json.dumps(docs))))
    c.eq(res, [[None, 'F-XQ34'], [None, None]], 'read: nothing for F-XQ12, the row of F-XQ34; not read: nothing for either', what='stateOf')
    c.check_errors()


_K3487 = r"""async () => {
  const R = await import('/modules/aircraft/fleet_state_read.js');
  const docs = __DOCS__;
  const ctx = { identity: { trigram: 'ABC' }, lang: () => 'fr', t: (row, v) => String(row[0]).replace(/\{(\w+)\}/g, (m, k) => v?.[k] ?? m),
    data: { get: async p => docs[p] ?? null, list: async p => Object.keys(docs).filter(k => k.startsWith(p)) },
    aerodb: { aircraft: async () => ({ resolve: async reg => ({ sheetId: '' }), sheets: { get: async id => docs[`aircraft/sheets/${id}.json`] }, label: () => '',
      classify: () => ({ family: 'L' }) }) } };
  const FD = window.FrameData, was = FD.airline;
  FD.airline = async () => ({ code: 'XQA', root: '', name: 'XQA', settings: null });
  try { return [(await R.stateOf(ctx, 'F-XQ12'))?.row?.reg ?? null, (await R.stateOf(ctx, 'F-XQ34'))?.row?.reg ?? null] } finally { FD.airline = was }
}"""


@case('K3488', 'SOG-0988 (Sécurisation, 30 Dec 2026) a .json of cr/reports/ that reads as NOTHING (not JSON, a failed read: null, or a text) counts as an unreadable '
      'report whose aircraft is not read — Fuel gives nothing for any aircraft, Flotte and Mes vols say the sentence — but only when the device HOLDS it '
      '(heldPaths): a file of the tree not yet downloaded, or deleted between the list and the read, is not counted; a readable .json that is not a report is '
      'not counted', 'K', tags=('aircraft', 'fuel'), designs=('standard',), screens=False, night=False)
def k3488(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.page.clock.install(time=_FS_TODAY)
    c.open('flightlog', docs=[['device/level.json', {'level': 3}, 'cache']])
    base = {'airline/fleet.json': dict(_FS_FLEET), 'airline/settings.json': {'maintenance': {'defaults': {'checkEveryH': 50}}},
            'aircraft/sheets/BE20.json': _FS_SHEETS[0][1]}
    for f in _FS_FLIGHTS:
        p, r, _ = _fs_report(*f)
        base[p] = r
    res = {}
    for name, extra, held in (('null held', {'cr/reports/2031/X-998A.json': None}, None), ('text held', {'cr/reports/2031/X-998A.json': 'pas du json'}, None),
                              ('null not held', {'cr/reports/2031/X-998A.json': None}, 'without'), ('not a report', {'cr/reports/2031/notes.json': {'hello': 1}}, None)):
        docs = {**base, **extra}
        res[name] = c.js(_K3488.replace('__DOCS__', json.dumps(docs)).replace('__HELD__', json.dumps(held)))
    c.eq(res, {'null held': [None, 1], 'text held': [None, 1], 'null not held': ['F-XQ34', 0], 'not a report': ['F-XQ34', 0]},
         'held and read as nothing: counted (Fuel silent, one in the sentence); not held, or a readable non-report: not counted', what='counted')
    c.check_errors()


_K3488 = r"""async () => {
  const R = await import('/modules/aircraft/fleet_state_read.js'), P = await import('/modules/flightlog/reports.js');
  const docs = __DOCS__, held = __HELD__;
  const data = { get: async p => docs[p] ?? null, list: async p => Object.keys(docs).filter(k => k.startsWith(p)) };
  // la couche du cadre : heldPaths dit ce que l'appareil tient ; « without » : le fichier vide est dans l'arbre seulement
  data.heldPaths = async p => Object.keys(docs).filter(k => k.startsWith(p) && !(held === 'without' && docs[k] === null));
  const ctx = { identity: { trigram: 'ABC' }, lang: () => 'fr', t: (row, v) => String(row[0]).replace(/\{(\w+)\}/g, (m, k) => v?.[k] ?? m), data,
    aerodb: { aircraft: async () => ({ resolve: async reg => ({ sheetId: '' }), sheets: { get: async id => docs[`aircraft/sheets/${id}.json`] }, label: () => '',
      classify: () => ({ family: 'L' }) }) } };
  const FD = window.FrameData, was = FD.airline;
  FD.airline = async () => ({ code: 'XQA', root: '', name: 'XQA', settings: null });
  try { return [(await R.stateOf(ctx, 'F-XQ34'))?.row?.reg ?? null, (await P.crFlights(ctx)).bad.length] } finally { FD.airline = was }
}"""


_K3489_SPY = r"""(() => { let v; Object.defineProperty(window, 'FrameData', { configurable: true, get: () => v, set: x => { v = x;
  if (!v || v.__spy || typeof v.adapter !== 'function') return;
  const make = v.adapter;
  v.__spy = true;
  window.__k = { held: [], gets: 0 };
  v.adapter = decl => { const a = make(decl);
    if (decl?.id !== 'flightlog') return a;
    return { ...a, get: async (p, ...r) => { if (p.startsWith('cr/reports/')) window.__k.gets += 1; return a.get(p, ...r) },
      heldDocs: async p => { const m = window.__noPass ? null : await a.heldDocs(p); window.__k.held.push([p, m instanceof Map ? m.size : null]); return m } } } } }) })()"""


@case('K3489', 'SOG-0988 Mes vols reads the reports in ONE pass of the frame (data.heldDocs, V3 Frame, 30 Dec 2026: « une fonction du cadre, pas une copie »): when the '
      'device holds them all, no report is read one by one and the list and the state of the aircraft are the same; when the frame answers null (a report not yet '
      'downloaded), the list and the reads as before, the same flights', 'K', tags=('flightlog', 'aircraft'), designs=('standard',), screens=False, night=False)
def k3489(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.page.clock.install(time=_FS_TODAY)
    c.page.add_init_script(_K3489_SPY)
    no_examples(c)
    seen = []
    for no_pass in (False, True):
        if no_pass:
            c.page.add_init_script('window.__noPass = true')
        c.open('flightlog', docs=_fs_docs(), aero_extra=_FS_AERO)
        c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block]')", timeout=20000, what='the block of the state of the aircraft')
        k = c.js('window.__k')
        seen.append([k['held'][:1], k['gets'] > 0, c.count('[data-module=flightlog] .f-list .fl-day'), norm(c.text('[data-fleet-block] .fl-act-say'))])
        c.check_errors()
    n = len(_FS_FLIGHTS)
    c.eq(seen, [[[['cr/reports/', n]], False, 8, '4 aéronefs sur 2 terrains'], [[['cr/reports/', None]], True, 8, '4 aéronefs sur 2 terrains']],
         'one pass: no report read one by one; no pass: read as before; the same list and state', what='pass')


_K3480 = r"""async () => {
  const H = await import('/modules/aircraft/fleet_history.js'), S = await import('/modules/aircraft/fleet_state.js'), out = {};
  out.clean = [H.cleanEvent({ kind: 'check', date: '2031-05-01', hours: '96.04', note: 'a\nb', cost: '350' }), H.cleanEvent({ kind: 'repair', date: '2031-05-01', hours: 1 }),
    H.cleanEvent({ kind: 'check', date: '01/05/2031', hours: 1 }), H.cleanEvent({ kind: 'check', date: '2031-05-01', hours: -1 }),
    H.cleanEvent({ kind: 'check', date: '2031-05-01', hours: 1, cost: 'x' }), H.cleanEvent({ kind: 'state', date: '2031-05-01', hours: 1, state: 'retired' })];
  const file = { schema: 2, extra: 1, aircraft: [{ registration: 'F-XQ12', type: 'BE20', keep: true, events: [{ kind: 'acquisition', date: '2031-05-01', hours: 100 }] },
    { registration: 'F-XQ34', type: 'DHC6' }] };
  const add = H.addEvent(file, 'fxq12', { kind: 'check', date: '2031-06-01', hours: 104, cost: 350 }, { by: 'ABC', now: 'T' });
  out.add = [add.file.extra, add.file.aircraft[0].keep, add.file.aircraft[0].events.length, add.file.aircraft[1], add.file.by, file.aircraft[0].events.length];
  out.refused = [H.addEvent(file, 'F-XQ12', { kind: 'acquisition', date: '2031-06-01', hours: 1 }).refused, H.addEvent(file, 'F-ZZZZ', { kind: 'check', date: '2031-06-01', hours: 1 }).refused,
    H.addEvent(file, 'F-XQ12', { kind: 'check', date: 'x', hours: 1 }).refused];
  const rm = H.removeEvent(add.file, 'F-XQ12', { kind: 'check', date: '2031-06-01', hours: 104, cost: 350 }, { now: 'T' });
  out.remove = [rm.aircraft[0].events.length, H.removeEvent(add.file, 'F-XQ12', { kind: 'check', date: '2031-06-02', hours: 104 })];
  out.state = [H.stateEvent({ state: 'service' }, { state: 'maintenance' }, { date: '2031-06-01', hours: 104.26 }), H.stateEvent({ state: 'service' }, { state: 'service' }, { date: '2031-06-01', hours: 1 }),
    H.stateEvent(null, { state: 'maintenance' }, { date: '2031-06-01', hours: 1 }), H.stateEvent({ operational: false }, { state: 'service' }, { date: '2031-06-01', hours: 1 })?.state];
  const fl = (d, t, block, hard) => ({ date: d, whenZ: `${d} ${t}`, reg: 'F-XQ12', arr: 'LFXD', block, airline: '', by: 'ABC', hard: hard ? { note: hard } : null, path: `cr/${d}.json` });
  const flights = [fl('2031-05-02', '08:00', 120), fl('2031-05-03', '08:00', 120, 'rebond'), fl('2031-05-04', '08:00', 60), fl('2031-05-05', '08:00', 60)];
  const hards = H.hardOf(flights);
  out.hard = [hards.map(h => [h.date, h.note]), H.openHard(hards, [])?.date, H.openHard(hards, [{ kind: 'overhaul', date: '2031-05-03', hours: 104 }])];
  // seuil de révision légère 3 h, compteur de révision au jour de l'acquisition : 100 h ; vols de 2 h, 2 h (dur), 1 h, 1 h
  out.derog = H.derogations({ ev: [{ kind: 'check', date: '2031-05-01', hours: 100 }], flights, startMin: 6000, sheet: null, defaults: { checkEveryH: 3 }, hards });
  out.noCounter = H.derogations({ ev: [], flights: flights.map(f => ({ ...f, hard: null })), startMin: 6000, defaults: { checkEveryH: 3 }, hards: [] });
  const st = S.fleetState({ aircraft: [{ registration: 'F-XQ12', type: 'BE20', events: [{ kind: 'acquisition', date: '2031-05-01', hours: 100 }] }], flights, sheetOf: () => null,
    defaults: null, airline: '', personal: false, me: 'ABC' });
  out.row = [st.rows[0].due, st.rows[0].hard?.date, st.rows[0].derog];
  return out;
}"""


@case('K3480', 'SOG-0989 the history of an aircraft, the pure model (modules/aircraft/fleet_history.js): an event is kept only whole (known kind, day, counter 0–200 000 h '
      'to the tenth, one-line note, cost ≥ 0), never cut; adding keeps the other aircraft and the fields it does not know, refuses a second acquisition, an unknown '
      'aircraft or a bad event without changing anything; removing takes the equal event; a change of state gives a « state » event, none for a new aircraft; the '
      'hard landings come from the reports, an overhaul on or after its day clears it; a flight is derogatory beyond a threshold only with a counter of check, or '
      'after an open hard landing; the state of the aircraft says the overhaul due after a hard landing',
      'K', tags=('aircraft',), designs=('standard',), screens=False, night=False)
def k3480(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.open('flightlog', docs=[['device/level.json', {'level': 3}, 'cache']])
    r = c.js(_K3480)
    c.eq(r['clean'], [{'kind': 'check', 'date': '2031-05-01', 'hours': 96, 'note': 'a b', 'cost': 350}, None, None, None, None, None],
         'whole or nothing: unknown kind, bad day, negative counter, bad cost, unknown state refused', what='clean')
    c.eq(r['add'], [1, True, 2, {'registration': 'F-XQ34', 'type': 'DHC6'}, 'ABC', 1], 'added: the rest kept, the input untouched', what='add')
    c.eq(r['refused'], ['acquisition', 'aircraft', 'event'], 'a second acquisition, an unknown aircraft, a bad event', what='refused')
    c.eq(r['remove'], [1, None], 'the equal event removed; none equal: nothing', what='remove')
    c.eq(r['state'], [{'kind': 'state', 'date': '2031-06-01', 'hours': 104.3, 'state': 'maintenance'}, None, None, 'service'],
         'a change of state gives its event (schema 1 operational:false read as maintenance)', what='state')
    c.eq(r['hard'], [[['2031-05-03', 'rebond']], '2031-05-03', None], 'the hard landing read; an overhaul the same day clears it', what='hard')
    # 100 h au départ du 2 mai (pas au seuil), 102 h le 3 (pas au seuil : 2 h < 3), 104 h le 4 (au-delà + dur avant), 105 h le 5
    c.eq(r['derog'], {'n': 2, 'since': '2031-05-04'}, 'beyond the threshold with a counter, or after the hard landing', what='derogations')
    c.eq(r['noCounter'], {'n': 0, 'since': ''}, 'no counter of check: no derogation made up', what='no counter')
    c.eq(r['row'], [{'kind': 'overhaul', 'inH': 0, 'hard': '2031-05-03'}, '2031-05-03', {'n': 2, 'since': '2031-05-04'}],
         'the state: the overhaul due after the hard landing; the derogatory flights (the hard landing alone, no threshold)', what='state row')
    c.check_errors()


# SOG-0989 lot 2 : F-XQ12 avec son acquisition et une révision (coût, note), un vol long qui le mène au seuil ; F-XQ34 avec un atterrissage dur déclaré
_HIST_EVENTS = [{'kind': 'acquisition', 'date': '2031-05-01', 'hours': 1100}, {'kind': 'check', 'date': '2031-05-01', 'hours': 1100, 'cost': 350, 'note': 'Filtre changé'}]


def _hist_docs(currency='EUR'):
    fleet = json.loads(json.dumps(_FS_FLEET))
    fleet['aircraft'][0]['events'] = _HIST_EVENTS
    docs = _fs_docs(fleet, _FS_FLIGHTS + [('X-908A', '2031-05-04', '08:00', 'F-XQ12', 'BE20', 3000, 'LFXC', None, '')])
    for d in docs:
        if d[0].endswith('/X-905A.json'):
            d[1]['timeline'].update({'hardLanding': True, 'hardLandingNote': 'Rebond au toucher'})
    return docs + ([['airline/settings.json', {'currency': currency}, 'document']] if currency else [])


def _hist_open(c, reg):
    """La fiche de `reg` ouverte, puis « Modifier » : l'éditeur et son groupe « Historique »."""
    c.tap(f'[data-module=aircraft] [data-pane=fleet] .ac-row[data-reg="{reg}"]')
    c.tap('[data-module=aircraft] [data-pane=sheet] [data-do="modify"]')
    c.until("!!document.querySelector('[data-module=aircraft] [data-hist]')", what=f'the history group of {reg}')


_HIST_READ = r"""() => { const g = document.querySelector('[data-module=aircraft] [data-hist]'), t = e => (e?.textContent || '').replace(/\s+/g, ' ').trim();
  return { legend: t(g.querySelector('legend')), items: [...g.querySelectorAll('.ac-hist > li')].map(li => [li.dataset.ev ? 'ev' : li.hasAttribute('data-hard') ? 'hard' : 'derog:' + li.dataset.derog,
      li.querySelector('.ac-hline') ? [...li.querySelectorAll('.ac-hline > span')].map(t).join(' | ') : t(li.querySelector('span')), t(li.querySelector('small')), li.querySelector('button') ? [t(li.querySelector('button')), li.querySelector('button').getAttribute('aria-label')] : null]),
    late: !!g.querySelector('.ac-hlate') && getComputedStyle(g.querySelector('.ac-hlate')).color !== getComputedStyle(g).color,
    changes: t(document.querySelector('[data-module=aircraft] [data-changes]')),
    primary: [...document.querySelectorAll('[data-module=aircraft] button.primary')].map(t),
    rows: [...g.querySelectorAll('.ac-hline')].map(l => { const p = [...l.children]; return p.length < 2 ? 1 : p[1].getBoundingClientRect().top > p[0].getBoundingClientRect().top + 2 ? 2 : 1 }),
    cut: [...g.querySelectorAll('.ac-hline > span')].filter(s => s.getClientRects().length > 1 || s.scrollWidth > s.clientWidth + 1).map(t), scroll: document.documentElement.scrollWidth > innerWidth } }"""


@case('K3481', 'SOG-0989 lot 2, the group « Historique » of the editor of an aircraft (the mockup looked at by the ergonomist, 30 Dec 2026): the events, newest first, '
      'with their counter and cost (the currency of the airline, the number alone without one), a trash button without text named « Supprimer cet évènement »; the '
      'flights beyond the check in orange at the head while no check followed them, then at their date, quiet; the hard landing of a report quiet, without a button; '
      '« Ajouter » opens the entry (counter prefilled, ordinary button, « Enregistrer » the only filled one); the line of changes says « 1 évènement à enregistrer. '
      'Prochaine échéance : … » BEFORE « Enregistrer »; saved, the event is in the fleet file; removed, it is gone; unchecking « En service » writes the state and a '
      '« state » event; « Heures comptées sur les comptes rendus seuls » names the aircraft without an acquisition. In the four languages: nothing left in French',
      'K', tags=('aircraft',), designs=('standard',), screens=True, langs4=True, night=False)
def k3481(c):
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    c.open('aircraft?view=fleet', docs=_hist_docs(), wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due]')", timeout=20000, what='the state of the aircraft is drawn in the list')
    W = {'fr': ['Historique', 'Supprimer cet évènement', 'Atterrissage dur (compte rendu)', 'Heures comptées sur les comptes rendus seuls : F-XQ34, F-XQ56, F-XQ78.'],
         'en': ['History', 'Delete this event', 'Hard landing (report)', 'Hours counted from reports only: F-XQ34, F-XQ56, F-XQ78.'],
         'de': ['Verlauf', 'Dieses Ereignis löschen', 'Harte Landung (Bericht)', 'Stunden nur aus den Berichten gezählt: F-XQ34, F-XQ56, F-XQ78.'],
         'es': ['Historial', 'Eliminar este evento', 'Aterrizaje duro (informe)', 'Horas contadas solo a partir de los informes: F-XQ34, F-XQ56, F-XQ78.']}[c.lang]
    c.eq(norm(c.text('[data-pane=fleet] [data-fs-how]')), W[3], 'one aircraft has an acquisition: the others are named', what='hours sentence')
    _hist_open(c, 'F-XQ12')
    r = c.js(_HIST_READ)
    c.eq([r['legend'], [x[0] for x in r['items']], r['items'][1][3], r['late'], r['scroll']], [W[0], ['derog:open', 'ev', 'ev'], ['', W[1]], True, False],
         'the flights beyond the check at the head, in orange; the two events with a trash button without text', what='list')
    if c.lang != 'fr':
        c.eq([w for w in ('vols au-delà', 'Révision', 'Ajouter', 'Supprimer') if w in json.dumps(r['items'], ensure_ascii=False)], [], f"nothing left in French: {r['items']}",
             what='French left')
        return c.check_errors()
    c.eq(r['items'], [['derog:open', '3 vols au-delà de la révision depuis le 21 mai', '', None],
                      ['ev', '1er mai · Révision rapide | 1 100 h · 350 EUR', 'Filtre changé', ['', 'Supprimer cet évènement']],
                      ['ev', '1er mai · Acquisition | 1 100 h', '', ['', 'Supprimer cet évènement']]], 'what the group says', what='items')
    c.eq([r['primary'], r['cut'], r['rows'][0]], [['Enregistrer'], [], 2 if c.width < 1000 else 1],
         '« Enregistrer » the only filled button; no piece cut in its middle; at 390 the counter and cost under the day and kind, on one line wide', what='layout')
    c.js("() => document.querySelector('[data-module=aircraft] [data-hist]').scrollIntoView({ block: 'start' })")
    c.wait(300)
    c.shot(f'K3481_historique_{c.width}.png')
    c.tap('[data-module=aircraft] [data-do="hist-open"]')
    c.eq(c.js("() => ['date', 'hours'].map(k => document.querySelector(`[data-h=${k}]`).value)"), ['2031-06-14', '1\u202f154,1'], 'the day and the counter prefilled',
         what='prefill')
    c.page.fill('[data-module=aircraft] [data-h=cost]', '120')
    c.page.fill('[data-module=aircraft] [data-h=note]', 'Visite')
    c.eq(c.js(_HIST_READ)['primary'], ['Enregistrer'], '« Ajouter à l’historique » keeps the ordinary style', what='one filled button')
    c.page.locator('[data-module=aircraft] [data-h=note]').blur()
    c.js("() => document.querySelector('[data-module=aircraft] [data-hist]').scrollIntoView({ block: 'start' })")
    c.wait(300)
    c.shot(f'K3481_saisie_{c.width}.png')
    c.tap('[data-module=aircraft] [data-do="hist-push"]')
    c.until("/Prochaine échéance/.test(document.querySelector('[data-module=aircraft] [data-changes]').textContent)", what='the next due said')
    r = c.js(_HIST_READ)
    c.eq([[x[0] for x in r['items']], r['items'][0][1]], [['ev', 'derog:past', 'ev', 'ev'], '14 juin · Révision rapide | 1 154,1 h · 120 EUR'],
         'the new check at the head; the flights beyond the check at their date, quiet', what='after add')
    c.ok(r['changes'].startswith('1 évènement à enregistrer. Prochaine échéance : révision dans 50 h') and 'après' not in r['changes'], r['changes'],
         'the line of changes says what will be saved and the next due, before « Enregistrer »')
    c.js("() => document.querySelector('[data-module=aircraft] [data-hist]').scrollIntoView({ block: 'start' })")
    c.wait(300)
    c.shot(f'K3481_apres_ajout_{c.width}.png')
    c.tap('[data-module=aircraft] [data-do="save"]')
    d = c.until_doc('airline/fleet.json', lambda d: len(((d or {}).get('aircraft') or [{}])[0].get('events') or []) == 3, 'the event written in the fleet file')
    c.eq(d['aircraft'][0]['events'][-1], {'kind': 'check', 'date': '2031-06-14', 'hours': 1154.1, 'cost': 120, 'note': 'Visite'}, 'the event as entered', what='written')
    c.eq(d['aircraft'][1].get('events'), None, 'the other aircraft untouched', what='others')
    # enregistré : la fiche de l'aéronef, en lecture ; « Modifier » rouvre l'éditeur
    c.tap('[data-module=aircraft] [data-pane=sheet] [data-do="modify"]')
    c.until("!!document.querySelector('[data-module=aircraft] [data-hist]')", what='the editor again')
    c.tap('[data-module=aircraft] [data-hist] li[data-ev="b2"] [data-do="hist-del"]')
    c.until("/1 évènement à supprimer/.test(document.querySelector('[data-module=aircraft] [data-changes]').textContent)", what='the removal said')
    c.tap('[data-module=aircraft] [data-do="save"]')
    c.until_doc('airline/fleet.json', lambda d: len(d['aircraft'][0].get('events') or []) == 2, 'the event removed from the fleet file')
    c.tap('[data-module=aircraft] [data-pane=sheet] [data-do="sheetback"]')
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row[data-reg=\"F-XQ34\"]')", what='back to the list')
    _hist_open(c, 'F-XQ34')
    r = c.js(_HIST_READ)
    c.eq(r['items'], [['derog:open', '1 vol au-delà de la révision depuis le 28 mai', '', None], ['hard', '25 avril · Atterrissage dur (compte rendu)', '« Rebond au toucher »', None]],
         'the hard landing of the report, quiet, no button; the flight after it, beyond (an open hard landing)',
         what='hard')
    c.js("() => { const b = document.querySelector('[data-module=aircraft] [data-f=operational]'); b.checked = false; b.dispatchEvent(new Event('change', { bubbles: true })) }")
    c.tap('[data-module=aircraft] [data-do="save"]')
    d = c.until_doc('airline/fleet.json', lambda d: d['aircraft'][1].get('state') == 'maintenance', 'the state written')
    c.eq([d['aircraft'][1].get('operational'), [(e['kind'], e.get('state'), e['date']) for e in d['aircraft'][1].get('events') or []]],
         [False, [('state', 'maintenance', '2031-06-14')]], 'both ways of the state, and the « state » event of the day', what='state')
    c.check_errors()



@case('K3494', 'SOG-0989 (Sécurisation, 30 Dec 2026) an event of airline/fleet.json whose note, day, counter or cost is an OBJECT (a `toString` posed by any pilot of the '
      'shared repository) is not read, alone: never converted, never thrown — the other events of the aircraft, and the state of the whole fleet, stay', 'K',
      tags=('aircraft',), designs=('standard',), screens=False, night=False)
def k3494(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.open('flightlog', docs=[['device/level.json', {'level': 3}, 'cache']])
    r = c.js(r"""async () => {
      const H = await import('/modules/aircraft/fleet_history.js'), bad = { toString: 1 }, hostile = { toString() { throw new Error('read') } }, ok = { kind: 'check', date: '2031-05-01', hours: 10 };
      const evs = [ok, { ...ok, note: bad }, { ...ok, date: bad }, { ...ok, hours: hostile }, { ...ok, cost: bad }, { ...ok, note: 12 }, { kind: 'overhaul', date: '2031-06-01', hours: '20.5', note: 'Moteur' }];
      try { return { list: H.eventsOf({ events: evs }), one: evs.map(e => H.cleanEvent(e)) } } catch (x) { return { thrown: String(x) } } }""")
    c.eq(r.get('thrown'), None, 'never thrown', what='thrown')
    c.eq(r.get('one'), [{'kind': 'check', 'date': '2031-05-01', 'hours': 10}, None, None, None, None, None, {'kind': 'overhaul', 'date': '2031-06-01', 'hours': 20.5, 'note': 'Moteur'}],
         'an object (or a number as a note) is not read, the event alone', what='clean')
    c.eq(len(r.get('list') or []), 2, 'the other events of the aircraft stay', what='kept')
    c.check_errors()



@case('K3495', 'SOG-0988 (Sécurisation, 30 Dec 2026) an aircraft of airline/fleet.json whose registration is an OBJECT (a `toString` posed by any pilot of the shared '
      'repository): never converted, never thrown — Flotte opens and lists the other aircraft with their state, Mes vols draws the state of the aircraft', 'K',
      tags=('aircraft', 'flightlog'), designs=('standard',), screens=False, night=False)
def k3495(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    fleet = dict(_FS_FLEET, aircraft=_FS_FLEET['aircraft'] + [{'registration': {'toString': 1}, 'type': 'BE20', 'state': 'service'}])
    c.open('aircraft?view=fleet', docs=_fs_docs(fleet), wait=False, app='company', aero_extra=_FS_AERO)
    c.until("document.querySelectorAll('[data-pane=fleet] .ac-row[data-reg]').length >= 4", timeout=20000, what='Flotte drawn')
    c.wait(1500)
    c.ok('2 terrains' in norm(c.text('[data-module=aircraft]')), norm(c.text('[data-module=aircraft]'))[:200], 'the state of the aircraft drawn (its map)', what='state')
    regs = c.js("() => [...document.querySelectorAll('[data-pane=fleet] .ac-row[data-reg]')].map(b => b.dataset.reg)")
    c.ok('F-XQ12' in regs and not any('object' in r.lower() for r in regs), str(regs), 'the other aircraft listed; the hostile one is not', what='Flotte')
    c.check_errors()
    c.open('flightlog', docs=_fs_docs(fleet), aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block]')", timeout=20000, what='the block of the state of the aircraft in Mes vols')
    c.check_errors()



@case('K3496', 'SOG-0988 (Sécurisation, 30 Dec 2026) airline/fleet.json read through ONE view (registry_read.js fleetRead): every field expected text or number that is '
      'neither (an object with a `toString`) is set aside, never converted — Flotte opens and lists the aircraft, its line of state drawn, Mes vols draws the block; '
      'saving an aircraft keeps what the screen cannot read (an unknown field, a broken field it does not edit, an aircraft whose registration is an object)', 'K',
      tags=('aircraft', 'flightlog'), designs=('standard',), screens=False, night=False)
def k3496(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    bad = {'toString': 1}
    broken = {'registration': 'F-XQ70', 'type': bad, 'variant': bad, 'operator': bad, 'base': bad, 'tacticalNumber': bad, 'callsigns': [bad, 'SAMU70'],
              'location': bad, 'locationAt': bad, 'sheetId': bad, 'state': 'service', 'futureField': {'kept': True}}
    hostile = {'registration': bad, 'type': 'BE20', 'state': 'service'}
    # the hostile aircraft BEFORE the one saved (Sécurisation: withHistory read the raw file from its head)
    fleet = dict(_FS_FLEET, aircraft=[hostile] + _FS_FLEET['aircraft'] + [broken])
    c.open('aircraft?view=fleet', docs=_fs_docs(fleet), wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row[data-reg=\"F-XQ70\"]')", timeout=20000, what='Flotte drawn, F-XQ70 listed')
    c.wait(1500)
    c.ok('2 terrains' in norm(c.text('[data-module=aircraft]')), norm(c.text('[data-module=aircraft]'))[:200], 'the state of the aircraft drawn', what='state')
    c.check_errors()
    _hist_open(c, 'F-XQ70')
    c.page.fill('[data-module=aircraft] [data-f="tacticalNumber"]', '7')
    c.tap('[data-module=aircraft] [data-do="save"]')
    d = c.until_doc('airline/fleet.json', lambda d: any(isinstance(a, dict) and a.get('registration') == 'F-XQ70' and a.get('tacticalNumber') == '7'
                                                        for a in (d or {}).get('aircraft') or []), 'F-XQ70 saved')
    a = [x for x in d['aircraft'] if isinstance(x, dict) and x.get('registration') == 'F-XQ70'][0]
    c.eq([a.get('futureField'), a.get('location'), a.get('locationAt'), a.get('sheetId'), any(x.get('registration') == bad for x in d['aircraft'] if isinstance(x, dict))],
         [{'kept': True}, bad, bad, bad, True], 'the write keeps what the screen cannot read: the unknown field, the broken fields it does not edit, the hostile aircraft',
         what='kept')
    c.check_errors()
    c.open('flightlog', docs=_fs_docs(fleet), aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block]')", timeout=20000, what='the block of the state of the aircraft in Mes vols')
    c.check_errors()



_K3497 = r"""async () => {
  const C = await import('/modules/aircraft/fleet_costs.js');
  const set = { hourlyCost: 600, currency: 'EUR', fuel: { price: { value: 2, per: 'kg' } } };
  const r = C.ratesOf(null, set);
  const f = (block, fuelUsed, fuelUnit) => ({ reg: 'F-XQ12', date: '2031-05-20', time: '08:00', block, fuelUsed, fuelUnit });
  const one = {
    kg: C.flightCost(f(90, 100, 'kg'), r),
    lFromSheet: C.flightCost(f(90, 100, 'L'), C.ratesOf({ fuelDensityKgPerL: 0.8 }, set)),
    lJetDefault: C.flightCost(f(60, 100, 'L'), C.ratesOf({ jetFuel: true }, set)),
    lNoKind: C.flightCost(f(60, 100, 'L'), C.ratesOf({}, set)),
    lb: C.flightCost(f(60, 220.462262185, 'lb'), r),
    perL: C.flightCost(f(60, 100, 'L'), C.ratesOf(null, { ...set, fuel: { price: { value: 1.5, per: 'L' } } })),
    noHourly: C.flightCost(f(60, 100, 'kg'), C.ratesOf(null, { fuel: set.fuel })),
    noPrice: C.flightCost(f(60, 100, 'kg'), C.ratesOf(null, { hourlyCost: 600 })),
    noFuel: C.flightCost(f(60, null, 'kg'), r),
    noBlock: C.flightCost(f(null, 100, 'kg'), r),
    hostile: C.flightCost({ block: true, fuelUsed: { toString: 1 }, fuelUnit: 'kg' }, r)
  };
  const rates = {
    sheetFirst: C.ratesOf({ hourlyCost: 900 }, set).hourly, badCur: C.ratesOf(null, { currency: 'eur' }).currency,
    usg: C.ratesOf(null, { fuel: { price: { value: 1, per: 'USG' } } }).price, alone: C.ratesOf(null, { fuel: { price: { value: 1 } } }).price,
    negative: C.ratesOf(null, { hourlyCost: -5 }).hourly, text: C.ratesOf(null, { hourlyCost: '450' }).hourly
  };
  const ac = { registration: 'F-XQ12', events: [{ kind: 'acquisition', date: '2031-01-10', hours: 1000, cost: 100000 },
    { kind: 'check', date: '2031-05-02', hours: 1100, cost: 350 }, { kind: 'check', date: '2031-02-01', hours: 1050, cost: 999 }] };
  const flights = [
    { ...f(60, 100, 'kg'), date: '2031-05-10' },                       // counted
    { ...f(60, 100, 'kg'), date: '2031-05-10' },                       // the same flight met twice: once
    { ...f(120, null, 'kg'), date: '2031-05-12', time: '09:00' },      // counted, without its fuel
    { ...f(60, 100, 'kg'), date: '2031-01-05' },                       // before the acquisition: not its own
    { ...f(60, 100, 'kg'), date: '2031-03-01' },                       // before the period
    { ...f(60, 100, 'kg'), date: '2031-05-15', airline: 'zzz' },       // another airline
    { ...f(60, 100, 'kg'), reg: 'F-XQ34', date: '2031-05-16' }         // another aircraft
  ];
  const tot = C.aircraftCosts({ aircraft: ac, flights, settings: set, since: '2031-04-20', airline: 'sog' });
  const all = C.aircraftCosts({ aircraft: ac, flights, settings: set, since: '', airline: 'sog' });
  return { one, rates, tot, all: [all.count, all.maintenance, all.total],
    since: [C.periodSince('30d', new Date('2031-05-20T12:00:00Z')), C.periodSince('7d', new Date('2031-05-20T12:00:00Z')),
      C.periodSince('year', new Date('2031-05-20T12:00:00Z')), C.periodSince('all')] };
}"""


@case('K3497', 'SOG-0990 lot 3, the pure computation of the costs (modules/aircraft/fleet_costs.js): a flight = block hours × hourly cost + fuel used × '
      'price — the type\'s sheet first, then the airline\'s settings (SOG-0991); the fuel converted only when the report\'s unit and the price\'s are one a mass, '
      'the other a volume, by the one density rule of frame/lib/fuel_units.js; a part that cannot be computed is not counted and its cause is given; the total '
      'of the FLIGHTS of ONE aircraft over a period, its flights counted by the rule of its hours (once, after its acquisition, of the current airline), the costs typed on its '
      'events apart (never added to it, never its acquisition)', 'K', tags=('aircraft',), designs=('standard',), screens=False, night=False,
      rule='SPEC § 3 bis L7; invented values')
def k3497(c):
    if c.lang != 'fr' or c.width > 1000:
        return
    c.open('flightlog')
    c.until("!!document.querySelector('[data-module=flightlog]')", timeout=12000, what='a page of the suite')
    r = c.js(_K3497)
    o = r['one']
    pick = lambda x: [x['hours'], x['fuel'], x['total'], x['missing']]
    c.eq({k: pick(v) for k, v in o.items()}, {
        'kg': [900, 200, 1100, []],
        'lFromSheet': [900, 160, 1060, []],
        'lJetDefault': [600, 160, 760, []],
        'lNoKind': [600, None, 600, ['density']],
        'lb': [600, 200, 800, []],
        'perL': [600, 150, 750, []],
        'noHourly': [None, 200, 200, ['hourly']],
        'noPrice': [600, None, 600, ['price']],
        'noFuel': [600, None, 600, ['fuel']],
        'noBlock': [None, 200, 200, ['block']],
        'hostile': [None, None, None, ['block', 'fuel']]}, 'one flight: each part, or its cause', what='flightCost')
    c.eq(r['rates'], {'sheetFirst': 900, 'badCur': '', 'usg': None, 'alone': None, 'negative': None, 'text': 450},
         'the rates: the sheet first; a currency of three capitals; a price per L or kg, with its unit; never a negative', what='ratesOf')
    t = r['tot']
    c.eq([t['count'], t['minutes'], t['hours'], t['fuel'], t['total'], t['maintenance'], t['maintenanceCount'], t['partial'], t['missing'], t['currency']],
         [2, 180, 1800, 200, 2350, 350, 1, True, {'fuel': 1}, 'EUR'],
         'F-XQ12 over the period: 2 flights (the one met twice once; before its acquisition, before the period, of another airline, of another aircraft: '
         'not), 3 h, the check of the period ADDED to the total (the user, 30 Dec 2026); one flight without its fuel said', what='aircraftCosts')
    c.eq(r['all'], [3, 1349, 4149], 'over all time: the flight of March and the check of February too, never the acquisition; the total is the flights\' '
         '2 800 plus the maintenance 1 349', what='all')
    c.eq(r['since'], ['2031-04-20', '2031-05-13', '2031-01-01', ''], 'the periods, the bounds of the tracks of Mes vols', what='periodSince')
    c.check_errors()



_K3498_READ = r"""() => { const g = document.querySelector('[data-module=aircraft] [data-pane=sheet] [data-costs]'), t = e => (e?.textContent || '').replace(/[\s\u00a0\u202f]+/g, ' ').trim();
  if (!g) return null;
  const sp = sel => [...g.querySelectorAll(sel + ' > span')].map(t);
  return { legend: t(g.querySelector('h3')), period: g.querySelector('[data-k=acperiod]').value, options: [...g.querySelectorAll('option')].map(t),
    flights: sp('[data-cost-flights]'), parts: sp('[data-cost-parts]'), maint: g.querySelectorAll('[data-cost-maint]').length,
    missing: [...g.querySelectorAll('[data-cost-missing] li')].map(t), link: g.querySelector('[data-cost-settings] a')?.getAttribute('href') || '',
    after: !!g.closest('[data-pane=sheet]') && g.nextElementSibling?.querySelector('[data-do=modify]') ? true : false,
    wraps: [...g.querySelectorAll('.ac-cline > span')].every(e => getComputedStyle(e).whiteSpace === 'nowrap'),
    order: [...g.children].map(e => Object.keys(e.dataset).find(k => k.startsWith('cost')) || e.className) } }"""


@case('K3498', 'SOG-0990 lot 3, the group « Coûts » of the sheet of an aircraft in Compagnie › Flotte (the ergonomist, 30 Dec 2026): on the period of the '
      'selector of Mes vols\' tracks (30 jours first), the flights of THIS registration in the airline\'s reports, their hours flown and their cost (hours, fuel; '
      '« au moins » when a part of a flight is missing), plus the maintenance typed on its events of the period, a third part ADDED to the total (the user, 30 Dec 2026); what is missing, one line per cause, three at most, and '
      'once the way to Réglages › « Coûts et maintenance » when a cause is a setting', 'K', tags=('aircraft',), designs=('standard',), screens=True, night=False,
      rule='invented fleet, reports and settings: the hourly cost and the fuel price of the airline (no hourly cost on the sheet)')
def k3498(c):
    if c.lang != 'fr':
        return
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    docs = [d for d in _hist_docs() if d[0] != 'airline/settings.json'] + [['airline/settings.json', {'currency': 'EUR', 'hourlyCost': 600,
                                                                                                        'fuel': {'price': {'value': 1.8, 'per': 'kg'}}}, 'document']]
    c.open('aircraft?view=fleet', docs=docs, wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due]')", timeout=20000, what='the state of the aircraft is drawn in the list')
    c.eq(c.count('[data-pane=fleet] [data-costs]'), 0, 'nothing in the list of Flotte', what='list')
    c.tap('[data-module=aircraft] [data-pane=fleet] .ac-row[data-reg="F-XQ12"]')
    c.until("!!document.querySelector('[data-module=aircraft] [data-pane=sheet] [data-costs]')", what='the group « Coûts » of the sheet')
    r = c.js(_K3498_READ)
    # 30 jours (since 15 May): X-900A (and its double X-900B, once) 95 min, 400 kg used; X-901A 80 min and X-903A 75 min, no fuel noted
    c.eq([r['legend'], r['period'], r['options'], r['flights'], r['parts'], r['maint'], r['missing'], r['link'], r['after'], r['wraps']],
         ['Coûts', '30d', ['30 jours', '7 jours', 'Cette année', 'Tout'], ['3 vols', '4 h 10 de vol', 'au moins 3 220 EUR'],
          ['heures 2 500 EUR', 'carburant 720 EUR'], 0, ['2 vols sans carburant noté dans leur compte rendu'], '', True, True],
         '30 days: 3 flights, 4 h 10 × 600 = 2 500, 400 kg × 1.8 = 720, « au moins » with 2 flights without fuel; no maintenance in the period (no part, no zero); no setting missing',
         what='30 days')
    if c.width in (390, 1280):
        c.page.locator('[data-module=aircraft] [data-pane=sheet] [data-costs]').scroll_into_view_if_needed()
        c.shot(f'K3498_couts_30j_{c.width}.png')
    c.page.select_option('[data-module=aircraft] [data-pane=sheet] [data-k=acperiod]', 'year')
    c.until("document.querySelector('[data-module=aircraft] [data-pane=sheet] [data-k=acperiod]').value === 'year' && "
            "/54/.test(document.querySelector('[data-module=aircraft] [data-cost-flights]').textContent)", what='this year')
    r = c.js(_K3498_READ)
    c.eq([r['flights'], r['parts'], r['maint'], r['missing']],
         [['4 vols', '54 h 10 de vol', 'au moins 33 570 EUR'], ['heures 32 500 EUR', 'carburant 720 EUR', 'maintenance 350 EUR (1 évènement)'], 0,
          ['3 vols sans carburant noté dans leur compte rendu']],
         'this year: X-908A too (50 h); the check of 1 May (350) a third part, ADDED to the total: 32 500 + 720 + 350', what='year')
    c.eq(r['order'], ['ac-chead', 'costFlights', 'costParts', 'costMissing'], 'the causes under the flights they explain; no line of maintenance apart (the same number twice)',
         what='order')
    if c.width in (390, 1280):
        c.page.locator('[data-module=aircraft] [data-pane=sheet] [data-costs]').scroll_into_view_if_needed()
        c.shot(f'K3498_couts_annee_{c.width}.png')
    c.check_errors()
    # the airline has only its currency: nothing counted, the three causes, the way to the settings once
    docs = [d for d in _hist_docs()]
    c.open('aircraft?view=fleet', docs=docs, wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due]')", timeout=20000, what='Flotte again')
    c.tap('[data-module=aircraft] [data-pane=fleet] .ac-row[data-reg="F-XQ12"]')
    c.until("!!document.querySelector('[data-module=aircraft] [data-pane=sheet] [data-costs]')", what='the group « Coûts »')
    r = c.js(_K3498_READ)
    c.eq([r['flights'], r['parts'], r['missing'], r['link']],
         [['3 vols', '4 h 10 de vol'], [], ['3 vols sans coût des heures : coût horaire non réglé', '2 vols sans carburant noté dans leur compte rendu',
                                               '1 vol sans coût du carburant : prix du carburant non réglé'], '#settings?card=admin&panel=costs'],
         'nothing set: no amount at all (no zero), the causes most frequent first, the way to « Coûts et maintenance » once', what='nothing set')
    if c.width == 390:
        c.page.locator('[data-module=aircraft] [data-pane=sheet] [data-costs]').scroll_into_view_if_needed()
        c.shot('K3498_couts_manques_390.png')
    c.check_errors()

    # an unreadable report of F-XQ12 (Sécurisation, 30 Dec 2026): its flights are missing, the total says « au moins » and the cause how many
    bad = _fs_report('X-999A', '2031-06-13', '10:00', 'F-XQ12', 'BE20', 60, 'LFXC', None, '')
    bad[1]['aircraft'][0]['callsign'] = {'toString': 1, 'valueOf': 1}
    docs = [d for d in _hist_docs() if d[0] != 'airline/settings.json'] + [bad, ['airline/settings.json', {'currency': 'EUR', 'hourlyCost': 600,
                                                                                                          'fuel': {'price': {'value': 1.8, 'per': 'kg'}}}, 'document']]
    c.open('aircraft?view=fleet', docs=docs, wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due]')", timeout=20000, what='Flotte with an unreadable report')
    c.tap('[data-module=aircraft] [data-pane=fleet] .ac-row[data-reg="F-XQ12"]')
    c.until("!!document.querySelector('[data-module=aircraft] [data-pane=sheet] [data-costs]')", what='the group « Coûts » of F-XQ12')
    r = c.js(_K3498_READ)
    c.eq([r['flights'], r['missing']], [['3 vols', '4 h 10 de vol', 'au moins 3 220 EUR'], ['2 vols sans carburant noté dans leur compte rendu',
                                                                                          '1 compte rendu illisible : ses vols ne sont pas comptés']],
         'its flights not counted, said under the others', what='unreadable report')
    # with three other causes (nothing set), the unreadable report keeps its place among the three said
    docs = [d for d in docs if d[0] != 'airline/settings.json'] + [['airline/settings.json', {'currency': 'EUR'}, 'document']]
    c.open('aircraft?view=fleet', docs=docs, wait=False, app='company', aero_extra=_FS_AERO)
    c.until("!!document.querySelector('[data-pane=fleet] .ac-row [data-due]')", timeout=20000, what='Flotte, nothing set, an unreadable report')
    c.tap('[data-module=aircraft] [data-pane=fleet] .ac-row[data-reg="F-XQ12"]')
    c.until("!!document.querySelector('[data-module=aircraft] [data-pane=sheet] [data-costs]')", what='the group « Coûts » of F-XQ12')
    c.eq(c.js(_K3498_READ)['missing'], ['3 vols sans coût des heures : coût horaire non réglé', '2 vols sans carburant noté dans leur compte rendu',
                                        '1 compte rendu illisible : ses vols ne sont pas comptés'],
         'four causes: the unreadable report is never cut from the three (it takes the third place, the price one goes)', what='unreadable kept')
    c.check_errors()



_K3499_OPEN = r"""(day) => { const b = [...document.querySelectorAll('[data-module=flightlog] .f-list > [data-key] > button.f-item')]
    .find(x => x.innerText.includes(day) && x.getAttribute('aria-expanded') === 'false'); if (b) b.click(); return !!b }"""
_K3499_READ = r"""() => { const d = document.querySelector('[data-module=flightlog] .fl-detail [data-flcost]'), t = e => (e?.textContent || '').replace(/[\s\u00a0\u202f]+/g, ' ').trim();
  if (!d) return null;
  return { label: t(d.previousElementSibling), total: t(d.querySelector('[data-cost-flights]')), parts: [...d.querySelectorAll('[data-cost-parts] > span')].map(t),
    missing: [...d.querySelectorAll('[data-cost-missing] > span')].map(t), link: d.querySelector('[data-cost-settings] a')?.getAttribute('href') || '' } }"""


def _k3499_flight(c, day):
    c.until(f"document.querySelectorAll('[data-module=flightlog] .f-list > [data-key]').length > 3", timeout=20000, what='the list of Mes vols')
    c.until("!!document.querySelector('[data-module=flightlog] details[data-fleet-block]')", timeout=20000, what='the state of the aircraft is read')
    c.eq(c.js(_K3499_OPEN, day), True, f'the flight of {day} is in the list', what='open')
    c.until("!!document.querySelector('[data-module=flightlog] .fl-detail')", what='its detail')
    return c.js(_K3499_READ)


@case('K3499', 'SOG-0990, the cost of ONE flight in its detail of Mes vols (the ergonomist\'s direction, 30 Dec 2026; the user: « le coût est sur les appareils, '
      'et dans mes vols également »): « Coût » after « CR », the flight\'s hours × hourly cost + fuel used × price (no maintenance: an event belongs to the '
      'aircraft), its parts muted under it, « au moins » and a short cause when a part is missing, NO link; no pair when nothing is set (neither hourly '
      'cost nor fuel price), nor for a flight the fleet does not count (another airline, perso)', 'K', tags=('aircraft', 'flightlog'), designs=('standard',),
      screens=True, night=False, rule='invented fleet, reports and settings')
def k3499(c):
    if c.lang != 'fr':
        return
    c.page.clock.install(time=_FS_TODAY)
    no_examples(c)
    perso = _fs_report('X-909A', '2031-06-05', '10:00', 'F-XQ12', 'BE20', 60, 'LFXD', 300, 'perso')
    base = [d for d in _hist_docs() if d[0] != 'airline/settings.json'] + [perso]
    sets = lambda v: base + [['airline/settings.json', v, 'document']]
    full = {'currency': 'EUR', 'hourlyCost': 600, 'fuel': {'price': {'value': 1.8, 'per': 'kg'}}}
    # 1. whole: X-900A, 95 min × 600 / 60 = 950 ; 1 040 − 640 = 400 kg × 1,8 = 720
    c.open('flightlog', docs=sets(full), aero_extra=_FS_AERO)
    r = _k3499_flight(c, '12 juin')
    c.eq(r, {'label': 'Coût', 'total': '1 670 EUR', 'parts': ['heures 950 EUR', 'carburant 720 EUR'], 'missing': [], 'link': ''},
         'the whole cost of the flight, its two parts under it', what='whole')
    if c.width in (390, 1280):
        c.page.locator('[data-module=flightlog] .fl-detail').scroll_into_view_if_needed()
        c.shot(f'K3499_vol_entier_{c.width}.png')
    # 2. partial, no fuel noted: X-901A, 80 min
    r = _k3499_flight(c, '3 juin')
    c.eq(r, {'label': 'Coût', 'total': 'au moins 800 EUR', 'parts': ['heures 800 EUR'], 'missing': ['Aucun carburant noté dans le compte rendu.'], 'link': ''},
         'X-901A, 80 min, no fuel noted: « au moins », the cause said, no link', what='partial, fuel')
    if c.width == 390:
        c.page.locator('[data-module=flightlog] .fl-detail').scroll_into_view_if_needed()
        c.shot('K3499_vol_partiel_390.png')
    # 5. a flight the fleet does not count: another airline (X-907A), perso (X-909A)
    c.eq(_k3499_flight(c, '15 mai'), None, 'X-907A belongs to another airline: no cost', what='other airline')
    c.eq(_k3499_flight(c, '5 juin'), None, 'X-909A is a perso flight: no cost', what='perso')
    c.check_errors()
    # 3. partial for a setting: the hourly cost only
    c.open('flightlog', docs=sets({'currency': 'EUR', 'hourlyCost': 600}), aero_extra=_FS_AERO)
    r = _k3499_flight(c, '12 juin')
    c.eq(r, {'label': 'Coût', 'total': 'au moins 950 EUR', 'parts': ['heures 950 EUR'], 'missing': ['Prix du carburant non réglé.'], 'link': ''},
         'no fuel price: « au moins », the hours, the short cause, no link', what='partial, setting')
    if c.width == 390:
        c.page.locator('[data-module=flightlog] .fl-detail').scroll_into_view_if_needed()
        c.shot('K3499_vol_reglage_390.png')
    c.check_errors()
    # 4. nothing set (the currency alone): no pair at all
    c.open('flightlog', docs=sets({'currency': 'EUR'}), aero_extra=_FS_AERO)
    c.eq(_k3499_flight(c, '12 juin'), None, 'neither hourly cost nor fuel price: no « Coût » under the flight (the sheet of Flotte says the causes once)',
         what='nothing set')
    c.check_errors()
