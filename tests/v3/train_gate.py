"""The gate of the trains (SOG-0922): a WIDE pass of run.py, and a push to v3, need a DEPARTURE in course.

The user, 11 Dec 2026: « Trouves un moyen de figer les choses » ; « s'il n'y a pas eu de train ce matin, c'est parce que j'ai repris
le relais au moins 6 fois ». The gate lives IN the project: nothing touches the configuration of Claude.

  Wide pass      a family (`--grep I`, `--grep K`), more than 20 cases, `--all`, `--changed`, `--touched`, `--for`, `--tag`,
                 `--journey`, `--failed-scope`, or no selector at all.  Free everywhere: a replay of 20 cases at most,
                 `--failed`, `--list`.
  Departure      the first wide pass launched in a WINDOW (12-14 h, 17-19 h, 0-2 h, local time) registers the departure of that
                 slot; a second pass of the same slot is the same departure.  A departure stays in course until the hour of the
                 next slot (12 h → 17 h, 17 h → 0 h, 0 h → 12 h): a morning replay on the pile of midnight passes, a train of
                 midnight that never left cannot leave in the morning.
  Urgent         `python tests/v3/train_gate.py urgent "his words, quoted"`: a departure valid 6 h, with the words of the user
                 written in the register.  Without the words: refused.
  Register       one JSON line per departure (slot, time, head, urgent, words, worktree), OUTSIDE the repository and outside the
                 temporary folder (it survives a restart): %LOCALAPPDATA%\\SOG\\trains.jsonl, or ~/.local/state/sog/trains.jsonl.
  Pre-push       DORMANT: the user does not want the hook, it is never installed (the gate that counts is the departure, the wide pass of
                 run.py); this code only says what such a hook would decide.  A push to v3 that only touches frame/help/recette.json passes; any other push to v3 needs a
                 departure in course (a push does not start one).  The diff is the REAL one of the push: from the head of the remote
                 to the pushed SHA.  When the remote has no such branch yet, or the head of the remote is not known here, or the
                 push deletes the branch, the diff is unknown: it counts as touching everything.  `--no-verify` stays forbidden.

    python tests/v3/train_gate.py status | urgent "words" | install | pre-push <remote> <url> (the hook, the pushed refs on stdin)
"""
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WINDOWS = ((0, 2), (12, 14), (17, 19))         # hours (local time) in which a wide pass starts the departure of the slot
URGENT_HOURS = 6
MIN_WORDS = 8                                  # signs: « the words of the user » are quoted, not « ok »
FREE_PUSH = ('frame/help/recette.json',)       # the only file a push to v3 may touch outside a departure
MARK = '# SOG-0922 train gate'
ZERO = '0' * 40
SHA = re.compile(r'[0-9a-f]{40}')


def ledger_path():
    """The register: outside the repository and outside the temporary folder (SOG_TRAIN_LEDGER for the cases; SOG_TRAIN_LEDGER_DIR: the
    real folder, resolved by profile_guard before a pass moves the profile)."""
    env = os.environ.get('SOG_TRAIN_LEDGER')
    if env:
        return Path(env)
    real = os.environ.get('SOG_TRAIN_LEDGER_DIR')
    if real:
        return Path(real) / 'trains.jsonl'
    base = os.environ.get('LOCALAPPDATA') if os.name == 'nt' else None
    base = Path(base) if base else Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state')
    return base / 'SOG' / 'trains.jsonl'


def window_of(now):
    """The start hour of the window that holds `now`, or None."""
    for a, b in WINDOWS:
        if a <= now.hour < b:
            return a
    return None


def slot_end(now, start):
    """When the departure of the slot that started at `start` o'clock (the day of `now`) stops being in course: the next slot."""
    starts = sorted(a for a, b in WINDOWS)
    nxt = [h for h in starts if h > start]
    day = datetime.datetime(now.year, now.month, now.day)
    return day + datetime.timedelta(hours=nxt[0]) if nxt else day + datetime.timedelta(days=1)


def next_slot_hour(now):
    """The hour of the next window that starts after `now`."""
    starts = sorted(a for a, b in WINDOWS)
    return next((h for h in starts if h > now.hour), starts[0])


def read(ledger=None):
    """The departures of the register: [{kind, slot, at, until, head, words, cwd}] (a line that cannot be read is skipped)."""
    p = Path(ledger) if ledger else ledger_path()
    out = []
    try:
        # errors='replace': a register that is not UTF-8 never crashes the gate (the bad line is skipped); a date WITH a time zone ("Z", "+01:00") is skipped too:
        # compared with the naive `now` it raises TypeError, and one forged line would block every train
        for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                d = json.loads(line)
                if not isinstance(d, dict):
                    continue
                if any(datetime.datetime.fromisoformat(d[k]).tzinfo is not None for k in ('at', 'until')):
                    continue
            except (ValueError, KeyError, TypeError):
                continue
            out.append(d)
    except OSError:
        pass
    return out


def in_course(now, ledger=None):
    """The departure in course at `now` (the latest started), or None."""
    live = [d for d in read(ledger) if datetime.datetime.fromisoformat(d['at']) <= now < datetime.datetime.fromisoformat(d['until'])]
    return max(live, key=lambda d: d['at']) if live else None


def head_of(cwd=None):
    try:
        p = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=str(cwd or ROOT), capture_output=True, text=True, encoding='utf-8')
        return p.stdout.strip() if p.returncode == 0 else ''
    except OSError:
        return ''


def _write(line, ledger=None):
    p = Path(ledger) if ledger else ledger_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + '\n')


def refusal(now):
    return f"Pas de départ en cours : prochain créneau à {next_slot_hour(now)} h. Train en urgence : sur les mots de l'utilisateur."


def admit(now=None, ledger=None, head=None, cwd=None):
    """A WIDE pass asks to run: (True, '') when a departure is in course or when this pass starts the one of its window (registered);
    (False, sentence) otherwise."""
    now = now or datetime.datetime.now()
    if in_course(now, ledger):
        return True, ''
    start = window_of(now)
    if start is None:
        return False, refusal(now)
    _write({'kind': 'slot', 'slot': f'{now:%Y-%m-%d} {start:02d}h', 'at': now.isoformat(timespec='seconds'), 'until': slot_end(now, start).isoformat(timespec='seconds'),
            'head': head if head is not None else head_of(cwd), 'urgent': False, 'words': '', 'cwd': str(cwd or ROOT)}, ledger)
    return True, ''


def urgent(words, now=None, ledger=None, head=None, cwd=None):
    """An urgent train: valid 6 h, the words of the user in the register.  (False, sentence) without the words."""
    now = now or datetime.datetime.now()
    words = ' '.join(str(words or '').split())
    if len(words) < MIN_WORDS:
        return False, "Train en urgence refusé : il faut les mots de l'utilisateur, cités (python tests/v3/train_gate.py urgent \"ses mots\")."
    _write({'kind': 'urgent', 'slot': 'urgent', 'at': now.isoformat(timespec='seconds'), 'until': (now + datetime.timedelta(hours=URGENT_HOURS)).isoformat(timespec='seconds'),
            'head': head if head is not None else head_of(cwd), 'urgent': True, 'words': words, 'cwd': str(cwd or ROOT)}, ledger)
    return True, f'Train en urgence ouvert pour {URGENT_HOURS} h : « {words} »'


def push_changes(remote_sha, local_sha, cwd=None):
    """The files of the REAL diff of a push (from the head of the remote to the pushed SHA), or None when it is unknown (a branch that
    does not exist yet, a deletion, a head of the remote that is not here)."""
    if local_sha == ZERO or remote_sha == ZERO or not (SHA.fullmatch(str(remote_sha)) and SHA.fullmatch(str(local_sha))):
        return None      # an unknown diff counts as touching everything; nothing that is not 40 hexadecimal signs reaches git
    # --no-renames: a rename « tools/x.py → frame/help/recette.json » shows BOTH paths (without it, only the new one)
    p = subprocess.run(['git', 'diff', '--name-only', '--no-renames', remote_sha, local_sha], cwd=str(cwd or ROOT), capture_output=True, text=True, encoding='utf-8')
    return None if p.returncode else [l.strip() for l in p.stdout.splitlines() if l.strip()]


def check_push(lines, now=None, ledger=None, cwd=None, changes=push_changes):
    """The hook: `lines` are those of the stdin of pre-push (local_ref local_sha remote_ref remote_sha).  (True, '') or (False, sentence)."""
    now = now or datetime.datetime.now()
    for line in lines:
        f = line.split()
        if len(f) < 4 or f[2] != 'refs/heads/v3':
            continue
        files = changes(f[3], f[1], cwd)
        if files is not None and all(x in FREE_PUSH for x in files):
            continue
        if not in_course(now, ledger):
            return False, 'Un push vers v3 exige un départ en cours. ' + refusal(now)
    return True, ''


HOOK = """#!/bin/sh
""" + MARK + """ (tests/v3/train_gate.py install): a push to v3 needs a departure in course; --no-verify stays forbidden.
input=$(cat)
printf '%s\\n' "$input" | grep -q ' refs/heads/v3 ' || exit 0
gate="$(git rev-parse --show-toplevel)/tests/v3/train_gate.py"
if [ ! -f "$gate" ]; then
  echo "Verrou des trains : ce dossier n'a pas tests/v3/train_gate.py : rebasez sur v3 avant de pousser vers v3." >&2
  exit 1
fi
py=python; command -v python >/dev/null 2>&1 || py=python3
printf '%s\\n' "$input" | "$py" "$gate" pre-push "$@"
"""


def hooks_dir(cwd=None):
    cwd = str(cwd or ROOT)
    cfg = subprocess.run(['git', 'config', 'core.hooksPath'], cwd=cwd, capture_output=True, text=True, encoding='utf-8').stdout.strip()
    if cfg:
        return Path(cfg) if os.path.isabs(cfg) else Path(cwd) / cfg
    common = subprocess.run(['git', 'rev-parse', '--git-common-dir'], cwd=cwd, capture_output=True, text=True, encoding='utf-8').stdout.strip()
    return (Path(common) if os.path.isabs(common) else Path(cwd) / common) / 'hooks'


def install(cwd=None):
    """Puts the pre-push hook in the common repository, once.  (True, text); never overwrites a hook that is not ours."""
    d = hooks_dir(cwd)
    d.mkdir(parents=True, exist_ok=True)
    f = d / 'pre-push'
    if f.exists() and MARK not in f.read_text(encoding='utf-8', errors='replace'):
        return False, f'{f} exists and is not the gate: not overwritten'
    f.write_text(HOOK, encoding='utf-8', newline='\n')
    try:
        f.chmod(0o755)
    except OSError:
        pass
    return True, f'pre-push placed: {f}'


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    cmd = argv[0] if argv else 'status'
    if cmd == 'urgent':
        ok, text = urgent(argv[1] if len(argv) > 1 else '')
        print(text)
        return 0 if ok else 2
    if cmd == 'install':
        ok, text = install()
        print(text)
        return 0 if ok else 1
    if cmd == 'pre-push':
        ok, text = check_push(sys.stdin.read().splitlines())
        if not ok:
            print(text, file=sys.stderr)
        return 0 if ok else 1
    now = datetime.datetime.now()
    d = in_course(now)
    print(f"Départ en cours : {d['slot']} (jusqu'à {d['until']}, tête {d['head']})" + (f" · urgent : « {d['words']} »" if d['urgent'] else '') if d else refusal(now))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
