"""Area K - the activity of a pilot (SOG-1023, modules/stats/activity.js): hours, flights, exercises and touches by period, by aircraft, by
type and by month, one pure calculation read by Mes vols. INVENTED flights (registrations F-XQ.., no file of the user is read).

Rules covered
  * K3795 the totals and the groups: what a flight does not say is counted as NOT SAID, never as zero; the same aircraft written two ways
    is one aircraft; the months run without a hole; the period and the fleet filter.
  * K3796 the touches: an exercise, the touch-and-goes without the full stop, a touch counted once, a flight that cannot be searched.
  * K3797 the periods and the bounds: the named periods, hostile input, nothing written.
"""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from lib import case

HEAD = r"""
const [A, D] = await Promise.all([import(process.argv[2]), import(process.argv[3])]);
const z = (d, h) => Date.parse(`${d}T${h}:00Z`);
const fl = (date, time, reg, type, block, extra = {}) => ({ date, time, whenZ: `${date} ${time}Z`, reg, type, block, callsign: 'X', ...extra });
const keyOf = f => `${f.date}|${f.time}`;
const touch = (d, h, over = {}) => ({ at: z(d, h), icao: 'BE20', fpm: 200, suspect: false, ...over });
const FLIGHTS = [
  fl('2031-05-10', '08:00', 'F-XQ12', 'BE20', 90),
  fl('2031-05-10', '10:00', 'F-XQ12', 'BE20', 60),
  fl('2031-05-10', '08:10', 'F-XQ12', 'BE20', 20),
  fl('2031-05-20', '09:00', 'F-XQ12', 'BE20', null),
  fl('2031-06-02', '09:00', 'FXQ12', 'BE20', 120),
  fl('2031-06-03', '09:00', 'F-XQ34', 'C172', 45),
  fl('2031-06-05', '09:00', '', '', 30),
  { date: '', time: '', whenZ: '', reg: 'F-XQ34', type: 'C172', block: 20 },
  fl('2031-08-01', '09:00', 'F-XQ34', 'C172', 60),
];
const ROWS = [touch('2031-05-10', '08:40'), touch('2031-05-10', '08:55'), touch('2031-05-10', '09:25'), touch('2031-05-10', '10:58', { fpm: 150 })];
const opts = extra => ({ rows: ROWS, windowOf: D.windowOf, keyOf, now: '2031-09-15', ...extra });
const o = {};
"""

SCRIPT_GROUPS = HEAD + r"""
const r = A.activityOf(FLIGHTS, opts());
const t = r.total;
o.total = [t.flights, t.minutes, t.unknownMinutes, t.exercises, t.touches, t.touchGo, t.measured, t.unmeasured, t.noWhen];
o.aircraft = r.byAircraft.map(a => [a.reg, a.type, a.flights, a.minutes, a.unknownMinutes]);
o.types = r.byType.map(a => [a.type, a.aircraft, a.flights, a.minutes]);
o.months = r.byMonth.map(m => [m.month, m.flights, m.minutes, m.unknownMinutes]);
o.loose = [r.noAircraft, r.noType, r.undated];
const june = A.activityOf(FLIGHTS, opts({ period: { from: '2031-06-01', to: '2031-06-30' } }));
o.june = [june.total.flights, june.total.minutes, june.byMonth.map(m => m.month), june.undated.flights, june.byAircraft.map(a => a.reg)];
const fleet = A.activityOf(FLIGHTS, opts({ fleet: ['f-xq34'] }));
o.fleet = [fleet.fleet, fleet.total.flights, fleet.total.minutes, fleet.byAircraft.map(a => a.reg), fleet.noAircraft.flights];
const from = A.activityOf(FLIGHTS, opts({ period: { from: '2031-07-01', to: null }, now: '' }));
o.from = [from.byMonth.map(m => m.month), from.total.flights];
const none = A.activityOf([], opts());
o.none = [none.total.flights, none.total.minutes, none.byMonth.length, none.byAircraft.length, none.exerciseList.length];
console.log(JSON.stringify(o));
"""

SCRIPT_TOUCHES = HEAD + r"""
const r = A.activityOf(FLIGHTS, opts());
o.exercise = r.exerciseList;
const f1 = r.byAircraft.find(a => a.reg === 'F-XQ12');
o.aircraft = [f1.exercises, f1.touches, f1.touchGo, f1.measured];
o.may = r.byMonth[0];
// a touch claimed by two flights stays with the older one: the flight of 08:10 overlaps the one of 08:00
const late = A.activityOf([fl('2031-05-10', '08:10', 'F-XQ12', 'BE20', 20)], opts());
o.lateAlone = [late.total.touches, late.total.measured, late.total.exercises];
o.once = [r.total.touches, r.total.touchGo];
// without any file: nothing measured, the touches are not said, never 0 touches
const bare = A.activityOf(FLIGHTS, { windowOf: D.windowOf, keyOf });
o.noRows = [bare.total.touches, bare.total.measured, bare.total.unmeasured, bare.total.noWhen, bare.exerciseList.length];
// without a window (no UTC time, and no way to read one): not searched, said apart
const nowin = A.activityOf(FLIGHTS, { rows: ROWS, keyOf });
o.noWindow = [nowin.total.noWhen, nowin.total.measured];
// a suspect touch, a touch of another type and a touch far from the flight count for nothing
const odd = A.activityOf([fl('2031-05-10', '08:00', 'F-XQ12', 'BE20', 90)], opts({
  rows: [touch('2031-05-10', '08:40', { suspect: true }), touch('2031-05-10', '08:45', { icao: 'C172' }), touch('2031-05-10', '13:00')] }));
o.odd = [odd.total.touches, odd.total.measured, odd.total.unmeasured];
// a single touch is a landing, not an exercise: no touch-and-go
const one = A.activityOf([fl('2031-05-10', '10:00', 'F-XQ12', 'BE20', 60)], opts());
o.one = [one.total.exercises, one.total.touches, one.total.touchGo, one.total.measured];
const many = A.activityOf(FLIGHTS, opts({ period: { from: '2031-05-01', to: '2031-05-31' } }));
o.mayOnly = [many.total.exercises, many.total.touches, many.total.touchGo];
console.log(JSON.stringify(o));
"""

SCRIPT_BOUNDS = HEAD + r"""
o.periods = ['month', 'lastMonth', '3m', '12m', 'year', 'all'].map(k => A.periodOf(k, '2031-03-15'));
o.edges = [A.periodOf('lastMonth', '2032-01-10'), A.periodOf('lastMonth', '2032-03-05'), A.periodOf('12m', '2031-01-31')];
o.bad = [A.periodOf('week', '2031-03-15'), A.periodOf('month', 'hier'), A.periodOf('month', ''), A.periodOf('all', '')];
const hostile = Object.freeze([null, 'x', 3, [], undefined,
  Object.freeze(fl('2031-05-10', '08:00', 'F-XQ12', 'BE20', 'abc')),
  Object.freeze(fl('2031-05-11', '08:00', 'F-XQ12', 'BE20', -5)),
  Object.freeze(fl('2031-05-12', '08:00', 'F-XQ12', 'BE20', 1440)),
  Object.freeze(fl('2031-05-13', '08:00', 'F-XQ12', 'BE20', 99999)),
  Object.freeze(fl('2031-05-14', '08:00', 'F-XQ12', 'BE20', '')),
  Object.freeze(fl('2031-05-15', '08:00', 'F-XQ12', 'BE20', '45')),
  Object.freeze(fl('2031-05-16', '08:00', 'F-XQ12', 'BE20', 90.4)),
  Object.freeze(fl('2031-13-40', '08:00', 'F-XQ12', 'BE20', 10)),
  Object.freeze(fl('2031-05-17', '08:00', '<IMG SRC=x>', 'BE20<', 10)),
  Object.freeze({ date: 20310518, block: 5 }),
  Object.freeze({ ...fl('2031-05-18', '08:00', { toString: 1 }, { toString: 1 }, { toString: 1 }), time: { toString: 1 }, whenZ: { toString: 1 },
    measured: { startUtc: { toString: 1 }, endUtc: { toString: 1 } } }),
  Object.freeze({ date: { toString: 1 }, block: { valueOf: () => { throw new Error('x'); } }, reg: { toString: 1 } })]);
const before = JSON.stringify(hostile);
const h = A.activityOf(hostile, opts({ rows: Object.freeze([null, 'x', { at: 'soon' }, touch('2031-05-10', '08:40')]) }));
o.hostile = [h.total.flights, h.total.minutes, h.total.unknownMinutes, h.undated.flights, h.byAircraft.map(a => a.reg)];
o.frozen = JSON.stringify(hostile) === before;
o.nonArray = [A.activityOf(null).total.flights, A.activityOf('x').total.flights, A.activityOf({}, null).total.flights, A.activityOf(undefined, { rows: 'x', period: 'x', fleet: 'x' }).total.flights];
const long = A.activityOf([fl('1900-01-05', '08:00', 'F-XQ12', 'BE20', 10), fl('2031-05-05', '08:00', 'F-XQ12', 'BE20', 10)], opts({ now: '' }));
o.long = [long.byMonth.length, long.byMonth[0].month, long.byMonth.at(-1).month, A.LIMITS.months, long.total.flights];
const many = Array.from({ length: 20000 }, (_, i) => fl('2031-05-10', '08:00', `F-XQ${i % 50}`, 'BE20', 5));
const t0 = Date.now();
const big = A.activityOf(many, opts());
o.big = [big.total.flights, big.total.minutes, big.byAircraft.length, Date.now() - t0 < 5000];
console.log(JSON.stringify(o));
"""


def _node(c, script):
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    args = [(c.root / 'modules' / m / n).as_uri() for m, n in (('stats', 'activity.js'), ('flightlog', 'debrief.js'))]
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.mjs'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), *args], capture_output=True, encoding='utf-8', timeout=120)
    c.ok(out.returncode == 0, out.stderr[-600:], 'the module runs in node', what='node')
    return json.loads(out.stdout)


@case('K3795', 'SOG-1023 the activity (modules/stats/activity.js): totals and groups by aircraft, type and month; what a flight does not say is counted as not said, never as zero',
      'K', tags=('aircraft',), static=True,
      rule='the ergonomist, 2 Jan 2027: what a flight does not say is counted as not said, never as zero; one calculation, not a second one beside the block')
def k3795(c):
    g = _node(c, SCRIPT_GROUPS)
    c.eq(g['total'], [9, 445, 1, 1, 4, 2, 2, 7, 1],
         'flights, minutes read, flights without a block, exercises, touches, touch-and-goes, flights measured, not measured, without a window (the undated one)', what='total')
    c.eq(g['aircraft'], [['F-XQ12', 'BE20', 5, 290, 1], ['F-XQ34', 'C172', 2, 105, 0]],
         'F-XQ12 and FXQ12 are one aircraft, shown as first written; the flight without a block is counted once and its minutes not', what='by aircraft')
    c.eq(g['types'], [['BE20', 1, 5, 290], ['C172', 1, 2, 105]], 'every type, with its number of aircraft', what='by type')
    c.eq(g['months'], [['2031-05', 4, 170, 1], ['2031-06', 3, 195, 0], ['2031-07', 0, 0, 0], ['2031-08', 1, 60, 0], ['2031-09', 0, 0, 0]],
         'from the oldest month to the month of now, July is a true zero; the undated flight is in no month', what='by month')
    c.eq(g['loose'], [{'flights': 1, 'minutes': 30, 'unknownMinutes': 0}, {'flights': 1, 'minutes': 30, 'unknownMinutes': 0},
                      {'flights': 1, 'minutes': 20, 'unknownMinutes': 0}],
         'the flight without an aircraft and without a type, and the flight without a day, are said apart, never filed under a question mark', what='said apart')
    c.eq(g['june'], [3, 195, ['2031-06'], 1, ['FXQ12', 'F-XQ34']],
         'a closed period keeps its own days only: the undated flight is not in the total, it is said apart', what='period')
    c.eq(g['fleet'], [['FXQ34'], 3, 125, ['F-XQ34'], 0],
         'a fleet is a list of registrations; the flight without one is in no fleet', what='fleet')
    c.eq(g['from'], [['2031-07', '2031-08'], 1], 'a period open at the end stops at the last flight when nothing says now', what='open end')
    c.eq(g['none'], [0, 0, 0, 0, 0], 'no flight: nothing, and no month invented', what='none')


@case('K3796', 'SOG-1023 the touches of the activity: exercises, touch-and-goes without the full stop, a touch counted once, a flight that cannot be searched',
      'K', tags=('aircraft',), static=True,
      rule='the ergonomist, 2 Jan 2027: the touches column never counts the full stop (« 3 exercices : 12 touchers »); a touch counts once, for the older flight; no file read is not 0 touch')
def k3796(c):
    g = _node(c, SCRIPT_TOUCHES)
    c.eq(g['exercise'], [{'key': '2031-05-10|08:00', 'date': '2031-05-10', 'reg': 'F-XQ12', 'type': 'BE20', 'touches': 3, 'touchGo': 2}],
         'three touches of one flight are an exercise; its line carries the key of the flight that opens its debriefing', what='exercise list')
    c.eq(g['aircraft'], [1, 4, 2, 2], 'F-XQ12: one exercise, four touches with the single landing, two touch-and-goes, two flights measured', what='by aircraft')
    c.eq(g['may'], {'month': '2031-05', 'flights': 4, 'minutes': 170, 'unknownMinutes': 1, 'exercises': 1, 'touches': 4, 'touchGo': 2}, 'the month says it too', what='month')
    c.eq(g['lateAlone'], [1, 1, 0], 'alone, the flight of 08:10 finds one touch of its window: a landing, no exercise', what='alone')
    c.eq(g['once'], [4, 2], 'with the older flight next to it, the touch it shares is counted once, for the older one', what='counted once')
    c.eq(g['noRows'], [0, 0, 9, 1, 0], 'no file read: no touch said, every flight not measured, never 0 touch said', what='no file')
    c.eq(g['noWindow'], [9, 0], 'without a way to read the time of the flights none is searched, and the screen is told so', what='no window')
    c.eq(g['odd'], [0, 0, 1], 'a suspect touch, a touch of another type and a touch far from the flight count for nothing', what='odd touches')
    c.eq(g['one'], [0, 1, 0, 1], 'one touch is a landing: no exercise, no touch-and-go', what='one touch')
    c.eq(g['mayOnly'], [1, 4, 2], 'the touches follow the period', what='period')


@case('K3797', 'SOG-1023 the periods and the bounds of the activity: the named periods, hostile input, nothing written, 240 months at most',
      'K', tags=('aircraft',), static=True,
      rule='a flight list and a landing file are untrusted input (CLAUDE.md); BUGS: every bound is a named constant with a case; a calculation writes nothing')
def k3797(c):
    g = _node(c, SCRIPT_BOUNDS)
    c.eq(g['periods'], [{'from': '2031-03-01', 'to': '2031-03-15'}, {'from': '2031-02-01', 'to': '2031-02-28'}, {'from': '2031-01-01', 'to': '2031-03-15'},
                        {'from': '2030-04-01', 'to': '2031-03-15'}, {'from': '2031-01-01', 'to': '2031-03-15'}, {'from': None, 'to': None}],
         'this month, last month, 3 and 12 calendar months with this one, this year, all', what='periods')
    c.eq(g['edges'], [{'from': '2031-12-01', 'to': '2031-12-31'}, {'from': '2032-02-01', 'to': '2032-02-29'}, {'from': '2030-02-01', 'to': '2031-01-31'}],
         'last month across a new year and a leap year; 12 months from the end of January', what='edges')
    c.eq(g['bad'], [None, None, None, {'from': None, 'to': None}], 'an unknown period or an unreadable day: nothing; all needs no day', what='bad')
    c.eq(g['hostile'], [12, 160, 7, 3, ['F-XQ12', '<IMG SRC=X>']],
         'null, text, a number and a list among the flights are skipped; a block that is not a duration (abc, -5, 1440, 99999, empty) is not said, 45 and 90.4 are read; a day that is no day is said apart; an object with a toString that is no function, in any field, is no text and no number and does not bring the summary down',
         what='hostile')
    c.ok(g['frozen'], g['frozen'], True, 'the input is not written', what='not written')
    c.eq(g['nonArray'], [0, 0, 0, 0], 'no list, a text, an empty object, a bad option: an empty activity, never an error', what='non array')
    c.eq(g['long'], [240, '2011-06', '2031-05', 240, 2], 'a flight of 1900 does not make 1 600 bars: the 240 most recent months', what='months')
    c.eq(g['big'], [20000, 100000, 50, True], '20 000 flights: grouped by 50 aircraft, in a few seconds at most', what='big')
