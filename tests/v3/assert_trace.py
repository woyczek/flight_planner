"""Compares the checks of two passes of the same cases: the proof that a rewritten case still checks the same things.

    python tests/v3/assert_trace.py BEFORE AFTER [--ids K1,K2]

BEFORE and AFTER are two `report.json` (or two journals of tests/v3/runs/) written by `run.py --trace-asserts`, the first on
the head before the rewrite, the second after it.  For every case and every run (width / design / language / tone) found in
both, the lists of checks must agree, in order, on the kind of the check, its label, its expected value and its verdict
(lib.Asserts._note).  The measured value is said when it differs, never judged: it may carry a time or a position that moves
by a pixel under load.

Exit 0: every compared run checks the same things.  Exit 1: a difference (printed).  Exit 2: nothing to compare (no trace, or
no case in common).  Standard library only.
"""
import argparse
import json
import sys
from pathlib import Path

KEY = 4          # kind, label, expected, verdict: what must be identical; the fifth field (measured) is only said


def label(r):
    """The run label of run.py (run_label), from a run of a journal."""
    if r['width'] == 0:
        return 'static'
    return f"{r['width']}/{r['design']}/{r['lang']}" + ('/night' if r['tone'] == 'night' else '')


def load(path):
    """{case id: {run label: [checks]}} from a report.json or a journal (.jsonl)."""
    p = Path(path)
    out = {}
    if p.suffix == '.jsonl':
        for line in p.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            if row.get('kind') == 'run' and row['r'].get('asserts'):
                out.setdefault(row['r']['id'], {})[label(row['r'])] = row['r']['asserts']
        return out
    for c in json.loads(p.read_text(encoding='utf-8'))['cases']:
        if c.get('asserts'):
            out[c['id']] = c['asserts']
    return out


def compare(before, after, ids=None):
    """(lines to print, number of runs compared, number of runs that differ)."""
    lines, compared, differ = [], 0, 0
    for cid in sorted(set(before) & set(after) if ids is None else ids):
        b, a = before.get(cid), after.get(cid)
        if b is None or a is None:
            lines.append(f'{cid}: no trace {"before" if b is None else "after"}')
            differ += 1
            continue
        for run in sorted(set(b) | set(a)):
            if run not in b or run not in a:
                lines.append(f'{cid} [{run}]: played {"after only" if run not in b else "before only"}')
                differ += 1
                continue
            compared += 1
            kb, ka = [x[:KEY] for x in b[run]], [x[:KEY] for x in a[run]]
            if kb != ka:
                differ += 1
                i = next((i for i, (x, y) in enumerate(zip(kb, ka)) if x != y), min(len(kb), len(ka)))
                lines.append(f'{cid} [{run}]: {len(kb)} checks before, {len(ka)} after; first difference at #{i + 1}: '
                             f'{kb[i] if i < len(kb) else "-"} -> {ka[i] if i < len(ka) else "-"}')
            else:
                moved = [(x[1], x[4], y[4]) for x, y in zip(b[run], a[run]) if len(x) > KEY and len(y) > KEY and x[4] != y[4]]
                if moved:
                    lines.append(f'{cid} [{run}]: same checks; measured values that moved (said, not judged): '
                                 + '; '.join(f'{w[:40]}: {m0[:30]} -> {m1[:30]}' for w, m0, m1 in moved[:3]))
    return lines, compared, differ


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('before')
    ap.add_argument('after')
    ap.add_argument('--ids', help='the case ids to compare (commas); default: every case traced in both')
    args = ap.parse_args()
    ids = [x.strip() for x in args.ids.split(',') if x.strip()] if args.ids else None
    lines, compared, differ = compare(load(args.before), load(args.after), ids)
    for line in lines:
        print(line)
    print(f'{compared} runs compared, {differ} with a difference')
    if not compared and not differ:
        return 2
    return 1 if differ else 0


if __name__ == '__main__':
    sys.exit(main())
