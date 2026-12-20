"""The single writer of the state of the charts (20 Dec 2026, AeroDB; design in the notes of the session « écrivain unique », conditions of the security session): what a writer BRINGS is applied to the CURRENT state, under the lock
of `chart_lock`, never a copy taken at the start of a long reading written back at its end (the defect: a chart read by a click while a whole pass was running was erased at the end of the pass).

First step (this file): the manifest of the local sources, for the writer of the clicks (`chart_keep.add`).

    with chart_lock.hold(data):
        ...chart_commit.update_manifest(data, files, read, tool, note)...

`update_manifest` reads the manifest as it is NOW (under the lock), adds the files and the reads that the writer brings (a record it brings replaces the one of the same key: it read that chart after the state it started from)
and writes the whole through `aero_chart_local.write_manifest` (the ONE check of the reader and of the writer, the set-aside of a refused file, the atomic replacement): the bounds, the closed reasons (`busy`, `disk`,
`aside-full`) and the guards are those of that function. A record it does not bring stays as it is. Never held during the reading of a PDF.

The rule of conflict, written once for the writers of this module (the ergonomist, 20 Dec 2026): what comes from the hand of the user (verdicts, calages, relayed tracks) always wins over a reading, and the most recent reading
of a chart wins over the older one; never « the last to write wins » without saying so. A writer that only ADDS (this one) cannot erase what another wrote. For the FILES of the manifest (one per path) the most recent identity wins: of two records of the same path the one with the later `mtime` is kept (a file replaced on the disk and recorded by another writer during a long reading is not
overwritten by the identity the reading started from); equal, the one that is brought.

Standard library and the modules of the family only; imports no reader other than `aero_chart_local` (the manifest functions, which it calls as they are)."""
import chart_lock
import aero_chart_local as L


def update_manifest(data, files, read, tool, note=None):
    """Bring `files` ({ rel: record }) and `read` ({ sha256: record }) to the manifest as it is now. `tool`: the print of the readers of this writer. True when the manifest is as it should be (written, or already the same bytes);
    False when the lock is not ours (`note['why']` = 'busy' | 'disk') or the file could not be written (`note['why']` as `write_manifest` says it). The `stopped` mark of the file stays as it is."""
    note = note if note is not None else {}
    try:
        with chart_lock.hold(data):
            cur = L.read_manifest(data)
            older = bool(cur['read']) and cur['tool'] != tool      # some reads of the file are of older readers: the new ones carry their own print (`tool` of the record), the file keeps its own
            merged = {**cur['read'], **read}
            newer = {rel: v for rel, v in files.items() if rel not in cur['files'] or v['mtime'] >= cur['files'][rel]['mtime']}      # the most recent identity of a path wins
            doc = {'schema': 1, 'tool': cur['tool'] if older else tool, 'files': {**cur['files'], **newer}, 'read': {s: merged[s] for s in sorted(merged)}, **({'stopped': True} if cur.get('stopped') else {})}
            return L.write_manifest(data, doc, note)
    except chart_lock.LockRefused as e:
        note['why'] = e.reason
        return False
