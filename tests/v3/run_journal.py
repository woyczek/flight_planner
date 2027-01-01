"""The journal of a pass of tests/v3/run.py: every RUN (case x width x design x language x tone) is written to a file of its own the moment it ends, so that a pass that is cut
(a timeout, a power cut, a SIGTERM) loses nothing of what it played, a red is seen while the pass goes on, and `--resume` plays only what was not played (Essais, 21 Dec 2026,
on the user's words: « Ils sont passés, on les garde, on ne tue pas le process » and « Si un test en rouge en cours de route, on investigue… on n'attend pas le bout du tunnel »).

The file is `tests/v3/runs/<head, 12 characters>-<date>-<time>.jsonl` (the folder is ignored by git; nothing in it leaves the computer):
  line 1  { "kind": "head", "v": 1, "head": <full SHA>, "dirty": <print of the tracked files changed>, "selection": <what was asked>, "plan": <print of the runs planned>, "planned": n, ... }
  then    { "kind": "run", "t": <seconds since the epoch>, "r": <the result of the run, as run.py aggregates it> }, one per run, written by the main process alone (one writer);
          { "kind": "resume", ... } when a later pass continues the file.
`--resume` takes the latest file of the SAME head, the SAME tracked changes, the SAME selection and the SAME plan; a run whose last line is PASS or SKIP is kept, the others
(FAIL, ERROR, never played) are played again; the report at the end is made from the kept runs and the new ones. Nothing here mixes two heads: a refusal says why, in one sentence.
A failed run is printed at once (`!! FAIL`), measured and expected cut to about 300 characters and with no path of the computer; every 200 runs a line of progress is printed and a
PARTIAL report (report.json, report.md; `meta.partial`) is written.

NO PROGRESS (the ergonomist, 25 Dec 2026, after the pass of 12:00 that froze for five hours at 13:20 and was seen at 18:40): a `Watch` thread of the pass writes its state to
`sog-pass-state.json` in the temp folder (the place of sog-heavy.lock; SOG_PASS_STATE names another file) every STATE_EVERY seconds: how many runs are played, the last run and
when, the runs in flight (the case, since when) and the process numbers of the pass and of its workers.  When no run ends for `stall_after` seconds (STALL_FACTOR times the
longest run known from the last report, with a margin, at least STALL_MIN) the state says « stalled since HH:MM », the pass prints ONE line, and says it again every
STALL_AGAIN seconds.  The Watch only SAYS: it kills nothing, it stops nothing (a pass is never killed by itself; whoever reads the state decides).  A pass that ends removes its file.
`python tests/v3/run_journal.py --state` prints it, in one sentence.

NO ANSWER (the ergonomist, 25 Dec 2026, the decision of the evening): a run that gets no answer from its worker for `noresp_bound` seconds is not waited for any longer.  The pass is NEVER
killed: the worker that holds the run is replaced (its process, and the browser and the driver under it, end; the pool starts a new worker with a fresh browser from bench_browser.launch,
behind the wall of the network), and the run gets a verdict of its own, `NORESP` (« sans réponse »): neither FAIL nor PASS, counted and listed apart in the report with the case, the
worker and the seconds, never mixed with a red of the product.  A run without answer is replayed ALONE before any verdict of a train: green alone, it does not hold the train back
(a red of load); red alone, or without answer again, it holds it like a red.  The bound comes from the durations read (NORESP_FACTOR times the longest run known + NORESP_MARGIN, at least
NORESP_MIN: 900 s on 25 Dec 2026, when the longest of 5 914 runs read was 114 s under four workers).  `NORESP_STREAK` runs in a row without answer: the pass SAYS it once (the browsers
no longer start again) and stops writing a line for each; Essais then decides.  The class `Bound` is the whole logic (a clock and a function that replaces a worker are given to it)."""
import datetime
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / 'runs'
EVERY = 200      # a line of progress and a partial report every EVERY runs
CUT = 300        # the characters of measured / expected on the line of a red
STACK_CUT = 420  # the characters of the first frames of a page error, added to the line of a red
TRACE_CUT = 4000  # the trace kept in the file (a run that is an ERROR)
STALL_MIN = 600      # seconds: the shortest silence that is called « no progress » (a run is a few seconds to three minutes)
STALL_FACTOR = 3     # times the longest run of the last report ...
STALL_MARGIN = 120   # ... plus this margin, in seconds
STALL_AGAIN = 1800   # a pass that stays stalled says it again every half hour
_OPEN = open          # the file opener as it is when this file is loaded: a static case that swaps builtins.open to record the writes of ITS code (K1448) never sees the writes of the journal, which come from this thread at any instant
STATE_EVERY = 30     # seconds between two writes of the state
NORESP_MIN = 900     # seconds: the shortest wait for an answer of a worker (the longest run read: 114 s, under four workers, 25 Dec 2026)
NORESP_FACTOR = 5    # times the longest run of the last report ...
NORESP_MARGIN = 300  # ... plus this margin, in seconds
NORESP_STREAK = 3    # runs in a row without answer: the pass says it, once, and stops writing one line for each
_PATH = re.compile(r"(?:[A-Za-z]:[\\/]|/(?:Users|home)/)[^\s'\"<>|)\]]*")


def scrub(text, n=CUT):
    """`text` with every path of the computer replaced by <path>, cut to n characters (an ellipsis says it)."""
    text = _PATH.sub('<path>', str(text if text is not None else '')).replace('\r', ' ').replace('\n', ' ')
    return text if len(text) <= n else text[:n] + '…'


def run_key(r):
    return (r['id'], r['width'], r['design'], r['lang'], r['tone'])


def label(r):
    if r['width'] == 0:
        return 'static'
    return f"{r['width']}/{r['design']}/{r['lang']}" + ('/night' if r['tone'] == 'night' else '')


def red_line(r):
    """The line printed at once for a run that fails: no path of the computer, measured and expected cut."""
    line = f"!! {r['status']} {r['id']} [{label(r)}] measured: {scrub(r.get('measured'))} | expected: {scrub(r.get('expected'))}"
    if r['status'] == 'ERROR' and r.get('trace'):
        tail = [x.strip() for x in str(r['trace']).strip().split('\n')[-2:]]
        line += ' | ' + scrub(' / '.join(tail))
    if r.get('stacks'):                          # the first frames of the first page error that had a stack: where the error came from
        line += ' | stack: ' + scrub(' / '.join(r['stacks'][0]['stack']), STACK_CUT)
    return line


def git_state(root):
    """(full SHA of HEAD, a short print of the tracked files that differ from it): the state a result belongs to."""
    def git(*a):
        p = subprocess.run(['git', *a], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
        return p.stdout if p.returncode == 0 else ''
    return git('rev-parse', 'HEAD').strip(), hashlib.sha256(git('diff', 'HEAD').encode('utf-8', 'replace')).hexdigest()[:12]


def plan_print(jobs):
    return hashlib.sha256(json.dumps(sorted([list(j) for j in jobs]), separators=(',', ':')).encode('utf-8')).hexdigest()[:12]


def read(path):
    """(head line | None, { run key: result of its last line }) of a journal; a line that is not whole (the pass was cut in it) is ignored."""
    head, runs = None, {}
    try:
        text = Path(path).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None, {}
    for raw in text.split('\n'):
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        if row.get('kind') == 'head' and head is None:
            head = row
        elif row.get('kind') == 'run' and isinstance(row.get('r'), dict):
            try:
                runs[run_key(row['r'])] = row['r']
            except KeyError:
                continue
    return head, runs


def find(state, header, jobs, explicit=None, folder=None):
    """(path, why): the journal to continue, or (None, the sentence that says why there is none). `explicit`: a file named by the caller (checked the same way)."""
    folder = Path(folder or RUNS)
    files = [Path(explicit)] if explicit else sorted(folder.glob('*.jsonl'), reverse=True)
    why = 'no journal of a pass in tests/v3/runs/ to continue'
    plan = plan_print(jobs)
    for f in files:
        head, _runs = read(f)
        if head is None:
            why = f'{f.name}: not a journal of a pass'
            continue
        if head.get('head') != state[0]:
            why = f'--resume: the journal {f.name} is of another head ({str(head.get("head"))[:10]}, this one is {state[0][:10]}): nothing is mixed'
            continue
        if head.get('dirty') != state[1]:
            why = f'--resume: tracked files have changed since the journal {f.name} was begun: nothing is mixed'
            continue
        if head.get('selection') != header or head.get('plan') != plan:
            why = f'--resume: the selection is not the one of the journal {f.name} ({head.get("selection")!s:.80}): give the same options'
            continue
        return f, ''
    return None, why


class Journal:
    """The writer of the journal of one pass (one instance, in the main process; `lock` also guards what the caller keeps beside it)."""

    def __init__(self, state, header, jobs, jobs_n, kept=0, folder=None):
        self.folder = Path(folder or RUNS)
        self.state, self.header, self.plan = state, header, plan_print(jobs)
        self.planned = len(jobs) + kept       # the runs of the plan: the ones kept from an earlier journal and the ones to play
        self.played, self.reds = kept, 0
        self.jobs_n = jobs_n
        self.lock = threading.RLock()
        self.path = None
        self.started = time.time()
        self.on_partial = None                # called (played, planned) every EVERY runs: the caller writes a partial report
        self.last = self.started              # when the last run ended (the Watch reads it)
        self.last_run = None                  # the key of the last run that ended
        self.flight = {}                      # the runs given out and not ended: { run key: when }
        self.workers = lambda: []             # the process numbers of the workers of the pool (run.py sets it)
        self.bound = None                     # the Bound of the pool (run.py sets it): the runs given up
        self.python = runtime()               # what this pass runs under (run.py gives the Chromium too): written in the head row and in the resume row
        self._broken = False

    def _write(self, row):
        if self._broken or self.path is None:
            return
        try:
            with _OPEN(self.path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(row, ensure_ascii=False, default=str, separators=(',', ':')) + '\n')
        except OSError:
            self._broken = True
            print('journal: the file cannot be written: this pass goes on without it', flush=True)

    def start(self, resume_path=None, skipped=0):
        """Opens the file: a new one, or `resume_path` continued."""
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
        if resume_path is not None:
            self.path = Path(resume_path)
            try:      # a pass cut in the middle of a line leaves it half written: the continuation begins on a line of its own, never glued to it
                with _OPEN(self.path, 'rb+') as f:
                    f.seek(0, 2)
                    if f.tell() and (f.seek(-1, 2) or f.read(1)) != b'\n':
                        f.write(b'\n')
            except OSError:
                pass
            self._write({'kind': 'resume', 'at': stamp, 'jobs': self.jobs_n, 'kept': skipped, 'python': self.python})
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / f'{self.state[0][:12]}-{stamp}.jsonl'
        self._write({'kind': 'head', 'v': 1, 'head': self.state[0], 'dirty': self.state[1], 'selection': self.header, 'plan': self.plan, 'planned': self.planned,
                     'jobs': self.jobs_n, 'at': stamp, 'python': self.python})

    def begin(self, job):
        """A run is given out (to a worker, or begun in this process): the state can say what is in flight."""
        with self.lock:
            self.flight[tuple(job)] = time.time()

    def add(self, r, quiet=False):
        """One run has ended: written, a red printed at once (`quiet`: not, after a streak of runs without answer), the progress every EVERY runs."""
        with self.lock:
            self.last = time.time()
            try:
                self.last_run = run_key(r)
                self.flight.pop(self.last_run, None)
            except KeyError:
                pass
            row = dict(r)
            if row.get('trace'):
                row['trace'] = str(row['trace'])[-TRACE_CUT:]
            self._write({'kind': 'run', 't': round(time.time(), 1), 'r': row})
            self.played += 1
            if r['status'] in ('FAIL', 'ERROR', 'NORESP'):
                self.reds += 1
                if not quiet:
                    print(red_line(r), flush=True)
            if self.played % EVERY == 0:
                print(self.progress(), flush=True)
                if self.on_partial:
                    self.on_partial(self.played, self.planned)

    def progress(self):
        return f'{self.played}/{self.planned} runs · {self.reds} FAIL · {round((time.time() - self.started) / 60)} min'


def runtime(chrome=None):
    """What the pass runs under, in one small dict: the exact version of Python (`platform.python_version()`, e.g. 3.14.7), its interpreter and the version of the playwright package,
    and the Chromium the bench drives (`chrome`: its path, from lib.CHROME; the build is named by its folder).  Written in the journal, in the state, in report.json and in report.md:
    a pass that does not say under which Python it ran proves nothing on the Python of a package (the ergonomist, 25 Dec 2026)."""
    try:
        from importlib import metadata
        pw = metadata.version('playwright')
    except Exception:
        pw = ''
    return {'version': platform.python_version(), 'implementation': platform.python_implementation(), 'executable': sys.executable, 'playwright': pw, 'chrome': str(chrome or '')}


def require_runtime(py):
    """The Python of a report: refused (ValueError) when it is missing, empty or not a version (MAJOR.MINOR.PATCH...)."""
    v = (py or {}).get('version') if isinstance(py, dict) else None
    if not isinstance(v, str) or not re.match(r'^\d+\.\d+\.\d+', v):
        raise ValueError('a report of a pass must say under which Python it ran (meta.python.version: MAJOR.MINOR.PATCH)')
    return py


def runtime_line(py):
    """The line of the report (and of the start of the pass): Python 3.14.7 (CPython, <path>), playwright 1.x, chrome <path>."""
    py = require_runtime(py)
    return (f"python {py['version']} ({py.get('implementation', '')}, {py.get('executable', '')})"
            + (f", playwright {py['playwright']}" if py.get('playwright') else '') + (f", chrome {py['chrome']}" if py.get('chrome') else ''))


def state_path():
    return Path(os.environ.get('SOG_PASS_STATE') or Path(tempfile.gettempdir()) / 'sog-pass-state.json')


def stall_after(prev_secs):
    """Seconds without a run ended after which the pass is said to have no progress: from the longest run known (`prev_secs`: the seconds per run of the last report)."""
    longest = max([float(v) for v in (prev_secs or {}).values()] or [0.0])
    return max(STALL_MIN, int(STALL_FACTOR * longest + STALL_MARGIN))


def _hm(t):
    return time.strftime('%H:%M', time.localtime(t))


class Watch:
    """Says, never acts: the state of a pass in a file, and the sentence « no progress since … » when no run ends for `after` seconds.  `clock` and `path` can be given (a case
    that proves it on a frozen pass); `out` is where the sentence is printed.  `step(now)` is one look; `start()` makes a thread that looks every few seconds."""

    def __init__(self, journal, after, label='', path=None, clock=time.time, out=lambda text: print(text, flush=True), pid=None):
        self.j, self.after, self.label = journal, after, label
        self.path, self.clock, self.out = Path(path) if path else state_path(), clock, out
        self.pid = pid if pid is not None else os.getpid()
        self.stalled_since = None      # when the silence began (the last run ended, or the pass began)
        self.said = None               # when it was said last
        self.wrote = None
        self._stop = threading.Event()
        self._thread = None

    def state(self, now):
        j = self.j
        with j.lock:
            flight = [{'run': list(k), 'since': round(t)} for k, t in sorted(j.flight.items(), key=lambda kv: kv[1])]
            last_run, last, played, planned, reds = j.last_run, j.last, j.played, j.planned, j.reds
        idle = now - last
        return {'v': 1, 'pid': self.pid, 'workers': list(j.workers() or []), 'label': self.label, 'cwd': str(Path.cwd()), 'journal': str(j.path or ''),
                'played': played, 'planned': planned, 'reds': reds, 'last_run': list(last_run) if last_run else None, 'last_run_at': round(last),
                'idle_seconds': round(idle), 'stall_after': self.after, 'stalled': idle > self.after, 'stalled_since': round(last) if idle > self.after else None,
                'in_flight': flight, 'no_answer': j.bound.total if j.bound else 0, 'python': j.python, 'updated_at': round(now)}

    def sentence(self, st):
        runs = ', '.join('/'.join(str(x) for x in f['run'][:4]) for f in st['in_flight'][:6]) or 'none given out'
        return (f"NO PROGRESS since {_hm(st['stalled_since'])} ({round(st['idle_seconds'] / 60)} min, the longest run known is under {round(st['stall_after'] / 60)} min): "
                f"{st['played']}/{st['planned']} runs played; in flight: {runs}; pass pid {st['pid']}, workers {st['workers']}.  Nothing is killed: whoever reads this decides.")

    def step(self, now=None):
        """One look: the state is written; the sentence is printed the first time a silence is long enough, then every STALL_AGAIN seconds.  Returns the state."""
        now = self.clock() if now is None else now
        st = self.state(now)
        if st['stalled']:
            if self.said is None or now - self.said >= STALL_AGAIN:
                st['say'] = self.sentence(st)
                self.said = now
                self.out(st['say'])
            elif self.stalled_since == st['stalled_since']:
                st['say'] = self.sentence(st)
            self.stalled_since = st['stalled_since']
        else:
            self.stalled_since, self.said = None, None
        self.write(st)
        return st

    def write(self, st):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(self.path.name + f'.{self.pid}.tmp')
            tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding='utf-8')
            os.replace(tmp, self.path)
            self.wrote = True
        except OSError:
            self.wrote = False      # a state that cannot be written must not stop a pass

    def start(self):
        def loop():
            while not self._stop.wait(STATE_EVERY):
                try:
                    self.step()
                except Exception:      # the watch never stops a pass
                    pass
        self.step()
        self._thread = threading.Thread(target=loop, daemon=True, name='pass-watch')
        self._thread.start()

    def stop(self):
        """The pass ends: the thread stops and the state of THIS pass is removed (another pass's file is never touched)."""
        self._stop.set()
        try:
            cur = json.loads(self.path.read_text(encoding='utf-8'))
            if cur.get('pid') == self.pid:
                self.path.unlink()
        except (OSError, ValueError):
            pass


def say_state(path=None, now=None):
    """The state of the pass on this computer, in one sentence (or why there is none)."""
    p = Path(path) if path else state_path()
    try:
        st = json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return 'no pass of tests/v3/run.py is running (no state file)'
    now = time.time() if now is None else now
    age = now - st.get('updated_at', 0)
    if age > 3 * STATE_EVERY + 30:
        return f"the state file is {round(age / 60)} min old (written {_hm(st.get('updated_at', 0))}): the pass pid {st.get('pid')} has ended or its watch is stopped"
    if st.get('stalled'):
        return Watch(Journal(('', ''), '', [], 1), st['stall_after']).sentence(st)
    return (f"progressing: {st.get('played')}/{st.get('planned')} runs, last run ended {_hm(st.get('last_run_at', 0))} ({st.get('idle_seconds')} s ago), "
            f"{len(st.get('in_flight', []))} in flight, pass pid {st.get('pid')}")




def noresp_bound(prev_secs, longest_read=0.0):
    """Seconds a worker may take for ONE run before the run is given up: from the longest run known (`prev_secs`: seconds per run of the last report; `longest_read`: the longest run read in a journal)."""
    longest = max([float(v) for v in (prev_secs or {}).values()] + [float(longest_read or 0)] or [0.0])
    return max(NORESP_MIN, int(NORESP_FACTOR * longest + NORESP_MARGIN))


class Bound:
    """The runs given to the workers of a pool, and the wait for each: a run that has no answer for `bound` seconds gets the verdict NORESP and its worker is replaced (never the pass).
    `pool_pids()` says which processes are workers of THIS pool; `replace(pid)` ends one of them (the pool starts another); `clock` is time.time or a frozen one."""

    def __init__(self, bound, pool_pids=lambda: [], replace=lambda pid: None, clock=time.time):
        self.bound, self.pool_pids, self.replace, self.clock = bound, pool_pids, replace, clock
        self.sent, self.started, self.declared = {}, {}, {}      # job -> when given out; job -> (worker pid, when it began); job -> the verdict
        self.streak, self.said, self.total = 0, False, 0

    def dispatch(self, job):
        self.sent[tuple(job)] = self.clock()

    def hello(self, job, pid, when=None):
        """The worker says it begins this run (its process number): the bound counts from here."""
        if tuple(job) in self.sent:
            self.started[tuple(job)] = (pid, when if when is not None else self.clock())

    def accept(self, r):
        """True when the result `r` of a worker is to be used; False for a run already given up (its worker answered late: ignored, never mixed)."""
        key = run_key(r)
        if key in self.declared:
            return False
        self.sent.pop(key, None)
        self.started.pop(key, None)
        self.streak = 0
        return True

    def expire(self, now=None):
        """The runs without answer for longer than the bound, as verdicts (the worker of each is replaced, once, and only if it is a worker of this pool)."""
        now = self.clock() if now is None else now
        out = []
        for job, given in list(self.sent.items()):
            pid, since = self.started.get(job, (None, given))
            waited = now - since
            if waited <= self.bound:
                continue
            gone = False
            if pid is not None and pid in set(self.pool_pids()):
                try:
                    self.replace(pid)
                    gone = True
                except Exception:      # a worker that cannot be ended leaves the run given up all the same
                    gone = False
            v = {'id': job[0], 'width': job[1], 'design': job[2], 'lang': job[3], 'tone': job[4], 'status': 'NORESP', 'noresp': True, 'worker': pid, 'bound': self.bound,
                 'secs': round(waited, 1), 'rule': '', 'expected': f'an answer of the worker within {self.bound} s',
                 'measured': f"no answer of the worker (pid {pid}) for {round(waited)} s" + (': the worker is replaced by a new one, with a fresh browser' if gone else ': the worker could not be replaced')
                 if pid is not None else f'the run was never begun by a worker in {round(waited)} s'}
            self.sent.pop(job, None)
            self.started.pop(job, None)
            self.declared[job] = v
            self.streak += 1
            self.total += 1
            out.append(v)
        return out

    def sentence(self):
        """Once, when NORESP_STREAK runs in a row have no answer: the browsers no longer start again; the pass goes on, silent on each one."""
        if self.streak >= NORESP_STREAK and not self.said:
            self.said = True
            return (f'NO ANSWER of {self.streak} runs in a row (each waited {self.bound} s): the workers no longer answer, a new browser does not start again; '
                    'the pass goes on and writes no line for each of the next ones.  Nothing is killed: Essais decides.')
        return ''


def _probe_hang():
    """A worker that never answers (the proof of Bound with a REAL pool, tests/v3/cases/repo.py I148)."""
    time.sleep(3600)


def _probe_pid():
    return os.getpid()


if __name__ == '__main__':
    if '--state' in sys.argv[1:]:
        print(say_state())
    else:
        print('python tests/v3/run_journal.py --state   # says whether the pass on this computer progresses')
