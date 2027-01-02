#!/usr/bin/env python3
"""Runner of the V3 non-regression suite (tests/v3/PLAN.md; how-to in tests/v3/README.md).

    python tests/v3/run.py                       # --all
    python tests/v3/run.py --changed [<base>]    # cases chosen by the files changed since <base> (default origin/v3)
    python tests/v3/run.py --touched [<base>]    # the same, plus the smoke base (domains.SMOKE): the pass before a push
    python tests/v3/run.py --for modules/atmosphere/module.js docs/x.md
    python tests/v3/run.py --grep B2             # an id, or text of a title / tag; commas for several
    python tests/v3/run.py --journey P1,P3       # the guard cases and the end-to-end case of those journeys (PLAN.md section N)
    python tests/v3/run.py --for modules/fuel/progress.js --list     # the areas and the journeys of a change, nothing run
    python tests/v3/run.py --failed [B2,D5]      # replay the failed cases of the last report, in the combinations that failed
    python tests/v3/run.py --failed-scope [BASE] # their full scope: every area and journey they belong to + the files changed since BASE
    python tests/v3/run.py --designs standard,metro --widths 390 --langs fr --tag overlay

Starts a static server (standard library) on a free port of 127.0.0.1 at the repository root, runs the selected cases
in Chromium (Playwright) in a few worker processes, writes tests/v3/report.md and report.json, prints one line per case
and a summary, kills the server, and exits 0 only if no case failed outside cases/known_failures.py.
Standard library and Playwright only.
"""
import argparse
import atexit
import datetime
import json
import multiprocessing
import os
import queue
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import case_readers  # noqa: E402
import domains  # noqa: E402
import journeys  # noqa: E402
import lib  # noqa: E402

ROOT = lib.ROOT
# workers by default: FOUR (the user's rule of 24 Nov 2026 after a process killed at 8 GiB: up to 11 headless browsers at once, the
# workers of ONE pass). A wide pass names its number (`--jobs N`) and is played at the end of the day, in Essais's queue (ESSAIS_REGLES.md)
DEFAULT_JOBS = 4
# more than CRASH_LIMIT browser crashes in a pass (each replayed once, lib.worker_run): the pass lowers itself to LOW_JOBS
# runs at a time for the rest, and says so (30 Oct 2026: four « Target crashed » under load, green alone)
CRASH_LIMIT, LOW_JOBS = 3, 6
SLOWEST = 20  # report.md: the slowest cases, to replace their fixed waits by waits on a condition
# ONE heavy job at a time on this computer (two at 10 workers each crashed a browser driver, 30 Oct 2026; decision of the ergonomist, 24 Nov 2026,
# SOG-0594): ANY pass that starts a browser takes the lock (a full pass, a targeted one, a single case), and so does every script of the sessions
# that starts a headless browser (a capture, a diagnostic) through the same helper, heavy_lock.py; a held lock makes the pass WAIT, it does not run
# beside the other (the old « targeted pass beside a full one at 4 runs » is gone).  The lock lives in the computer's temp folder, not in the
# repository, so that the sessions' worktrees see each other's; the lock of a LIVE process is never freed (past two hours the one that waits says so and waits),
# an orphan (its process dead, by number AND start time) is said and freed, and a wait has a said end (--lock-timeout: it gives up, it never runs anyway).
HEAVY = 30  # kept for the reports: a pass of more cases than this is « large »
import heavy_lock as HL  # noqa: E402
import run_journal as RJ  # noqa: E402   # every run written as it ends, a red printed at once, `--resume` (tests/v3/run_journal.py)
import profile_guard  # noqa: E402   # the profile of the machine is hidden from every process of a pass
import train_gate as TG  # noqa: E402   # SOG-0922: a WIDE pass needs a departure in course (tests/v3/train_gate.py)
FULL_LOCK = HL.LOCK
pid_alive, lock_holder, drop_lock = HL.pid_alive, HL.holder, HL.drop


def take_lock(wait=False, path=None, timeout=None):
    """Takes the heavy lock (see heavy_lock.py); True when taken."""
    return HL.take('a noreg pass', wait, path, timeout=timeout)


def heavy_slot(browser, jobs, wait=True, timeout=None, measure=False):
    """The place of a pass on this computer: (allowed, jobs).  A pass with no browser case (the static ones) is free; any other takes
    one of the TWO heavy places and waits for it (wait=False: refused at once; `timeout` seconds: gives up; both exit 3).  A pass that gives figures of time
    (`--measure`) takes BOTH places: nobody runs beside it.  Its runs are not lowered: the number of workers is what the pass names."""
    if not browser:
        return True, jobs
    return HL.take('a measure pass' if measure else 'a noreg pass', wait, None, timeout=timeout, exclusive=measure), jobs


def is_wide(args, cases, registry):
    """SOG-0922: a pass that plays a family (`--grep I`), more than 20 cases, or what no id names (`--all`, `--changed`, `--touched`, `--for`, `--tag`,
    `--journey`, `--failed-scope`, no selector at all) is WIDE and needs a departure in course.  Free: a replay of 20 cases at most, `--failed`, `--list`."""
    if args.list or args.failed is not None:
        return False
    if args.failed_scope is not None or args.all or args.changed is not None or args.touched is not None or args.paths or args.tag or args.journey:
        return True
    if args.grep:
        areas = {c.area.lower() for c in registry.values()}
        toks = [t.lower() for t in csv(args.grep)]
        return any(t in areas for t in toks) or len(toks) > 20 or len(cases) > 20
    return True


def full_pass(args):
    """A full pass: no selector and no filter (the targeted passes, --touched first, stay free)."""
    # --changed, --touched, --failed, --failed-scope without a value are '' (given), not None (absent)
    return (all(getattr(args, k, None) is None for k in ('changed', 'touched', 'failed', 'failed_scope'))
            and not any(getattr(args, k, None) for k in ('paths', 'grep', 'designs', 'widths', 'langs', 'tag', 'journey')))


# ------------------------------------------------------------------------------------------------------ server
def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


def start_server(parent=True):
    """Static server of the repository root; returns (Popen, base url).  The caller terminates it, and the server itself dies with this
    process (`--parent`: parent_watch.py) whatever the way this one ends, even killed the hard way; `parent=False` (--keep-server) leaves it."""
    port = free_port()
    # our own server (static_server.py): python -m http.server lost loads at random under Windows (its queue of 5)
    proc = subprocess.Popen([sys.executable, str(Path(__file__).with_name('static_server.py')), str(port), str(ROOT)] + (['--parent', str(os.getpid())] if parent else []),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(ROOT))
    base = f'http://127.0.0.1:{port}'
    for _ in range(100):                         # wait until it answers
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=0.2):
                break
        except OSError:
            time.sleep(0.1)
    return proc, base


def install_exit_handlers():
    """A pass that is asked to stop (SIGTERM, Ctrl-Break) ends by SystemExit: the `finally` blocks and the exit handlers run, the server and the browsers are closed.
    (Ctrl-C already raises KeyboardInterrupt.)  A pass killed the hard way is covered by the children, which watch their parent (parent_watch.py)."""
    def stop(signum, frame):
        raise SystemExit(128 + signum)
    for name in ('SIGTERM', 'SIGBREAK'):
        sig = getattr(signal, name, None)
        if sig is not None:
            try:
                signal.signal(sig, stop)
            except (ValueError, OSError):
                pass                                # not the main thread, or a signal this system does not give


def replace_worker(pid):
    """Ends ONE worker of the pool (and the browser and the driver under it): the pool starts another, with a fresh browser.  Only a pid that Bound saw in the pool is given here."""
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True, timeout=60)
    else:
        os.kill(pid, signal.SIGKILL)


def wait_result_bounded(q, hello, bound):
    """The next result of the pool, like wait_result, and every second: the workers that say which run they begin are noted; a run without answer for the bound gets its verdict
    (its worker is replaced); a result of a run already given up is ignored (None)."""
    while True:
        try:
            while not hello.empty():
                job, pid, when = hello.get()
                bound.hello(job, pid, when)
        except (OSError, EOFError, ValueError):
            pass
        for v in bound.expire():
            q.put(v)
        try:
            r = q.get(timeout=1)
        except queue.Empty:
            continue
        if r.get('noresp'):
            return r
        return r if bound.accept(r) else None


def wait_result(q):
    """The next result of the pool.  A wait without end is not woken by a stop request on Windows (the signal handler runs only when the main thread is in Python code again),
    so the pass waits one second at a time: SIGTERM / Ctrl-Break end it within a second, by SystemExit, and its `finally` blocks run."""
    while True:
        try:
            return q.get(timeout=1)
        except queue.Empty:
            pass


def stop_server(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


# ------------------------------------------------------------------------------------------------------ selection
def csv(v):
    return [x.strip() for x in v.split(',') if x.strip()] if v else []


_GIT_HEAD = []        # the branch and head of the checkout, read ONCE at the start of the pass (30 Dec 2026): a case that replaces subprocess.Popen for a moment (regen_reads, « no network or process in this case ») made the partial report of a running pass crash on its own `git log`


def git_head():
    if _GIT_HEAD:
        return _GIT_HEAD[0]
    try:
        p = subprocess.run(['git', 'log', '-1', '--format=%h %s'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        b = subprocess.run(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                           errors='replace')
    except Exception as e:  # noqa: BLE001 - a report is never worth the pass: the head is said unknown, and tried again at the next report
        return f'? @ head unread ({type(e).__name__})'
    _GIT_HEAD.append(f'{b.stdout.strip()} @ {p.stdout.strip()[:90]}')
    return _GIT_HEAD[0]


def select_cases(args, registry):
    """(cases, header, touched) following --all / --changed / --for / --journey, then --grep and --tag.  `touched` is the
    journeys the paths map to ({id: [paths]}, PLAN.md section O), None when the run is not chosen by paths or by --journey."""
    cases = list(registry.values())
    header = 'all areas'
    touched = None
    paths = None
    if args.touched is not None:
        args.changed = args.touched
    if args.changed is not None:
        paths = domains.changed_paths(ROOT, args.changed or None)
        if not paths and not args.journey:
            if args.touched is not None:  # nothing changed: the smoke base still runs
                return [registry[i] for i in domains.SMOKE if i in registry], '--touched: no changed path, smoke base only', {}
            return [], 'no changed path since ' + (args.changed or domains.BASE_DEFAULT), {}
        sel, why = domains.select(paths)
        header = f'--changed {args.changed or domains.BASE_DEFAULT}: ' + '; '.join(why[:12]) + (f' (+{len(why) - 12} more)' if len(why) > 12 else '')
    elif args.paths:
        paths = args.paths
        sel, why = domains.select(paths)
        header = '--for: ' + '; '.join(why)
    if paths is not None:
        touched = journeys.touched(paths)
        ids = {journeys.JOURNEYS[j]['e2e'] for j in touched}                  # the end-to-end case of each journey touched is added
        if args.touched is not None:
            ids |= set(domains.SMOKE)
            header = header.replace('--changed', '--touched', 1) + ' | + smoke base'
        read = case_readers.readers(ROOT, paths, (args.changed or domains.BASE_DEFAULT) if args.changed is not None else None)   # the cases that USE a helper changed in a module of cases (PLAN.md section M)
        applevel = domains.app_level_cases(ROOT, paths, (args.changed or None) if args.changed is not None else None)   # the cases that open an application whose `level:` changed in frame/app.js (N89, 23 Dec 2026)
        cases = [c for c in cases if domains.matches(c, sel) or c.id in ids or c.id in read or c.id in applevel]
        if applevel:
            header += f' | + {len([c for c in registry.values() if c.id in applevel])} case(s) that open an application whose level changed: ' + ', '.join(sorted({a for v in applevel.values() for a in v}))
        if read:
            names = sorted({n for v in read.values() for n in v})
            header += f' | + {len([c for c in registry.values() if c.id in read])} case(s) that read the changed helper(s) of the cases: ' + ', '.join(names[:6]) + (f' (+{len(names) - 6})' if len(names) > 6 else '')
    if args.journey:
        wanted = [j.upper() for j in csv(args.journey)]
        bad = [j for j in wanted if j not in journeys.JOURNEYS]
        if bad:
            raise SystemExit(f'--journey: unknown journey {", ".join(bad)} (known: {", ".join(journeys.JOURNEYS)})')
        ids = set(journeys.journey_cases(wanted))
        if paths is None:
            cases = [c for c in registry.values() if c.id in ids]
            header = f'--journey {",".join(wanted)}'
        else:                                                    # with --changed / --for: those too
            cases = cases + [c for c in registry.values() if c.id in ids and c not in cases]
            header += f' | --journey {",".join(wanted)}'
        touched = dict(touched or {})
        for j in wanted:
            touched.setdefault(j, [])
    if args.grep:
        toks = [t.lower() for t in csv(args.grep)]
        def hit(c):
            for t in toks:
                if t == c.id.lower() or t == c.area.lower():
                    return True
                if len(t) >= 2 and t[0].isalpha() and t[1:].isdigit():     # a word shaped like a case id (K2383) names THAT case only: a title that cites it must not run another (K2384 ran as a browser case, 23 Dec 2026)
                    continue
                if len(t) >= 3 and (t in c.title.lower() or t in ' '.join(c.tags).lower()):
                    return True
            return False
        cases = [c for c in cases if hit(c)]
        header += f' | --grep {args.grep}'
        say_grep(toks, cases, registry)
    if args.tag:
        tags = set(csv(args.tag))
        cases = [c for c in cases if tags & set(c.tags)]
        header += f' | --tag {args.tag}'
    cases, header = hold_noreg_only(cases, header, args, paths)
    return cases, header, touched


def say_grep(toks, cases, registry):
    """What `--grep` chose, said out loud (1 Jan 2027, the relay: `--grep K371` played the one case K371 when K3710 to K3717 were meant, three times in a morning):
    the ids of a short selection are listed; a token shaped like a case id that names NO case, or that is the beginning of other ids, says so (those cases are NOT selected)."""
    ids = list(registry)
    for t in toks:
        if len(t) >= 2 and t[0].isalpha() and t[1:].isdigit():
            exact = [i for i in ids if i.lower() == t]
            more = [i for i in ids if i.lower().startswith(t) and i.lower() != t]
            if not exact:
                print(f'WARNING --grep {t.upper()}: no case has this id, it selects nothing' + (f' ({len(more)} ids begin with it: {", ".join(more[:6])}{" ..." if len(more) > 6 else ""}; name them, no prefix is matched)' if more else ''), flush=True)
            elif more:
                print(f'WARNING --grep {t.upper()}: selects the case {exact[0]} ONLY; {len(more)} other ids begin with it and are NOT selected: {", ".join(more[:8])}{" ..." if len(more) > 8 else ""} (name them, no prefix is matched)', flush=True)
    if 0 < len(cases) <= 12:
        print(f'--grep selects {len(cases)} case(s): ' + ', '.join(c.id for c in cases), flush=True)


def hold_noreg_only(cases, header, args, paths):
    """The cases tagged `noreg-only` (a long exhaustive sweep: 26 Dec 2026) play in a pass that is a NOREG (`--noreg`), when a case or a family is named (`--grep`, `--tag`,
    `--journey`), and in a pass that is not when a file of the stack names them by id in domains.RULES or is the file that defines them.  Otherwise they are held back and the pass SAYS
    so (header, report.md, report.json meta.noreg_only): a pass that holds one back is not a complete noreg.  `paths`: the files changed (--changed, --touched, --for), None for --all
    (read here against origin/v3; a base that cannot be read plays them: never held back for want of knowing)."""
    tagged = [c for c in cases if domains.NOREG_ONLY in c.tags]
    args.noreg_held, args.noreg_played = [], sorted(c.id for c in tagged)
    if not tagged or args.noreg or args.grep or args.tag or args.journey:
        return cases, header
    why = ''
    if paths is None:
        try:
            paths = domains.changed_paths(ROOT)
        except SystemExit:
            return cases, header + ' | noreg-only played: the base of the stack cannot be read'
    held = []
    for c in tagged:
        try:
            source = Path(c.fn.__code__.co_filename).resolve().relative_to(ROOT.resolve()).as_posix()
        except (ValueError, OSError, AttributeError):
            source = ''
        if not domains.noreg_only_plays(c, paths, source):
            held.append(c)
    if held:
        ids = sorted(c.id for c in held)
        args.noreg_held = ids
        args.noreg_played = sorted(c.id for c in tagged if c not in held)
        header += f' | noreg-only NOT played: {", ".join(ids)} (no file of the stack names them; --noreg plays them)'
    return [c for c in cases if c not in held], header


def areas_text(sel):
    """`F I (+A7)`: the area letters of a selection, then the single cases it adds (PLAN.md section M)."""
    letters = sorted(x for x in sel if len(x) == 1)
    ids = sorted((x for x in sel if len(x) > 1), key=lambda x: (x[0], int(x[1:]) if x[1:].isdigit() else 0))
    return ' '.join(letters) + (' (+' + ' +'.join(ids) + ')' if ids else '')


def journey_lines(touched):
    """The `JOURNEY P1 Préparer un vol — <files>` lines of a run chosen by paths or by --journey (PLAN.md section O); nothing
    for a full run (touched is None).  A journey named by --journey alone has no file: it says so."""
    if touched is None:
        return []
    if not touched:
        return ['JOURNEY none (areas only)']
    return [journeys.line(j, files or ['(named by --journey)']) for j, files in touched.items()]


# ------------------------------------------------------------------------------------------------------ replaying failures
REPORT = HERE / 'report.json'
PREV_SECS = {}  # id -> seconds per run in the last report (order of the browser jobs)


def parse_label(label):
    """The (width, design, lang, tone) of a run label as `run_label` wrote it: `390/metro/fr`, `390/standard/fr/night`, `static`."""
    if label == 'static':
        return (0, '-', '-', '-')
    p = label.split('/')
    return (int(p[0]), p[1], p[2], 'night' if len(p) > 3 and p[3] == 'night' else 'day')


def failures_of(results):
    """The failures of a run: [{id, status, known, runs}] (FAIL, ERROR and NORESP; `known`: the mark of cases/known_failures.py or None)."""
    return [{'id': r['id'], 'status': r['status'], 'known': r.get('known'), 'runs': list(r.get('failing', []))}
            for r in results if r['status'] in ('FAIL', 'ERROR', 'NORESP')]


def previous_report():
    """(report dict, None) or (None, why) for the last tests/v3/report.json."""
    if not REPORT.exists():
        return None, 'no previous report (tests/v3/report.json): run the suite first, then replay what failed'
    try:
        return json.loads(REPORT.read_text(encoding='utf-8')), None
    except ValueError:
        return None, 'tests/v3/report.json is not readable: run the suite again'


def previous_failures(report):
    """The failures the last report tracks.  A replay or scope run carries the failures it replays (`meta.failed`), so that the two
    commands of the routine (`--failed`, then `--failed-scope`) can follow one another even when the first one passes."""
    tracked = (report.get('meta') or {}).get('failed')
    return tracked if tracked is not None else failures_of(report.get('cases', []))


def select_failed(args, registry, report):
    """(cases, header, touched, jobs) for --failed [IDS]: the failed cases of the last report, in the combinations that failed."""
    tracked = previous_failures(report)
    wanted = [i.upper() for i in csv(args.failed)]
    if wanted:
        unknown = [i for i in wanted if i not in {f['id'] for f in tracked}]
        if unknown:
            print(f'--failed: {", ".join(unknown)} did not fail in the last report; failed there: {", ".join(f["id"] for f in tracked) or "nothing"}')
        tracked = [f for f in tracked if f['id'] in wanted]
    tracked = [f for f in tracked if f['id'] in registry]
    jobs = [(f['id'], *parse_label(lab)) for f in tracked for lab in f['runs']]
    cases = [registry[f['id']] for f in tracked]
    ids = ', '.join(f['id'] for f in tracked)
    return cases, f'Replay of {report["meta"].get("date", "?")} : {ids}', None, jobs


def select_scope(args, registry, report):
    """(cases, header, touched, paths) for --failed-scope [BASE]: every area and journey the failed cases belong to, in the full
    grid, plus the cases chosen by the files changed since BASE (the files of the fix)."""
    tracked = [f for f in previous_failures(report) if f['id'] in registry]
    ids = [f['id'] for f in tracked]
    areas = sorted({registry[i].area for i in ids} - {'J'})      # a journey case belongs to its journey, not to a whole area J
    js = [j for j, d in journeys.JOURNEYS.items() if any(i in journeys.guard_cases(j) + [d['e2e']] for i in ids)]
    selected = {c.id for c in registry.values() if c.area in areas} | set(journeys.journey_cases(js)) | set(ids)
    try:
        paths = domains.changed_paths(ROOT, args.failed_scope or None)
        base_err = ''
    except SystemExit as e:
        paths, base_err = [], str(e)
    sel, _ = domains.select(paths) if paths else (set(), [])
    touched = journeys.touched(paths)
    selected |= {c.id for c in registry.values() if domains.matches(c, sel)} | {journeys.JOURNEYS[j]['e2e'] for j in touched}
    cases = [c for c in registry.values() if c.id in selected]
    for j in js:                                       # a journey reached by a failed case, not by a file: the line says which case
        own = [i for i in ids if i in journeys.guard_cases(j) + [journeys.JOURNEYS[j]['e2e']]]
        touched.setdefault(j, []).append('failed case ' + ' '.join(own))
    touched = {j: touched[j] for j in journeys.JOURNEYS if j in touched}
    shown = ', '.join(paths[:6]) + (f' (+{len(paths) - 6} more)' if len(paths) > 6 else '') if paths else ('none' + (f' ({base_err})' if base_err else ''))
    header = (f'Scope of failures {" ".join(ids) or "(none)"}: areas {" ".join(areas) or "-"}, journeys {" ".join(js) or "-"}, changed: {shown}')
    return cases, header, touched, paths


def jobs_for(cases, args):
    designs, widths, langs = set(csv(args.designs)), {int(w) for w in csv(args.widths)}, set(csv(args.langs))
    jobs, kept = [], []
    for c in cases:
        if c.static and getattr(args, 'skip_static', False):
            continue
        runs = [r for r in c.runs()
                if c.static or ((not widths or r[0] in widths) and (not designs or r[1] in designs) and (not langs or r[2] in langs))]
        if runs:
            kept.append(c)
            jobs += [(c.id, *r) for r in runs]
    return kept, jobs


# ------------------------------------------------------------------------------------------------------ aggregation
def run_label(r):
    if r['width'] == 0:
        return 'static'
    return f"{r['width']}/{r['design']}/{r['lang']}" + ('/night' if r['tone'] == 'night' else '')


def aggregate(case, runs, known):
    """One result per case from its runs: ERROR > FAIL > PASS > SKIP."""
    runs = sorted(runs, key=lambda r: (r['width'] == 0, -r['width'], lib.DESIGNS.index(r['design']) if r['design'] in lib.DESIGNS else 9,
                                       r['lang'], r['tone']))
    bad = [r for r in runs if r['status'] in ('FAIL', 'ERROR')]
    silent = [r for r in runs if r['status'] == 'NORESP']      # no answer of the worker: a verdict of its own, never a red of the product
    out = {'id': case.id, 'title': case.title, 'area': case.area, 'tags': list(case.tags), 'rule': case.rule,
           'runs': len(runs), 'secs': round(sum(r.get('secs', 0) for r in runs), 1), 'known': None}
    if bad:
        first = bad[0]
        out.update(status='ERROR' if any(r['status'] == 'ERROR' for r in bad) else 'FAIL',
                   measured=first.get('measured', ''), expected=first.get('expected', ''), rule=first.get('rule') or case.rule,
                   where=run_label(first), failing=[run_label(r) for r in bad], shot=first.get('shot', ''))
        if first['status'] == 'ERROR' and first.get('trace'):
            out['trace'] = first['trace']
        stacked = next((r['stacks'] for r in bad if r.get('stacks')), None)      # the first failing run that carried the stack of a page error
        if stacked:
            out['stacks'] = stacked
        if case.id in known and out['status'] == 'FAIL':
            out['known'] = known[case.id]
    elif silent:
        first = silent[0]
        out.update(status='NORESP', measured=first.get('measured', ''), expected=first.get('expected', ''), rule=case.rule, where=run_label(first),
                   failing=[run_label(r) for r in silent], shot='', noresp=[{'run': run_label(r), 'worker': r.get('worker'), 'secs': r.get('secs'), 'bound': r.get('bound')} for r in silent])
    elif any(r['status'] == 'PASS' for r in runs):
        out.update(status='PASS', skipped_runs=[run_label(r) for r in runs if r['status'] == 'SKIP'])
        steps = sorted({x for r in runs if r['status'] == 'PASS' for x in r.get('skipped_steps', [])})
        if steps:
            out['skipped_steps'] = steps
        if case.id in known:
            out['note'] = 'known failure fixed: remove it from cases/known_failures.py'
        shots = [r['shot'] for r in runs if r.get('shot')]
        if shots:
            out['shot'] = shots[0]
    else:
        out.update(status='SKIP', reason=runs[0].get('reason', ''))
    touched = sorted({tuple(t) for r in runs for t in r.get('data_touched', [])})      # the data of the workstation, noted by the guard (note mode)
    if touched:
        out['data_touched'] = [list(t) for t in touched[:40]]
    imported = sorted({tuple(t) for r in runs for t in r.get('data_import', [])})      # noted while the case modules were imported (no case owns it: meta.data_guard.import)
    if imported:
        out['data_import'] = [list(t) for t in imported[:40]]
    retried = [f"{run_label(r)}: {r['retried']}" for r in runs if r.get('retried')]
    if retried:
        out['retried'] = retried
    t = {}                                        # seconds per helper over the runs of the case (lib.TIMED, plus context and close)
    for r in runs:
        for k, v in r.get('t', {}).items():
            t[k] = t.get(k, 0) + v
    if t:
        out['t'] = {k: round(v, 1) for k, v in sorted(t.items())}
    traced = {run_label(r): r['asserts'] for r in runs if r.get('asserts')}      # --trace-asserts: the checks of each run, in order (assert_trace.py compares two reports)
    if traced:
        out['asserts'] = traced
    return out


def status_text(r):
    if r['status'] == 'FAIL' and r['known']:
        return f"FAIL (known: {r['known']})"
    if r['status'] == 'PASS' and r.get('note'):
        return f"PASS ({r['note']})"
    return r['status']


def counts(results):
    n = {'pass': 0, 'fail': 0, 'known': 0, 'skip': 0, 'error': 0, 'noresp': 0}
    for r in results:
        if r['status'] == 'PASS':
            n['pass'] += 1
        elif r['status'] == 'SKIP':
            n['skip'] += 1
        elif r['status'] == 'ERROR':
            n['error'] += 1
        elif r['status'] == 'NORESP':
            n['noresp'] += 1
        elif r['known']:
            n['known'] += 1
        else:
            n['fail'] += 1
    return n


# ------------------------------------------------------------------------------------------------------ reports
AREA_NAMES = {'A': 'Frame: layout and chrome', 'B': 'Overlay layer and full screen', 'C': 'Sheet primitive', 'D': 'Maps',
              'E': 'Atmosphere', 'F': 'Fuel', 'G': 'Flightlog and report', 'H': 'Designs', 'I': 'Repository rules (static)',
              'J': 'Journeys (end to end)', 'M': 'Aircraft (Maintenance)',
              'N': 'Missions'}


def md_cell(s):
    return str(s).replace('|', '\\|').replace('\n', ' ')


def write_reports(results, n, header, args, dur, touched=None, tracked=None, replay_of=None, partial=None):
    stamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    jl = journey_lines(touched)
    slow = sorted(results, key=lambda r: -r.get('secs', 0))[:SLOWEST]
    meta = {'date': stamp, 'commit': git_head(), 'selection': header, 'counts': n, 'seconds': round(dur), 'jobs': args.jobs,
            'case_seconds': round(sum(r.get('secs', 0) for r in results)),
            # where the case seconds go (lib.TIMED): the sum per helper over the pass; what is left of case_seconds is the cases' own code and direct page calls
            'time_by_helper': {k: round(sum(r.get('t', {}).get(k, 0) for r in results)) for k in sorted({k for r in results for k in r.get('t', {})})},
            'shots': os.environ.get(lib.SHOTS_ENV) or 'fr', 'trace_asserts': os.environ.get(lib.ASSERT_TRACE_ENV) == '1',
            'slowest': [{'id': r['id'], 'runs': r['runs'], 'secs': r.get('secs', 0)} for r in slow],
            'failed': tracked if tracked is not None else failures_of(results), 'replay_of': replay_of,
            'journeys': None if touched is None else [{'id': j, 'title': journeys.JOURNEYS[j]['title'], 'files': f, 'e2e': journeys.JOURNEYS[j]['e2e']} for j, f in touched.items()],
            'options': {k: v for k, v in vars(args).items() if v not in (None, False, [], '')},
            # a figure of time taken beside another heavy job is declared: who held the other place when this pass took its own, and who holds one now
            'heavy': HL.beside_report(),
            # the network is cut (G1) and, when the guard tells its attempts (G2), a run that tried a real host is an ERROR: false = this pass could not keep G2
            'net_cut': True, 'net_attempts_checked': lib.attempts_known(),
            # the data of the workstation: the mode of the guard and, in note mode, the cases that read or wrote there (kind, path relative to data/, never a content)
            'data_guard': {'mode': args.data_guard, 'roots_found': lib.data_roots_found(), 'touched': {r['id']: r['data_touched'] for r in results if r.get('data_touched')},
                           'import': sorted({tuple(t) for r in results for t in r.get('data_import', [])})}}
    meta['python'] = RJ.require_runtime(RJ.runtime(lib.CHROME))      # a report that does not say its Python is refused (ValueError), never written without
    meta['noreg_only'] = {'played': getattr(args, 'noreg_played', []), 'held': getattr(args, 'noreg_held', []), 'noreg': bool(getattr(args, 'noreg', False))}      # a pass that holds one back is not a complete noreg
    meta['no_answer'] = [{'id': r['id'], **x} for r in results for x in r.get('noresp', [])]      # the runs that got no answer of their worker: apart from the reds, to replay alone
    if partial:      # a pass still going on, or cut: what was played of what was planned (run_journal.py)
        meta['partial'] = partial
    (HERE / 'report.json').write_text(json.dumps({'meta': meta, 'cases': results}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    replay = header.startswith(('Replay of', 'Scope of'))
    L = [f'**{header if replay else "Areas run: " + header}**', '',
         f'**Journeys touched: {"; ".join(l[len("JOURNEY "):] for l in jl) if jl else "not chosen by paths (the combinations that failed)" if replay else "all (full run)"}**', '',
         f'# V3 non-regression report', '',
         f'- date: {stamp}   - commit: `{meta["commit"]}`   - duration: {round(dur)} s'
         + (f'   - **{args.lowered}**' if getattr(args, 'lowered', '') else ''),
         f'- runtime: {RJ.runtime_line(meta["python"])}',
         *([f'- **noreg-only NOT PLAYED: {", ".join(meta["noreg_only"]["held"])} - this pass is not a complete noreg (no tag, no release on it)**'] if meta['noreg_only']['held']
           else [f'- noreg-only played: {", ".join(meta["noreg_only"]["played"])}'] if meta['noreg_only']['played'] else []),
         f'- **pass {n["pass"]} - fail {n["fail"]} - known {n["known"]} - skip {n["skip"]}**' + (f' - error {n["error"]}' if n['error'] else '') + (f' - NO ANSWER {n["noresp"]}' if n['noresp'] else ''), '']
    for a in sorted({r['area'] for r in results}):
        L += [f'## {a}. {AREA_NAMES.get(a, a)}', '', '| Id | Case | Result | Measured vs expected | Screenshot |', '|---|---|---|---|---|']
        for r in [x for x in results if x['area'] == a]:
            detail = ''
            if r['status'] in ('FAIL', 'ERROR', 'NORESP'):
                detail = f"[{r['where']}] measured: {r['measured']} - expected: {r['expected']}"
                if r.get('rule'):
                    detail += f" - rule: {r['rule']}"
                if r.get('stacks'):
                    detail += ' - stack: ' + ' ← '.join(r['stacks'][0]['stack'][:3])
                if len(r['failing']) > 1:
                    detail += f" - failing runs: {', '.join(r['failing'][:8])}" + (' ...' if len(r['failing']) > 8 else '')
            elif r['status'] == 'SKIP':
                detail = r.get('reason', '')
            elif r.get('skipped_runs'):
                detail = 'skipped runs: ' + ', '.join(r['skipped_runs'][:6])
            if r['status'] == 'PASS' and r.get('skipped_steps'):
                detail = (detail + ' - ' if detail else '') + 'skipped steps: ' + ' / '.join(r['skipped_steps'])
            if r.get('retried'):  # each says why: a load failure of the static server, or « replayed after a browser crash »
                detail = (detail + ' - ' if detail else '') + ', '.join(r['retried'][:4])
            L.append(f"| {r['id']} | {md_cell(r['title'])} | {md_cell(status_text(r))} | {md_cell(detail)} | {r.get('shot', '')} |")
        L.append('')
    if meta['no_answer']:
        L += ['## No answer of the worker (replay each ALONE before any verdict)', '', '| Id | Run | Worker pid | Seconds | Bound |', '|---|---|---|---|---|']
        L += [f"| {x['id']} | {x['run']} | {x['worker']} | {x['secs']} | {x['bound']} |" for x in meta['no_answer']] + ['']
    L += [f'## The {len(slow)} slowest cases', '', f'Seconds of the case summed over its runs ({args.jobs} workers, wall time {round(dur)} s, '
          f'{meta["case_seconds"]} s of cases). Their fixed waits go first: wait for a condition, never for a delay.', '',
          '| Id | Case | Runs | Seconds | Per run |', '|---|---|---|---|---|']
    L += [f"| {r['id']} | {md_cell(r['title'])} | {r['runs']} | {r.get('secs', 0)} | {round(r.get('secs', 0) / max(1, r['runs']), 1)} |" for r in slow]
    L.append('')
    (HERE / 'report.md').write_text('\n'.join(L) + '\n', encoding='utf-8')


# ------------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--all', action='store_true', help='every case (the default)')
    ap.add_argument('--changed', nargs='?', const='', default=None, metavar='BASE', help='cases chosen by the files changed since BASE (default origin/v3, plus the working tree)')
    ap.add_argument('--touched', nargs='?', const='', default=None, metavar='BASE', help='--changed BASE plus the smoke base (domains.SMOKE): the pass before a push')
    ap.add_argument('--for', dest='paths', nargs='+', metavar='PATH', help='cases chosen by these paths')
    ap.add_argument('--grep', help='case id, or text of a title or tag (commas for several)')
    ap.add_argument('--designs', help='comma list, e.g. standard,metro')
    ap.add_argument('--widths', help='comma list, e.g. 390,1280')
    ap.add_argument('--langs', help='comma list, e.g. fr,en')
    ap.add_argument('--skip-static', action='store_true', help='leave the static cases out (they have no language and no width: `--langs` never filters them, so a second pass in other languages would play all of them again)')
    ap.add_argument('--failed', nargs='?', const='', default=None, metavar='IDS', help='replay the failed cases of the last report.json, in the combinations (design, width, language, tone) that failed; IDS (commas) limits them')
    ap.add_argument('--failed-scope', nargs='?', const='', default=None, metavar='BASE', help='the full scope of the failed cases: every area and journey they belong to, in the full grid, plus the cases chosen by the files changed since BASE (default origin/v3)')
    ap.add_argument('--noreg', action='store_true', help='this pass is a NOREG (evening, release): it also plays the cases tagged `noreg-only` (long exhaustive sweeps); a pass without it holds them back unless a file of the stack names them (domains.RULES) and says so')
    ap.add_argument('--tag', help='run the cases carrying one of these tags')
    ap.add_argument('--journey', help='the guard cases and the end-to-end case of these journeys (P1..P6, commas), added to --changed / --for if given')
    ap.add_argument('--keep-server', action='store_true', help='leave the static server running and print its address')
    ap.add_argument('--data-guard', choices=('note', 'refuse'), default='refuse', help='the data of the workstation (data/ of the checkout and of the main checkout): `refuse` (default since 30 Dec 2026) makes a run that reads or writes there an ERROR « lecture hors fixture » (the cases of lib.DATA_READERS, which read it by construction, are left out as a SKIP with the file and the reason); `note` (on request) lists them (report.json, last line of the pass) and refuses nothing')
    ap.add_argument('--bundle-check', action='store_true', help='I4 compares apps/aide/docs_bundle.js with a fresh build (only the relay regenerates it, once per train: it is judged in a wide pass, which is the train, and here on demand)')
    ap.add_argument('--wait', action='store_true', help='(kept: waiting is now the rule) a pass waits for the heavy job already running on this computer')
    ap.add_argument('--lock-timeout', type=int, default=HL.DEFAULT_TIMEOUT, metavar='SECONDS', help=f'how long a pass waits for the heavy lock before giving up (exit 3, it does not run anyway); default {HL.DEFAULT_TIMEOUT}, 0: no end')
    ap.add_argument('--no-wait', action='store_true', help='refuse to start (exit 3) instead of waiting when both heavy places of this computer are held')
    ap.add_argument('--measure', action='store_true', help='this pass gives figures of time: it takes BOTH heavy places and nobody runs beside it (a figure taken beside another heavy job says so in report.json: meta.heavy.beside)')
    ap.add_argument('--jobs', type=int, default=DEFAULT_JOBS, help=f'worker processes (default {DEFAULT_JOBS}: a wide pass names its number, at the end of the day; 1 runs in this process)')
    ap.add_argument('--resume', nargs='?', const='', default=None, metavar='JOURNAL', help='continue the pass of the latest journal of tests/v3/runs/ of the SAME head, tracked files and selection (or the file named): the runs that passed are kept, the others are played; --jobs may change')
    ap.add_argument('--list', action='store_true', help='show the areas, the journeys and the cases chosen, and exit (nothing runs)')
    ap.add_argument('--shots', choices=('fr', 'all'), default='fr', help='captures of c.shot: `fr` (default, 24 Dec 2026) writes them in the French runs only (every design and tone), plus always the capture of a failure; `all`: in every language')
    ap.add_argument('--trace-asserts', action='store_true', help='note every check of every run (kind, label, expected, verdict, measured) in report.json and the journal: two passes of the same cases are compared by assert_trace.py (the proof that a rewritten case still checks the same things)')
    git_head()      # read now, before any case runs (see _GIT_HEAD)
    args = ap.parse_args()
    os.environ[lib.SHOTS_ENV] = args.shots                            # the workers inherit both (spawned after this line)
    os.environ[lib.ASSERT_TRACE_ENV] = '1' if args.trace_asserts else '0'
    lib.net_guard()      # the network of this pass is cut before anything is read or imported (G1, 22 Dec 2026); the workers cut theirs (lib.worker_init)
    os.environ[lib.DATA_GUARD_ENV] = args.data_guard      # the workers of the pass read the mode here
    lib.data_guard(args.data_guard)     # the data of the workstation is watched: noted (default) or refused (23 Dec 2026, D297); the workers arm theirs

    # BEFORE the cases are imported (some resolve paths at import): a throw-away profile, inherited by every process of the pass
    profile_guard.isolate(lib.CHROME, TG.ledger_path().parent)
    registry = lib.load_cases()
    from cases.known_failures import KNOWN
    for pb in journeys.check_cases(registry):
        print('JOURNEYS TABLE', pb)
    if args.failed is not None and args.failed_scope is not None:
        raise SystemExit('--failed and --failed-scope are two steps: run them one after the other (PLAN.md section P)')
    replay, prev_date, jobs_override = None, None, None
    if args.failed is not None or args.failed_scope is not None:
        prev, why = previous_report()
        if prev is None:
            print('--failed:' if args.failed is not None else '--failed-scope:', why)
            return 2
        prev_date = prev['meta'].get('date', '?')
        replay = previous_failures(prev)
        if args.failed is not None:
            cases, header, touched, jobs_override = select_failed(args, registry, prev)
        else:
            cases, header, touched, scope_paths = select_scope(args, registry, prev)
        if not replay:
            print(f'nothing failed in the last report ({prev_date}): nothing to replay')
            return 0
    else:
        cases, header, touched = select_cases(args, registry)
    if args.changed is not None:
        lib.TOUCHED = domains.changed_paths(ROOT, args.changed or None)
    elif args.paths:
        lib.TOUCHED = [p.replace('\\', '/') for p in args.paths]
    elif args.failed_scope is not None and scope_paths:
        lib.TOUCHED = scope_paths
    if jobs_override is not None:
        cases, jobs = cases, jobs_override
    else:
        cases, jobs = jobs_for(cases, args)
    if args.list:                                   # no browser needed: areas, journeys, cases
        paths = lib.TOUCHED
        if jobs_override is not None:
            print('Replay: ' + ', '.join(f'{j[0]}[{run_label({"width": j[1], "design": j[2], "lang": j[3], "tone": j[4]})}]' for j in jobs))
        if paths and args.failed_scope is None:
            print('Paths: ' + ', '.join(paths))
            print('Areas: ' + areas_text(domains.select(paths)[0]))
        for l in journey_lines(touched):
            print(l)
        for c in cases:
            n_runs = sum(1 for j in jobs if j[0] == c.id)
            print(f'{c.id:5} {c.title}  [{n_runs} runs]')
        print(f'{len(cases)} case(s); selection: {header}')
        return 0
    problems = lib.preflight(browser=any(not registry[j[0]].static for j in jobs))      # a pass with no browser case needs neither Playwright nor Chromium
    if problems:
        for pb in problems:
            print('PREFLIGHT', pb)
        print('nothing ran: fix the environment above (exit 2)')
        return 2
    if not cases:
        for l in journey_lines(touched):
            print(l)
        print(f'nothing selected ({header})')
        return 0
    for l in journey_lines(touched):                # PLAN.md section O: before the first case
        print(l)

    state = RJ.git_state(ROOT)
    plan_jobs = list(jobs)
    resume_path, kept_runs = None, []
    if args.resume is not None:      # the runs of the journal that passed are kept; the others (red, never played) are played again
        if args.failed is not None or args.failed_scope is not None:
            print('--resume and --failed are two ways to replay: use one')
            return 2
        resume_path, why = RJ.find(state, header, plan_jobs, args.resume or None)
        if resume_path is None:
            print(why)
            return 2
        planned_keys = {tuple(j) for j in plan_jobs}
        kept_runs = [r for k, r in RJ.read(resume_path)[1].items() if r['status'] in ('PASS', 'SKIP') and k in planned_keys]
        played = {RJ.run_key(r) for r in kept_runs}
        jobs = [j for j in jobs if tuple(j) not in played]
        print(f'--resume {resume_path.name}: {len(kept_runs)} runs kept, {len(jobs)} to play')
    # SOG-0922: a WIDE pass needs a departure in course (the first one of a window registers it); exit 3 with the sentence otherwise
    wide = is_wide(args, cases, registry)
    os.environ['SOG_BUNDLE_CHECK'] = '1' if (wide or args.bundle_check) else '0'      # I4: the help bundle is judged in a train (wide pass) or on demand; the workers inherit it
    if wide:
        allowed, why = TG.admit()
        if not allowed:
            print(why)
            return 3
    # any pass that starts a browser takes one of the TWO heavy places of this computer and waits for it (--no-wait: refused, exit 3)
    ok, args.jobs = heavy_slot(any(not registry[j[0]].static for j in jobs), args.jobs, not args.no_wait, args.lock_timeout or None, args.measure)
    if not ok:
        return 3
    t0 = time.time()
    journal = RJ.Journal(state, header, plan_jobs, args.jobs)
    journal.python = RJ.runtime(lib.CHROME)      # the Python (and the Chromium) this pass runs under: in the journal, the state and the report
    print(f'runtime: {RJ.runtime_line(journal.python)}', flush=True)
    journal.played = len(kept_runs)
    journal.start(resume_path, len(kept_runs))
    watch = None
    try:  # seconds per run of each case in the last report: the slowest jobs are given out first
        PREV_SECS.update({c['id']: c.get('secs', 0) / max(1, c.get('runs', 1)) for c in json.loads(REPORT.read_text(encoding='utf-8'))['cases']})
    except (OSError, ValueError, KeyError, TypeError):
        pass
    install_exit_handlers()
    server, base = start_server(parent=not args.keep_server)
    if not args.keep_server:
        atexit.register(stop_server, server)
    else:
        print(f'static server kept running: {base}  (pid {server.pid})')
    all_runs = {}
    for r in kept_runs:
        all_runs.setdefault(r['id'], []).append(r)

    def got(r, quiet=False):      # a run has ended: kept for the report, written to the journal, a red printed at once (`quiet`: after a streak without answer, no line for each)
        with journal.lock:
            all_runs.setdefault(r['id'], []).append(r)
            journal.add(r, quiet=quiet)

    def partial(played, planned):      # the report of what is played so far (every RJ.EVERY runs, and when the pass is cut)
        with journal.lock:
            snap = {k: list(v) for k, v in all_runs.items()}
        part = [aggregate(c, snap[c.id], KNOWN) for c in cases if c.id in snap]
        part.sort(key=lambda r: list(registry).index(r['id']))
        write_reports(part, counts(part), header, args, time.time() - t0, touched, None, prev_date, partial={'played': played, 'planned': planned})
    journal.on_partial = partial
    # the pass SAYS when no run ends for longer than its longest known run (run_journal.Watch, 25 Dec 2026): a state file beside the heavy lock and one sentence here; it kills nothing
    watch = RJ.Watch(journal, RJ.stall_after(PREV_SECS), label=f'run.py {header}'[:120])
    watch.start()
    try:
        static = [j for j in jobs if registry[j[0]].static]
        browser_jobs = [j for j in jobs if not registry[j[0]].static]

        def run_static():
            for j in static:                      # the repository rules need no browser: one after the other, in this process
                journal.begin(j)
                got(lib.run_one(None, base, *j))
        # the static cases (a sixth of the full pass, one after the other) run beside the browser workers, not before them
        st = threading.Thread(target=run_static, daemon=True)
        st.start()
        if browser_jobs and args.jobs > 1:
            n_workers = max(1, min(args.jobs, len(browser_jobs)))
            mp = multiprocessing.get_context('spawn')
            # the longest jobs first (last report's seconds per run): a slow case never starts last, alone
            browser_jobs.sort(key=lambda j: -PREV_SECS.get(j[0], 0))
            hello = mp.SimpleQueue()      # each worker says which run it begins: the bound of the wait for an answer counts from there (run_journal.Bound)
            with mp.Pool(n_workers, initializer=lib.worker_init, initargs=(base, os.getpid(), hello)) as pool:
                # the runs are given out one by one, at most `limit` at a time: after CRASH_LIMIT crashes the limit drops to LOW_JOBS
                done, todo, limit, busy, crashes = queue.Queue(), list(browser_jobs), n_workers, 0, 0
                journal.workers = lambda: [p.pid for p in getattr(pool, '_pool', [])]      # for the state of the pass: who works
                bound = RJ.Bound(RJ.noresp_bound(PREV_SECS), pool_pids=journal.workers, replace=replace_worker)
                journal.bound = bound
                while todo or busy:
                    while todo and busy < limit:
                        j = todo.pop(0)
                        journal.begin(j)
                        bound.dispatch(j)
                        pool.apply_async(lib.worker_run, (j,), callback=done.put,
                                         error_callback=lambda e, j=j: done.put({'id': j[0], 'width': j[1], 'design': j[2], 'lang': j[3], 'tone': j[4],
                                                                                 'status': 'ERROR', 'measured': f'worker failed: {type(e).__name__}: {str(e)[:160]}',
                                                                                 'expected': 'no crash', 'rule': '', 'secs': 0}))
                        busy += 1
                    r = wait_result_bounded(done, hello, bound)
                    if r is None:      # the answer of a run already given up: ignored
                        continue
                    busy -= 1
                    got(r, quiet=bound.said)
                    say = bound.sentence()
                    if say:
                        print(say, flush=True)
                    crashes += 1 if r.get('crashed') else 0
                    if crashes > CRASH_LIMIT and limit > LOW_JOBS:
                        limit = LOW_JOBS
                        args.lowered = f'{crashes} browser crashes: {LOW_JOBS} runs at a time for the last {len(todo) + busy} runs'
                        print(f'  {args.lowered}', flush=True)
                if bound.total:      # a worker was replaced and its run given up for ever: the pool would wait for it, so it is ended (all the runs are accounted)
                    pool.terminate()
                else:
                    pool.close()
                    pool.join()
        st.join()
        if browser_jobs and args.jobs <= 1:  # one worker: in this process, after the static cases (Playwright's sync API)
            lib.worker_init(base)
            try:
                for j in browser_jobs:
                    journal.begin(j)
                    got(lib.worker_run(j))
            finally:
                lib.worker_close()
    except BaseException:      # a pass that is stopped (SIGTERM, Ctrl-C): what was played is in the journal and in a partial report
        partial(journal.played, journal.planned)
        raise
    finally:
        if watch:
            watch.stop()
        if not args.keep_server:
            stop_server(server)

    results = [aggregate(c, all_runs[c.id], KNOWN) for c in cases if c.id in all_runs]
    results.sort(key=lambda r: list(registry).index(r['id']))
    for r in results:
        line = f"{status_text(r):<38} {r['id']:<4} {r['title']}"
        if r['status'] == 'SKIP':
            line += f"  -- {r.get('reason', '')}"
        print(line)
        for st in r.get('skipped_steps', []) if r['status'] == 'PASS' else []:
            print(f'      skipped step: {st}')
        for rt in r.get('retried', []):
            print(f'      {rt}')
        if r['status'] in ('FAIL', 'ERROR', 'NORESP'):
            print(f"      [{r['where']}] measured: {r['measured']}\n      expected: {r['expected']}" + (f"\n      rule: {r['rule']}" if r.get('rule') else '')
                  + (f"\n      failing runs: {', '.join(r['failing'][:6])}" + (' ...' if len(r['failing']) > 6 else '') if len(r['failing']) > 1 else '')
                  + (f"\n      screenshot: {r['shot']}" if r.get('shot') else ''))
            if r['status'] == 'ERROR' and r.get('trace'):
                print('      ' + '\n      '.join(r['trace'].strip().split('\n')[-2:]))
            for st in r.get('stacks', []):
                print(f"      page error: {st['error']}\n        " + '\n        '.join(st['stack']))
    n = counts(results)
    dur = time.time() - t0
    tracked = replay if replay is not None else failures_of(results)       # a replay carries the failures it replays
    write_reports(results, n, header, args, dur, touched, tracked, prev_date)
    HL.note(cases=len(results))      # the counter of the heavy jobs (heavy_lock.py): how many cases this pass played
    print(f"\n{len(results)} case(s): pass {n['pass']}, fail {n['fail']}, known {n['known']}, skip {n['skip']}" + (f", error {n['error']}" if n['error'] else '')
          + (f", NO ANSWER {n['noresp']}" if n['noresp'] else '') + f" in {round(dur)} s  (tests/v3/report.md, report.json)")
    if n['noresp']:
        print('NO ANSWER of a worker (neither FAIL nor PASS): replay each ALONE before any verdict; green alone it does not hold the train, red or without answer again it does: '
              'python tests/v3/run.py --grep ' + ','.join(r['id'] for r in results if r['status'] == 'NORESP') + ' --jobs 1')
    notplayed = sorted({r['id'] for r in results if r['status'] == 'SKIP' and r['id'] in lib.DATA_READERS})
    if notplayed:      # NOT in the known skips: these cases read the real base of the workstation, so what they prove is NOT verified in this pass (30 Dec 2026, the relay)
        print(f"NOT PLAYED, they read the real base of the workstation (data guard refuse, lib.DATA_READERS): {len(notplayed)} case(s): {', '.join(notplayed)}")
    seen = sorted(r['id'] for r in results if r.get('data_touched'))
    imp = sorted({tuple(t) for r in results for t in r.get('data_import', [])})
    if seen or imp:      # the guard sees THIS process only (not the subprocesses, not stat/exists): « at least », never « the cases that read data/ »; the paths are in report.json, meta.data_guard
        print(f"data guard ({args.data_guard}, {lib.data_roots_found()} folder(s) watched): AT LEAST {len(seen)} case(s) went into the data of the workstation" + (f": {', '.join(seen[:30])}" + (f' (+{len(seen) - 30})' if len(seen) > 30 else '') if seen else '')
              + (f"; {len(imp)} access(es) while the case modules were imported" if imp else '') + ' (this process only; a pass without this line does not say that no case reads data/)')
    return 1 if (n['fail'] or n['error'] or n['noresp']) else 0


if __name__ == '__main__':
    # case titles and commit subjects in UTF-8 (→, ✕…): a Windows console or an output redirected in cp1252 no longer crashes
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
