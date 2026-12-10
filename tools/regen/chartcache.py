"""The launcher's verbs of the chart cache and of the measure of the space of the workstation (SOG-0903, lot 1) — loaded by regen_jobs.load_verbs().

- `base/chartcache` { action: 'status' | 'purge' | 'limit', mio?: 64 to 4096 (with 'limit' only) } (nothing else: 400). 'status' measures the cache (tools/chart_cache.py: `<suite>/.launcher/chartcache/`);
  'purge' removes the copies (that folder only, never data/); 'limit' sets the ceiling in MiB and evicts down to it. Result { ok, action, bytes, count, mio, removed?, freed? }.
- `base/space` {} (READ ONLY: nothing is written, no file is opened): the size of `data/local/` — the local data, the originals of the SIA included — by sub-folder of the first level, counted by
  the size of the entries (links not followed, 200 000 entries and 8 seconds at most: `partial` says it was cut), with the kept charts. Result { ok, local: { bytes, files, partial }, folders: { <name>: bytes } (20 at most),
  charts: { bytes, count, mio } }.
Standard library only."""
import os
import sys
import time

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import chart_cache as CC  # noqa: E402

ACTIONS = ('status', 'purge', 'limit')
MAX_ENTRIES = 200_000
MAX_SECONDS = 8
MAX_FOLDERS = 20


def check_cache(a):
    """Argument check (→ 400 if None): { action, mio? } — mio only with 'limit', an integer in 64 to 4096."""
    if not isinstance(a, dict) or not set(a) <= {'action', 'mio'} or a.get('action') not in ACTIONS:
        return None
    if a['action'] == 'limit':
        m = a.get('mio')
        if set(a) != {'action', 'mio'} or not isinstance(m, int) or isinstance(m, bool) or not CC.LIMIT_MIN <= m <= CC.LIMIT_MAX:
            return None
    elif 'mio' in a:
        return None
    return dict(a)


def run_cache(job, args, ctx):
    action = args['action']
    out = {'ok': True, 'action': action}
    if action == 'purge':
        out.update({'removed': (r := CC.purge())['removed'], 'freed': r['bytes']})
    elif action == 'limit':
        CC.set_limit(args['mio'])
    return {**out, **CC.measure()}


def check_space(a):
    """Argument check: no argument at all."""
    return {} if a == {} or a is None else None


def _walk(top, budget):
    """Sum of the sizes of the files under `top` (links and junctions not followed), cut at the budget { n, t0 }: (bytes, files)."""
    total = files = 0
    stack = [top]
    while stack:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except OSError:
            continue
        with it:
            for e in it:
                budget['n'] += 1
                if budget['n'] > MAX_ENTRIES or time.monotonic() - budget['t0'] > MAX_SECONDS:
                    budget['cut'] = True
                    return total, files
                try:
                    if e.is_symlink() or getattr(e, 'is_junction', lambda: False)():
                        continue
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    elif e.is_file(follow_symlinks=False):
                        total += e.stat(follow_symlinks=False).st_size
                        files += 1
                except OSError:
                    continue
    return total, files


def run_space(job, args, ctx):
    local = os.path.join(ctx['data'], 'local')
    budget = {'n': 0, 't0': time.monotonic(), 'cut': False}
    folders, total, files = {}, 0, 0
    try:
        tops = sorted(os.scandir(local), key=lambda e: e.name)
    except OSError:
        tops = []
    for e in tops:
        try:
            if e.is_symlink() or getattr(e, 'is_junction', lambda: False)() or not e.is_dir(follow_symlinks=False):
                if e.is_file(follow_symlinks=False) and not e.is_symlink():
                    size = e.stat(follow_symlinks=False).st_size
                    total, files = total + size, files + 1
                continue
        except OSError:
            continue
        b, n = _walk(e.path, budget)
        total, files = total + b, files + n
        if len(folders) < MAX_FOLDERS:
            folders[e.name[:60]] = b
        if budget['cut']:
            break
    return {'ok': True, 'local': {'bytes': total, 'files': files, 'partial': budget['cut']}, 'folders': folders, 'charts': CC.measure()}


VERBS = {('base', 'chartcache'): (run_cache, check_cache), ('base', 'space'): (run_space, check_space)}
