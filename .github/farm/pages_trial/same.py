#!/usr/bin/env python3
"""Build farm, trial of the token of pages.yml: the trial plays the TEXT of pages.yml, not a copy typed by hand.

    python3 -I .github/farm/pages_trial/same.py <pages.yml> <pages_token_trial.yml> <out folder>

pages.yml is its owner's file and is never edited here. The trial workflow cannot call its steps, so this command
 - checks that the two checkouts of pages.yml are, line for line, the first two steps of the trial;
 - checks that the two lines which make the encoded form of the token and mask it in the log, and the two lines
   which give it to `git lfs pull` through three variables, are the same in both files, and that the trial adds
   `--include` to the command and nothing else;
 - cuts the control step of pages.yml (« Aucun jeton dans la configuration git… ») out of it, byte for byte, into
   <out folder>/control.sh, and writes control_kept.sh, the same text with ONE change: the folders it reads.
A pages.yml that moved under one of these is refused, and the trial is then read again by a person.
Standard library only; reads two files, writes two files; prints no value of any configuration.
"""
import hashlib, io, os, sys

CHECKOUTS = '''      - name: V2 (develop), sans ses images
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        env:
          GIT_LFS_SKIP_SMUDGE: '1'
        with:
          ref: develop
          path: v2
          persist-credentials: false
      - name: V3 (v3), sans ses images
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        env:
          GIT_LFS_SKIP_SMUDGE: '1'
        with:
          ref: v3
          path: v3
          persist-credentials: false
'''
# the two lines that give the token, then the command: as pages.yml writes them, and as the trial must
GIVEN = ['''GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0='http.https://github.com/.extraheader' \\''',
         '''GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $BASIC" \\''']
PULL_PAGES = 'git -C "$1" lfs pull'
PULL_TRIAL = 'git -C v3 lfs pull --include="$IMAGE_TAKEN"'
# the encoded form of the token, made once and masked in the log before anything can print it
MASKED = ['''BASIC=$(printf 'x-access-token:%s' "$LFS_TOKEN" | base64 -w 0)''', '''echo "::add-mask::$BASIC"''']
TOKEN_ENV = '          LFS_TOKEN: ${{ github.token }}'
CONTROL = '      - name: Aucun jeton dans la configuration git avant la construction'
FOLDERS, KEPT = '          for d in v2 v3; do\n', '          for d in kept; do\n'


def refuse(why):
    raise SystemExit('same: ' + why)


def after(lines, wanted, what):
    """The index after the ONE place where the stripped lines `wanted` follow each other."""
    bare = [line.strip() for line in lines]
    found = [i for i in range(len(bare)) if bare[i:i + len(wanted)] == wanted]
    if len(found) != 1:
        refuse(f'{what}: found {len(found)} times, 1 expected')
    return found[0] + len(wanted)


def control(pages):
    """The text of the `run: |` block of the control step, as its lines stand in pages.yml."""
    lines = pages.split('\n')
    at = [i for i, line in enumerate(lines) if line.startswith(CONTROL)]
    if len(at) != 1 or lines[at[0] + 1] != '        run: |':
        refuse('the control step of pages.yml is not found once, followed by « run: | »')
    block = []
    for line in lines[at[0] + 2:]:
        if line.strip() and not line.startswith('          '):
            break
        block.append(line)
    while block and not block[-1].strip():
        block.pop()
    if not block:
        refuse('the control step of pages.yml is empty')
    return '\n'.join(block) + '\n'


def main(argv):
    if len(argv) != 3:
        refuse('usage: <pages.yml> <pages_token_trial.yml> <out folder>')
    pages, trial = (io.open(p, encoding='utf-8', newline='').read() for p in argv[:2])
    for name, text in (('pages.yml', pages), ('the trial', trial)):
        if '\r' in text:
            refuse(f'{name} has carriage returns: it is not the blob of the commit')
    if pages.count(CHECKOUTS) != 1:
        refuse('the two checkouts of pages.yml are not the text written here')
    if trial.count('    steps:\n' + CHECKOUTS) != 1:
        refuse('the first two steps of the trial are not the two checkouts of pages.yml')
    for name, text in (('pages.yml', pages), ('the trial', trial)):
        after(text.split('\n'), MASKED, f'{name}, the two lines that make and mask the encoded form')
    rows = pages.split('\n')
    if rows[after(rows, GIVEN, 'pages.yml, the two lines that give the token')].strip() != PULL_PAGES:
        refuse('pages.yml: the command that follows the two lines is not « git -C "$1" lfs pull »')
    rows = trial.split('\n')
    if rows[after(rows, GIVEN, 'the trial, the two lines that give the token')].strip() != PULL_TRIAL:
        refuse('the trial: the command that follows the two lines is not the pull of ONE image')
    if pages.count(TOKEN_ENV) != 1 or trial.count(TOKEN_ENV) != 1:
        refuse('LFS_TOKEN is not given once, by the same line, in each file')
    if trial.count('github.token') != 1 or '${{ secrets' in trial or 'secrets: inherit' in trial:
        refuse('the trial reads the token of the run more than once, or names a secret')
    text = control(pages)
    if text.count(FOLDERS) != 1:
        refuse('the control of pages.yml does not read « v2 v3 » once')
    out = argv[2]
    for name, body in (('control.sh', text), ('control_kept.sh', text.replace(FOLDERS, KEPT))):
        io.open(os.path.join(out, name), 'w', encoding='utf-8', newline='\n').write(body)
    print(f'same: the two checkouts, the mask and the two lines of the token are those of pages.yml; its control, {text.count(chr(10))} lines, '
          f'SHA-256 {hashlib.sha256(text.encode("utf-8")).hexdigest()}, cut into control.sh')


if __name__ == '__main__':
    main(sys.argv[1:])
