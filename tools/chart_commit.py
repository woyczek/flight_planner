"""The single writer of the state of the charts (20 Dec 2026, AeroDB; design in the notes of the session « écrivain unique », conditions of the security session): what a writer BRINGS is applied to the CURRENT state, under the lock
of `chart_lock`, never a copy taken at the start of a long reading written back at its end (the defect: a chart read by a click while a whole pass was running was erased at the end of the pass).

Two writers go through it:
- `update_manifest`: the writer of the clicks (`chart_keep.add`) brings files and reads to the manifest of the local sources.
- `Batch`: the whole pass (`aero_charts.build`) keeps the state it started from and, at its end, merges its result into the state of NOW (three ways: what it started from, what it derived, what is there now), under the lock.

`update_manifest` reads the manifest as it is NOW (under the lock), adds what the writer brings and writes the whole through `aero_chart_local.write_manifest` (the ONE check of the reader and of the writer, the set-aside of a refused file, the
atomic replacement): the bounds, the closed reasons (`busy`, `disk`, `aside-full`) and the guards are those of that function. A record it does not bring stays as it is. Never held during the reading of a PDF.

The rule of conflict, written once for the writers of this module (the ergonomist, 20 Dec 2026):
- what comes from the hand of the user (verdicts, calages, relayed tracks) always wins over a reading: a page of the chart file that another writer changed since the pass read it (a verdict, a calage) is taken as it is there;
- the most recent reading of a chart wins over the older one: a chart that ANOTHER writer recorded or read again in the manifest after the pass started is taken as that writer left it (the pages and the record), the pass never writes
  over it from the state it started from; the pass removes only what it knows (a record or a page of a chart that appeared during the pass is not its to remove), and only at the end of a COMPLETE pass;
- for the FILES of the manifest (one per path) the most recent identity wins: of two records of the same path the one with the later `mtime`; equal, the one that is brought;
- never « the last to write wins » without saying so: what the pass could not weigh (a chart it did not know) stays.

The written rules held: what it wrote is read again (the chart file byte for byte); a refused file is put aside, never written over; the checkpoints are spaced and give way to a gesture that waits.

Standard library and the modules of the family only."""
import contextlib
import json
import os
import tempfile
import time

import aero_chart_local as L
import aero_charts as A
import chart_lock
import charts_verdict

CHECKPOINT_MIN_S = 20.0      # between two checkpoints of a whole pass: the manifest is written whole each time, a long pass must not hold the lock every few seconds (Sécurisation, condition D1)
CHECKPOINT_WAIT_S = 0.25      # a checkpoint is a convenience: it does not wait for the place, it is skipped (the next one, or the end, writes)
FINISH_TRIES = 6      # the end of a pass waits for the place `FINISH_TRIES` times the wait of the lock: its reads are in memory only, a pass that read for minutes is not given up at the first `busy`


def update_manifest(data, files, read, tool, note=None, stopped=None, wait=None):
    """Bring `files` ({ rel: record }) and `read` ({ sha256: record }) to the manifest as it is now. `tool`: the print of the readers of this writer. `stopped`: True puts the mark of a pass that was stopped (checkpoints); None leaves
    the mark of the file as it is. True when the manifest is as it should be (written, or already the same bytes); False when the lock is not ours (`note['why']` = 'busy' | 'disk') or the file could not be written (`note['why']`
    as `write_manifest` says it)."""
    note = note if note is not None else {}
    try:
        with chart_lock.hold(data, wait=wait):
            cur = L.read_manifest(data)
            older = bool(cur['read']) and cur['tool'] != tool      # some reads of the file are of older readers: the new ones carry their own print (`tool` of the record), the file keeps its own
            merged = {**cur['read'], **read}
            newer = {rel: v for rel, v in files.items() if rel not in cur['files'] or v['mtime'] >= cur['files'][rel]['mtime']}      # the most recent identity of a path wins
            doc = {'schema': 1, 'tool': cur['tool'] if older else tool, 'files': {**cur['files'], **newer}, 'read': {s: merged[s] for s in sorted(merged)}, **({'stopped': True} if stopped or cur.get('stopped') else {})}
            return L.write_manifest(data, doc, note)
    except chart_lock.LockRefused as e:
        note['why'] = e.reason
        return False


def _same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


class Batch:
    """The state a whole pass started from, and its way to write: `checkpoint` (a point of resume), `manifest` (what it keeps when it stops), `finish` (the end: the chart file and the manifest, merged into the state of now)."""

    def __init__(self, data, start):
        self.data = data
        self.files0, self.read0 = dict(start['files']), dict(start['read'])      # what the pass knew when it started
        self.wrote_files, self.wrote_read = {}, {}      # what the pass itself wrote since (its checkpoints): not « changed by another writer »
        self.base = {}      # the chart file as the pass read it, by key: canonical text (a reading that mends an entry in place never changes what it is compared to)
        self.last = -CHECKPOINT_MIN_S

    def previous(self, previous):
        """The chart file as the pass read it (`previous`: the parsed document or None)."""
        self.base = {A.key_of(e): json.dumps(e, sort_keys=True) for e in (previous['pages'] if previous else ())}

    def checkpoint(self, files, read, tool, shield):
        """A point of resume: what was read so far, with the mark `stopped`. Skipped (False) when the last one is younger than CHECKPOINT_MIN_S, when a gesture waits for the place, when the lock is not taken at once."""
        if time.monotonic() - self.last < CHECKPOINT_MIN_S or chart_lock.waiting():
            return False
        self.last = time.monotonic()
        with shield():
            if not update_manifest(self.data, files, read, tool, stopped=True, wait=CHECKPOINT_WAIT_S):
                return False
        self.wrote_files.update(files)
        self.wrote_read.update(read)
        return True

    def _moved(self, cur):
        """What ANOTHER writer recorded or changed in the manifest since the pass started: { rel: record }, { sha256: record }."""
        files = {rel: v for rel, v in cur['files'].items() if not _same(v, self.files0.get(rel)) and not _same(v, self.wrote_files.get(rel))}
        read = {s: r for s, r in cur['read'].items() if not _same(r, self.read0.get(s)) and not _same(r, self.wrote_read.get(s))}
        return files, read

    @staticmethod
    def _merged_manifest(mine, moved_files, moved_read):
        files = dict(mine['files'])
        for rel, v in moved_files.items():
            if rel not in files or v['mtime'] >= files[rel]['mtime']:
                files[rel] = v
        read = {**mine['read'], **moved_read}
        return {**mine, 'files': files, 'read': {s: read[s] for s in sorted(read)}}

    def manifest(self, mine, note=None):
        """What a pass that stops (or whose chart file is held) keeps: the manifest it derived, merged into the one of now. True when written."""
        note = note if note is not None else {}
        try:
            with chart_lock.hold(self.data):
                moved_files, moved_read = self._moved(L.read_manifest(self.data))
                return L.write_manifest(self.data, self._merged_manifest(mine, moved_files, moved_read), note)
        except chart_lock.LockRefused as e:
            note['why'] = e.reason
            return False

    def finish(self, doc, mine, counts, pinfo, cancelled=None, shield=None, listed=None):
        """The end of a pass. `doc`: the chart file it derived (its `pages` may be empty: nothing to list), `mine`: the manifest it derived, `counts` and `pinfo`: its counters of the pages that the bound retires, `listed(sha256)`: is the PDF still listed by this pass (the words of the owner are read again under the lock for the pages it lost). -> (answer, pages): `answer` None when
        everything is written (and `pages` is what the file holds), else the closed answer of the pass (`busy`, `disk`, `aside-full`, `invalid-output`, a stop) with `pages` None."""
        shield = shield or contextlib.nullcontext
        for attempt in range(FINISH_TRIES):
            try:
                with chart_lock.hold(self.data):
                    return self._finish(doc, mine, counts, pinfo, cancelled, shield, listed)
            except chart_lock.LockRefused as e:
                if e.reason != 'busy' or attempt == FINISH_TRIES - 1 or (cancelled is not None and cancelled()):
                    return {'ok': False, 'reason': e.reason}, None
        return {'ok': False, 'reason': 'busy'}, None

    def _finish(self, doc, mine, counts, pinfo, cancelled, shield, listed):
        data = self.data
        folder = os.path.join(data, *A.FOLDER)
        target = os.path.join(folder, A.NAME)
        moved_files, moved_read = self._moved(L.read_manifest(data))
        man = self._merged_manifest(mine, moved_files, moved_read)
        moved = set(moved_read) | {v['sha256'] for v in moved_files.values()}      # the charts that another writer recorded or read again since the pass started
        try:
            theirs = A._previous(folder, {}) if os.path.isdir(folder) else None      # the chart file as it is NOW (a refused one is put aside, as at the start)
        except A.HeldIndex as e:
            self._keep(man)
            return ({'ok': False, 'reason': 'aside-full', 'cause': 'aside-full', 'limit': L.ASIDE_LIMIT} if isinstance(e, L.AsideFull) else {'ok': False, 'reason': 'disk'}), None
        pages = {A.key_of(e): e for e in doc['pages'] if e['sha256'] not in moved}      # of a chart that another writer read again, the pages of that reading
        for e in (theirs['pages'] if theirs else ()):
            key = A.key_of(e)
            if key[0] in moved or key not in self.base or self.base[key] != json.dumps(e, sort_keys=True):      # recorded, read again or changed by another writer since the pass read the file: as it is there
                pages[key] = e
        if listed is not None and theirs:      # the words of the owner as they are NOW (a gesture that came while the pass derived): a page they judge is kept as it was, as the pass did with the words it read at its start
            charts_verdict.keep_judged(data, theirs, pages, listed)
        merged = sorted(pages.values(), key=A.order_of)
        raw = None
        if merged:
            doc = {**doc, 'pages': merged, 'refused': counts.listing()}
            raw = A.serialise(doc)
            while len(raw) > A.MAX_FILE and any(e.get('state') == 'stale' for e in merged):      # the bytes bound commands: the stale pages go first, from the end
                old = [e for e in merged if e.get('state') == 'stale']
                drop = max(1, len(old) // 4)
                counts.add('previous', 'retired-bound', drop)
                gone = {id(e) for e in old[-drop:]}
                merged = [e for e in merged if id(e) not in gone]
                pinfo['kept_stale'] = len(old) - drop
                doc['pages'], doc['refused'] = merged, counts.listing()
                raw = A.serialise(doc)
            try:
                A.parse(raw, cancelled)      # the writer never writes what the reader would refuse
            except A.Cancelled:
                self._keep({**man, 'stopped': True})
                return {'ok': False, 'cancelled': True}, None
            except A.Refused as r:
                return {'ok': False, 'reason': 'invalid-output', 'code': r.code}, None
        os.makedirs(folder, exist_ok=True)
        temp = None
        try:
            with shield():      # the writes of the end of the pass are not cut by a gesture; refused on entry when the place was asked for already (Cancelled)
                note = {}
                if not L.write_manifest(data, man, note):      # the manifest first: a chart file that is missing a page is made again from the reads (`unlisted`), a manifest that is missing a read reads the chart again
                    return {'ok': False, 'reason': note.get('why') or 'disk', **({'cause': 'aside-full', 'limit': L.ASIDE_LIMIT} if note.get('why') == 'aside-full' else {})}, None
                if raw is None:
                    try:
                        if os.path.isfile(target):
                            os.remove(target)      # nothing to list: no file (the derived file only)
                    except OSError:
                        pass
                else:
                    fd, temp = tempfile.mkstemp(prefix='.pages-', suffix='.tmp', dir=folder)
                    with os.fdopen(fd, 'wb') as f:
                        f.write(raw)
                        f.flush()
                        os.fsync(f.fileno())
                    if not A._replace(temp, target, cancelled):
                        return {'ok': False, 'reason': 'busy', 'message': 'the file is held open: the previous one is kept'}, None
                    temp = None
                    if not self._written(target, raw):      # what was written is read again
                        return {'ok': False, 'reason': 'disk'}, None
                L.prune_tracks(data, man['read'])
        except A.Cancelled:
            self._keep({**man, 'stopped': True})      # the reads are kept as at a stop (not under the shield: it would refuse), the chart file is left as it was
            return {'ok': False, 'cancelled': True}, None
        finally:
            try:
                if temp is not None:
                    os.remove(temp)
            except OSError:
                pass
        return None, merged

    @staticmethod
    def _written(target, raw):
        """The file there is an ordinary file of exactly these bytes (read back at most one byte more than they are)."""
        try:
            if A._lstat_file(target, A.MAX_FILE) is None:
                return False
            with open(target, 'rb') as f:
                return f.read(len(raw) + 1) == raw
        except OSError:
            return False

    def _keep(self, man):
        """Inside the lock already: the manifest of a pass that stops, written as it is (merged)."""
        try:
            L.write_manifest(self.data, man)
        except OSError:
            pass
