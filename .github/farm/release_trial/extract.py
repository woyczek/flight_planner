#!/usr/bin/env python3
"""Build farm, trial of the release workflow: cut ONE script out of a copy of release.yml, byte for byte.

    python .github/farm/release_trial/extract.py <release.yml> <step name> <out.py>

The release workflow (its owner's file, never edited here) runs its controls as Python scripts written inside a step,
between a line ending with <<'PY' and a line holding PY alone. The trial must play THAT text, not a copy typed by
hand: this command finds the step by its exact name, takes the lines between the two marks, removes the indentation
of the block and writes them with LF ends. Refused: no such step or several, no script or several in it, a line of
the script less indented than the block. Standard library only; reads one file, writes one file.
"""
import hashlib, io, sys

INDENT = ' ' * 10           # a script line inside "run: |" of a step of a job
STEP = '      - '           # where a step of a job starts


def cut(text, name):
    lines = text.split('\n')
    heads = [i for i, line in enumerate(lines) if line == STEP + 'name: ' + name]
    if len(heads) != 1:
        raise SystemExit(f'extract: {len(heads)} steps named {name!r}, one expected')
    end = next((i for i in range(heads[0] + 1, len(lines)) if lines[i].startswith(STEP) or
                (lines[i].strip() and not lines[i].startswith(' ' * 6))), len(lines))
    body = lines[heads[0] + 1:end]
    opens = [i for i, line in enumerate(body) if line.endswith("<<'PY'")]
    closes = [i for i, line in enumerate(body) if line == INDENT + 'PY']
    if len(opens) != 1 or len(closes) != 1 or closes[0] <= opens[0]:
        raise SystemExit(f'extract: {len(opens)} script starts and {len(closes)} ends in the step, one of each expected')
    script = body[opens[0] + 1:closes[0]]
    short = [n for n, line in enumerate(script, 1) if line.strip() and not line.startswith(INDENT)]
    if short or not script:
        raise SystemExit(f'extract: empty script, or lines less indented than the block: {short[:5]}')
    return ''.join((line[len(INDENT):] if line.strip() else '') + '\n' for line in script), body[opens[0]].strip()


def main(argv):
    if len(argv) != 3:
        raise SystemExit('extract: usage: <release.yml> <step name> <out.py>')
    source = io.open(argv[0], encoding='utf-8', newline='').read()
    if '\r' in source:
        raise SystemExit('extract: the copy has carriage returns: it is not the blob of the commit')
    script, call = cut(source, argv[1])
    io.open(argv[2], 'w', encoding='utf-8', newline='\n').write(script)
    print(f'extract: {script.count(chr(10))} lines, SHA-256 {hashlib.sha256(script.encode("utf-8")).hexdigest()}')
    print(f'extract: called in release.yml as: {call}')


if __name__ == '__main__':
    main(sys.argv[1:])
