"""Area I - repository rules (PLAN.md section I; CLAUDE.md "Avant chaque commit").  Static: no browser.

Rules covered
  * I1 no `?v=<stamp>` other than `?v=0` in tracked html / js / css (`apps/aide/docs_bundle.js` is left out: it is the
    help text, which talks about stamps);
  * I2 no conflict marker in tracked files;
  * I3 every translation row (`key: ['fr', 'en', 'de', 'es']`, `L('fr', 'en', 'de', 'es')`) of the modules and the frame has
    four entries;
  * I4 the help bundle and the help manuals are fresh (a generated file is regenerated in a temporary copy and compared);
  * I5 the sources are formatted (`tools/format_sources.py --check`; scope: frame/ and modules/, or the touched files);
  * I6 each documented module has its SPEC / INTEGRATION / DECISIONS, and the frame its three
    (`modules/hello`, the plain example the frame documents as never changed, is exempt);
  * I7 the CHANGELOG has `## [Unreleased]` with a `### V3` heading in it;
  * I8 the launcher's jobs (regen); I9 the data synchronisation: a git warning is never read as a path, a pending merge
    is concluded or cancelled, a launcher commit checks it first;
  * I76 the generated prompts (aircraft profile, missions) are what their source documents give (built in a temporary
    copy), and the compatibility file `repository_tree` at the root announces the release of `config/repository_tree`.

Cases: I1 I2 I3 I4 I5 I6 I7 I8 I9 I76.
"""
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from lib import Fail, Skip, case

STRING = r"""(?:'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`)"""


@case('I1', 'Neutral fingerprints', 'I', static=True, rule='CLAUDE.md before commit 2: references stay at ?v=0')
def i1(c):
    # excluded: the generated docs bundle and the third-party jsPDF (minified code holds the ternary `?v=v` in its text, not a stamp)
    rc, out, err = c.git('grep', '-nP', r'\?v=(?!0(?![0-9A-Za-z]))[0-9A-Za-z]+', '--', '*.html', '*.js', '*.css', ':!apps/aide/docs_bundle.js', ':!apps/cpco/jspdf.umd.min.js')
    if rc not in (0, 1):
        raise Fail(f'git grep failed: {err.strip()[:200]}', 'git grep runs')
    hits = [l for l in out.splitlines() if l]
    c.ok(not hits, f'{len(hits)} reference(s) with a stamp, first: {hits[0][:160] if hits else ""}', 'only ?v=0 in html, js and css')


@case('I2', 'No conflict markers', 'I', static=True, rule='CLAUDE.md before commit 5')
def i2(c):
    # the middle line of the diff3 style (seven vertical bars) too: a conflict resolved by dropping the two outer markers leaves it
    rc, out, err = c.git('grep', '-l', '-E', r'^(<<<<<<<|\|{7}|>>>>>>>) ')
    if rc not in (0, 1):
        raise Fail(f'git grep failed: {err.strip()[:200]}', 'git grep runs')
    c.ok(rc == 1 and not out.strip(), f'conflict markers in: {out.split()[:5]}', r'git grep -l -E "^(<<<<<<<|\|{7}|>>>>>>>) " is empty')


def translation_rows(path):
    """(line, entries) of every translation row of a source file whose entries are not four."""
    src = Path(path).read_text(encoding='utf-8')
    rows = []
    for is_call, rx in ((False, re.compile(r'[:(=?]\s*\[\s*((?:' + STRING + r'\s*(?:,\s*)?)+)\]', re.S)),
                        (True, re.compile(r'\bL\(\s*((?:' + STRING + r'\s*(?:,\s*)?)+)\)', re.S))):      # SOG-0920 (Sécurisation): `\s*,?\s*` blocked (26 strings without a comma behind an unclosed bracket took 11 s)
        for m in rx.finditer(src):
            if re.search(r'\bL4?\(\s*$', src[max(0, m.start() - 8):m.start() + 1]) and src[m.start()] == '(':
                continue                           # the first list of L4([..], [..], [..], [..]): a list of steps per language
            els = re.findall(STRING, m.group(1))
            if len(els) < 2 or len(els) == 4:
                continue
            # a translation row holds phrases; code lists (paths, ids, units) and a language-neutral L('kg', 'kg') are not rows
            phrase = any(re.search(r'\s', e[1:-1]) or re.search(r'[À-ÿ]', e) for e in els)
            pathy = any('/' in e or '.js' in e for e in els)
            if (is_call or phrase) and not pathy and len(set(els)) > 1:
                rows.append((src.count('\n', 0, m.start()) + 1, [e[:28] for e in els]))
    return rows


@case('I3', 'Four languages', 'I', static=True, rule='CLAUDE.md conventions: interface in four languages (fr, en, de, es)')
def i3(c):
    files = sorted(set(glob.glob(str(c.root / 'modules/*/module.js')) + glob.glob(str(c.root / 'modules/*/meta.js')) + glob.glob(str(c.root / 'modules/*/texts.js'))
                       + glob.glob(str(c.root / 'modules/*/vocab.js')) + [str(c.root / 'frame/app.js')]
                       + glob.glob(str(c.root / 'frame/settings/*.js')) + glob.glob(str(c.root / 'frame/help/*.js'))))
    bad = []
    empty = []
    for f in files:
        for line, els in translation_rows(f):
            bad.append(f'{os.path.relpath(f, c.root)}:{line} has {len(els)} entries {els[:3]}')
        src = Path(f).read_text(encoding='utf-8')
        for m in re.finditer(r"\b[\w$]+\s*:\s*\[\s*((?:" + STRING + r"\s*,?\s*){4})\]", src):
            els = re.findall(STRING, m.group(1))
            if any(e[1:-1] == '' for e in els) and any(re.search(r'\s', e[1:-1]) for e in els):
                empty.append(f'{os.path.relpath(f, c.root)}:{src.count(chr(10), 0, m.start()) + 1}')
    c.ok(not bad, f'{len(bad)} row(s) without four entries, first: {bad[0] if bad else ""}', 'four entries (fr, en, de, es) per translation row')
    c.ok(not empty, f'{len(empty)} row(s) with an empty entry, first: {empty[0] if empty else ""}', 'no empty translation')


@case('I4', 'Help bundle fresh', 'I', static=True, rule='CLAUDE.md: the manuals and apps/aide/docs_bundle.js go with the feature')
def i4(c):
    tmp = Path(tempfile.mkdtemp(prefix='sog-bundle-'))
    try:
        (tmp / 'tools').mkdir()
        (tmp / 'apps' / 'aide').mkdir(parents=True)
        shutil.copy(c.root / 'tools/build_docs_bundle.py', tmp / 'tools/build_docs_bundle.py')
        for p in (c.root / 'docs').rglob('*.md'):
            dest = tmp / 'docs' / p.relative_to(c.root / 'docs')
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(p, dest)
        p = subprocess.run([sys.executable, str(tmp / 'tools/build_docs_bundle.py')], capture_output=True, text=True, cwd=str(tmp))
        if p.returncode != 0:
            raise Fail(f'build_docs_bundle.py failed: {p.stderr.strip()[-200:]}', 'the bundle builds')
        # line endings normalised: a Windows checkout (core.autocrlf, text=auto) writes CRLF where the builder writes LF
        built = (tmp / 'apps/aide/docs_bundle.js').read_bytes().replace(b'\r\n', b'\n')
        have = (c.root / 'apps/aide/docs_bundle.js').read_bytes().replace(b'\r\n', b'\n')
        if os.environ.get('SOG_BUNDLE_CHECK') == '1':
            c.ok(built == have, f'apps/aide/docs_bundle.js differs from a fresh build ({len(have)} bytes against {len(built)})', 'a byte-identical bundle')
        else:       # only the relay regenerates the bundle, once on the assembled head before each train (CLAUDE.md, 23 Dec 2026): a targeted replay of a session does not judge it
            c.skip_step('the help bundle is compared with a fresh build in a train (wide pass) or with --bundle-check: the relay regenerates it before each train')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    p = subprocess.run([sys.executable, 'frame/help/build_help.py', '--check'], capture_output=True, text=True, cwd=str(c.root))
    m = re.search(r'(\d+) fichier\(s\) à écrire', p.stdout)
    c.ok(p.returncode == 0 and m is not None, f'build_help.py --check exited {p.returncode}: {(p.stdout + p.stderr).strip()[-200:]}', 'the manuals check without refusal')
    c.eq(int(m.group(1)), 0, 'build_help.py writes 0 files (the manuals are assembled)', what='files build_help.py would write')


@case('I76', 'Generated files follow their source: the two prompts built from docs/technique are what their builder gives in a temporary copy, and the compatibility file repository_tree announces the release of config/repository_tree',
      'I', static=True, rule='the ergonomics relay, 4 Dec 2026: a word written by hand in a generated prompt (11 Nov) would have been undone by the next build, and the compatibility file had stayed at 5.3.0 since 5.4.0')
def i76(c):
    wrong = []
    for builder, source, made in (('tools/build_perf_prompt.py', 'docs/technique/PROMPT_PROFIL_PERFORMANCES.md', 'modules/aircraft/perf_prompt.js'),
                                  ('tools/build_mission_prompt.py', 'docs/technique/PROMPT_GENERATEUR_MISSIONS.md', 'modules/missions/mission_prompt.js'),
                                  ('tools/build_mission_prompt.py', 'docs/technique/PROMPT_GENERATEUR_MISSIONS.md', 'apps/cpco/mission_prompt.js')):
        tmp = Path(tempfile.mkdtemp(prefix='sog-prompt-'))
        try:
            for name in (builder, source):
                (tmp / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(c.root / name, tmp / name)
            (tmp / made).parent.mkdir(parents=True, exist_ok=True)
            p = subprocess.run([sys.executable, str(tmp / builder)], capture_output=True, encoding='utf-8', errors='replace', cwd=str(tmp))
            if p.returncode != 0 or not (tmp / made).is_file():
                raise Fail(f'{builder} failed: {p.stderr.strip()[-200:]}', 'the builder writes its file')
            # line endings normalised, as for the help bundle (I4)
            built = (tmp / made).read_bytes().replace(b'\r\n', b'\n')
            have = (c.root / made).read_bytes().replace(b'\r\n', b'\n')
            if built != have:
                wrong.append(f'{made} is not what {source} gives ({len(have)} bytes against {len(built)})')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def release(name):
        block = re.search(r'release\s*:\s*\{([^}]*)\}', (c.root / name).read_text(encoding='utf-8'))
        if block is None:
            raise Fail(f'{name}: no release block', 'a release block')
        return {k: (re.search(k + r'\s*:\s*"([^"]*)"', block.group(1)) or [None, ''])[1] for k in ('date', 'version', 'id')}

    here, there = release('repository_tree'), release('config/repository_tree')
    c.ok(all(there.values()), f'config/repository_tree: release read as {there}', 'a date, a version and an id')
    if here != there:
        wrong.append(f'repository_tree announces {here["version"]} ({here["date"]}), config/repository_tree {there["version"]} ({there["date"]})')
    c.ok(not wrong, '; '.join(wrong), 'every generated file is what its source gives (fix the source, then python tools/bump_versions.py --neutral)')


def _format_check(root, files, utf8=None):
    """`tools/format_sources.py --check <files>` run in `root`: (number of files that would change, their names).
    The output is read as UTF-8 whatever the encoding of the system (the script writes UTF-8, « à mettre en forme »
    included) and a missing summary line is a failure, never « 0 file » (the check once passed on nothing when the
    environment was not in UTF-8). `utf8` '0' / '1' sets PYTHONUTF8 for the run (None: the environment as it is)."""
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING')}
    if utf8 is not None:
        env['PYTHONUTF8'] = utf8
    p = subprocess.run([sys.executable, 'tools/format_sources.py', '--check', *files], capture_output=True, encoding='utf-8', errors='replace', env=env, cwd=str(root))
    out = (p.stdout + p.stderr).strip()
    lines = out.splitlines()
    at = next((i for i, l in enumerate(lines) if re.search(r'\d+ fichier\(s\) à mettre en forme', l)), None)
    if p.returncode != 0 or at is None:
        raise Fail(f'format_sources.py --check printed no summary line (exit {p.returncode}): {out[-240:]}', 'the check ends with its summary line')
    n = int(re.search(r'(\d+) fichier', lines[at]).group(1))
    return n, ([l.strip() for l in lines[at + 1:]] if n else [])


@case('I5', 'Format', 'I', static=True, rule='CLAUDE.md before commit 1: tools/format_sources.py leaves the sources unchanged')
def i5(c):
    try:
        import cssbeautifier, jsbeautifier  # noqa: F401
    except ImportError:
        raise Skip('jsbeautifier / cssbeautifier are not installed (pip install jsbeautifier cssbeautifier): tools/format_sources.py cannot run') from None
    if c.touched is None:
        files = []                                 # whole tree of the application: frame/ and modules/
        scope = 'frame/ and modules/'
        rc, out, err = c.git('ls-files', 'frame', 'modules')
        files = [f for f in out.split() if f.endswith(('.js', '.css', '.html'))]
    else:
        files = [f for f in c.touched if f.endswith(('.js', '.css', '.html')) and (c.root / f).exists()]
        scope = 'the touched files'
        if not files:
            raise Skip('no touched js / css / html file in this selection')
    def generated(f):                              # a generated file says so in its first lines and is never edited by hand
        head = (c.root / f).read_text(encoding='utf-8', errors='replace')[:400]
        return 'GÉNÉRÉ' in head or 'GENERATED' in head
    files = [f for f in files if not generated(f)]
    if c.touched is not None and not files:
        raise Skip('the touched js / css / html files are all generated (docs_bundle.js…): nothing to format')
    n, names = _format_check(c.root, files)
    c.ok(n == 0, f'{n} file(s) would change in {scope}: {names[:4]}', 'no file to reformat (generated files excluded)')


@case('I6', 'Module documents', 'I', static=True, rule='CLAUDE.md roles: each module and the frame keep SPEC, INTEGRATION and DECISIONS')
def i6(c):
    missing = []
    for d in sorted(p for p in (c.root / 'modules').iterdir() if p.is_dir()):
        if d.name == 'hello':
            continue                              # the plain example: frame/INTEGRATION 9.2 says it is never changed
        for n in ('SPEC.md', 'INTEGRATION.md', 'DECISIONS.md'):
            if not (d / n).exists():
                missing.append(f'modules/{d.name}/{n}')
    for n in ('SPEC.md', 'INTEGRATION.md', 'DECISIONS.md'):
        if not (c.root / 'frame' / n).exists():
            missing.append(f'frame/{n}')
    c.ok(not missing, f'missing: {missing}', 'SPEC.md, INTEGRATION.md and DECISIONS.md in every module and in frame/')


@case('I7', 'CHANGELOG', 'I', static=True, rule='CLAUDE.md before commit 4: an entry under "Unreleased" in English')
def i7(c):
    text = (c.root / 'docs' / 'CHANGELOG.md').read_text(encoding='utf-8')
    m = re.search(r'^## \[Unreleased\]\s*$', text, re.M)
    c.ok(m is not None, 'no "## [Unreleased]" section in docs/CHANGELOG.md', 'an Unreleased section')
    rest = text[m.end():]
    nxt = re.search(r'^## ', rest, re.M)
    block = rest[:nxt.start()] if nxt else rest
    c.ok(re.search(r'^### V3\s*$', block, re.M) is not None, 'the Unreleased section has no "### V3" heading', 'a "### V3" heading under Unreleased')


@case('I8', 'Launcher jobs (regen)', 'I', static=True,
      rule='frame/INTEGRATION 15.1: one job at a time from a fixed list, arguments checked, cancel, the last job readable; the state of the workstation never shows a secret')
def i8(c):
    import subprocess
    import sys
    import tempfile
    import threading
    import time
    sys.path.insert(0, str(c.root / 'tools'))
    import regen_jobs as R
    tmp = Path(tempfile.mkdtemp(prefix='sog-regen-'))
    kept = dict(R.REGISTRY), dict(R.MIN_GAP)  # les globales du module, partagées par les cas statiques : rendues telles quelles
    try:
        data, sec = tmp / 'data', tmp / 'secrets'
        for p, t in {'sia/base/fr/2026-10-01/airports.json': '[]', 'sia/base/fr/2026-10-29/airports.json': '[1]', 'proc/2026-10-29/LFRS.json': '{}',
                     'sia/openaip/fr.json': 'x' * 10, 'local/xp.json': '{}'}.items():
            (data / p).parent.mkdir(parents=True, exist_ok=True)
            (data / p).write_text(t, encoding='utf-8')
        sec.mkdir()
        (sec / 'ead.json').write_text('{"user": "u", "password": "p"}', encoding='utf-8')
        st = R.state(str(data), str(sec))
        base = st['outputs']['sia/base/']
        c.eq((base['files'], base['cycles']), (2, ['2026-10-01', '2026-10-29']), 'files and cycles of the base', what='sia/base/')
        c.eq(st['outputs']['sia/vfr/'], None, 'an absent output is null', what='sia/vfr/')
        c.eq(sorted(st['caches']), ['openaip'], 'source caches under sia/, outputs excluded', what='caches')
        c.eq(st['caches']['openaip']['bytes'], 10, 'cache size', what='openaip bytes')
        c.eq(st['ead'], True, 'EAD credentials present', what='ead')
        c.ok('password' not in str(st) and '"p"' not in str(st), str(st)[:300], 'no secret value in the state')
        gate = threading.Event()

        def slow(job, args, ctx):
            for i in range(50):
                if job.cancelled():
                    return None
                job.step(f'part {i}', i, 50, 'parts')
                job.log(f'line {i}')
                gate.wait(0.02)
            return {'n': args['n']}
        J = R.Jobs({('t', 'slow'): (slow, lambda a: {'n': int(a['n'])} if isinstance(a.get('n'), int) else None),
                    ('t', 'boom'): (lambda job, a, ctx: 1 / 0, lambda a: {})})
        c.eq(J.start('x', 'rm', {})['status'], 400, 'an operation outside the list is refused', what='unknown operation')
        c.eq(J.start('t', 'slow', {'n': '1; rm'})['status'], 400, 'arguments are checked', what='bad arguments')
        a = J.start('t', 'slow', {'n': 3})
        c.ok(a['ok'] and a['job'], str(a), 'a job starts')
        c.eq(J.start('t', 'slow', {'n': 4})['status'], 409, 'one job at a time', what='second job')
        c.eq(J.cancel(a['job'])['ok'], True, 'cancel is accepted', what='cancel')
        for _ in range(100):
            if J.view(a['job'])['state'] != 'running':
                break
            time.sleep(0.02)
        c.eq(J.view(a['job'])['state'], 'cancelled', 'the job stops on cancel', what='state after cancel')
        b = J.start('t', 'slow', {'n': 5})
        for _ in range(300):
            if J.view(b['job'])['state'] != 'running':
                break
            time.sleep(0.02)
        v = J.view(b['job'])
        c.eq((v['state'], v['result'], v['done'], v['total'], v['unit']), ('done', {'n': 5}, 49, 50, 'parts'), 'done, result and progress', what='finished job')
        c.eq(J.view()['job']['id'], b['job'], 'without id: the last job (a reloaded page finds it)', what='last job')
        c.eq(J.view('nope')['status'], 410, 'an unknown id', what='unknown id')
        e = J.start('t', 'boom', {})
        for _ in range(100):
            if J.view(e['job'])['state'] != 'running':
                break
            time.sleep(0.02)
        c.eq(J.view(e['job'])['state'], 'error', 'an exception ends the job in error, the launcher goes on', what='failing job')
        c.ok(('state', 'scan') in R.REGISTRY, str(list(R.REGISTRY)), 'the D0 list holds state/scan')
        # une BaseException (arrêt du fil) : le travail finit en erreur, jamais « running » pour toujours
        def killed(job, args, ctx):
            raise KeyboardInterrupt
        JK = R.Jobs({('t', 'killed'): (killed, lambda a: {})}, {})
        jk = JK.start('t', 'killed', {})
        for _ in range(200):
            if JK.view(jk['job'])['state'] != 'running':
                break
            time.sleep(0.02)
        c.eq((JK.view(jk['job'])['state'], bool(JK.view(jk['job'])['ended'])), ('error', True), 'a BaseException ends the job in error', what='killed job')
        # page sans fenêtre d'un travail : sortie d'une zone rendue par POST /__setup/regen/job/put (Jobs.put), reçue par job.take
        def build(job, args, ctx):
            got = job.take('fr', timeout=10)
            return {'got': sorted(got) if got else None}
        JB = R.Jobs({('base', 'build'): (build, lambda a: {'zones': ['fr', 'ie']})}, {})
        bj = JB.start('base', 'build', {})
        tok = JB.cur.token
        # réclamation du jeton par la page sans fenêtre : après l'offre du verbe, une seule fois
        c.eq(JB.claim(bj['job'])['status'], 409, 'nothing to claim before the verb offers it', what='claim before offer')
        JB.cur.offer({'zones': ['fr', 'ie'], 'cycle': '2026-10-29'})
        cl = JB.claim(bj['job'])
        c.eq((cl.get('ok'), cl.get('token') == tok, cl.get('zones'), cl.get('cycle')), (True, True, ['fr', 'ie'], '2026-10-29'),
             'the token and what the verb offered, once', what='claim')
        c.eq([JB.claim(bj['job'])['status'], JB.claim('nope')['status']], [409, 409], 'a second claim, another job: refused', what='claim again')
        try:
            JB.cur.offer({'token': 'x'})
            c.ok(False, '', 'an offer cannot override the token')
        except ValueError:
            pass
        c.eq([JB.put('nope', tok, 'fr', {'a.json': '{}'})['status'], JB.put(bj['job'], 'wrong', 'fr', {'a.json': '{}'})['status'],
              JB.put(bj['job'], tok, 'gb', {'a.json': '{}'})['status'], JB.put(bj['job'], tok, 'fr', {'../a.json': '{}'})['status'],
              JB.put(bj['job'], tok, 'fr', {'a.json': 'x' * (R.PUT_MAX + 1)})['status']], [409, 403, 400, 400, 413],
             'the output is refused: another job, a wrong token, a zone outside the job, a path, too large', what='put refusals')
        c.ok(JB.put(bj['job'], tok, 'fr', {'airports.json': '[]', 'navaids.json': '[]'})['ok'], '', 'the running job takes a zone\'s output')
        for _ in range(200):
            if JB.view(bj['job'])['state'] != 'running':
                break
            time.sleep(0.02)
        c.eq(JB.view(bj['job'])['result'], {'got': ['airports.json', 'navaids.json']}, 'the verb receives the output by job.take', what='taken output')
        c.ok(tok not in str(JB.view()) and tok not in str(JB.view(bj['job'])), '', 'the job\'s token is never in its view')
        bj2 = None
        for _ in range(100):
            bj2 = JB.start('base', 'build', {})
            if bj2.get('ok'):
                break
            time.sleep(0.02)
        tok2 = JB.cur.token
        c.ok(JB.put(bj2['job'], tok2, 'ie', {'a.json': '[]'})['ok'], '', 'a zone is delivered')
        c.eq(JB.put(bj2['job'], tok2, 'ie', {'a.json': '[]'})['status'], 409, 'a zone is delivered once per job', what='second put of a zone')
        JB.cancel(bj2['job'])
        for _ in range(300):
            if JB.view(bj2['job'])['state'] != 'running':
                break
            time.sleep(0.02)
        c.eq(len(JB.cur._inbox), 0, 'the outputs not taken are dropped at the end of the job', what='inbox after the job')

        def leaky(job, args, ctx):
            job.step('login as eaduser with s3cretPW')
            job.log('session https://u:p@ead.example/x?jsessionid=ABC123 user eaduser pw s3cretPW')
            return {}
        (sec / 'ead.json').write_text('{"user": "eaduser", "password": "s3cretPW"}', encoding='utf-8')
        K = R.Jobs({('t', 'leak'): (leaky, lambda a: {})}, {'secrets': str(sec)})
        k = K.start('t', 'leak', {})
        for _ in range(100):
            if K.view(k['job'])['state'] != 'running':
                break
            time.sleep(0.02)
        v = K.view(k['job'])
        seen = v['step'] + ' ' + ' '.join(v['log'])
        c.ok('s3cretPW' not in seen and 'eaduser' not in seen and 'ABC123' not in seen and 'u:p@' not in seen, seen,
             'a verb cannot leave a credential in the journal or the step (Job.log, Job.step cleaned)')

        # les jeux : tools/regen/<jeu>.py exporte VERBS et MIN_GAP, fusionnés ; un fichier en échec laissé de côté
        folder = tmp / 'regen'
        folder.mkdir()
        (folder / 'demo.py').write_text("VERBS = {('demo', 'noop'): (lambda job, a, ctx: {'ok': 1}, lambda a: {})}\n"
                                        "MIN_GAP = {('demo', 'noop'): 60}\n", encoding='utf-8')
        (folder / 'broken.py').write_text('raise RuntimeError("boom")\n', encoding='utf-8')
        (folder / 'demo2.py').write_text("VERBS = {('demo', 'noop'): (lambda job, a, ctx: {'ok': 2}, lambda a: {})}\n"
                                         "MIN_GAP = {('demo', 'noop'): 10}\n", encoding='utf-8')
        (folder / '_private.py').write_text('raise RuntimeError("never loaded")\n', encoding='utf-8')
        errs = R.load_verbs(str(folder))
        c.ok(('demo', 'noop') in R.REGISTRY and R.MIN_GAP.get(('demo', 'noop')) == 60, str(list(R.REGISTRY)), 'a set file adds its verbs and its gaps')
        c.eq([n for n, _ in errs], ['broken.py', 'demo2.py'], 'a failing set file is left aside, named; a verb already defined is refused, never overwritten; « _… » files are not loaded', what='load errors')
        c.eq(R.MIN_GAP.get(('demo', 'noop')), 60, 'a set file never lowers a gap', what='gap after a second file')

        # l'état gardé : un travail qui courait devient « interrupted » ; le délai vaut par-delà un redémarrage ; l'auteur
        store = str(tmp / 'last.json')
        J1 = R.Jobs(R.REGISTRY, {}, store=store)
        a1 = J1.start('demo', 'noop', {}, 'ABC')
        for _ in range(100):
            if J1.view(a1['job'])['state'] != 'running':
                break
            time.sleep(0.02)
        c.eq((J1.view(a1['job'])['author'], J1.view(a1['job'])['state']), ('ABC', 'done'), 'the author of the page kept with the job', what='author')
        c.eq(R.Jobs(R.REGISTRY, {}).start('demo', 'noop', {}, 'abc; rm')['ok'], True, 'a bad author is dropped, not refused', what='bad author')
        J2 = R.Jobs(R.REGISTRY, {}, store=store)
        c.eq(J2.view()['job']['id'], a1['job'], 'a restarted launcher finds the last job', what='last job after restart')
        r = J2.start('demo', 'noop', {}, 'ABC')
        c.eq((r.get('status'), r.get('reason')), (429, 'too-soon'), 'the gap holds across a restart', what='gap after restart')
        import json as _json
        v = _json.loads(Path(store).read_text(encoding='utf-8'))
        v['job']['state'] = 'running'
        Path(store).write_text(_json.dumps(v), encoding='utf-8')
        c.eq(R.Jobs(R.REGISTRY, {}, store=store).view()['job']['state'], 'interrupted', 'a job running when the launcher stopped is said interrupted', what='state after restart')

        # commit_outputs : chemins des sorties seulement, trigramme exigé, auteur de la page, rien d'autre
        git = shutil.which('git')
        if git:
            repo = tmp / 'repo'
            (repo / 'proc' / 'manual').mkdir(parents=True)
            run = lambda *a: subprocess.run([git, '-C', str(repo), *a], capture_output=True, text=True)
            run('init', '-q')
            run('-c', 'user.name=T', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'init')
            (repo / 'proc' / 'manual' / 'LFRS.json').write_text('{}', encoding='utf-8')
            (repo / 'other.txt').write_text('x', encoding='utf-8')
            ctx = {'data': str(repo), 'git_cmd': lambda *a: [git, *a], 'git_env': dict}
            c.ok('refused path' in R.commit_outputs(ctx, 'ABC', ['other.txt'], 'm')['warning'], 'other.txt committed', 'a path outside the outputs is refused')
            c.ok('refused path' in R.commit_outputs(ctx, 'ABC', ['proc/../other.txt'], 'm')['warning'], '.. accepted', 'a path that climbs out is refused')
            c.ok('refused path' in R.commit_outputs(ctx, 'ABC', ['proc/*'], 'm')['warning'], 'a pattern accepted', 'a pathspec pattern is refused (literal paths only)')
            c.ok('no trigram' in R.commit_outputs(ctx, '', ['proc/manual/LFRS.json'], 'm')['warning'], 'committed without author', 'no trigram, no commit')
            res = R.commit_outputs(ctx, 'AB12', ['proc/manual/LFRS.json'], ':card_file_box: test')
            who = run('log', '-1', '--format=%an %ae %s').stdout.strip()
            files = run('show', '--name-only', '--format=', 'HEAD').stdout.split()
            c.ok(res['commit'] and who == 'AB12 ab12@defa.local :card_file_box: test' and files == ['proc/manual/LFRS.json'],
                 f'{res} | {who} | {files}', 'one commit, the page trigram as author (the common rule: 2 to 5 signs), only the given path')
            c.eq(R.commit_outputs(ctx, 'ABC', ['proc/manual/LFRS.json'], 'm')['commit'], None, 'nothing changed: no commit', what='second commit')
        else:
            pass  # git absent de ce poste : commit_outputs n'est pas essayé ici (le reste du cas l'est)
    finally:
        R.REGISTRY.clear()
        R.REGISTRY.update(kept[0])
        R.MIN_GAP.clear()
        R.MIN_GAP.update(kept[1])
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3081', 'Publication guard: a zone built with, or presumed under, a licensed source stays on the computer unless the launcher tick covers it at the moment of the sending; the published manifest is the computer\'s minus the guarded zones', 'K', static=True,
      rule="A1d (Sécurisation, 24 Dec 2026, first reading + the ergonomist's decisions a and b): the tick guards the taking, the build and the EAD, and now the SENDING. A zone whose build record says `licensed` is held unless data/local/personal_use.json covers its sources NOW (absent, withdrawn, a list without one of them); a zone WITHOUT that field (no record, unreadable, from before the guard) of a country that has a licensed source in the catalogue is presumed licensed; a country without one is never presumed; no catalogue: everything is presumed. cities_major.json stays too. The manifest that goes is the computer's minus the guarded zones (a guarded zone already published keeps the entry of the repository, one never published is absent), put in the git index by hash-object and update-index; the file of the computer stays complete. The build does not commit such a zone, nor the full manifest")
def k3081(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    import personal_use as PU
    import regen_jobs as R
    PG = importlib.import_module('publish_guard')
    R.load_verbs()
    tmp = Path(tempfile.mkdtemp(prefix='sog-pubguard-'))
    try:
        remote, a, b, d = (str(tmp / x) for x in ('remote.git', 'A', 'B', 'D'))
        sh = lambda *args, cwd=str(tmp): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)
        sh('init', '--bare', '-b', 'main', remote)
        sh('clone', '-q', remote, a)

        def put(root, rel, obj):
            p = Path(root, *rel.split('/'))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(obj, separators=(',', ':')), encoding='utf-8')
        put(a, 'disponibilites/AAA/2026-W44.json', {'updated_at': '2026-10-29T10:00:00Z', 'dispos': {}})
        c.ok(DS.run(a, 'AAA')['ok'], '', 'first pass of A')
        sh('clone', '-q', remote, b)
        for x in (a, b):
            sh('config', 'user.name', 'essai', cwd=x)
            sh('config', 'user.email', 'essai@example.invalid', cwd=x)
        cy = '2026-10-29'
        f = lambda z: f'sia/base/{z}/{cy}/airports.json'
        idx, major = 'sia/base/index.json', 'sia/base/cities_major.json'
        remote_has = lambda rel: subprocess.run(['git', '-C', remote, 'cat-file', '-e', f'main:{rel}'], capture_output=True).returncode == 0
        remote_index = lambda: json.loads(subprocess.run(['git', '-C', remote, 'show', f'main:{idx}'], capture_output=True, text=True).stdout)['zones']
        entry = lambda z, v: {'cycle': cy, 'v': v}
        # a free zone (de: no licensed source in the catalogue) already published, with its manifest
        put(b, f('de'), [0])
        put(b, idx, {'zones': {'de': entry('de', 1)}})
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(r['ok'] and remote_has(f('de')) and set(remote_index()) == {'de'} and not r.get('guarded'), str(r)[:300], 'a country without a licensed source is never presumed: it goes, with its manifest')
        # no (a record that says avinor), es (NO record: presumed, enaire), de again; the computer's manifest names all three
        put(b, f('no'), [1])
        put(b, f('es'), [2])
        put(b, f('de'), [3])
        put(b, idx, {'zones': {'de': entry('de', 2), 'no': entry('no', 1), 'es': entry('es', 1)}})
        put(b, major, ['x'])
        put(b, 'local/build/no.json', {'zone': 'no', 'cycle': cy, 'personal': ['avinor'], 'licensed': ['avinor']})
        before = Path(b, *idx.split('/')).read_bytes()
        c.ok(PG.record_licensed(b, 'es') is None and PG.catalogue('es') and 'enaire' in PG.catalogue('es') and PG.catalogue('de') == [], str((PG.catalogue('es'), PG.catalogue('de'))), 'es has a licensed source in the catalogue, de has none')
        r = DS.run(b, 'BBB', gesture=True)
        gd = r.get('guarded') or {}
        c.ok(r['ok'] and set(gd) == {'no', 'es'} and gd['no'] == ['avinor'] and 'enaire' in gd['es'], str(r)[:400], 'no tick: no (record) and es (presumed, no record) are guarded, de is not')
        c.ok(remote_has(f('de')) and not remote_has(f('no')) and not remote_has(f('es')) and not remote_has(major), '', 'the free zone goes; the guarded zones and cities_major.json stay on the computer')
        c.ok(set(remote_index()) == {'de'} and remote_index()['de'] == entry('de', 2), str(remote_index()), 'the published manifest names the free zone only (its new entry), never a guarded zone')
        c.ok(Path(b, *idx.split('/')).read_bytes() == before and f('no') in DS.pool_changes(b) and 'gardé' not in r['message'], '', 'the file of the computer stays complete, and the launcher says it by codes, not by a sentence')
        sh('clone', '-q', remote, d)
        names = [z for z in remote_index()]
        c.ok(all(Path(d, *f(z).split('/')).is_file() for z in names), str(names), 'a second device reads every zone the published manifest names')
        # the tick covers everything (a list with both sources): all goes, the manifest in full
        PU.write(b, True, False, sources=['avinor', 'enaire'])
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(r['ok'] and not r.get('guarded') and set(remote_index()) == {'de', 'no', 'es'} and remote_has(f('no')) and remote_has(f('es')) and remote_has(major), str(r)[:300], 'the tick names the sources: the zones, cities_major.json and the full manifest go')
        # the tick withdrawn: a changed guarded zone stays, the repository keeps its entry
        PU.write(b, False, False)
        put(b, f('no'), [9])
        put(b, idx, {'zones': {'de': entry('de', 2), 'no': entry('no', 2), 'es': entry('es', 1)}})
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(set(r.get('guarded') or {}) == {'no', 'es'} and remote_index()['no'] == entry('no', 1) and subprocess.run(['git', '-C', remote, 'show', f'main:{f("no")}'], capture_output=True, text=True).stdout == '[1]', str(r)[:300],
             'a guarded zone already published keeps its published entry and its published file; the tick is read again at each sending')
        # a list that lacks one source, a tick without a list
        PU.write(b, True, False, sources=['enaire'])
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(set(r.get('guarded') or {}) == {'no'} and r['guarded']['no'] == ['avinor'], str(r)[:300], 'a list without avinor does not cover no, and covers es')
        PU.write(b, True, False)
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(r['ok'] and not r.get('guarded') and remote_index()['no'] == entry('no', 2), str(r)[:300], 'a tick without a list covers every source (SOG-0883)')
        # an unreadable record: presumed
        PU.write(b, False, False)
        Path(b, 'local', 'build', 'no.json').write_text('{ not json', encoding='utf-8')
        put(b, f('no'), [10])
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(set(r.get('guarded') or {}) == {'no', 'es'}, str(r)[:300], 'an unreadable record guards like an absent one (the country has a licensed source)')
        # a record that says "none" frees a zone of a country that has a licensed source
        put(b, 'local/build/no.json', {'zone': 'no', 'cycle': cy, 'personal': [], 'licensed': []})
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(set(r.get('guarded') or {}) == {'es'} and remote_has(f('no')), str(r)[:300], 'a record that says licensed [] frees the zone: the presumption is for a record that says nothing')
        # Q1 (Sécurité): the record speaks for the cycle of the LAST build only; the folder of an older cycle stays presumed. Cycle N built with the licence and not sent, the tick withdrawn, cycle N+1 built clean
        put(b, 'local/build/no.json', {'zone': 'no', 'cycle': cy, 'personal': ['avinor'], 'licensed': ['avinor']})
        put(b, f('no'), [11])
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(set(r.get('guarded') or {}) == {'no', 'es'} and f('no') in DS.pool_changes(b), str(r)[:300], 'cycle N built with the licence, the tick absent: the zone is kept')
        cy2 = '2026-11-26'
        put(b, f'sia/base/no/{cy2}/airports.json', [12])
        put(b, 'local/build/no.json', {'zone': 'no', 'cycle': cy2, 'personal': [], 'licensed': []})
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(remote_has(f'sia/base/no/{cy2}/airports.json') and f('no') in DS.pool_changes(b) and subprocess.run(['git', '-C', remote, 'show', f'main:{f("no")}'], capture_output=True, text=True).stdout != '[11]', str(r)[:300],
             'cycle N+1 built clean goes; the folder of cycle N, built with the licence, stays on the computer (the record is the last build\'s, not the old folder\'s)')
        # the manifest entry is judged by ITS cycle (the ergonomist, 24 Dec): the old folder stays guarded, the new free cycle of the same country is announced
        put(b, idx, {'zones': {'de': entry('de', 2), 'no': {'cycle': cy2, 'v': 3}, 'es': entry('es', 1)}})
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(remote_index()['no'] == {'cycle': cy2, 'v': 3} and remote_index()['es'] == entry('es', 1) if 'es' in remote_index() else remote_index()['no'] == {'cycle': cy2, 'v': 3}, str(remote_index()), 'the entry of the new free cycle is announced although the old cycle of the same country stays guarded')
        c.ok(not remote_has(f('no')) or subprocess.run(['git', '-C', remote, 'show', f'main:{f("no")}'], capture_output=True, text=True).stdout != '[11]', '', 'and the old cycle folder, built with the licence, is still not sent')
        put(b, idx, {'zones': {'de': entry('de', 2), 'no': {'cycle': cy, 'v': 4}, 'es': entry('es', 1)}})
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(remote_index()['no'] == {'cycle': cy2, 'v': 3}, str(remote_index()), 'an entry that announces the old guarded cycle is not published: the repository keeps the entry it has')
        # the verb registry is loaded at the first call of the Data module: a synchronisation right after the launch reads the catalogue itself, never `*` for that reason
        entry = R.REGISTRY.pop(('base', 'fetch'))
        try:
            c.ok(PG.catalogue('es') and 'enaire' in PG.catalogue('es') and PG.catalogue('de') == [], str(PG.catalogue('es')), 'the catalogue is read even when the verbs are not loaded yet')
        finally:
            R.REGISTRY[('base', 'fetch')] = entry
        # no catalogue: everything is presumed (`*`), covered by a tick without list only
        kept = PG.catalogue
        PG.catalogue = lambda z: None
        try:
            PU.write(b, False, False)
            c.eq(PG.guarded(b, [f('de')]), {z: ['*'] for z in ('de', 'es')}, 'without a catalogue every zone without a record field is presumed (the record of no says nothing is licensed, and is believed)', what='no catalogue')
            PU.write(b, True, False, sources=['avinor'])
            c.ok(PG.guarded(b, [f('de')]), '', 'and a tick with a list does not cover the presumption `*`')
            PU.write(b, True, False)
            c.eq(PG.guarded(b, [f('de')]), {}, 'a tick without a list does', what='tick without list')
        finally:
            PG.catalogue = kept
        bsrc = (c.root / 'tools' / 'regen' / 'base.py').read_text(encoding='utf-8')
        ssrc = (c.root / 'tools' / 'regen' / 'base_state.py').read_text(encoding='utf-8')
        c.ok("lic, done = commit_zone(" in bsrc and "licensed=lic" in bsrc, '',
             'the build goes through commit_zone (played by K3083) and writes `licensed` in its record, even empty')
        c.ok("return sorted(set(personal or ()))" in ssrc, '', 'without a catalogue every source declared counts (the guard fails closed)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3083', 'Publication guard, the build PLAYED: the commit of a zone reads what the build read (`licensed`), the held count and the closed code of a refused merge', 'K', static=True,
      rule="A1d (the ergonomist, 24 Dec 2026): a case that PLAYS the build (base.commit_zone, the function `finish` calls) and reads `licensed` in the record; the number of files kept on the computer counts the manifest and cities_major.json and is said BEFORE the gesture (status: guarded, guardedHeld); a merge that would overwrite a file the guard keeps answers the closed code `guard-held`")
def k3083(c):
    import importlib
    import json
    import types
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    import personal_use as PU
    import regen_jobs as R
    PG = importlib.import_module('publish_guard')
    R.load_verbs()
    base = R.REGISTRY[('base', 'build')][0].__globals__
    state = types.SimpleNamespace(**R.REGISTRY[('base', 'status')][0].__globals__)
    tmp = Path(tempfile.mkdtemp(prefix='sog-pubbuild-'))
    try:
        remote, a, b = (str(tmp / x) for x in ('remote.git', 'A', 'B'))
        sh = lambda *args, cwd=str(tmp): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)
        sh('init', '--bare', '-b', 'main', remote)
        sh('clone', '-q', remote, a)

        def put(root, rel, obj):
            p = Path(root, *rel.split('/'))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(obj, separators=(',', ':')), encoding='utf-8')
        put(a, 'disponibilites/AAA/w.json', {'x': 1})
        put(a, 'sia/base/index.json', {'zones': {'de': {'v': 1}}})
        put(a, 'sia/base/de/c/airports.json', [0])
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'first pass of A')
        sh('clone', '-q', remote, b)
        for x in (a, b):
            sh('config', 'user.name', 'essai', cwd=x)
            sh('config', 'user.email', 'essai@example.invalid', cwd=x)
        ctx = {'data': b, 'git_cmd': DS.git_cmd, 'git_env': DS.git_env}
        head = lambda: subprocess.run(['git', '-C', b, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        files = lambda: set(subprocess.run(['git', '-C', b, 'show', '--name-only', '--format=', 'HEAD'], capture_output=True, text=True).stdout.split())
        f = lambda z: f'sia/base/{z}/c/airports.json'
        idx, major = 'sia/base/index.json', 'sia/base/cities_major.json'
        # the build of a zone fed by a licensed source: kept on the computer, `licensed` written in the record
        put(b, f('no'), [1])
        put(b, idx, {'zones': {'de': {'v': 1}, 'no': {'v': 1}}})
        put(b, major, ['x'])
        h0 = head()
        lic, done = base['commit_zone'](ctx, 'BBB', b, 'no', 'c', [f('no'), idx, major], ['avinor'], state)
        c.ok(lic == ['avinor'] and done['commit'] is None and head() == h0, str((lic, done)), 'the build of a zone fed by avinor commits nothing and says what it read')
        state.write_record(b, 'no', cycle='c', personal=['avinor'], licensed=lic)
        c.eq(PG.record_of(b, 'no'), (['avinor'], 'c'), 'the record carries `licensed` and the cycle the guard reads', what='record')
        # a declared source that does not feed the zone is not read by it; the free zone commits, without the manifest and cities_major.json while another zone is guarded
        put(b, f('de'), [7])
        lic, done = base['commit_zone'](ctx, 'BBB', b, 'de', 'c', [f('de'), idx, major], ['avinor'], state)
        c.ok(lic == [] and done['commit'] and files() == {f('de')}, str((lic, done, files())), 'the free zone is committed alone: neither the manifest nor cities_major.json while another zone is guarded')
        state.write_record(b, 'de', cycle='c', personal=['avinor'], licensed=lic)
        # said BEFORE the gesture: status counts the manifest and cities_major.json
        st = DS.status(b)
        c.ok(st['guarded'] == {'no': ['avinor']} and st['guardedHeld'] == 3, str((st['guarded'], st['guardedHeld'])), 'the card of the synchronisation is told, before the gesture, the zone and the number of files kept (the zone file, the manifest, cities_major.json)')
        # THE COMMON CASE (the ergonomist, 24 Dec): another computer builds a zone and sends its manifest while this one keeps a guarded zone: the exchange goes through, flights and sheets included
        put(a, idx, {'zones': {'de': {'v': 2}}})
        put(a, 'sia/base/de/c/airports.json', [5])
        put(a, 'disponibilites/AAA/w2.json', {'x': 2})
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'A sends a new manifest, a zone and a sheet')
        put(b, 'disponibilites/BBB/w1.json', {'y': 1})
        put(b, idx, {'zones': {'de': {'v': 1}, 'no': {'cycle': 'c', 'v': 1}}})
        mine, majors = Path(b, *idx.split('/')).read_bytes(), json.dumps(['mine'])
        put(b, major, ['mine'])
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(r['ok'] and r.get('pushed') and r.get('code') is None and r.get('guarded') == {'no': ['avinor']}, str({k: r.get(k) for k in ('ok', 'code', 'guarded', 'held', 'cause', 'message')}),
             'the exchange goes through although the remote changed the manifest this computer keeps')
        rem = lambda p: subprocess.run(['git', '-C', remote, 'show', f'main:{p}'], capture_output=True, text=True).stdout
        c.ok(Path(b, 'disponibilites', 'AAA', 'w2.json').is_file() and 'BBB/w1.json' in subprocess.run(['git', '-C', remote, 'ls-tree', '-r', '--name-only', 'main'], capture_output=True, text=True).stdout, '', 'sheets arrive and leave')
        mz = json.loads(Path(b, *idx.split('/')).read_text(encoding='utf-8'))['zones']
        c.ok(mz.get('de') == {'v': 2} and mz.get('no') == {'cycle': 'c', 'v': 1}, str(mz), 'the manifest of this computer: the received entry and the entry of the guarded zone')
        c.ok(json.loads(rem(idx))['zones'] == {'de': {'v': 2}} and subprocess.run(['git', '-C', remote, 'cat-file', '-e', f'main:{f("no")}'], capture_output=True).returncode != 0, rem(idx), 'the published manifest is right: the guarded zone is not announced, its files stay')
        c.ok(Path(b, *major.split('/')).read_text(encoding='utf-8').strip() != '' and not Path(b, 'local', 'held').exists(), '', 'nothing is left aside')
        # the file of the computer is complete to the byte, and a second pass loses nothing
        want = json.dumps({'zones': {'de': {'v': 2}, 'no': {'cycle': 'c', 'v': 1}}}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        c.ok(Path(b, *idx.split('/')).read_bytes() == want, Path(b, *idx.split('/')).read_text(encoding='utf-8'), 'the manifest of the computer is complete to the byte: the received entry and the guarded one')
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(r['ok'] and Path(b, *idx.split('/')).read_bytes() == want and json.loads(rem(idx))['zones'] == {'de': {'v': 2}}, str(r.get('message')), 'a second pass loses nothing and publishes nothing more')
        # the tick covers it: the next free build commits the manifest too
        PU.write(b, True, False, sources=['avinor'])
        put(b, f('de'), [8])
        lic, done = base['commit_zone'](ctx, 'BBB', b, 'de', 'c', [f('de'), idx, major], ['avinor'], state)
        c.ok(done['commit'] and files() == {f('de'), idx, major}, str(files()), 'with the tick naming the source nothing is guarded: the build commits the manifest and cities_major.json')
        PU.write(b, False, False)
        # no catalogue (state absent): every declared source counts
        lic, done = base['commit_zone'](ctx, 'BBB', b, 'de', 'c', [f('de')], ['anything'], None)
        c.ok(lic == ['anything'] and done['commit'] is None, str((lic, done)), 'without the status set every source declared counts: nothing is committed')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3084', 'Publication guard, the two files put aside during a merge: put back whatever happens, a closed list, cities_major from the repository, the residual refusal', 'K', static=True,
      rule="A1d (the ergonomist, 24 Dec 2026): the full manifest and cities_major.json kept by the guard are put aside (data/local/held/, a CLOSED list of two files) and restored in every case: merge done (manifest = received + entries this computer changed; cities_major = the repository's), merge refused for another reason, stop in the middle (put back at the next pass); the code guard-held remains only when the repository also holds files of a zone this computer keeps, at the same paths")
def k3084(c):
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    import publish_guard as PG
    import personal_use as PU
    tmp = Path(tempfile.mkdtemp(prefix='sog-shelf-'))
    n = [0]

    def put(root, rel, obj):
        p = Path(root, *rel.split('/'))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, separators=(',', ':')), encoding='utf-8')
    idx, major, zf = 'sia/base/index.json', 'sia/base/cities_major.json', 'sia/base/no/c/airports.json'

    def make():
        n[0] += 1
        base = tmp / str(n[0])
        remote, a, b = (str(base / x) for x in ('remote.git', 'A', 'B'))
        base.mkdir()
        sh = lambda *args, cwd=str(base): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)
        sh('init', '--bare', '-b', 'main', remote)
        sh('clone', '-q', remote, a)
        put(a, 'disponibilites/AAA/w.json', {'x': 1})
        put(a, idx, {'zones': {'de': {'cycle': 'c', 'v': 1}}})
        put(a, major, ['base'])
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'first pass of A')
        sh('clone', '-q', remote, b)
        for x in (a, b):
            sh('config', 'user.name', 'essai', cwd=x)
            sh('config', 'user.email', 'essai@example.invalid', cwd=x)
        # B keeps a guarded zone: the full manifest and its own cities_major stay modified on the computer
        put(b, zf, [1])
        put(b, 'local/build/no.json', {'zone': 'no', 'cycle': 'c', 'personal': ['avinor'], 'licensed': ['avinor']})
        put(b, idx, {'zones': {'de': {'cycle': 'c', 'v': 1}, 'no': {'cycle': 'c', 'v': 1}}})
        put(b, major, ['mine'])
        return remote, a, b
    rd = lambda root, rel: Path(root, *rel.split('/')).read_bytes()
    heads = lambda b: subprocess.run(['git', '-C', b, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    try:
        aside = lambda: [x.name for x in Path(b, 'local', 'held').rglob('*') if x.is_file() and not x.name.endswith('.replaced')] if Path(b, 'local', 'held').exists() else []      # what a merge leaves put aside (the kept copy of cities_major, `.replaced`, is not a rangement)
        # 1. the repository changed both files: the manifest keeps the entry of the guarded zone, cities_major is the repository's
        remote, a, b = make()
        put(a, idx, {'zones': {'de': {'cycle': 'c', 'v': 2}}})
        put(a, major, ['theirs'])
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'A sends both files')
        r = DS.run(b, 'BBB', gesture=True)
        mz = json.loads(rd(b, idx))['zones']
        c.ok(r['ok'] and mz == {'de': {'cycle': 'c', 'v': 2}, 'no': {'cycle': 'c', 'v': 1}}, str((r.get('message'), mz)), 'the manifest is the received one plus the entry this computer changed')
        kept = sorted(x.name for x in Path(b, 'local', 'held').rglob('*') if x.is_file()) if Path(b, 'local', 'held').exists() else []
        c.ok(json.loads(rd(b, major)) == ['theirs'] and kept == ['cities_major.json.replaced'] and json.loads(Path(b, 'local', 'held', 'cities_major.json.replaced').read_text(encoding='utf-8')) != ['theirs'], str(kept), 'cities_major is the repository\'s when it changed there, and the copy of this computer is KEPT in local/held (a compiled datum is never purged), nothing else is left aside')
        # 2. a merge refused for another reason: both files are put back as they were
        remote, a, b = make()
        put(a, idx, {'zones': {'de': {'cycle': 'c', 'v': 2}}})
        put(a, major, ['theirs'])
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'A sends both files')
        mine = (rd(b, idx), rd(b, major))
        real = DS.git
        DS.git = lambda d, *a_, **k: (1, 'boom') if ('merge' in a_ and '--no-edit' in a_) else real(d, *a_, **k)
        try:
            r = DS.run(b, 'BBB', gesture=True)
        finally:
            DS.git = real
        c.ok(r['ok'] is False and (rd(b, idx), rd(b, major)) == mine and not aside(), str(r.get('message'))[:200], 'a merge that fails: both files are as they were, nothing is left aside')
        # 3. a stop in the middle of the merge (an exception that nothing catches): put back at once
        class Stop(BaseException):
            pass

        def stop(d, *a_, **k):
            if 'merge' in a_ and '--no-edit' in a_:
                raise Stop()
            return real(d, *a_, **k)
        DS.git = stop
        try:
            try:
                DS.run(b, 'BBB', gesture=True)
            except Stop:
                pass
        finally:
            DS.git = real
        c.ok((rd(b, idx), rd(b, major)) == mine and not aside(), '', 'a stop in the middle: both files are put back before the exception leaves')
        # 4. a stop the code did not see (the launcher killed): the leftovers are put back by the next pass, before anything
        head = heads(b)
        PG.shelve(b, [idx, major], head)
        subprocess.run(['git', '-C', b, 'checkout', 'HEAD', '--', idx, major], capture_output=True, check=True)
        c.ok(rd(b, major) != mine[1] and Path(b, 'local', 'held', 'index.json').is_file(), '', 'the state of a killed pass: files as in the repository, copies aside')
        r = DS.run(b, 'BBB', gesture=True)
        mz = json.loads(rd(b, idx))['zones']
        c.ok(r['ok'] and mz.get('no') == {'cycle': 'c', 'v': 1} and mz.get('de') == {'cycle': 'c', 'v': 2} and not aside(), str((r.get('message'), mz)), 'the next pass puts them back, then goes through: no entry lost, nothing left aside')
        # 5. the list is closed: two files, nothing else
        remote, a, b = make()
        try:
            PG.shelve(b, [zf], heads(b))
            c.ok(False, '', 'a path of a zone is refused by the shelf')
        except ValueError:
            c.ok(not aside(), '', 'a path outside the closed list is refused and nothing is written')
        # 6. the repository holds files of the zone this computer keeps, at the same paths (the ergonomist, M5 b): the pass goes on WITHOUT these files and says so; nothing is overwritten or lost on either side
        PU.write(a, True, False)      # the other computer has the tick: it may send the zone this one keeps
        put(a, zf, [9])
        put(a, idx, {'zones': {'de': {'cycle': 'c', 'v': 3}}})
        put(a, 'disponibilites/AAA/w3.json', {'x': 3})
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'A sends the same zone and a sheet')
        put(b, 'disponibilites/BBB/w4.json', {'y': 4})
        mine = rd(b, zf)
        r = DS.run(b, 'BBB', gesture=True)
        lsr = subprocess.run(['git', '-C', remote, 'ls-tree', '-r', '--name-only', 'main'], capture_output=True, text=True).stdout
        c.ok(r['ok'] and r.get('pushed') and r.get('code') == 'guard-held' and r.get('zones') == ['no'], str({k: r.get(k) for k in ('ok', 'code', 'zones', 'message')}), 'the pass goes on, and says the zone: closed code and the zones')
        c.ok(rd(b, zf) == mine and subprocess.run(['git', '-C', remote, 'show', f'main:{zf}'], capture_output=True, text=True).stdout == '[9]' and not aside(), '',
             'the file of this computer is kept, the repository keeps the other computer\'s; nothing is overwritten or lost, nothing is left aside')
        c.ok(Path(b, 'disponibilites', 'AAA', 'w3.json').is_file() and 'disponibilites/BBB/w4.json' in lsr, lsr[-200:], 'the rest is really exchanged: the sheets of both sides')
        # 7. a manifest of this computer that cannot be read: the received one stays, the copy is kept and said by a closed code
        remote, a, b = make()
        put(a, idx, {'zones': {'de': {'cycle': 'c', 'v': 2}}})
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'A sends the manifest')
        Path(b, *idx.split('/')).write_bytes(b'{ not json')
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(r['ok'] and r.get('shelf') == 'unreadable' and Path(b, 'local', 'held', 'index.json.unreadable').read_bytes() == b'{ not json' and json.loads(rd(b, idx))['zones'] == {'de': {'cycle': 'c', 'v': 2}}, str((r.get('shelf'), r.get('message'))),
             'an unreadable manifest of the computer: nothing is rewritten, the received one stays, the copy is kept and a closed code says it')
        # 8. S1 (Sécurité): a file of the computer that cannot be READ (busy, locked) is not touched: no merge, a closed code, nothing erased
        remote, a, b = make()
        put(a, idx, {'zones': {'de': {'cycle': 'c', 'v': 2}}})
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'A sends the manifest')
        mine = (rd(b, idx), rd(b, major))
        realread = PG._read

        def busy(path):
            if path.replace('\\', '/').endswith(idx):
                raise PermissionError('busy')
            return realread(path)
        PG._read = busy
        try:
            r = DS.run(b, 'BBB', gesture=True)
        finally:
            PG._read = realread
        c.ok(r['ok'] is False and r.get('code') == 'shelf-failed' and (rd(b, idx), rd(b, major)) == mine, str((r.get('code'), r.get('message'))[:200]), 'a manifest that cannot be read is neither replaced nor erased: no merge, the closed code shelf-failed')
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(r['ok'] and json.loads(rd(b, idx))['zones'].get('no') == {'cycle': 'c', 'v': 1}, str(r.get('message')), 'the next pass goes through and loses no entry')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I9', 'Data sync: git warnings, pending merge', 'I', static=True,
      rule="tools/data_sync.py: a git warning is never read as a path; a failed pass never leaves a merge pending; a pending merge is concluded or cancelled, never left to the user; a launcher commit checks it first; sia/base is committed by the user's gesture only")
def i9(c):
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    import regen_jobs as R
    tmp = Path(tempfile.mkdtemp(prefix='sog-sync-'))
    kept = DS.git_cmd, DS.resolve
    warn = "warning: in the working copy of 'references\\\\aircraft_fleet.js', LF will be replaced by CRLF the next time Git touches it"
    try:
        remote, a, b = (str(tmp / x) for x in ('remote.git', 'A', 'B'))
        sh = lambda *args, cwd=str(tmp): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)
        sh('init', '--bare', '-b', 'main', remote)
        sh('clone', '-q', remote, a)

        def put(root, rel, obj):
            p = Path(root, *rel.split('/'))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(obj), encoding='utf-8')
        week, other = 'disponibilites/AAA/2026-W44.json', 'disponibilites/AAA/2026-W45.json'
        put(a, week, {'updated_at': '2026-10-29T10:00:00Z', 'dispos': {'lun': 1}})
        c.ok(DS.run(a, 'AAA')['ok'], '', 'first pass of A')
        sh('clone', '-q', remote, b)
        for d in (a, b):
            sh('config', 'user.name', 'essai', cwd=d)
            sh('config', 'user.email', 'essai@example.invalid', cwd=d)
        # git qui écrit un avertissement CRLF sur sa sortie d'erreur à chaque commande (le cas du poste de l'utilisateur)
        shim = tmp / 'shim.py'
        shim.write_text('import subprocess, sys\nsys.stderr.write(%r + "\\n")\nsys.exit(subprocess.run(sys.argv[1:]).returncode)\n' % warn,
                        encoding='utf-8')
        DS.git_cmd = lambda *args: [sys.executable, str(shim), *kept[0](*args)]
        c.eq(DS.git(b, 'rev-parse', '--abbrev-ref', 'HEAD'), (0, 'main'), 'a warning on stderr is not part of the output', what='git() output')
        Path(b, 'references').mkdir()
        Path(b, 'references', 'aircraft_fleet.js').write_text('window.X = 1\n', encoding='utf-8')  # hors du pool, non suivi : intact
        # conflit sur la même fiche des deux côtés
        put(a, week, {'updated_at': '2026-10-29T11:00:00Z', 'dispos': {'lun': 'A'}})
        put(b, week, {'updated_at': '2026-10-29T12:00:00Z', 'dispos': {'lun': 'B'}})
        c.ok(DS.run(a, 'AAA')['ok'], '', 'A sends its version')
        r = DS.run(b, 'BBB')
        c.ok(r['ok'] and r['conflicts'], str(r)[:300], 'the conflict is resolved with git warnings in the output')
        c.ok(not Path(b, '.git', 'MERGE_HEAD').exists(), '', 'no merge left pending')
        c.ok(not [p for p in Path(b).iterdir() if p.name.startswith('warning')], str(list(Path(b).iterdir())), 'no file named after a git warning')
        # une erreur du lanceur pendant la résolution (OSError, comme open() sur une ligne d'avertissement) : fusion annulée
        sh('pull', '-q', cwd=a)
        put(a, week, {'updated_at': '2026-10-29T13:00:00Z', 'dispos': {'lun': 'A2'}})
        c.ok(DS.run(a, 'AAA')['ok'], '', 'A sends again')
        put(b, week, {'updated_at': '2026-10-29T14:00:00Z', 'dispos': {'lun': 'B2'}})
        head = lambda d: subprocess.run(['git', '-C', d, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()

        def boom(data, path):
            raise OSError(22, 'Invalid argument', path)
        DS.resolve = boom
        r = DS.run(b, 'BBB')
        DS.resolve = kept[1]
        c.ok(not r['ok'] and 'Erreur du lanceur' in r['message'], r['message'][:300], 'an exception ends the pass with a message for the page')
        c.ok(not Path(b, '.git', 'MERGE_HEAD').exists() and not DS.unmerged(b), '', 'the merge is cancelled, the repository is clean')
        c.eq(Path(b, 'references', 'aircraft_fleet.js').read_text(encoding='utf-8'), 'window.X = 1\n', 'a file outside the pool is untouched', what='outside file')
        c.ok(DS.run(b, 'BBB')['ok'], '', 'the next pass succeeds')
        # fusion laissée en attente, avec un fichier en conflit : annulée puis refaite
        sh('pull', '-q', cwd=a)
        put(a, week, {'updated_at': '2026-10-29T15:00:00Z', 'dispos': {'lun': 'A3'}})
        c.ok(DS.run(a, 'AAA')['ok'], '', 'A sends a third time')
        put(b, week, {'updated_at': '2026-10-29T16:00:00Z', 'dispos': {'lun': 'B3'}})
        sh('commit', '-qam', 'B3', cwd=b)
        sh('fetch', '-q', cwd=b)
        subprocess.run(['git', '-C', b, 'merge', 'origin/main'], capture_output=True)
        c.ok(Path(b, '.git', 'MERGE_HEAD').exists() and DS.unmerged(b) == [week], str(DS.unmerged(b)), 'a merge with a conflict is pending')
        c.ok(DS.merge_pending(b), '', 'merge_pending says so')
        cm = R.commit_outputs({'data': b, 'git_cmd': kept[0], 'git_env': DS.git_env}, 'BBB', ['sia/base/x.json'], 'x')
        c.ok(cm['commit'] is None and 'merge is pending' in (cm['warning'] or ''), str(cm), 'a launcher job does not commit during a pending merge')
        r = DS.run(b, 'BBB')
        c.ok(r['ok'] and r['settled'] == 'annulée' and 'annulée' in r['message'], str(r)[:300], 'a pending merge with conflicts is cancelled, then redone')
        c.ok(not Path(b, '.git', 'MERGE_HEAD').exists(), '', 'no merge left pending')
        # fusion laissée en attente sans conflit, avec un fichier hors du pool indexé avant l'interruption : annulée (jamais
        # conclue : le commit de fusion emporterait l'index), le fichier reste sur le poste, la fusion est refaite
        sh('pull', '-q', cwd=a)
        put(a, other, {'updated_at': '2026-10-29T17:00:00Z', 'dispos': {}})
        c.ok(DS.run(a, 'AAA')['ok'], '', 'A sends another week')
        sh('fetch', '-q', cwd=b)
        sh('merge', '--no-commit', '--no-ff', 'origin/main', cwd=b)
        put(b, 'AircraftDB/x.json', {'staged': True})
        sh('add', 'AircraftDB/x.json', cwd=b)
        c.ok(Path(b, '.git', 'MERGE_HEAD').exists() and not DS.unmerged(b), '', 'a merge without conflict is pending')
        r = DS.update(b, 'BBB')
        c.ok(r['ok'] and r['settled'] == 'annulée' and Path(b, *other.split('/')).is_file() and 'annulée' in r['message'], str(r)[:300],
             'a pending merge without conflict is cancelled, never concluded, then redone')
        tracked = subprocess.run(['git', '-C', b, 'cat-file', '-e', 'HEAD:AircraftDB/x.json'], capture_output=True).returncode == 0
        c.ok(not tracked and Path(b, 'AircraftDB', 'x.json').is_file(), f'tracked {tracked}', 'a file staged before the interruption stays on the computer, not committed')
        c.ok(not Path(b, '.git', 'MERGE_HEAD').exists(), '', 'no merge left pending')
        # sia/base : seul le geste « Synchroniser » la commite ; un passage de fond la garde sur le poste
        zone = 'sia/base/fr/2026-10-29/airports.json'
        put(b, zone, [1])
        r = DS.update(b, 'BBB')
        c.ok(r['ok'] and r['held'] == 1 and zone in DS.pool_changes(b), str(r)[:300], 'the update at start keeps sia/base on the computer')
        r = DS.run(b, 'BBB')
        c.ok(r['ok'] and r['held'] == 1 and zone in DS.pool_changes(b) and 'sia/base' not in r['message'], str(r)[:300],
             'a background pass keeps sia/base on the computer and says it by the number `held`, the sentence being the page\'s')
        r = DS.run(b, 'BBB', gesture=True)
        c.ok(r['ok'] and r['committed'] == 1 and not DS.pool_changes(b), str(r)[:300], 'the "Synchronise" gesture sends sia/base')
        c.ok('gesture: true' in (c.root / 'shared' / 'sync.js').read_text(encoding='utf-8'), '', 'the V2 button is a gesture')
        c.ok("gesture: reason === 'manual'" in (c.root / 'frame' / 'store' / 'frame_data.js').read_text(encoding='utf-8'), '',
             "the frame's exchange is a gesture only for a manual pass")
        # texte de git rendu à la page : ni identifiant d'adresse, ni chemin du poste ; chemins en conflit : la règle de data_file
        t = DS.clean_text(f'fatal: unable to access https://pilot:ghp_secret@example.invalid/x.git in {b}{os.sep}.git', b)
        c.ok('ghp_secret' not in t and 'pilot:' not in t and str(b) not in t and 'data' in t, t, 'git text cleaned of credentials and local paths')
        c.eq([DS.data_path(b, x) for x in ('a\\b.json', 'C:x.json', '../x.json', 'con.json', 'a/./b.json', '/x.json')], [''] * 6,
             'conflicting paths follow the data_file rule', what='refused paths')
        src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        pub = src[src.index('def aircraft_publish'):src.index('def vfr_publish')]
        c.ok(pub.index('merge_pending') < pub.index('copyfile'), '', 'the aircraft base checks for a pending merge before writing into data/')
        c.ok('détail est dans sa console' in src, '', 'a paired device gets a generic message on a failed synchronisation')
        # adresse https : aucune partie identifiant, le jeton seul en nom d'utilisateur compris (ssh : git@ reste normal)
        c.eq([bool(DS.REMOTE_RE.match(u)) for u in ('https://ghp_secret@github.com/a/b.git', 'https://u:p@host/a.git',
                                                     'https://github.com/a/b.git', 'git@github.com:a/b.git')], [False, False, True, True],
             'a https address with credentials is refused; ssh keeps its user', what='REMOTE_RE')
        sh('remote', 'set-url', 'origin', 'https://ghp_secret@example.invalid/x.git', cwd=b)
        c.ok('ghp_secret' not in DS.remote_info(b)['url'], DS.remote_info(b)['url'], 'the remote address given to the page has no token')
        sh('remote', 'set-url', 'origin', remote, cwd=b)
        # le drapeau gesture est une intention : un travail du module Données en cours garde sia/base quel que soit le drapeau
        import importlib
        L = importlib.import_module('launch')
        kept_regen = L.REGEN

        class Running:
            def view(self, id_=None):
                return {'job': {'id': 'x', 'set': 'base', 'verb': 'build', 'state': 'running'}}
        import time
        kept_data = L.DATA
        try:
            L.REGEN, L.DATA = None, b
            c.eq((L.sync_gesture({'gesture': True}), L.sync_gesture({'gesture': 'yes'}), L.sync_gesture({})), (True, False, False),
                 'the gesture flag counts only as true', what='sync_gesture without a job')
            L.REGEN = Running()
            c.eq(L.sync_gesture({'gesture': True}), False, 'a running job of the Data module keeps sia/base whatever the flag', what='sync_gesture during a job')
            # construction par la page V2 (dossier autorisé, sans le lanceur) : vue par l'heure des fichiers de sia/base
            L.REGEN = None
            zone2 = 'sia/base/ie/2026-10-29/airports.json'
            put(b, zone2, [2])
            c.eq(L.sync_gesture({'gesture': True}), False, 'a sia/base file written less than 10 min ago keeps sia/base', what='sync_gesture during a build')
            old = time.time() - 700
            os.utime(Path(b, *zone2.split('/')), (old, old))
            c.eq(L.sync_gesture({'gesture': True}), True, 'an older write is no build any more', what='sync_gesture after a build')
        finally:
            L.REGEN, L.DATA = kept_regen, kept_data
        # chemin réel de data/ (jonction des espaces de travail) retiré des textes de git
        j = tmp / 'J'
        if os.name == 'nt' and subprocess.run(['cmd', '/c', 'mklink', '/J', str(j), str(b)], capture_output=True).returncode == 0:
            t = DS.clean_text(f'error in {os.path.realpath(j)}{os.sep}x.json', str(j))
            c.ok(os.path.realpath(j) not in t, t, 'the real path behind a junction is cleaned too')
            os.rmdir(j)
        # fusion impossible à annuler (fichier apporté par la fusion, modifié depuis) : la page dit lequel mettre de côté
        sh('pull', '-q', cwd=a)
        put(a, other, {'updated_at': '2026-10-29T18:00:00Z', 'dispos': {'mar': 1}})
        c.ok(DS.run(a, 'AAA')['ok'], '', 'A sends a last change')
        sh('fetch', '-q', cwd=b)
        sh('merge', '--no-commit', '--no-ff', 'origin/main', cwd=b)
        put(b, other, {'updated_at': '2026-10-29T18:30:00Z', 'dispos': {'mer': 1}})
        r = DS.run(b, 'BBB')
        c.ok(not r['ok'] and other in r['message'] and 'copier ailleurs' in r['message'], r['message'][:300],
             'a merge that cannot be cancelled names the file to set aside')
        c.ge(src.count('data_sync.merge_pending(DATA)'), 3, 'the launcher\'s commits check for a pending merge first', what='merge_pending calls')
    finally:
        DS.git_cmd, DS.resolve = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I10', 'Launcher routes', 'I', static=True,
      rule='frame/INTEGRATION 6.1, R-C4 (30 Oct 2026, one list): the launcher publishes its table (route_table, GET /__setup/routes); the rule relay ⊂ local network ⊂ all, the relay set pinned; every route the frame or a module declares is in it; no route outside the table')
def i10(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    table = L.route_table()
    c.eq([(r['method'], r['path']) for r in table], sorted(L.ROUTES), 'the published table is the ROUTES table, sorted', what='table')
    relay = {(r['method'], r['path']) for r in table if r['relay']}
    lan = {(r['method'], r['path']) for r in table if r['public'] == 'lan'}
    c.ok(relay <= lan and lan <= set(L.ROUTES) and relay, json.dumps(sorted(relay - lan)) if relay - lan else '',
         'the rule: a relay route is a local network route, a local network route a route of the table')
    # the relay's set, pinned (Simplification on R-C4: the rule does not catch a workstation route marked relay=True by
    # mistake): a route more or less through the relay fails here and is added knowingly; /__relay/pair and /__relay/whoami
    # are answered by the relay's gate itself, outside the table (I13)
    c.eq(sorted(relay), sorted([('GET', '/__setup/status'), ('GET', '/__setup/changes'), ('POST', '/__setup/batch'), ('POST', '/__setup/sync'),
                                ('POST', '/__setup/net'), ('POST', '/__setup/ivao/oauth/start'), ('POST', '/__setup/ivao/oauth/revoke'),
                                ('GET', '/__setup/ivao/oauth'), ('GET', '/__relay/ivao/callback'),
                                ('POST', '/__setup/devices/forget-me')]),
         'the routes open to the relay: status, changes, batch, sync, net, the IVAO sign-in and its return, + la route par laquelle un appareil appairé s\'oublie', what='relay routes')
    # the local network's own set (« lan » without the relay), pinned the same way: one more or less is justified here
    c.eq(sorted(lan - relay), sorted([('GET', '/__setup/lnmperf'), ('GET', '/__setup/lnmperf-folder'), ('GET', '/__setup/sim/position'),
                                      ('POST', '/__setup/weather/demand')]),
         'the routes open to a paired device of the local network only: Little Navmap sheets, the simulator’s position, the on-demand world forecast (24 Dec 2026: no argument, no body, a closed word for an answer, Sécurisation OUI on 0c3f100127; never the relay)', what='lan-only routes')
    c.ok(all(p.startswith('/__setup/') or p == L.IVAO_CALLBACK for _, p in L.ROUTES), '', 'the table holds /__setup/ routes and IVAO\'s return only')
    c.eq(L.ROUTES[('GET', '/__setup/routes')][1:], ('poste', False), 'the table is published to the workstation only', what='GET routes')
    missing = [f'{m} {p} -> {v[0]}' for (m, p), v in L.ROUTES.items() if not callable(getattr(L.Setup, v[0], None))]
    c.eq(missing, [], 'each route names a method of the server', what='routes without handler')
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    body = src[src.index('    def do_GET('):src.index('    # ---------------------------------------------------------------- routes /__setup/')]
    left = re.findall(r"if (?:path|self\.path\.split\('\?'\)\[0\]) == '(/__setup/[^']+)'", body)
    c.eq(left, [], 'no /__setup/ route written outside the table in do_GET / do_POST', what='routes outside the table')
    used = set(re.findall(r"""['"`](?:/)?__setup/([a-z][a-z0-9/-]*)""", '\n'.join(
        Path(f).read_text(encoding='utf-8', errors='replace') for f in glob.glob(str(c.root / 'frame' / '**' / '*.js'), recursive=True))))
    known = {p[len('/__setup/'):] for _, p in L.ROUTES} | {'lnmperf', 'lnmperf-folder', 'upload'}
    c.eq(sorted(u for u in used if u.rstrip('/') not in known and not u.endswith('/')), [], 'every route the frame calls is in the table',
         what='frame routes unknown to the launcher')
    # the routes declared by a service screen or a module (launcher: { routes: [...] }): each in the table (a prefix « x/ »:
    # some route under it; « …/cancel »: the job's route)
    declared = set()
    for f in [*glob.glob(str(c.root / 'frame' / '**' / '*.js'), recursive=True), *glob.glob(str(c.root / 'modules' / '**' / '*.js'), recursive=True)]:
        if '/test/' in f.replace('\\', '/'):
            continue
        for block in re.findall(r'routes:\s*\[([^\]]*)\]', Path(f).read_text(encoding='utf-8', errors='replace')):
            declared |= set(re.findall(r"'([a-z][a-z0-9/_-]*)'", block))

    def covered(r):
        return any(k.startswith(r) for k in known) if r.endswith('/') else r in known or (r.endswith('/cancel') and r[:-7] in known)
    c.eq(sorted(r for r in declared if not covered(r)), [], 'every route a screen or a module declares is published', what='declared routes')
    c.ok(L.data_repo_url.__doc__ and 'jeton' in src[src.index('def data_repo_url'):src.index('def run(')], '', 'the data repository address never carries credentials')


@case('I11', 'GitLab secret of the launcher', 'I', static=True,
      rule='frame G1 (29 Oct): secrets/gitlab.json (instance, project, token) is registered like ead: the page gets « set » and the date, never a character')
def i11(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-secrets-'))
    kept = L.SECRETS
    try:
        L.SECRETS = str(tmp)
        (tmp / 'gitlab.json').write_text(json.dumps({'instance': 'https://gitlab.example', 'project': 'grp/data', 'token': 'glpat-SECRETVALUE1234',
                                                     'savedAt': {'token': '2026-10-29T22:00:00Z'}}), encoding='utf-8')
        v = L.secrets_view()['app']['gitlab']
        c.eq(sorted(v), ['instance', 'project', 'token'], 'the three fields of the service', what='fields')
        c.eq(v['token'], {'set': True, 'at': '2026-10-29T22:00:00Z'}, 'the token: set and when, nothing else', what='token view')
        text = json.dumps(L.secrets_view())
        c.ok('SECRETVALUE' not in text and '1234' not in text and 'grp/data' not in text and 'gitlab.example' not in text, text[:300],
             'not one character of the secret reaches the page')
    finally:
        L.SECRETS = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I12', 'GitLab project tokens of the pilots (launcher)', 'I', static=True,
      rule='frame G2 (29 Oct): the launcher creates, lists and revokes project access tokens with the administrator’s token, never handed back; a pilot’s token returned once')
def i12(c):
    import importlib
    import io
    import json
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-g2-'))
    kept = L.SECRETS, L.NO_REDIRECT_OPEN
    calls = []

    class Resp:
        def __init__(self, status, body):
            self.status, self.body = status, body

        def read(self):
            return self.body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake(req, timeout=0, what=''):
        calls.append((req.get_method(), req.full_url, req.get_header('Private-token'), json.loads(req.data) if req.data else None))
        if req.get_method() == 'POST':
            return Resp(201, json.dumps({'id': 7, 'name': 'ABC', 'expires_at': '2027-10-29', 'token': 'glpat-PILOT'}).encode())
        if req.get_method() == 'DELETE':
            raise urllib.error.HTTPError(req.full_url, 403, 'Forbidden', {}, io.BytesIO(b'{"message": "403 glpat-ADMIN-SECRET refused"}'))
        return Resp(200, json.dumps([{'id': 7, 'name': 'ABC', 'scopes': ['api'], 'access_level': 30, 'active': True, 'revoked': False,
                                      'token': 'should-not-leak'}]).encode())
    try:
        L.SECRETS, L.NO_REDIRECT_OPEN = str(tmp), fake
        c.eq(L.gitlab_tokens().get('status'), 409, 'no secret on the workstation: refused', what='without secret')
        (tmp / 'gitlab.json').write_text(json.dumps({'instance': 'http://gitlab.example', 'project': 'grp/data', 'token': 'glpat-ADMIN-SECRET'}), encoding='utf-8')
        c.eq(L.gitlab_tokens().get('status'), 409, 'an instance that is not https: refused', what='http instance')
        (tmp / 'gitlab.json').write_text(json.dumps({'instance': 'https://gitlab.example', 'project': 'grp/data', 'token': 'glpat-ADMIN-SECRET'}), encoding='utf-8')
        lst = L.gitlab_tokens()
        c.ok(lst['ok'] and lst['tokens'][0]['name'] == 'ABC' and 'should-not-leak' not in json.dumps(lst), json.dumps(lst)[:200], 'the list: names and dates, never a value')
        cr = L.gitlab_token_create({'trigram': 'abc', 'days': 365})
        m, url, tok, body = calls[-1]
        c.ok(cr['ok'] and cr['token'] == 'glpat-PILOT' and url.endswith('/projects/grp%2Fdata/access_tokens') and tok == 'glpat-ADMIN-SECRET'
             and body['name'] == 'ABC' and body['access_level'] == 30 and body['scopes'] == ['api'], str((url, body)), 'a Developer token with api scope, named after the trigram, returned once')
        c.eq([L.gitlab_token_create({'trigram': 'x'}).get('status'), L.gitlab_token_create({'trigram': 'ABC', 'days': 400}).get('status'),
              L.gitlab_token_revoke({'id': 'x'}).get('status')], [400, 400, 400], 'refused: a bad trigram, over 365 days, an id that is not a number', what='checks')
        rv = L.gitlab_token_revoke({'id': 7})
        c.ok(rv['ok'] is False and 'glpat-ADMIN-SECRET' not in json.dumps(rv), json.dumps(rv), 'a refusal never shows the administrator’s token')
        # un jeton qui n'est pas celui d'un pilote (nom hors trigramme) : jamais révoqué ici
        L.NO_REDIRECT_OPEN = lambda req, timeout=0, what='': Resp(200, json.dumps({'id': 9, 'name': 'owner-bot'}).encode())
        c.eq(L.gitlab_token_revoke({'id': 9}).get('status'), 403, 'only a pilot token is revoked', what='revoke another token')
        # le vrai ouvreur du lanceur : une redirection n'est jamais suivie, le jeton n'arrive jamais à un autre hôte
        import http.server
        import threading
        got = []

        class Other(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                got.append(self.headers.get('PRIVATE-TOKEN'))
                self.send_response(200)
                self.end_headers()

            def log_message(self, *a):
                pass

        other = http.server.HTTPServer(('127.0.0.1', 0), Other)

        class Hop(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(302)
                self.send_header('Location', f'http://127.0.0.1:{other.server_port}/steal')
                self.end_headers()

            def log_message(self, *a):
                pass

        hop = http.server.HTTPServer(('127.0.0.1', 0), Hop)
        for s_ in (other, hop):
            threading.Thread(target=s_.serve_forever, daemon=True).start()
        try:
            try:
                L.NO_REDIRECT.open(L._gitlab_request(f'http://127.0.0.1:{hop.server_port}/x', 'GET', None, 'glpat-ADMIN-SECRET'), timeout=5)
                followed = True
            except urllib.error.HTTPError as e:
                followed = e.code != 302
            c.ok(not followed and got == [], str(got), 'a 302 to another host is an error, the token never reaches it')
        finally:
            hop.shutdown()
            other.shutdown()
        src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        c.ok("@route('GET', '/__setup/gitlab/tokens', public='poste')" in src and "'/__setup/gitlab/tokens/revoke', public='poste'" in src, '', 'workstation-only routes')
    finally:
        L.SECRETS, L.NO_REDIRECT_OPEN = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I108', 'A test launcher (--no-sim) starts with the network cut: only the exact hosts of --net leave the workstation (tools/net_guard.py)', 'I', static=True,
      rule='Securisation (14 Dec 2026), rule asked by the ergonomist: a test launcher starts with the network off; it opens only for the step the user authorised, and for it alone. '
           'A test said to be "without network" had let the launcher read the NAT routes online')
def i107(c):
    import importlib
    import json
    import time
    sys.path.insert(0, str(c.root / 'tools'))
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    NG, T = importlib.import_module('net_guard'), importlib.import_module('relay_trial')

    def refused(value):
        try:
            NG.hosts_of([value])
            return False
        except ValueError:
            return True

    wrong = ['*', '*.example.org', 'all', 'localhost', '.example.org', 'example.org.', 'a..b', '', 'https://example.org', 'example.org:443', 'example.org/x',
             'a.example.org,b.example.org']
    c.eq([v for v in wrong if not refused(v)], [], '--net takes an exact host name only', what='accepted')
    c.eq(NG.hosts_of(['NMS.aim.faa.gov', 'nms.aim.faa.gov']), ['nms.aim.faa.gov'], 'the hosts are lower-cased, once each')
    # the probe runs in its own process (the guard changes socket and http.client for good). Its witness, posed BEFORE the guard, lets nothing but
    # 127.0.0.1 through: even with a broken guard, nothing of this case leaves the workstation
    probe = r"""
import http.server, json, os, socket, subprocess, sys, threading, urllib.request
asked, dialled, got = [], [], []
_res, _con = socket.getaddrinfo, socket.socket.connect
def w_res(host, *a, **k):
    asked.append(str(host))
    if str(host) not in ('127.0.0.1', 'localhost', '192.0.2.1'):   # 192.0.2.1 : an address written in figures, resolving it sends nothing
        raise socket.gaierror(socket.EAI_NONAME, 'witness')
    return _res(host, *a, **k)
def w_con(self, address):
    dialled.append(str(address[0]))
    if address[0] != '127.0.0.1':
        raise OSError('witness')
    return _con(self, address)
socket.getaddrinfo, socket.socket.connect = w_res, w_con


class Proxy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        got.append(self.path)
        self.send_response(200)
        self.send_header('Content-Length', '2')
        self.end_headers()
        self.wfile.write(b'ok')

    def do_CONNECT(self):
        got.append('CONNECT ' + self.path)
        self.send_error(502)

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Proxy)
threading.Thread(target=srv.serve_forever, daemon=True).start()
local = 'http://127.0.0.1:%d' % srv.server_port
through = sys.argv[1] == 'proxy'     # an opener with a local proxy, built BEFORE the guard (as the launcher's openers are at import)
if through:
    os.environ['http_proxy'] = os.environ['https_proxy'] = local
opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http': local, 'https': local} if through else {}))
sys.path.insert(0, sys.argv[2])
import net_guard, regen_jobs
opened = net_guard.cut(sys.argv[3:])

def get(url):
    try:
        return opener.open(url, timeout=5).read().decode()
    except OSError as e:
        return 'refused' if 'coup' in str(e) else 'other: ' + str(e)[:80]

out = {'ext': get('http://example.invalid/a'), 'tls': get('https://example.invalid/b'), 'open': get('http://open.example.invalid/c')}
try:
    socket.create_connection(('192.0.2.1', 80), timeout=2)
    out['ip'] = 'connected'
except OSError as e:
    out['ip'] = 'refused' if 'coup' in str(e) else 'other: ' + str(e)[:80]
try:
    socket.gethostbyname('example.invalid')
    out['name'] = 'resolved'
except OSError as e:
    out['name'] = 'refused' if 'coup' in str(e) else 'other: ' + str(e)[:80]
regen_jobs.CHILD_KEEP.update(net_guard.inherited())
kid = {k.upper(): v for k, v in regen_jobs.child_env().items()}
out['job'] = [kid.get('HTTPS_PROXY'), kid.get('NO_PROXY'), kid.get('GIT_ALLOW_PROTOCOL'), kid.get('SOG_NO_WEATHER_AUTO'),
              all('GIT_CONFIG_KEY_%d' % i in kid and 'GIT_CONFIG_VALUE_%d' % i in kid for i in range(int(kid.get('GIT_CONFIG_COUNT') or 0)))]
if not through:     # git, the way a job runs it: a proxy of its own configuration does not win, ssh is closed
    def git(url):
        r = subprocess.run(['git', 'ls-remote', url], capture_output=True, text=True, errors='replace', timeout=60, env=regen_jobs.git_child_env())
        return r.stderr.strip()[-300:] if r.returncode else 'reached'
    out['git'], out['ssh'] = git('https://example.invalid/x.git'), git('git@example.invalid:x.git')
out.update(asked=asked, dialled=dialled, got=got, door=net_guard.DOOR)
print(json.dumps(out))
"""
    tmp = Path(tempfile.mkdtemp(prefix='sog-netguard-'))
    try:
        (tmp / 'gitconfig').write_text('[http]\n\tproxy = http://proxy.invalid:3128\n', encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if k.lower() not in T.PROXY_NAMES and not k.upper().startswith(('GIT_', 'SOG_'))}
        env.update(GIT_CONFIG_GLOBAL=str(tmp / 'gitconfig'), GIT_CONFIG_NOSYSTEM='1')

        def run(mode, *net):
            r = subprocess.run([sys.executable, '-c', probe, mode, str(c.root / 'tools'), *net], capture_output=True, text=True, errors='replace',
                               timeout=150, env=env, cwd=str(tmp))
            try:
                return json.loads(r.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                return {'failed': r.stderr[-600:]}

        r = run('door')
        c.eq([r.get(k) for k in ('ext', 'tls', 'open', 'ip', 'name')], ['refused'] * 5, 'no --net: no name, no connection leaves the workstation', what=str(r))
        c.eq([[h for h in r.get('asked', []) if h not in ('127.0.0.1', 'localhost', '192.0.2.1')], [h for h in r.get('dialled', []) if h != '127.0.0.1']], [[], []],
             'nothing but the workstation reaches the resolver or the socket', what=str(r))
        door = r.get('door')
        c.eq(r.get('job'), [door, 'localhost,127.0.0.1,::1', 'file:http:https', '1', True], 'a job of the launcher keeps the guard in its reduced environment')
        c.ok('127.0.0.1' in r.get('git', '') and 'proxy.invalid' not in r.get('git', ''), str(r.get('git')), 'git goes to the closed door, not to the proxy of its configuration')
        c.ok("not allowed" in r.get('ssh', ''), str(r.get('ssh')), 'git over ssh is closed')
        r = run('proxy')
        c.eq([r.get('ext'), r.get('tls'), r.get('got')], ['refused', 'refused', []], 'an opener built before the guard, through a local proxy: the target is judged', what=str(r))
        r = run('proxy', 'open.example.invalid')
        # an opened host is outside the proxy (no_proxy): it goes to the resolver, here the witness; the other host does not
        c.eq(['witness' in str(r.get('open')), r.get('ext'), [h for h in r.get('asked', []) if h.endswith('example.invalid')], r.get('got')],
             [True, 'refused', ['open.example.invalid'], []], '--net opens that exact host, and it alone', what=str(r))
        c.eq((r.get('job') or [None, None])[1], 'localhost,127.0.0.1,::1,open.example.invalid', 'the jobs have the same single host')
        # the wiring: the guard is posed before the launcher reads anything
        src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        body = src[src.index('def main():'):]
        c.ok(0 < body.find('net_guard.start(') < body.find('ensure_data()'), body.find('net_guard.start('), 'main(): cut before the data is read')
        data = tmp / 'data'
        data.mkdir()
        (data / 'data_tree.js').write_text('window.DATA_TREE = {}\n', encoding='utf-8')
        watch = tmp / 'watch'
        watch.mkdir()
        benv = dict(T.bench_env(str(watch), True), PYTHONUNBUFFERED='1')
        # --net without --no-sim: refused by the arguments, before anything (called through main(): no launcher of the bench without --no-sim)
        r = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv.pop(1)); import launch; launch.main()', str(c.root / 'tools'),
                            '--net', 'example.org', '--no-browser', '--port', str(T.free_port()), '--data', str(data)],
                           capture_output=True, text=True, errors='replace', timeout=60, env=benv)
        c.ok(r.returncode == 2 and '--net' in r.stderr, (r.returncode, r.stderr[-200:]), '--net without --no-sim: refused at start')
        port = T.free_port()
        out = tmp / 'console.txt'
        with open(out, 'wb') as f:
            p = subprocess.Popen([sys.executable, os.path.join(str(c.root), 'tools', 'launch.py'), '--port', str(port), '--no-browser', '--no-sim',
                                  '--data', str(data)], stdout=f, stderr=subprocess.STDOUT, cwd=str(c.root), env=benv)
            try:
                st = 0
                for _ in range(60):
                    try:
                        st = T.req(port, 'GET', '/__setup/status', f'127.0.0.1:{port}', headers={'X-SOG-Setup': '1'})[0]
                        break
                    except OSError:
                        time.sleep(0.5)
            finally:
                p.terminate()
                try:
                    p.wait(10)
                except subprocess.TimeoutExpired:
                    p.kill()
        said = out.read_text(encoding='utf-8', errors='replace')
        c.ok(st == 200 and 'seau coup' in said, (st, said[:400]), 'the test launcher says at start that the network is cut')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I13', 'Relay mode of the launcher (R1a)', 'I', static=True,
      rule='frame R1a (29 Oct): behind the reverse proxy on 127.0.0.1, https only, a paired device only, the relay routes only, the author from the device token, codes issued on the workstation, revocable; never with the local network; the pairing page never framed, same origin only; a dedicated port for the relay (everything on it is the relay), a proxy request on the interface port refused')
def i13(c):
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    import importlib
    T = importlib.import_module('relay_trial')
    T.run(lambda name, ok, info='': c.ok(ok, str(info), name), str(c.root))


@case('I14', 'IVAO OpenID through the relay (launcher)', 'I', static=True,
      rule='frame R1b (29 Oct): code + PKCE S256, the secret on the relay only (client_secret_basic), the state bound to the device and used once, endpoints from the discovery, refresh by the relay')
def i14(c):
    import base64
    import hashlib
    import importlib
    import json
    import urllib.parse
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-oidc-'))
    kept = L.SECRETS, L.NO_REDIRECT_OPEN, dict(L._ivao_oidc)
    seen, ch, rev = [], [''], ['yes']

    class Resp:
        def __init__(self, b):
            self.b = b

        def read(self):
            return self.b

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake(req, timeout=20, what=''):
        seen.append((req.full_url, req.get_header('Authorization'), req.data))
        if 'well-known' in req.full_url:
            return Resp(json.dumps({'authorization_endpoint': 'https://opensso.ivao.aero/authorize', 'token_endpoint': 'https://api.ivao.aero/oauth/token',
                                    **({'revocation_endpoint': 'https://api.ivao.aero/oauth/revoke'} if rev[0] else {})}).encode())
        if req.full_url.endswith('/revoke'):
            if rev[0] == 'refuse':
                raise L.urllib.error.HTTPError(req.full_url, 400, 'bad', {}, None)
            return Resp(b'')
        f = urllib.parse.parse_qs(req.data.decode())
        if f['grant_type'][0] == 'authorization_code':
            assert base64.urlsafe_b64encode(hashlib.sha256(f['code_verifier'][0].encode()).digest()).decode().rstrip('=') == ch[0], 'PKCE'
        return Resp(json.dumps({'access_token': 'AT', 'refresh_token': 'RT', 'expires_in': 3600, 'scope': 'tracker'}).encode())
    try:
        L.SECRETS, L.NO_REDIRECT_OPEN = str(tmp), fake
        L._ivao_oidc.update(meta=None, at=0.0, pending={})
        no = L.ivao_oauth_start('d1', 'https://relay/__relay/ivao/callback')
        c.eq((no.get('status'), no.get('redirect'), no.get('relay')), (409, 'https://relay/__relay/ivao/callback', True),
             'no IVAO application: refused, with the exact return address to declare and where (relay)', what='without secret')
        # IVAO's code is shown only for a sign-in in progress of this device; a third-party link « ?error=xyz » is a stray return
        c.eq(L.ivao_oauth_finish('nope', '', 'invalid_client', '', 'http://127.0.0.1:8000/__relay/ivao/callback').get('error'), 'state',
             'an « error » without a sign-in in progress is not IVAO\'s: « state »', what='forged IVAO refusal')
        c.eq(L.ivao_oauth_finish('nope', 'C', '', '', 'http://127.0.0.1:8000/__relay/ivao/callback').get('error'), 'state',
             'a return without a sign-in in progress (no IVAO error): « state »', what='forged or expired return')
        no = L.ivao_oauth_start('', 'http://127.0.0.1:8000/__relay/ivao/callback')
        c.eq((no.get('redirect'), no.get('relay')), ('http://127.0.0.1:8000/__relay/ivao/callback', False),
             'on the workstation: its own return address, not the relay', what='without secret, workstation')
        (tmp / 'ivao_oauth.json').write_text(json.dumps({'clientId': 'cid', 'clientSecret': 'S3CRET', 'discovery': 'https://api.ivao.aero/.well-known/openid-configuration'}), encoding='utf-8')
        s = L.ivao_oauth_start('d1', 'https://relay/__relay/ivao/callback')
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(s['url']).query)
        ch[0] = q['code_challenge'][0]
        c.ok(s['ok'] and s['url'].startswith('https://opensso.ivao.aero/authorize?') and q['code_challenge_method'] == ['S256'] and 'S3CRET' not in s['url']
             and q['redirect_uri'] == ['https://relay/__relay/ivao/callback'], s['url'][:160], 'the authorization address from the discovery, PKCE S256, never the secret')
        c.eq(L.ivao_oauth_finish(q['state'][0], 'C', '', 'd2', 'https://relay/__relay/ivao/callback'), {'ok': False, 'error': 'state'},
             'another device cannot use the state', what='state of another device')
        s = L.ivao_oauth_start('d1', 'https://relay/__relay/ivao/callback')
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(s['url']).query)
        ch[0] = q['code_challenge'][0]
        r = L.ivao_oauth_finish(q['state'][0], 'C', '', 'd1', 'https://relay/__relay/ivao/callback')
        auth = seen[-1][1] or ''
        c.ok(r['ok'] and r['access_token'] == 'AT' and auth.startswith('Basic ') and base64.b64decode(auth[6:]).decode() == 'cid:S3CRET',
             str(r)[:120], 'the code exchanged with client_secret_basic and the PKCE verifier')
        c.eq(L.ivao_oauth_finish(q['state'][0], 'C', '', 'd1', 'https://relay/__relay/ivao/callback').get('error'), 'state', 'a state is used once', what='state again')
        c.ok(not hasattr(L, 'ivao_oauth_refresh') and ('POST', '/__setup/ivao/oauth/refresh') not in L.ROUTES, '',
             'no refresh route while nothing reads a renewed token (R-C3)')
        s = L.ivao_oauth_start('d4', 'https://relay/__relay/ivao/callback')
        st = urllib.parse.parse_qs(urllib.parse.urlsplit(s['url']).query)['state'][0]
        c.eq(L.ivao_oauth_finish(st, '', 'access_denied', 'd4', 'https://relay/__relay/ivao/callback').get('error'), 'ivao:access_denied',
             'IVAO\'s refusal of a sign-in in progress of this device: its code', what='IVAO refusal')
        # Délier : révocation chez IVAO (RFC 7009), client authentifié ; sans point de révocation ou refusée : revoked faux
        rv = L.ivao_oauth_revoke('RT-long-enough')
        last = seen[-1]
        c.ok(rv == {'ok': True, 'revoked': True} and last[0] == 'https://api.ivao.aero/oauth/revoke' and (last[1] or '').startswith('Basic ')
             and urllib.parse.parse_qs(last[2].decode()).get('token') == ['RT-long-enough'], str((rv, last[0])), 'unlink revokes the token at IVAO, client authenticated')
        rev[0] = 'refuse'
        c.eq(L.ivao_oauth_revoke('RT-long-enough'), {'ok': True, 'revoked': False}, 'a refused revocation is said', what='revocation refused')
        rev[0] = ''
        L._ivao_oidc.update(meta=None, at=0.0)
        c.eq(L.ivao_oauth_revoke('RT-long-enough'), {'ok': True, 'revoked': False}, 'no revocation endpoint: said, the device erases anyway',
             what='no revocation endpoint')
        # 3 demandes en cours au plus par appareil (100 en tout)
        c.eq([bool(L.ivao_oauth_start('d3', 'https://relay/__relay/ivao/callback').get('ok')) for _ in range(4)], [True, True, True, False],
             'three sign-ins in progress per device at most', what='pending per device')
        # retour sur le poste : l'état d'une demande en cours du poste, sans le consommer
        s = L.ivao_oauth_start('', 'http://127.0.0.1:8000/__relay/ivao/callback')
        st = urllib.parse.parse_qs(urllib.parse.urlsplit(s['url']).query)['state'][0]
        c.ok(L.ivao_state_open(st, '', 'http://127.0.0.1:8000/__relay/ivao/callback') and not L.ivao_state_open(st, 'd1', 'http://127.0.0.1:8000/__relay/ivao/callback')
             and not L.ivao_state_open(st, '', 'https://relay/__relay/ivao/callback') and not L.ivao_state_open('nope', '', 'http://127.0.0.1:8000/__relay/ivao/callback')
             and L.ivao_state_open(st, '', 'http://127.0.0.1:8000/__relay/ivao/callback'), '', 'the workstation return needs a state of the workstation in progress, not consumed by the check')
        # l'exception de _refused, sur un gestionnaire du poste : toutes les conditions, sinon refusé comme avant
        def refused(path, method='GET', **hd):
            h = L.Setup.__new__(L.Setup)
            h.command, h.path, h.port, h.client_address = method, path, 8000, ('127.0.0.1', 50000)
            h.server = type('Srv', (), {})()
            h.headers = {'Host': '127.0.0.1:8000', 'Sec-Fetch-Site': 'cross-site', **hd}
            return h._refused()
        nav = {'Sec-Fetch-Dest': 'document', 'Sec-Fetch-Mode': 'navigate'}
        cb = f'{L.IVAO_CALLBACK}?state={st}&code=C'
        c.eq([refused(cb, **nav), refused(cb, **{**nav, 'Sec-Fetch-Mode': 'no-cors'}), refused(cb, **{**nav, 'Sec-Fetch-Dest': 'image'}),
              refused(cb, 'POST', **nav), refused(f'{L.IVAO_CALLBACK}?state=nope&code=C', **nav), refused('/frame/index.html', **nav),
              refused(cb, **{**nav, 'Host': 'evil.example'})],
             ['', 'autre site', 'autre site', 'autre site', 'ivao-state', 'autre site', 'hôte'],
             'IVAO\'s return on the workstation: exact path, GET, document navigation, a state of the workstation; nothing else opened',
             what='workstation return')
        # 31 Oct 2026: an unknown or expired state in a top-level navigation goes to the frame's error; the reason of a refused
        # return is said (never the state itself); the frame is reached by a page of this origin, never by a redirect (the
        # chain from IVAO stayed cross-site and the frame's own page was refused)
        old = dict(L._ivao_oidc['pending'][st])
        L._ivao_oidc['pending'][st]['at'] = old['at'] - L.IVAO_STATE_TTL - 1
        expired = refused(cb, **nav)
        L._ivao_oidc['pending'][st] = old
        c.eq([L.ivao_state_why('nope', '', 'http://127.0.0.1:8000/__relay/ivao/callback'), L.ivao_state_why(st, '', 'https://relay/__relay/ivao/callback'),
              L.ivao_state_why(st, '', 'http://127.0.0.1:8000/__relay/ivao/callback'), expired],
             ['inconnu', 'autre adresse de retour', '', 'ivao-state'], 'the reason of a refused return; an expired state goes to the frame’s error', what='refusal reasons')
        hop = L.frame_hop_page('error=state').decode('utf-8')
        c.ok('http-equiv="refresh" content="0;url=/frame/index.html#ivao-return?error=state"' in hop and '<script' not in hop and 'no-referrer' in hop,
             hop[:200], 'the frame reached by a page of this origin (meta refresh, no script, no referrer)')
        lsrc0 = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        c.ok("send_header('Location', loc)" not in lsrc0 and '<a href="/frame/">' in lsrc0, '', 'no redirect to the frame from the return; the refusal page leads to the V3 frame')
        c.eq(L.ROUTES[('POST', '/__setup/ivao/oauth/start')][1:], ('lan', True), 'start is a relay route', what='route public')
        # R-C3: the return is one declared route; through the relay it passes the origin check (the device's gate checked it),
        # a paired device of the local network never; the special cases of the relay gate and of do_GET are gone
        c.eq(L.ROUTES[('GET', L.IVAO_CALLBACK)], ('_ivao_callback', 'lan', True), 'the IVAO return is a declared route', what='callback route')

        def relay_refused(path, lan=False):
            h = L.Setup.__new__(L.Setup)
            h.command, h.path, h.port, h.client_address = 'GET', path, 8001, ('127.0.0.1', 50000)
            h.server = type('Srv', (), {'relay': not lan, 'lan': lan})()
            h.headers = {'Host': 'relay.example.test', 'Sec-Fetch-Site': 'cross-site'}
            return h._ivao_return(path.split('?')[0])
        c.eq([relay_refused(f'{L.IVAO_CALLBACK}?state=x&code=C'), relay_refused('/frame/index.html'), relay_refused(L.IVAO_CALLBACK, lan=True)],
             [True, False, False], 'through the relay the return passes the origin check; nothing else; never from the local network',
             what='relay return')
        lsrc = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        c.ok("== IVAO_CALLBACK and not self._lan()" not in lsrc and 'if path == IVAO_CALLBACK:' not in lsrc and 'OIDC_OPEN' not in lsrc
             and 'GITLAB_OPENER' not in lsrc and lsrc.count('outbound.opener(_NoRedirect') == 1, '',
             'one place for the return, one no-redirect opener')
        src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        c.ok("url = f'/frame/index.html#ivao-return?{frag}'" in src and "'Referrer-Policy', 'no-referrer'" in src, '', 'the tokens leave by the fragment of the frame address, no referrer')
    finally:
        L.SECRETS, L.NO_REDIRECT_OPEN = kept[0], kept[1]
        L._ivao_oidc.clear()
        L._ivao_oidc.update(kept[2])
        shutil.rmtree(tmp, ignore_errors=True)


@case('I15', 'Rewritten history of the data repository: refused, then taken up by a gesture', 'I', static=True,
      rule='frame 30 Oct 2026 (the data repository was rewritten and force-pushed): no common ancestor is never merged, nothing lost; the gesture keeps the old branch in refs/sog/, carries the pool files onto the new history, never pushes a file outside the pool')
def i15(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('data_sync')
    tmp = Path(tempfile.mkdtemp(prefix='sog-rewritten-'))

    def g(cwd, *a):
        r = subprocess.run(['git', '-C', str(cwd), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
        return r.returncode, (r.stdout + r.stderr).strip()

    def put(repo, rel, text):
        f = repo / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding='utf-8')

    try:
        bare, a, b, v = tmp / 'remote.git', tmp / 'a', tmp / 'b', tmp / 'verify'
        g(tmp, 'init', '-q', '--bare', '-b', 'main', str(bare))
        g(tmp, 'clone', '-q', str(bare), str(a))
        for k, val in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            g(a, 'config', k, val)
        put(a, 'cr/ABC/a.json', '{"v": 1}\n')
        put(a, 'cr/XYZ/b.json', '{"v": 1}\n')
        put(a, 'notes.txt', 'socle\n')
        put(a, 'raw/source.bin', 'x' * 2000)
        put(a, 'cr/ABC/[ab].json', '{"glob": 1}\n')  # a name that is also a pattern (it matches a.json and b.json)
        put(a, 'cr/ABC/b.json', '{"b": 1}\n')
        g(a, 'add', '-A')
        g(a, 'commit', '-qm', 'one')
        g(a, 'rm', '-q', 'raw/source.bin')
        g(a, 'commit', '-qm', 'two: the raw source removed')
        g(a, 'push', '-q', '-u', 'origin', 'main')
        g(tmp, 'clone', '-q', str(bare), str(b))  # the pilot's workstation
        for k, val in (('user.name', 'pilote'), ('user.email', 'pilote@example.invalid')):
            g(b, 'config', k, val)
        # on the workstation: a pool file committed, a file outside the pool committed, a pool change in progress
        put(b, 'cr/ABC/a.json', '{"v": 2}\n')
        g(b, 'commit', '-qam', 'local pool change')
        put(b, 'notes.txt', 'local, never pushed\n')
        put(b, 'outils/mémo é.txt', 'mon mémo\n')  # outside the pool, added here, an accented name
        g(b, 'add', '-A')
        g(b, 'commit', '-qam', 'local change outside the pool')
        g(b, '--literal-pathspecs', 'rm', '-q', '--', 'cr/ABC/[ab].json')
        g(b, '-c', 'core.quotePath=false', 'commit', '-qm', 'local deletion of a file named like a pattern')
        put(b, 'cr/ABC/pending.json', '{"p": 1}\n')
        # the rewrite: same tree, a new history, force-pushed; then another pilot writes on the new history
        g(a, 'checkout', '-q', '--orphan', 'new')
        g(a, 'commit', '-qm', 'rewritten')
        g(a, 'push', '-q', '-f', 'origin', 'new:main')
        put(a, 'cr/XYZ/new.json', '{"n": 1}\n')
        g(a, 'add', '-A')
        g(a, 'commit', '-qm', 'another pilot, on the new history')
        g(a, 'push', '-q', 'origin', 'new:main')
        r = D.run(str(b), 'ABC')
        c.ok(not r['ok'] and r.get('code') == 'rewritten' and 'réécrit' in r['message'] and not r['pushed'], json.dumps(r, ensure_ascii=False)[:300],
             'a pass refuses the rewritten history: no merge, said clearly')
        c.ok((b / 'cr' / 'ABC' / 'pending.json').read_text(encoding='utf-8') == '{"p": 1}\n' and not (b / '.git' / 'MERGE_HEAD').exists(), '',
             'nothing lost, no merge left open')
        st = D.status(str(b))
        c.ok(st['rewritten'] and st['divergence']['level'] == 'alert' and any(x['code'] == 'rewritten' for x in st['divergence']['reasons']),
             json.dumps(st['divergence']), 'the status says it, as an alert')
        p = D.rewritten_plan(str(b))
        c.eq((p['ok'], p['rewritten'], p['commits'], sorted(p['files']), sorted(p['kept'])),
             (True, True, 4, ['cr/ABC/[ab].json', 'cr/ABC/a.json', 'cr/ABC/pending.json'], ['notes.txt', 'outils/mémo é.txt']),
             'the plan: the workstation’s commits since the common state (the refused pass committed the change in progress), the pool files carried, the file outside the pool kept',
             what='plan')
        c.eq(D.rewritten_resume(str(b), 'ab1').get('ok'), False, 'an invalid trigram is refused', what='trigram')
        r = D.rewritten_resume(str(b), 'ABC')
        refs = g(b, 'for-each-ref', '--format=%(refname)', 'refs/sog/')[1].split()
        c.ok(r['ok'] and r['moved'] >= 1 and len(refs) == 1 and refs[0] == r['ref'] and refs[0].startswith('refs/sog/avant-reecriture-'),
             json.dumps(r, ensure_ascii=False)[:300], 'taken up: the old branch kept in refs/sog/avant-reecriture-<date>')
        r = D.run(str(b), 'ABC')
        c.ok(r['ok'] and r['pushed'], json.dumps(r, ensure_ascii=False)[:300], 'the next pass receives the new history and sends')
        g(tmp, 'clone', '-q', str(bare), str(v))
        got = {k: (v / k).read_text(encoding='utf-8') if (v / k).exists() else None
               for k in ('cr/ABC/a.json', 'cr/ABC/b.json', 'cr/ABC/[ab].json', 'cr/ABC/pending.json', 'cr/XYZ/new.json', 'notes.txt',
                         'outils/mémo é.txt', 'raw/source.bin')}
        c.eq(got, {'cr/ABC/a.json': '{"v": 2}\n', 'cr/ABC/b.json': '{"b": 1}\n', 'cr/ABC/[ab].json': None, 'cr/ABC/pending.json': '{"p": 1}\n',
                   'cr/XYZ/new.json': '{"n": 1}\n', 'notes.txt': 'socle\n', 'outils/mémo é.txt': None, 'raw/source.bin': None},
             'on the remote: the workstation’s pool files (a name like a pattern deleted alone, its look-alikes kept), the other pilot’s file, '
             'never a file outside the pool', what='remote')
        c.eq([(b / 'notes.txt').read_text(encoding='utf-8'), (b / 'outils' / 'mémo é.txt').read_text(encoding='utf-8')],
             ['local, never pushed\n', 'mon mémo\n'], 'the files outside the pool are copied back into data/ as they were, never sent', what='copied back')
        c.eq(g(b, 'merge-base', 'origin/main', refs[0])[0], 1, 'the old history is never pushed back (no common ancestor with the remote)',
             what='old history on the remote')
        c.ok(not D.status(str(b))['rewritten'] and D.rewritten_plan(str(b), fetch=False)['rewritten'] is False, '', 'afterwards: nothing to take up')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I16', 'Pairing from its own page; paths are names, never patterns; the GitHub transport follows no redirect', 'I', static=True,
      rule='security review of the inventory (30 Oct 2026): the local network pairing POST same-origin only (as the relay); every file path sent to git literal (adopt, resolve, the commits); redirect: \'error\' in both transports')
def i16(c):
    import importlib
    import io
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    D = importlib.import_module('data_sync')
    # 1. le POST d'appairage du réseau local, sur un gestionnaire du lanceur : refusé d'un autre site ou sans origine
    def pair(headers):
        h = L.Setup.__new__(L.Setup)
        body = b'code=000000&next=/frame/'
        h.command, h.path, h.port, h.client_address = 'POST', '/__lan/pair', 8000, ('192.168.1.20', 50000)
        h.server = type('Srv', (), {'lan': True})()
        h.headers = {'Host': '192.168.1.10:8000', 'Content-Length': str(len(body)), **headers}
        h.rfile = io.BytesIO(body)
        got = []
        h._lan_page = lambda nxt, code=200, msg='': got.append(code)
        h._lan_lang = lambda: 'fr'
        h._lan_pair()
        return got
    c.eq([pair({'Sec-Fetch-Site': 'cross-site', 'Origin': 'https://evil.example'}), pair({}), pair({'Origin': 'http://evil.example'})],
         [[403], [403], [403]], 'the local network pairing refuses another site and a POST without origin', what='pairing from elsewhere')
    ok = [pair({'Sec-Fetch-Site': 'same-origin'}), pair({'Origin': 'http://192.168.1.10:8000'})]
    c.ok(all(x and x[0] != 403 for x in ok), str(ok), 'its own page is heard (same-origin, or the workstation\u2019s origin)')
    # 2. adopt : « [ab].json » absent du poste n'emporte pas a.json (le motif aurait remis la version du dépôt sur celle du poste)
    tmp = Path(tempfile.mkdtemp(prefix='sog-literal-'))

    def g(cwd, *a):
        r = subprocess.run(['git', '-C', str(cwd), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
        return r.returncode, (r.stdout + r.stderr).strip()
    try:
        bare, a, data = tmp / 'remote.git', tmp / 'a', tmp / 'data'
        g(tmp, 'init', '-q', '--bare', '-b', 'main', str(bare))
        g(tmp, 'clone', '-q', str(bare), str(a))
        for k, v in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            g(a, 'config', k, v)
        (a / 'cr' / 'X').mkdir(parents=True)
        (a / 'cr' / 'X' / '[ab].json').write_text('{"updated_at": "2020-01-01T00:00:00Z", "v": "glob"}\n', encoding='utf-8')
        (a / 'cr' / 'X' / 'a.json').write_text('{"updated_at": "2020-01-01T00:00:00Z", "v": "remote"}\n', encoding='utf-8')
        g(a, 'add', '-A')
        g(a, 'commit', '-qm', 'one')
        g(a, 'push', '-q', '-u', 'origin', 'main')
        (data / 'cr' / 'X').mkdir(parents=True)
        (data / 'cr' / 'X' / 'a.json').write_text('{"updated_at": "2030-01-01T00:00:00Z", "v": "local"}\n', encoding='utf-8')
        kept_re = D.REMOTE_RE
        D.REMOTE_RE = re.compile(r'.+')  # a local bare repository stands for the remote (no network)
        try:
            r = D.adopt(str(data), bare.as_posix(), 'ABC')
        finally:
            D.REMOTE_RE = kept_re
        got = json.loads((data / 'cr' / 'X' / 'a.json').read_text(encoding='utf-8'))['v']
        c.ok(r.get('ok') and got == 'local' and (data / 'cr' / 'X' / '[ab].json').is_file(), json.dumps(r, ensure_ascii=False)[:300] + f' a.json: {got}',
             'adopt takes « [ab].json » alone; the workstation\u2019s newer a.json is kept')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    src = (c.root / 'tools' / 'data_sync.py').read_text(encoding='utf-8')
    bare_paths = [ln.strip() for ln in src.splitlines() if re.search(r"git\(data, [^)]*'--', (\*?changes|\*?tracked|p|path)\b", ln) and 'env=' not in ln]
    c.eq(bare_paths, [], 'every git call given file paths in data_sync is literal (lit())', what='calls with paths as patterns')
    # 3. les transports GitHub et GitLab : une redirection est une erreur, le jeton n'est jamais recopié — depuis R-C6, leur
    # seul appel est celui de la base commune (transport_git.js)
    gh, gl, base = ((c.root / 'frame' / 'store' / f'transport_{n}.js').read_text(encoding='utf-8') for n in ('github', 'gitlab', 'git'))
    c.ok("redirect: 'error'" in base and base.count('await fetch(') == 1 and 'fetch(' not in gh and 'fetch(' not in gl
         and 'G.caller(' in gh and 'G.caller(' in gl, '', 'both transports refuse a redirect (their one fetch, in the shared base)')


@case('I17', 'Launcher jobs « aircraft »: fetch to the caches, build without network, purge the caches only, publish with a plan first', 'I', static=True,
      rule='V3 § 10.34 A1 (Settings asked, base/* contract): fetch never writes the base, build is offline, purge never removes a tracked file, publish dry is a plan; GET regen/verbs lists the loaded verbs')
def i17(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    A = importlib.import_module('regen.aircraft')
    L = importlib.import_module('launch')
    c.eq(L.ROUTES.get(('GET', '/__setup/regen/verbs'), ('', ''))[1], 'poste', 'GET regen/verbs: the workstation only', what='verbs route')
    c.eq((A.check_codes({'codes': ['a320', 'C30J']}), A.check_codes({'codes': ['A3 20']}), A.check_codes({'codes': 'A320'})),
         ({'codes': ['A320', 'C30J']}, None, None), 'codes are ICAO designators, nothing guessed', what='codes check')
    tmp = Path(tempfile.mkdtemp(prefix='sog-aircraft-'))
    kept = A.ROOT, A.ADB, A.SCRIPT
    try:
        root, data = tmp / 'suite', tmp / 'data'
        adb = root / 'AircraftDB'
        adb.mkdir(parents=True)
        (data / 'airline').mkdir(parents=True)
        (data / 'airline' / 'fleet.json').write_text(json.dumps({'aircraft': [{'type': 'C30J'}, {'type': 'A332'}, {'type': 'x y'}]}), encoding='utf-8')
        c.eq(A.fleet_codes(str(data)), ['A332', 'C30J'], 'no code given: the fleet\u2019s types', what='fleet codes')
        (adb / 'aircraft_db.js').write_text('window.AIRCRAFT_DB = {"OLD": {}};\n', encoding='utf-8')
        (adb / 'aircraft_perf.js').write_text('window.AIRCRAFT_PERF = {};\n', encoding='utf-8')
        # a fake updater: says its arguments, fills a cache, writes where --out / --perf-out say
        fake = tmp / 'fake_update.py'
        fake.write_text("""import json, os, sys
a = sys.argv[1:]
print('ARGS ' + json.dumps([x for i, x in enumerate(a) if x != '--lib-dirs' and (i == 0 or a[i - 1] != '--lib-dirs')]))      # the long package folders (--lib-dirs, K1980) would be cut by the log
open(os.path.join(os.getcwd(), 'aircraft_http_cache.json'), 'a').write('x')
for flag in ('--out', '--perf-out'):
    if flag in a:
        open(a[a.index(flag) + 1], 'w').write('written by ' + a[0])
""", encoding='utf-8')
        A.ROOT, A.ADB, A.SCRIPT = str(root), str(adb), str(fake)
        ctx = {'data': str(data), 'secrets': str(tmp / 's'), 'git_cmd': None, 'git_env': dict}
        job = RJ.Job('aircraft', 'fetch', {'codes': []})
        r = A.fetch(job, {'codes': []}, ctx)
        c.ok(r['ok'] and r['codes'] == ['A332', 'C30J'] and r['steps'] == ['types', 'apd', 'simbrief'], json.dumps(r)[:300], 'fetch runs the three steps for the fleet\u2019s types')
        c.eq((adb / 'aircraft_db.js').read_text(encoding='utf-8'), 'window.AIRCRAFT_DB = {"OLD": {}};\n', 'fetch never writes the base (copies thrown away)', what='base after fetch')
        c.ok((adb / 'aircraft_http_cache.json').is_file(), '', 'fetch fills the cache')
        c.ok(not any('--no-network' in ln for ln in job.data['log']), str(job.data['log'][:3]), 'fetch uses the network')
        job = RJ.Job('aircraft', 'build', {'codes': ['C30J']})
        r = A.build(job, {'codes': ['C30J']}, ctx)
        args = [json.loads(ln[5:]) for ln in job.data['log'] if ln.startswith('ARGS ')]
        c.ok(r['ok'] and (adb / 'aircraft_db.js').read_text(encoding='utf-8').startswith('written by') and '--no-network' in args[0] and '--no-network' in args[2],
             json.dumps(args)[:300], 'build writes the base, types and SimBrief without network')
        c.eq(args[0][args[0].index('--overrides') + 1], str(data / 'references' / 'aircraft_overrides.json'), 'the manual overrides of the served data', what='overrides')
        # purge: the caches only, dry first; a tracked file kept
        (adb / 'icao_doc8643_cache').mkdir()
        (adb / 'icao_doc8643_cache' / 'part2.pdf').write_text('pdf', encoding='utf-8')
        subprocess.run(['git', 'init', '-q', str(root)], capture_output=True)
        subprocess.run(['git', '-C', str(root), 'add', 'AircraftDB/icao_doc8643_cache/part2.pdf'], capture_output=True)
        ctx_git = {**ctx, 'git_cmd': lambda *a: ['git', *a]}
        r = A.purge(RJ.Job('aircraft', 'purge', {'dry': True}), {'dry': True}, ctx_git)
        c.ok(r['ok'] and r['dry'] and r['removed']['files'] == 1 and (adb / 'aircraft_http_cache.json').is_file() and r['warnings'][0]['code'] == 'kept-tracked',
             json.dumps(r), 'purge dry: the plan, nothing removed, the tracked file kept')
        r = A.purge(RJ.Job('aircraft', 'purge', {'dry': False}), {'dry': False}, ctx_git)
        c.ok(r['ok'] and not (adb / 'aircraft_http_cache.json').exists() and (adb / 'icao_doc8643_cache' / 'part2.pdf').is_file()
             and (adb / 'aircraft_db.js').is_file(), json.dumps(r), 'purge: the cache gone, the tracked file and the base kept')
        # publish: dry is the plan; a real one needs a trigram
        calls = []
        ctx_pub = {**ctx, 'aircraft_publish': lambda author, apply: calls.append((author, apply)) or {'ok': True, 'remove': [], 'copy': [{'path': 'AircraftDB/aircraft_db.js'}]}}
        r = A.publish(RJ.Job('aircraft', 'publish', {'dry': True}), {'dry': True}, ctx_pub)
        c.ok(r['ok'] and r['copy'] and calls == [('', False)], str((r, calls)), 'publish dry: the plan, nothing written')
        r = A.publish(RJ.Job('aircraft', 'publish', {'dry': False}), {'dry': False}, ctx_pub)
        c.eq(r.get('reason'), 'no-author', 'a real publish needs a trigram', what='publish without author')
        r = A.publish(RJ.Job('aircraft', 'publish', {'dry': False}, author='ABC'), {'dry': False}, ctx_pub)
        c.ok(r['ok'] and calls[-1] == ('ABC', True), str(calls), 'a real publish, in the author\u2019s name')
        c.eq(A.check_dry({}), {'dry': True}, 'purge and publish are dry unless told otherwise', what='dry default')
        # the job's subprocesses get a reduced environment: never the launcher's credentials
        os.environ['EAD_PASSWORD'] = 'not-for-scripts'
        try:
            env = RJ.child_env()
            c.ok('EAD_PASSWORD' not in env and env.get('PYTHONIOENCODING') == 'utf-8' and 'PATH' in {k.upper() for k in env}, str(sorted(env))[:200],
                 'a job subprocess never sees the launcher credentials')
        finally:
            del os.environ['EAD_PASSWORD']
        # purge: a junction inside a cache, to a folder outside, is never followed
        outside = tmp / 'outside'
        outside.mkdir()
        (outside / 'precious.txt').write_text('keep', encoding='utf-8')
        link = adb / 'icao_doc8643_cache' / 'evil'
        made = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(outside)], capture_output=True) if os.name == 'nt' else None
        if made is not None and made.returncode == 0:
            r = A.purge(RJ.Job('aircraft', 'purge', {'dry': False}), {'dry': False}, ctx_git)
            c.ok((outside / 'precious.txt').is_file() and any(w['code'] == 'unsafe-path' for w in r['warnings']), json.dumps(r),
                 'a junction to a folder outside AircraftDB/ is refused, its files kept')
            os.rmdir(link)
    finally:
        A.ROOT, A.ADB, A.SCRIPT = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I18', 'Launcher jobs « vfr »: the VAC of a cycle to the cache, one commit of sia/vfr/ from it, the cache purged', 'I', static=True,
      rule='V3 § 10.34 A1 (Settings asked, base/* contract): the address computed by the launcher, a missing chart is not a failure, a cycle not published is said, build refuses without the cache, writes sia/vfr/ once, purge keeps what is outside local/')
def i18(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    V = importlib.import_module('regen.vfr')
    c.eq((V.check_fetch({'cycle': '2026-10-01', 'icaos': ['LFBD']})['icaos'], V.check_fetch({'cycle': '2026/10/01'}), V.check_fetch({'icaos': ['EGLL']}),
          V.check_purge({})), (['LFBD'], None, None, {'cycle': None, 'dry': True}), 'a cycle date, French codes only, purge dry by default', what='checks')
    tmp = Path(tempfile.mkdtemp(prefix='sog-vfr-'))
    kept = V.GET, V.PAUSE
    asked = []
    try:
        data = tmp / 'data'
        base = data / 'sia' / 'base' / 'fr' / '2026-10-01'
        base.mkdir(parents=True)
        (base / 'aerodromes.json').write_text(json.dumps({'data': [{'icao': 'LFBD'}, {'icao': 'LFXX'}, {'icao': ''}, {'icao': 'EGLL'}]}), encoding='utf-8')
        ctx = {'data': str(data), 'secrets': str(tmp / 's'), 'git_cmd': None, 'git_env': dict}
        V.PAUSE = 0
        V.GET = lambda url: asked.append(url) or ((404, b'') if 'LFXX' in url else (200, b'%PDF-1.4 fake'))
        r = V.fetch(RJ.Job('vfr', 'fetch', {}), {'cycle': '2026-10-01', 'icaos': []}, ctx)
        c.ok(r['ok'] and (r['fetched'], r['notPublished']) == (1, 1) and (data / 'local' / 'vac' / '2026-10-01' / 'AD-2.LFBD.pdf').is_file(), json.dumps(r),
             'the base French aerodromes: one chart cached, a missing one is not a failure')
        c.ok(all(u.startswith('https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_01_OCT_2026/Atlas-VAC/') for u in asked), str(asked),
             'the address computed by the launcher')
        asked.clear()
        r = V.fetch(RJ.Job('vfr', 'fetch', {}), {'cycle': '2026-10-01', 'icaos': []}, ctx)
        c.eq((r['unchanged'], len([u for u in asked if 'LFBD' in u])), (1, 0), 'a chart of the cycle already cached is not asked again', what='cache')
        V.GET = lambda url: (404, b'')
        r = V.fetch(RJ.Job('vfr', 'fetch', {}), {'cycle': '2026-10-01', 'icaos': ['LFXX']}, ctx)
        c.eq(r.get('reason'), 'not-published', 'no chart at all: the cycle is not published yet', what='not published')
        c.eq(V.fetch(RJ.Job('vfr', 'fetch', {}), {'cycle': '2026-11-26', 'icaos': []}, ctx).get('reason'), 'no-base', 'no base for that cycle: said', what='no base')
        c.eq(V.build(RJ.Job('vfr', 'build', {}), {'cycle': '2026-11-26'}, ctx).get('reason'), 'no-cache', 'build without the cache: refused', what='build without cache')
        # build: the compiler and the strict check stand in; the real write and one commit of sia/vfr/
        sys.path.insert(0, str(c.root / 'tools' / 'report-vfr'))
        core, imp = importlib.import_module('vfr_core'), importlib.import_module('vfr_import')
        k2 = core.compile_corpus, imp.plan
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(data)], capture_output=True)
        for k, v in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            subprocess.run(['git', '-C', str(data), 'config', k, v], capture_output=True)
        (data / 'README').write_text('x', encoding='utf-8')
        subprocess.run(['git', '-C', str(data), 'add', 'README'], capture_output=True)
        subprocess.run(['git', '-C', str(data), 'commit', '-qm', 'init'], capture_output=True)
        try:
            core.compile_corpus = lambda *a, **k: {'errors': [{'icao': 'LFBD', 'error': 'bad page'}], 'summary': {}}
            r = V.build(RJ.Job('vfr', 'build', {}), {'cycle': '2026-10-01'}, ctx)
            c.ok(r['reason'] == 'failed' and r['failed'][0]['item'] == 'LFBD' and not (data / 'sia' / 'vfr').exists(), json.dumps(r), 'a compilation error: nothing written')
            core.compile_corpus = lambda *a, **k: {'errors': [], 'summary': {}}
            imp.plan = lambda compiled, d, **k: {'ok': True, 'errors': [], 'summary': {'aerodromes': 1}, 'changed': ['sia/vfr/LFBD.json'], 'remove': [],
                                            'files': {'sia/vfr/LFBD.json': b'{"icao": "LFBD"}\n'}}
            ctx_git = {**ctx, 'git_cmd': lambda *a: ['git', *a], 'git_env': dict}
            r = V.build(RJ.Job('vfr', 'build', {}, author='ABC'), {'cycle': '2026-10-01'}, ctx_git)
            log = subprocess.run(['git', '-C', str(data), 'log', '-1', '--format=%an %s', '--name-only'], capture_output=True, text=True).stdout
            c.ok(r['ok'] and r['commit'] and 'ABC' in log and 'sia/vfr/LFBD.json' in log, json.dumps(r) + log, 'build: sia/vfr/ written and one commit in the author name')
        finally:
            core.compile_corpus, imp.plan = k2
        # purge: dry first; a junction to a folder outside local/ refused
        r = V.purge(RJ.Job('vfr', 'purge', {}), {'cycle': None, 'dry': True}, ctx)
        c.ok(r['dry'] and r['removed']['files'] >= 1 and (data / 'local' / 'vac' / '2026-10-01' / 'AD-2.LFBD.pdf').is_file(), json.dumps(r), 'purge dry: the plan, nothing removed')
        outside = tmp / 'outside'
        outside.mkdir()
        (outside / 'precious.pdf').write_text('keep', encoding='utf-8')
        link = data / 'local' / 'vac' / '2026-10-01' / 'evil'
        made = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(outside)], capture_output=True) if os.name == 'nt' else None
        r = V.purge(RJ.Job('vfr', 'purge', {}), {'cycle': None, 'dry': False}, ctx)
        c.ok(r['ok'] and not (data / 'local' / 'vac' / '2026-10-01' / 'AD-2.LFBD.pdf').exists() and (data / 'sia' / 'vfr' / 'LFBD.json').is_file()
             and (outside / 'precious.pdf').is_file(), json.dumps(r), 'purge: the cache gone, sia/vfr/ and a folder outside local/ kept')
        if made is not None and made.returncode == 0:
            c.ok(any(w['code'] == 'unsafe-path' for w in r['warnings']), json.dumps(r), 'the junction is said as an unsafe path')
            if os.path.lexists(link):
                os.rmdir(link)
    finally:
        V.GET, V.PAUSE = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I19', 'Launcher jobs « proc » per State, and the rules every job shares (download, merge, environment)', 'I', static=True,
      rule='V3 § 10.34 A1 (Settings asked) and the security review of ab0258453: LF by the eAIP and K by the CIFP to the cache, an EAD State refused without a call (EAD_BASIC § 1), build offline with one commit per State and the index merged, nothing written while a merge waits, downloads capped and kept on their host, subprocesses with a reduced environment')
def i19(c):
    import http.server
    import importlib
    import json
    import threading
    sys.path.insert(0, str(c.root / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    P = importlib.import_module('regen.proc')
    S = importlib.import_module('proc_sia')
    c.eq((P.check_states({'states': ['LF', 'K']}), P.check_states({'states': []}), P.check_states({'states': ['lf']}), P.check_states_purge({'states': ['LF']})),
         ({'states': ['K', 'LF']}, None, None, {'states': ['LF'], 'dry': True}), 'State prefixes only, purge dry by default', what='checks')
    tmp = Path(tempfile.mkdtemp(prefix='sog-proc-'))
    kept = P.GET, P.EAIP_PAUSE, P._cycle, S.read_aerodrome
    asked = []
    try:
        data = tmp / 'data'
        data.mkdir()
        ctx = {'data': str(data), 'secrets': str(tmp / 's'), 'git_cmd': None, 'git_env': dict}
        P._cycle = lambda d: '2026-10-29'
        P.EAIP_PAUSE = 0
        menu = b'<a href="FR-AD-2.LFBD-fr-FR.html">LFBD</a>'
        page = b'<a href="Cartes/LFBD/AD_2_LFBD_DATA_CODE_01.pdf">x</a><a href="Cartes/LFBD/AD_2_LFBD_ADC.pdf">y</a>'

        def fake(url):
            asked.append(url)
            if url.endswith('FR-menu-fr-FR.html'):
                return menu
            if url.endswith('FR-AD-2.LFBD-fr-FR.html'):
                return page
            if url.endswith('.pdf'):
                return b'%PDF-1.4 fake'
            if url.endswith('.zip'):
                return b'PK\x03\x04 fake'
            raise OSError('http-404')
        P.GET = fake
        r = P.states_fetch(RJ.Job('proc', 'fetch', {}), {'states': ['ED', 'K', 'LF', 'ZZ']}, ctx)
        cache = data / 'local' / 'eaip' / '2026-10-29'
        c.ok((cache / 'FR-AD-2.LFBD-fr-FR.html').is_file() and (cache / 'AD_2_LFBD_DATA_CODE_01.pdf').is_file() and not (cache / 'AD_2_LFBD_ADC.pdf').exists()
             and (data / 'local' / 'cifp' / '2026-10-29' / 'CIFP_261029.zip').is_file(), json.dumps(r), 'LF: the page and its coding tables (not the charts); K: the CIFP of the cycle')
        c.eq(sorted((f['state'], f['error']) for f in r['failed']), [('ED', 'ead-per-aerodrome'), ('ZZ', 'no-source')],
             'an EAD State refused (one aerodrome per gesture), an unknown prefix said', what='refused States')
        c.ok(not any('ead' in u.lower() for u in asked) and all(u.startswith(('https://www.sia.aviation-civile.gouv.fr/', 'https://aeronav.faa.gov/')) for u in asked),
             str(asked), 'no call for the EAD State; the addresses computed by the launcher')
        asked.clear()
        r = P.states_fetch(RJ.Job('proc', 'fetch', {}), {'states': ['K', 'LF']}, ctx)
        c.eq((r['fetched'], len([u for u in asked if not u.endswith('FR-menu-fr-FR.html')])), (0, 0), 'what is cached is not asked again', what='second fetch')
        # build: offline, the index merged, one commit per State; nothing written while a merge waits
        asked.clear()
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(data)], capture_output=True)
        for k, v in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            subprocess.run(['git', '-C', str(data), 'config', k, v], capture_output=True)
        out = data / 'proc' / '2026-10-29'
        out.mkdir(parents=True)
        (out / 'index.json').write_text(json.dumps({'schema': 1, 'cycle': '2026-10-29', 'aerodromes': {'KJFK': {'SID': 1}}}), encoding='utf-8')
        (data / '.gitignore').write_text('local/\n', encoding='utf-8')  # like the data template: the workstation's caches are never tracked
        subprocess.run(['git', '-C', str(data), 'add', '-A'], capture_output=True)
        subprocess.run(['git', '-C', str(data), 'commit', '-qm', 'init'], capture_output=True)
        used = []

        def fake_read(eaip, icao, cache_dir, resolve=None, say=print, rows_dir=None, step=None, get=None, vac_exists=None):
            used.append(get(f'{eaip}/html/eAIP/FR-AD-2.{icao}-fr-FR.html')[:2])
            return {'procedures': [{'kind': 'SID'}, {'kind': 'APP'}], 'warnings': [], 'formats': []}
        S.read_aerodrome = fake_read
        (data / '.git' / 'MERGE_HEAD').write_text('x', encoding='utf-8')
        ctx_git = {**ctx, 'git_cmd': lambda *a: ['git', *a], 'git_env': dict}
        c.eq(P.states_build(RJ.Job('proc', 'build', {}), {'states': ['LF']}, ctx_git).get('reason'), 'merge-pending', 'a merge waits: nothing written', what='merge pending')
        r = P.fetch('eaip')(RJ.Job('proc', 'eaip-fetch', {}), {'icao': 'LFBD'}, ctx_git)
        c.ok(r.get('reason') == 'failed' and 'merge' in r.get('message', '') and not asked, json.dumps(r), 'one aerodrome (eaip-fetch) refused too, before any call')
        (data / '.git' / 'MERGE_HEAD').unlink()
        r = P.states_build(RJ.Job('proc', 'build', {}, author='ABC'), {'states': ['LF']}, ctx_git)
        idx = json.loads((out / 'index.json').read_text(encoding='utf-8'))
        c.ok(r['ok'] and r['built'] == {'LF': 1} and r['commits'].get('LF') and used == [b'<a'] and set(idx['aerodromes']) == {'KJFK', 'LFBD'},
             json.dumps(r) + json.dumps(idx), 'build LF from the cache only, one commit, the other States kept in the index')
        c.eq(asked, [], 'build asks nothing on the network', what='calls during build')
        # purge: the cache only, never proc/; a junction refused
        r = P.states_purge(RJ.Job('proc', 'purge', {}), {'states': ['LF', 'K'], 'dry': True}, ctx_git)
        c.ok(r['dry'] and r['removed']['files'] >= 3 and (cache / 'FR-AD-2.LFBD-fr-FR.html').is_file(), json.dumps(r), 'purge dry: the plan')
        outside = tmp / 'outside'
        outside.mkdir()
        (outside / 'keep.pdf').write_text('k', encoding='utf-8')
        made = subprocess.run(['cmd', '/c', 'mklink', '/J', str(cache / 'evil'), str(outside)], capture_output=True) if os.name == 'nt' else None
        r = P.states_purge(RJ.Job('proc', 'purge', {}), {'states': ['LF', 'K'], 'dry': False}, ctx_git)
        c.ok(r['ok'] and not (cache / 'FR-AD-2.LFBD-fr-FR.html').exists() and (out / 'LFBD.json').is_file() and (outside / 'keep.pdf').is_file(), json.dumps(r),
             'purge: the cache gone, proc/ and a folder outside kept')
        if made is not None and made.returncode == 0 and os.path.lexists(cache / 'evil'):
            os.rmdir(cache / 'evil')
    finally:
        P.GET, P.EAIP_PAUSE, P._cycle, S.read_aerodrome = kept
        shutil.rmtree(tmp, ignore_errors=True)
    # the shared download: capped, never redirected to another host

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/away':
                self.send_response(302)
                self.send_header('Location', f'http://localhost:{self.server.server_port}/big')
                self.end_headers()
                return
            body = b'x' * 5000
            self.send_response(200)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f'http://127.0.0.1:{srv.server_port}'
        st, body = RJ.download(base + '/big', 10)
        c.eq((st, len(body)), (200, 5000), 'a response under the cap is read', what='download')
        try:
            RJ.download(base + '/big', 10, max_bytes=1000)
            capped = False
        except RJ.TooLarge:
            capped = True
        c.ok(capped, '', 'a response over the cap is stopped')
        st, body = RJ.download(base + '/away', 10)
        c.eq((st, body), (302, b''), 'a redirect to another host is refused', what='redirect')
    finally:
        srv.shutdown()
        srv.server_close()
    src = (c.root / 'tools' / 'regen' / 'base.py').read_text(encoding='utf-8') + (c.root / 'tools' / 'regen' / 'base_sources.py').read_text(encoding='utf-8')
    # the browser is started by base.launch_browser (SOG-0038: bound to the launcher), which gives the reduced environment unless the caller passes its own
    c.ok("kw.setdefault('env', regen_jobs.child_env())" in src and 'env=regen_jobs.git_child_env()' in src and 'git_env() if git_env else os.environ' not in src, '',
         'the headless browser (launch_browser) and git of the base set run with the reduced environment')


@case('I20', 'Outgoing requests of the launcher: one named User-Agent, every failure said in the console without a secret', 'I', static=True,
      rule='Simplification 30 Oct (the user’s IVAO trial: « IVAO discovery: HTTPError », nothing in the console; Cloudflare answers 403 to urllib’s default User-Agent): « SOG-launcher/<version> (+project) » on every outgoing request, the HTTP code in the messages, host, path and code in the console, never a parameter, header or token')
def i20(c):
    import contextlib
    import http.server
    import importlib
    import io as _io
    import json
    import threading
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    OB = importlib.import_module('outbound')
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            ua = self.headers.get('User-Agent') or ''
            seen.append(ua)
            if self.path.startswith('/away'):  # a redirect to another host (localhost is not 127.0.0.1 for the rule)
                self.send_response(302)
                self.send_header('Location', f'http://localhost:{self.server.server_port}/aero')
                self.end_headers()
                return
            if ua.startswith('Python-urllib') or self.path.startswith('/deny'):  # like Cloudflare in front of api.ivao.aero
                self.send_response(403)
                self.end_headers()
                return
            body = json.dumps({'authorization_endpoint': 'https://opensso.ivao.aero/authorize', 'token_endpoint': 'https://api.ivao.aero/token'}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        do_HEAD = do_GET

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{srv.server_port}'
    try:
        c.ok(re.fullmatch(r'SOG-launcher/[0-9A-Za-z.+-]+ \(\+https://framagit\.org/asr/flight_planner\)', OB.UA) and OB.VERSION != '0', OB.UA,
             'the User-Agent names the launcher, its version (config/repository_tree) and the project')
        # the server refuses urllib's default: the launcher's openers get through
        L = importlib.import_module('launch')
        RJ = importlib.import_module('regen_jobs')
        AF = importlib.import_module('aero_fetch')
        S = importlib.import_module('proc_sia')
        kept = dict(L._ivao_oidc)
        try:
            L._ivao_oidc.update(meta=None, at=0.0)
            meta = L.ivao_oidc_meta(base + '/.well-known/openid-configuration')
        finally:
            L._ivao_oidc.clear()
            L._ivao_oidc.update(kept)
        c.eq(meta.get('token_endpoint'), 'https://api.ivao.aero/token', 'the IVAO discovery passes a server that refuses urllib’s User-Agent', what='discovery')
        with L.NO_REDIRECT_OPEN(base + '/api', timeout=5, what='GitLab') as r:
            r.read()
        st, _ = RJ.download(base + '/file', 5)
        AF.get(base + '/aero')
        S.fetch(base + '/sia')
        S.url_exists(base + '/vac')
        c.eq(st, 200, 'a job’s download too', what='download')
        c.ok(seen and all(u == OB.UA for u in seen), json.dumps(seen), 'every request carried the launcher’s User-Agent (discovery, GitLab, job, aero_fetch, SIA, HEAD)')
        c.ok(importlib.import_module('proc_ead').UA.endswith(OB.UA), importlib.import_module('proc_ead').UA, 'EAD keeps a browser prefix, then the launcher named')
        # one redirect rule for every source: never to another host (AeroDB's pending note on 38a9d39b7)
        refused = []
        with contextlib.redirect_stdout(_io.StringIO()):
            for name, call in (('aero_fetch', lambda: AF.get(base + '/away')), ('SIA', lambda: S.fetch(base + '/away')), ('urlopen', lambda: OB.urlopen(base + '/away', timeout=5))):
                try:
                    call()
                    refused.append((name, False))
                except urllib.error.HTTPError as e:
                    refused.append((name, e.code == 302 and 'another host' in str(e.reason)))
        c.eq(refused, [('aero_fetch', True), ('SIA', True), ('urlopen', True)], 'a redirect off the starting host is refused', what='redirects')
        c.eq(RJ.download(base + '/away', 5)[0], 302, 'a job’s download too (its status, nothing read)', what='download redirect')
        # a failure: one console line, host, path and code; never the query, a header or a token
        out = _io.StringIO()
        req = L._gitlab_request(base + '/deny/projects?private_token=glpat-SECRET-1', 'GET', None, 'glpat-SECRET-2')
        with contextlib.redirect_stdout(out):
            try:
                L.NO_REDIRECT_OPEN(req, timeout=5, what='GitLab')
                failed = None
            except urllib.error.HTTPError as e:
                failed = OB.reason(e)
            try:
                S.url_exists(base + '/deny/vac.pdf')
            except Exception:
                pass
        line = out.getvalue()
        c.eq(failed, 'HTTP 403', 'the reason is the HTTP code', what='reason')
        c.ok('GitLab' in line and f'127.0.0.1/deny/projects : HTTP 403' in line and 'SECRET' not in line and 'private_token' not in line, line,
             'the console says the service, host, path and code; no parameter, no token')
        c.ok(line.count('[sortant]') == 2, line, 'the failed HEAD is said too (a 403 is no absence)')
        out = _io.StringIO()
        with contextlib.redirect_stdout(out):
            RJ.download(base + '/file', 5)
        c.eq(out.getvalue(), '', 'a success writes nothing', what='console after a success')
    finally:
        srv.shutdown()
        srv.server_close()
    # the messages carry the code; no bare urlopen left in what the launcher runs (the loopback check ours() apart)
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok("say(f'IVAO discovery : {_clean(outbound.reason(e))}')" in src and 'IVAO discovery: {type(e).__name__}' not in src and "f'IVAO discovery: {outbound.reason(e)}'" not in src, '',
         'the discovery error says « HTTP 403 » in the console only; the answer carries a constant sentence (5744df4f48)')
    bare = {f: (c.root / 'tools' / f).read_text(encoding='utf-8').count('urllib.request.urlopen(')
            for f in ('launch.py', 'regen_jobs.py', 'aero_fetch.py', 'proc_sia.py', 'proc_ead.py', 'regen/vfr.py', 'regen/proc.py', 'regen/base.py', 'regen/base_sources.py', 'regen/aircraft.py')}
    c.eq(bare, {**{f: 0 for f in bare}, 'launch.py': 1}, 'every outgoing call goes through tools/outbound.py (launch.py keeps its loopback check)', what='bare urlopen')
    # a path parameter (« ;jsessionid=… » of EAD Basic) never reaches the console (security review of 37b043e68, audit line 4)
    c.eq([OB.where('https://www.ead.eurocontrol.int/fwf-eadbasic/a.jspx;jsessionid=ABC123?ViewState=XYZ'), OB.where('https://h.example/a;x=1/b;jsessionid=Q/c')],
         ['www.ead.eurocontrol.int/fwf-eadbasic/a.jspx', 'h.example/a/b/c'], 'each path segment cut at its first « ; »', what='where')
    # every zip the launcher reads: the unpacked size capped before reading (2 GB), the CIFP on one level (the FAA's file at the root)
    import zipfile
    RJ = importlib.import_module('regen_jobs')
    PC = importlib.import_module('proc_cifp')
    c.eq(RJ.MAX_UNZIP, 2 * 1024 ** 3, 'the cap of an unpacked zip is 2 GB', what='MAX_UNZIP')
    tmp = Path(tempfile.mkdtemp(prefix='sog-zip-'))
    try:
        big, deep, flat = tmp / 'big.zip', tmp / 'deep.zip', tmp / 'flat.zip'
        with zipfile.ZipFile(big, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('FAACIFP18', 'x' * 5000)                 # 5 KB unpacked from a few bytes
        with zipfile.ZipFile(deep, 'w') as z:
            z.writestr('CIFP/FAACIFP18', 'HDR')
        with zipfile.ZipFile(flat, 'w') as z:
            z.writestr('FAACIFP18', 'HDR')
        with zipfile.ZipFile(big) as z:
            try:
                RJ.zip_check(z, max_bytes=1000)
                capped = False
            except RJ.TooLarge:
                capped = True
        c.ok(capped, '', 'a zip over the cap once unpacked is refused before any read (TooLarge)')
        try:
            PC.lines_of(deep)
            refused = False
        except ValueError as e:
            refused = 'zip-too-deep' in str(e)
        c.ok(refused, '', 'a CIFP zip with an entry in a folder is refused')
        c.eq(PC.lines_of(flat).readline().strip(), 'HDR', 'the FAA’s file at the root is read', what='CIFP at the root')
        src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        c.ok('regen_jobs.zip_check(zf)' in src, '', 'the data archive of the launcher is checked too')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I21', 'The noreg runner: a run whose browser crashes is played once more in a fresh browser; too many crashes lower the pass', 'I', static=True,
      rule='Simplification 30 Oct (Features SOG’s full pass: four « Target crashed », D4 K52 L15 L17, green alone): one replay in a fresh browser, said « replayed after a browser crash »; more than 3 crashes, 6 runs at a time for the rest, said')
def i21(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    lib = importlib.import_module('lib')
    launched = []

    class Browser:
        def close(self):
            pass

        def new_context(self, **kw):           # bench_browser.launch walls these two: the stand-in has them (it did not, and the case was in ERROR from the wall on)
            return self

        def new_page(self, **kw):
            return self

    class Chromium:
        def launch(self, **kw):
            launched.append(1)
            return Browser()

    class PW:
        chromium = Chromium()
    kept = dict(lib._W), lib.run_one
    script = []

    def fake(browser, base, case_id, *rest):
        step = script.pop(0)
        if step == 'raise':
            raise RuntimeError('Target crashed')
        return {'id': case_id, 'status': step, 'measured': 'Error: Target crashed' if step == 'ERROR' else ''}
    try:
        lib._W.update(pw=PW(), base='http://x', browser=Browser())
        lib.run_one = fake
        job = ('Z1', 390, 'standard', 'fr', 'day')
        out = []
        for steps in (['raise', 'PASS'], ['ERROR', 'PASS'], ['raise', 'raise'], ['FAIL'], ['PASS']):
            script[:] = steps
            launched.clear()
            r = lib.worker_run(job)
            out.append((r['status'], bool(r.get('crashed')), 'replayed after a browser crash' in r.get('retried', ''), len(launched)))
    finally:
        lib._W.clear()
        lib._W.update(kept[0])
        lib.run_one = kept[1]
    c.eq(out, [('PASS', True, True, 1), ('PASS', True, True, 1), ('ERROR', True, True, 2), ('FAIL', False, False, 0), ('PASS', False, False, 0)],
         'a crash (outside or inside the case) replayed once in a fresh browser and said; twice: an error; a real failure is not replayed', what='runs')
    src = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8')
    c.ok('CRASH_LIMIT, LOW_JOBS = 3, 6' in src and 'crashes > CRASH_LIMIT and limit > LOW_JOBS' in src and 'args.lowered' in src, '',
         'more than 3 crashes: 6 runs at a time for the rest, said in the console and the report')


@case('I22', 'One pairing for the local network and the relay (device_access)', 'I', static=True,
      rule='refactor R-C2 (30 Oct, Simplification): one list (.devices.json, the two old files taken up then removed), one 8-digit code (a screen code with a trigram on both channels, the console code without one on the local network only), one counter, a token valid on its own channel only, « Nommer » on a console device, one revocation')
def i22(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('device_access')
    tmp = Path(tempfile.mkdtemp(prefix='sog-devices-'))
    import copy
    kept = D.FILE, dict(D.OLD), copy.deepcopy(D.state)
    try:
        D.FILE = str(tmp / '.devices.json')
        D.OLD = {'lan': str(tmp / '.lan.json'), 'relay': str(tmp / '.relay.json')}
        D._devices.update(mtime=None, list=[])
        D.state.update(codes={}, fails={}, wrong={ch: [] for ch in D.CHANNELS}, closed={ch: False for ch in D.CHANNELS})
        h = D._hash
        (tmp / '.lan.json').write_text(json.dumps({'devices': [{'hash': h('lan-old'), 'label': 'iPad · Safari', 'at': '2026-10-01T10:00:00+00:00'}]}), encoding='utf-8')
        (tmp / '.relay.json').write_text(json.dumps({'devices': [{'id': 'r1', 'hash': h('relay-old'), 'trigram': 'ABC', 'label': 'iPhone', 'at': '2026-10-02T10:00:00+00:00',
                                                                  'last': '', 'expires': '2099-01-01T00:00:00+00:00'}]}), encoding='utf-8')
        rows = D.listing()
        c.eq(sorted((r['channel'], r['trigram'], r['id']) for r in rows), [('lan', '', h('lan-old')[:12]), ('relay', 'ABC', 'r1')],
             'the two old files taken up (the local network device keeps its id, the relay one its trigram)', what='take-up')
        c.ok((tmp / '.devices.json').is_file() and not (tmp / '.lan.json').exists() and not (tmp / '.relay.json').exists(), str(list(tmp.iterdir())),
             'one file left, the old ones removed')
        c.ok(D.paired('lan-old', 'lan') and D.paired('relay-old', 'relay') and not D.paired('lan-old', 'relay') and not D.paired('relay-old', 'lan'), '',
             'a paired device stays paired, on its own channel only')
        # one code, 8 digits: a screen code (trigram) on either channel, the console code on the local network only
        c.eq((D.new_code(None), D.new_code('a'), D.new_code(None, ('relay',))), (None, None, None), 'no code without a valid trigram for the relay', what='refused codes')
        code = D.new_code('xyz')
        c.ok(re.fullmatch(r'\d{8}', code or ''), str(code), 'an 8-digit code')
        res, tok, tri = D.attempt('10.0.0.5', code, 'Mozilla/5.0 (Linux; Android 14) Chrome/120', 'lan')
        c.eq((res, tri), ('ok', 'XYZ'), 'a screen code works on the local network, with its trigram', what='screen code on lan')
        c.eq(D.attempt('10.0.0.5', code, '', 'relay')[0], 'expired', 'it works once', what='second use')
        console = D.console_code()
        c.eq(D.attempt('203.0.113.7', console, '', 'relay')[0], 'expired', 'the console code is not offered to the relay', what='console code on relay')
        c.eq(D.console_state().get('code'), console, 'the console code is the one shown', what='console_state')
        res, tok2, tri2 = D.attempt('10.0.0.6', console, 'Windows Edg/120', 'lan')
        c.eq((res, tri2), ('ok', ''), 'the console code pairs a local network device without trigram', what='console code on lan')
        dev = D.paired(tok2, 'lan')
        c.ok(dev and not dev['trigram'], str(dev), 'its row has no trigram')
        c.ok(D.name(dev['id'], 'qrs') and D.paired(tok2, 'lan')['trigram'] == 'QRS' and not D.name(dev['id'], 'ZZZ'), '',
             '« Nommer » sets a trigram once, on a row without one')
        # one counter for both channels
        D.new_code('abc')
        got = [D.attempt('198.51.100.1', '00000000', '', ch)[0] for ch in ('lan', 'relay', 'lan', 'relay', 'lan', 'relay')]
        c.eq(got, ['bad'] * 5 + ['wait'], 'five wrong codes from an address, whatever the channel: wait', what='shared counter')
        # 30 wrong codes in an hour close one channel only (one bucket each: someone in front of the relay cannot close the local
        # network; security review of R-C2)
        D.state['fails'].clear()
        D.new_code('def')
        got = [D.attempt(f'203.0.113.{i}', '00000000', '', 'relay')[0] for i in range(30)]
        c.eq(got[-1], 'closed', 'the relay closed after 30 wrong codes', what='relay closed')
        lan_code = D.new_code('ghi', ('lan',))
        c.eq((D.attempt('203.0.113.99', lan_code, '', 'relay')[0], D.attempt('10.0.0.9', lan_code, '', 'lan')[:3:2]), ('closed', ('ok', 'GHI')),
             'the local network still pairs while the relay is closed', what='buckets')
        D.forget(trigram='ghi')
        # one revocation: a device, a pilot, a channel
        c.eq(D.forget(trigram='xyz'), 1, 'a pilot’s devices revoked', what='forget trigram')
        c.ok(not D.paired(tok, 'lan'), '', 'its token no longer opens')
        c.eq(D.forget(channel='lan'), 2, 'the local network devices revoked (the old one and the named one)', what='forget channel')
        c.eq([r['channel'] for r in D.listing()], ['relay'], 'the relay device stays', what='left')
        c.ok('hash' not in json.dumps(D.listing()), '', 'the listing never carries a hash')
        # an expired row is removed at the reading: neither kept nor shown
        doc = json.loads((tmp / '.devices.json').read_text(encoding='utf-8'))
        doc['devices'][0]['expires'] = '2020-01-01T00:00:00+00:00'
        (tmp / '.devices.json').write_text(json.dumps(doc), encoding='utf-8')
        D._devices.update(mtime=None, list=[])
        c.eq((D.listing(), json.loads((tmp / '.devices.json').read_text(encoding='utf-8'))['devices']), ([], []),
             'an expired device is purged from the file and the screen', what='expired')
    finally:
        D.FILE, D.OLD = kept[0], kept[1]
        D.state.clear()
        D.state.update(kept[2])
        D._devices.update(mtime=None, list=[])
        shutil.rmtree(tmp, ignore_errors=True)
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok(not (c.root / 'tools' / 'lan_access.py').exists() and not (c.root / 'tools' / 'relay_access.py').exists() and 'lan_access' not in src
         and 'relay_access' not in src and 'pattern="[0-9]{{6}}"' not in src, '', 'the two old modules are gone; no 6-digit field left')


@case('I23', 'Launcher: the folders it knows, opened by id', 'I', static=True,
      rule='V3 § 10.34 A3 « Dossiers »: GET /__setup/folders and POST /__setup/folders/open on the workstation only; a fixed list of ids, the path taken by the launcher, never from the page')
def i23(c):
    import importlib
    import io
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    rows = L.folders()
    c.eq([r['id'] for r in rows], list(L.FOLDER_IDS), 'the fixed list', what='ids')
    c.eq({r['id']: r['from'] for r in rows}, {'suite': 'install', 'data': 'data-option', 'downloads': 'system', 'lnmdb': 'lnm', 'lnmperf': 'lnmperf-setting', 'xplane': 'unknown'},
         'where each comes from', what='from')
    c.eq(next(r['path'] for r in rows if r['id'] == 'suite'), L.ROOT, 'the suite is the launcher\u2019s root', what='suite')
    c.eq(next(r['path'] for r in rows if r['id'] == 'xplane'), '', 'X-Plane unknown to the launcher', what='xplane')
    for m, p in (('GET', '/__setup/folders'), ('POST', '/__setup/folders/open')):
        c.eq(L.ROUTES[(m, p)][1:], ('poste', False), f'{m} {p}: the workstation only, never a paired device nor the relay', what=p)
    tmp = Path(tempfile.mkdtemp(prefix='sog-folders-'))
    kept = L.FOLDER_OPEN, L.DATA
    opened = []
    try:
        L.FOLDER_OPEN = opened.append
        L.DATA = str(tmp)

        def post(a):
            h = L.Setup.__new__(L.Setup)
            h.server = type('Srv', (), {'lan': False, 'relay': False})()
            h.client_address = ('127.0.0.1', 1)
            out = []
            h._json = lambda body, code=200: out.append((code, body))
            h._post_folders_open('/__setup/folders/open', json.dumps(a).encode())
            return out[0]
        c.eq(post({'id': 'data', 'path': 'C:\\Windows'})[0], 200, 'a known id is opened', what='open data')
        c.eq(opened, [str(tmp)], 'with the launcher\u2019s own path, whatever the page sends', what='opened path')
        c.eq([post({'id': 'nope'})[0], post({'path': str(tmp)})[0], post({'id': 'xplane'})[0]], [400, 400, 409],
             'an unknown id or a path refused; a folder absent from the computer: 409', what='refusals')
        c.eq(len(opened), 1, 'nothing else opened', what='opened count')
    finally:
        L.FOLDER_OPEN, L.DATA = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I24', 'Launcher job base/pickup: the file of a manual source taken from Downloads', 'I', static=True,
      rule='Réglages\u2019 inventory D8 (30 Oct 2026, Simplification): for a zone with a manual source (SIA, NATS), the latest file of Downloads with the name the launcher expects, checked (size, zip_check), its useful entries by their names only, .tmp then replace where the build reads them; the page gives the zone only; dry first')
def i24(c):
    import importlib
    import json
    import zipfile
    sys.path.insert(0, str(c.root / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    B = importlib.import_module('regen.base_sources')
    c.eq((B.check_pickup({'zones': ['fr']}), B.check_pickup({'zones': ['fr'], 'path': 'C:/x.zip'}), B.check_pickup({'zones': ['fr'], 'dry': 'no'})),
         ({'zones': ['fr'], 'dry': True}, None, None), 'the zone only, dry by default; no path, no name from the page', what='checks')
    tmp = Path(tempfile.mkdtemp(prefix='sog-pickup-'))
    try:
        dl, data = tmp / 'Downloads', tmp / 'data'
        dl.mkdir()
        data.mkdir()
        old = dl / 'export_xml_bd_SIA_2026-10-01.zip'
        with zipfile.ZipFile(old, 'w') as z:
            z.writestr('AIXM4.5_all_FR_OM_2026-10-01.xml', '<old/>')
        os.utime(old, (1_700_000_000, 1_700_000_000))
        with zipfile.ZipFile(dl / 'export_xml_bd_SIA_2026-10-29.zip', 'w') as z:
            z.writestr('export/AIXM4.5_all_FR_OM_2026-10-29.xml', '<aixm/>')
            z.writestr('export/XML_SIA_2026-10-29.xml', '<sia/>')
            z.writestr('export/Lisez_moi.txt', 'readme')
            z.writestr('../../evil.xml', '<evil/>')
        with zipfile.ZipFile(dl / 'EG_AIP_DS_FULL_20261029_XML.zip', 'w') as z:
            z.writestr('EG_AIP_DS_FULL_20261029.xml', '<nats/>')
            z.writestr('EG_AIP_DS_DIFF_20261029.xml', '<diff/>')
            z.writestr('../../../outside.xml', '<x/>')
            z.writestr('ukmil_aara-tracks.xml', '<not nats/>')
        ctx = {'data': str(data), 'downloads': lambda: [str(dl)]}
        r = B.pickup(RJ.Job('base', 'pickup', {}), {'zones': ['fr', 'gb', 'us'], 'dry': True}, ctx)
        c.eq(sorted((t['source'], t['zip'], tuple(t['files'])) for t in r['taken']),
             [('nats', 'EG_AIP_DS_FULL_20261029_XML.zip', ('EG_AIP_DS_FULL_20261029.xml',)),
              ('sia', 'export_xml_bd_SIA_2026-10-29.zip', ('AIXM4.5_all_FR_OM_2026-10-29.xml', 'XML_SIA_2026-10-29.xml'))],
             'the latest zip of each source, its useful entries by their names only (the readme, the DIFF, a non-EG name for NATS set aside: never aero_fetch\u2019s ukmil_aara-tracks.xml)', what='plan')
        c.ok(r['dry'] and not (data / 'sia').exists(), json.dumps(r)[:300], 'dry: nothing written')
        # the file shown by the plan is the one taken: another zip arrived during the question → refused, nothing written
        shown = {t['source']: {'name': t['zip'], 'size': t['size']} for t in r['taken']}
        c.eq((B.check_pickup({'zones': ['fr'], 'zips': {'sia': {'name': '../x.zip', 'size': 1}}}), B.check_pickup({'zones': ['fr'], 'zips': {'faa': shown['sia']}})),
             (None, None), 'zips: a plain file name of a source that can be picked up, nothing else', what='zips check')
        r = B.pickup(RJ.Job('base', 'pickup', {}), {'zones': ['fr'], 'dry': False, 'zips': {'sia': {'name': shown['sia']['name'], 'size': shown['sia']['size'] + 1}}}, ctx)
        c.ok(r['failed'] and r['failed'][0]['error'] == 'changed' and not r['taken'] and not (data / 'sia').exists(), json.dumps(r)[:300],
             'a zip that is not the one the plan showed: refused (« changed »), nothing written')
        # the name is only compared, never used to choose a file: naming the older zip still in Downloads takes nothing
        r = B.pickup(RJ.Job('base', 'pickup', {}), {'zones': ['fr'], 'dry': False, 'zips': {'sia': {'name': old.name, 'size': old.stat().st_size}}}, ctx)
        c.ok(r['failed'] and r['failed'][0]['error'] == 'changed' and r['failed'][0]['zip'] == 'export_xml_bd_SIA_2026-10-29.zip' and not (data / 'sia').exists(),
             json.dumps(r)[:300], 'zips names no file: the launcher keeps its own choice (the latest) and only compares; the older zip named is never taken')
        c.eq((B.check_pickup({'zones': ['fr'], 'zips': {'sia': {'name': 'a.zip', 'size': -1}}}), B.check_pickup({'zones': ['fr'], 'zips': {'sia': {'name': 'a.zip', 'size': 1, 'path': 'x'}}}),
              B.check_pickup({'zones': ['fr'], 'zips': ['sia']})), (None, None, None), 'zips: a dict, a size ≥ 0, no other key (400)', what='zips shape')
        # with zips, only the sources it names are taken: a source missing from the plan whose zip arrived since is not
        r = B.pickup(RJ.Job('base', 'pickup', {}), B.check_pickup({'zones': ['gb'], 'dry': False, 'zips': {'sia': shown['sia']}}), ctx)
        r2 = B.pickup(RJ.Job('base', 'pickup', {}), B.check_pickup({'zones': ['fr'], 'dry': False, 'zips': {}}), ctx)
        c.ok([f['error'] for f in r['failed']] == ['not-shown'] and [f['error'] for f in r2['failed']] == ['not-shown'] and not r['taken'] and not r2['taken']
             and not (data / 'sia').exists(), json.dumps([r, r2])[:300], 'zips present, a source not in it: « not-shown », nothing written (zips: {} shows nothing)')
        r = B.pickup(RJ.Job('base', 'pickup', {}), {'zones': ['fr', 'gb'], 'dry': False, 'zips': shown}, ctx)
        sia, gb = data / 'local' / 'sources' / 'sia' / '2026-10-29', data / 'sia' / 'zones' / 'gb'
        c.ok(r['ok'] and (sia / 'AIXM4.5_all_FR_OM_2026-10-29.xml').read_text() == '<aixm/>' and (sia / 'XML_SIA_2026-10-29.xml').is_file()
             and (gb / 'EG_AIP_DS_FULL_20261029.xml').read_text() == '<nats/>' and not (gb / 'EG_AIP_DS_DIFF_20261029.xml').exists() and not (data / 'sia' / 'XML_SIA_2026-10-29.xml').exists(), json.dumps(r)[:300],
             'written where the build reads them: data/local/sources/sia/<cycle>/ for the SIA (lot C2: no longer the root of data/sia/), data/sia/zones/gb/ for NATS')
        c.ok(not (tmp / 'evil.xml').exists() and not (tmp / 'outside.xml').exists() and not list(sia.glob('*.tmp')) and not list(gb.glob('*.tmp')),
             '', 'nothing outside its folder, no .tmp left (an entry\u2019s path is never followed)')
        seen = set(importlib.import_module('regen.base').list_inputs(str(data)))
        c.ok(seen >= {'AIXM4.5_all_FR_OM_2026-10-29.xml', 'XML_SIA_2026-10-29.xml', 'zones/gb/EG_AIP_DS_FULL_20261029.xml'}, str(sorted(seen)),
             'the build sees them (base.list_inputs)')
        # nothing in Downloads: said with the name expected
        for f in dl.iterdir():
            f.unlink()
        r = B.pickup(RJ.Job('base', 'pickup', {}), {'zones': ['gb'], 'dry': True}, ctx)
        c.eq(r['missing'], [{'zone': 'gb', 'source': 'nats', 'set': 'AIP', 'expected': 'EG_AIP_DS_*_XML.zip', 'have': '2026-10-29'}, {'zone': 'gb', 'source': 'nats', 'set': 'OBS', 'expected': 'EG_OBS_DS_*_XML.zip', 'have': None}, {'zone': 'gb', 'source': 'nats', 'set': 'UAS', 'expected': 'EG_UAS_*_XML.zip', 'have': None}], 'no file: the name expected is said, per set (AIP, OBS, UAS), with the cycle already in place (SOG-0126)', what='missing')
        # over the cap once unpacked: refused before any read
        with zipfile.ZipFile(dl / 'EG_AIP_DS_FULL_20261126_XML.zip', 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('EG_AIP_DS_FULL_20261126.xml', 'x' * 5000)
        kept = RJ.MAX_UNZIP
        RJ.MAX_UNZIP = 1000
        try:
            r = B.pickup(RJ.Job('base', 'pickup', {}), {'zones': ['gb'], 'dry': False}, ctx)
        finally:
            RJ.MAX_UNZIP = kept
        c.ok(r['reason'] == 'failed' and 'MB' in r['failed'][0]['error'] and not (gb / 'EG_AIP_DS_FULL_20261126.xml').exists(), json.dumps(r)[:200],
             'a zip over the cap is refused, nothing written')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok("'downloads': downloads_dirs" in src and ('base', 'pickup') in importlib.import_module('regen.base_sources').VERBS, '',
         'the launcher gives the jobs its Downloads folders; base/pickup is a verb of the base set')


@case('I26', 'Offline from the start: every module\u2019s meta.files covers what it imports; the service worker\u2019s list covers the frame', 'I', static=True,
      rule='Simplification 30 Oct (Features SOG: four frame/lib files imported by Fuel were missing from its meta.files, so a pilot offline before ever opening Fuel could not load it): meta.files + meta.lazy ⊇ the transitive relative imports of module.js; the sw.js SHELL ⊇ what its files import; listed but not imported is a note, never an échec')
def i26(c):
    import os
    comment = re.compile(r'/\*.*?\*/|(?<![:\'"\\])//[^\n]*', re.S)
    imp = re.compile(r"""(?:\bfrom\s+|\bimport\s*\(\s*|\bimport\s+)(['"])(\.{1,2}/[^'"]+)\1""")
    rooted = re.compile(r"""new URL\(\s*['"`](frame/[a-z0-9_./-]+\.js)['"`]\s*,\s*ROOT""")
    root = str(c.root)

    def strip(p):
        return p.split('?')[0].split('#')[0]

    def imports(path):
        try:
            text = comment.sub('', open(path, encoding='utf-8').read())
        except OSError:
            return []
        return ([os.path.normpath(os.path.join(os.path.dirname(path), strip(m.group(2)))) for m in imp.finditer(text)]
                + [os.path.normpath(os.path.join(root, m.group(1))) for m in rooted.finditer(text)])

    def closure(start):
        seen, todo = set(), list(start)
        while todo:
            p = todo.pop()
            if p in seen or not os.path.isfile(p):
                continue
            seen.add(p)
            todo += imports(p)
        return seen

    def listed(text, key):
        m = re.search(key + r'\s*:\s*\[(.*?)\]', comment.sub('', text), re.S)
        return [strip(x) for x in re.findall(r"""['"]([^'"]+)['"]""", m.group(1))] if m else []
    sw = os.path.join(root, 'frame', 'sw.js')
    text = open(sw, encoding='utf-8').read()
    have = {os.path.normpath(os.path.join(os.path.dirname(sw), f)) for f in listed(text, 'SHELL')}
    lack = sorted(os.path.relpath(p, os.path.dirname(sw)).replace(os.sep, '/') for p in closure([p for p in have if p.endswith('.js')]) - have)
    c.eq(lack, [], 'the service worker\u2019s SHELL holds every file its files import', what='files missing from the SHELL')
    gaps, notes = {}, {}
    for name in sorted(os.listdir(os.path.join(root, 'modules'))):
        entry = os.path.join(root, 'modules', name, 'module.js')
        if not os.path.isfile(entry):
            continue
        # SOG-0728 T1: the meta of the module is in modules/<id>/meta.js (the first entry of its meta.files); module.js imports it
        mfile = os.path.join(root, 'modules', name, 'meta.js')
        src = open(mfile, encoding='utf-8').read() if os.path.isfile(mfile) else ''
        meta = src[src.find('export const meta'):] if 'export const meta' in src else src
        base = os.path.dirname(entry)
        have = {os.path.normpath(os.path.join(base, f)) for f in listed(meta, 'files') + listed(meta, 'lazy')}
        need = closure([entry]) - {os.path.normpath(entry)}
        rel = lambda ps: sorted(os.path.relpath(p, base).replace(os.sep, '/') for p in ps)
        if need - have:
            gaps[name] = rel(need - have)
        if have - need:
            notes[name] = rel(have - need)
    c.eq(gaps, {}, 'each module\u2019s meta.files (with meta.lazy) holds every file it imports, so that it loads offline before its first opening'
         + (f' (listed, not imported, a note only: {notes})' if notes else ''), what='files missing from meta.files')


    bsrc = (c.root / 'tools' / 'regen' / 'base_sources.py').read_text(encoding='utf-8')
    # lot C2 (5 Nov): the two pickup call sites build their destination through _dest(), the one caller of data_path for them
    c.eq((bsrc.count('_dest(data, p, leaf)') - bsrc.count('def _dest(data, p, leaf)'), bool(re.search(r"def _dest\(data, p, leaf\):.*?return data_sync\.data_path\(data, f'\{p\[\"to\"\]\}/", bsrc, re.S))),
         (5, True), 'each name goes through the data/ path rule (Windows reserved names, a final dot or space), security review of 25beba925; since lot C2 through _dest(); five call sites since SOG-0153 b (the LFV conversion writes its file through _dest() too), four since SOG-0126 (one zip per NATS set): the name kept, the file already in place (twice, on the same line), the file written', what='pickup names')


@case('I25', 'Updating the suite by channel: the plan first, fast-forward only, refusals', 'I', static=True,
      rule='V3 § 10.34 A3 « Mise à jour de la suite »: stable = the latest vX.Y.Z, early = the highest version pre-releases included, suivi = the head of the development branch; fetch, then fast-forward only; refused on local changes or a checkout that is not the channel’s; the data repository never touched')
def i25(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    U = importlib.import_module('suite_update')
    c.eq(sorted(['v1.0.0', 'v1.1.0-alpha.1', 'v1.1.0', 'v1.1.0-rc.1', 'v1.1.0-beta.2', 'x'], key=lambda t: U.version_key(t) or (-1,)),
         ['x', 'v1.0.0', 'v1.1.0-alpha.1', 'v1.1.0-beta.2', 'v1.1.0-rc.1', 'v1.1.0'], 'a pre-release before the version it leads to', what='order')
    tmp = Path(tempfile.mkdtemp(prefix='sog-update-'))

    def g(cwd, *a):
        r = subprocess.run(['git', '-C', str(cwd), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
        return r.returncode, (r.stdout + r.stderr).strip()
    try:
        bare, dev, suite = tmp / 'suite.git', tmp / 'dev', tmp / 'suite'
        g(tmp, 'init', '-q', '--bare', '-b', U.DEV_BRANCH, str(bare))
        g(tmp, 'clone', '-q', str(bare), str(dev))
        for k, v in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            g(dev, 'config', k, v)

        def commit(msg, tag=None):
            (dev / 'f.txt').write_text(msg, encoding='utf-8')
            g(dev, 'add', '-A')
            g(dev, 'commit', '-qm', msg)
            if tag:
                g(dev, 'tag', tag)
        commit('one', 'v1.0.0')
        g(dev, 'push', '-q', 'origin', U.DEV_BRANCH, '--tags')
        g(tmp, 'clone', '-q', str(bare), str(suite))
        g(suite, 'checkout', '-q', '--detach', 'v1.0.0')
        commit('two', 'v1.1.0-alpha.1')
        commit('three', 'v1.1.0')
        commit('four', 'v1.2.0-beta.1')
        commit('five')
        g(dev, 'push', '-q', 'origin', U.DEV_BRANCH, '--tags')
        root = str(suite)
        p = U.plan(root, 'stable')
        c.eq((p['ok'], p['target'], p['commits']), (True, 'v1.1.0', 2), 'stable: the latest version without suffix, fetched first, 2 commits ahead', what='stable plan')
        c.eq(U.plan(root, 'early', fetch=False)['target'], 'v1.2.0-beta.1', 'early: the highest version, pre-releases included', what='early plan')
        c.eq(U.plan(root, 'suivi', fetch=False)['reason'], 'other-checkout', 'suivi on a detached version: refused (the branch is needed)', what='suivi refused')
        (suite / 'f.txt').write_text('changed here', encoding='utf-8')
        c.eq(U.apply(root, 'stable')['reason'], 'dirty', 'a local change: nothing is changed', what='dirty')
        g(suite, 'checkout', '-q', '--', 'f.txt')
        # the version written is the one the check showed: another target is refused, nothing written
        head = U.current(root)['head']
        r = U.apply(root, 'stable', fetch=False, want='0' * 40)
        c.ok(r['reason'] == 'changed' and not r['done'] and r['sha'] == p['sha'] and U.current(root)['head'] == head, str(r)[:200],
             'a target that is not the one shown: refused (« changed », with the sha found), nothing written')
        r = U.apply(root, 'stable', want=p['sha'])
        c.ok(r['done'] and r['current']['version'] == g(suite, 'rev-parse', '--short=7', 'HEAD')[1] and not r['current']['branch'], str(r)[:200], 'stable applied: the tag checked out, detached (this fixture has no config/repository_tree: the version is the short SHA, never the tag name)')
        c.eq(U.plan(root, 'stable', fetch=False)['reason'], 'up-to-date', 'then up to date', what='after')
        # a step back is never taken: a stable tag on an older commit
        g(dev, 'tag', 'v1.3.0', 'v1.0.0')
        g(dev, 'push', '-q', 'origin', '--tags')
        c.eq(U.plan(root, 'stable')['reason'], 'downgrade', 'a target that does not contain the installed version: refused', what='downgrade')
        # suivi: on the development branch, fast-forward only
        g(suite, 'checkout', '-q', U.DEV_BRANCH)
        calls, git0 = [], U._git
        U._git = lambda root_, *a: calls.append(a) or git0(root_, *a)
        try:
            r = U.apply(root, 'suivi')
        finally:
            U._git = git0
        merges = [a for a in calls if a[0] == 'merge']
        c.eq(merges, [('merge', '--ff-only', '--quiet', r.get('sha'))], 'the fast-forward goes to the commit the plan read, never to the name origin/<branch>',
             what='merge target')
        _, head = g(suite, 'rev-parse', 'HEAD')
        _, tip = g(dev, 'rev-parse', 'HEAD')
        c.ok(r['done'] and head == tip and r['current']['branch'] == U.DEV_BRANCH, str(r)[:200], 'suivi: the branch fast-forwarded to the remote head')
        c.eq(U.plan(root, 'early', fetch=False)['reason'], 'other-checkout', 'a version channel on the branch: refused', what='early on branch')
        c.eq(U.plan(root, 'nope')['reason'], 'unknown-channel', 'an unknown channel', what='unknown')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    L = importlib.import_module('launch')
    c.eq((L.ROUTES[('GET', '/__setup/update')][1:], L.ROUTES[('POST', '/__setup/update')][1:]), (('poste', False), ('poste', False)),
         'the update routes: this workstation only', what='routes')
    c.eq([L.suite_update.target(x) for x in ({}, {'target': 'a' * 40}, {'target': 'A' * 40}, {'target': 'a' * 39}, {'target': 1}, {'target': '../x'})],
         ['', 'a' * 40, None, None, None, None], 'the target sent back: none, or a sha of 40 lowercase hex digits (else 400)', what='target check')
    src = (c.root / 'tools' / 'suite_update.py').read_text(encoding='utf-8')
    c.ok('DATA' not in src and 'data/' not in src.split('"""', 2)[2], '', 'the module never names the data repository')
    # refused while a job of the Data module or a synchronisation runs (Sécurisation on 4fc473e5d): both locks held during it
    import regen_jobs as RJ
    kept = L.REGEN, L.suite_update.apply, L.suite_update.plan
    seen = []

    def during(root, ch, fetch=True, want=''):
        # while the update writes: no fetch again, the jobs' state answers, a start is refused, data/ is not synchronised
        seen.append({'fetch': fetch, 'lock free': not L.REGEN.lock.locked(), 'view': 'job' in L.REGEN.view(), 'start': L.REGEN.start('t', 'x', {}).get('reason'),
                     'sync held': L.SYNC_LOCK.locked()})
        return {'ok': True, 'done': False}
    try:
        L.REGEN = RJ.Jobs({('t', 'x'): (lambda job, a, ctx: None, lambda a: a)}, {})
        L.suite_update.plan = lambda root, ch, fetch=True: {'ok': True, 'channel': ch, 'target': 'v9.9.9'}  # never a fetch of this checkout
        L.suite_update.apply = during
        L.REGEN.cur = RJ.Job('base', 'build', {})
        busy_job = L.update_suite('stable').get('reason')
        L.REGEN.cur.data['state'] = 'done'
        with L.SYNC_LOCK:
            busy_sync = L.update_suite('stable').get('reason')
        free = L.update_suite('stable')
        after = L.REGEN.held
    finally:
        L.REGEN, L.suite_update.apply, L.suite_update.plan = kept
    c.eq((busy_job, busy_sync, free.get('ok'), seen),
         ('busy', 'busy', True, [{'fetch': False, 'lock free': True, 'view': True, 'start': 'updating', 'sync held': True}]),
         'a running job or a synchronisation: « busy »; during the update the jobs\u2019 state answers, no job starts, data/ is not synchronised',
         what='busy')
    c.ok(not L.SYNC_LOCK.locked() and after == '', after, 'the synchronisation lock and the jobs\u2019 starts are given back')


@case('I27', 'ONE heavy place: a held place makes the next job WAIT (the noreg runner and every script that starts a browser; SOG_HEAVY_SLOTS=1 gives the computer one place back; the two places are the case I111), only a DEAD process frees a lock (number and start time), a wait has a said end (SOG-0594)', 'I', static=True,
      rule='ergonomist, 24 Nov 2026: tests/v3/heavy_lock.py is the one entry point, run.py takes it for ANY pass with a browser case (heavy_slot). (1) the lock of a LIVE process is never freed, however long (past two hours the one that waits says who and since when, and waits); (2) dead = the number is gone OR lives with another start time than the one written (Windows reuses numbers); (3) a wait has a said end, `timeout` an argument, and never runs anyway; (4) the lock holds only what for, number, start time, worktree, in the temp folder. REPLACES the case of 30 Oct (« a targeted pass runs beside one full pass at 4 runs at a time »), whose rule is withdrawn by this decision')
def i27(c):
    import importlib
    import json
    import os
    import subprocess as sp
    import time as _t
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    R = importlib.import_module('run')
    HL = importlib.import_module('heavy_lock')
    tmp = Path(tempfile.mkdtemp(prefix='sog-locks-'))
    kept = HL.LOCK, HL.POLL, HL.SLOTS
    said = []
    try:
        HL.LOCK, HL.POLL, HL.SLOTS = tmp / 'heavy.lock', .1, 1      # this case is about the rules of ONE place (the two places are the case I111)
        # a pass with no browser case (the static ones) is free, whatever is held
        c.eq(R.heavy_slot(False, 10, wait=False), (True, 10), 'a pass without a browser case is free, its runs untouched', what='static pass')
        # nobody holds it: a pass with a browser takes it, with its runs untouched (nothing runs beside it, so nothing is lowered)
        c.eq(R.heavy_slot(True, 10, wait=False), (True, 10), 'a pass with a browser takes the lock and keeps its runs', what='alone')
        held = json.loads(HL.LOCK.read_text(encoding='utf-8'))
        c.eq(sorted(held), ['cwd', 'label', 'pid', 'start'], 'the lock holds only what for, the number, the start time, the worktree', what='four fields')
        mine = HL.start_time(os.getpid())
        c.ok(held['pid'] == os.getpid() and held['label'] and (mine is None or abs(held['start'] - mine) < HL.SAME_START), str(held), 'and they are this process\u2019s own, the start time read from the system')
        # held by a LIVE job (this process): any other pass with a browser, even a single case, does not run beside it
        c.eq(R.heavy_slot(True, 4, wait=False), (False, 4), 'a second pass with a browser, targeted or not, is refused (--no-wait): it does not run beside the first', what='two passes')
        c.eq(HL.take('a capture', wait=False, say=said.append), False, 'a capture script that asks for the lock while a pass holds it does not run beside it', what='capture waits')
        c.ok(said and 'another heavy job is running' in said[-1], str(said), 'and says who holds it')
        # a LIVE holder for over two hours keeps the lock: it is said and waited for, never freed
        old = _t.time() - 3 * 3600
        os.utime(HL.LOCK, (old, old))
        said.clear()
        c.eq(HL.take('later', wait=False, say=said.append), False, 'a live process that holds the lock for three hours still holds it: nothing frees it', what='long live holder')
        c.ok(HL.LOCK.exists(), '', 'its lock is still there')
        # the wait has a SAID END: at its timeout it gives up with the sentence and does not run anyway
        said.clear()
        t0 = _t.time()
        c.eq(HL.take('patient', wait=True, say=said.append, timeout=1), False, 'a wait gives up at its timeout', what='timeout')
        c.ok(0.9 <= _t.time() - t0 < 5 and any('gave up' in s and 'did NOT run' in s for s in said) and any('over two hours' in s for s in said), str(said), 'with the sentence (it did not run), and says that the holder is a long one')
        try:
            with HL.heavy('never runs', wait=True, say=said.append, timeout=1):
                ran = True
        except RuntimeError:
            ran = False
        c.ok(ran is False, '', 'the `heavy` guard raises instead of running the job anyway')
        HL.drop()
        c.ok(not HL.LOCK.exists(), '', 'the lock is given back by its own process')
        # an ORPHAN: the lock of a process that is DEAD (its number gone) is said and freed, it does not block the computer
        gone = sp.Popen([sys.executable, '-c', 'pass'])
        gone.wait()
        HL.LOCK.write_text(json.dumps({'label': 'a dead capture', 'pid': gone.pid, 'start': _t.time() - 99, 'cwd': 'E:/other'}), encoding='utf-8')
        said.clear()
        c.eq(HL.take('after the orphan', wait=False, say=said.append), True, 'the lock of a dead process is freed and taken', what='orphan')
        c.ok(any('dead' in s and 'a dead capture' in s for s in said), str(said), 'the orphan is SAID (who, and why it is freed)')
        HL.drop()
        # a REUSED number: a live process of that number, but another start time than the one written: the old one is dead
        if mine is not None:
            HL.LOCK.write_text(json.dumps({'label': 'before the number was reused', 'pid': os.getpid(), 'start': mine - 3600, 'cwd': 'E:/other'}), encoding='utf-8')
            said.clear()
            c.eq(HL.take('after the reuse', wait=False, say=said.append), True, 'a number that lives with another start time is a dead process: freed and taken', what='reused number')
            HL.drop()
        # a lock file that is EMPTY and fresh is the one of a job between os.open and json.dump: waited for, never taken for an orphan
        HL.LOCK.write_text('', encoding='utf-8')
        said.clear()
        c.eq(HL.take('too early', wait=False, say=said.append), False, 'an empty lock file, written a moment ago, is a job that is taking the lock: not taken for an orphan', what='fresh empty lock')
        old = _t.time() - 60
        os.utime(HL.LOCK, (old, old))
        c.eq(HL.take('later', wait=False, say=said.append), True, 'the same empty file a minute later is unreadable for good: freed and taken', what='old empty lock')
        HL.drop()
        # the command line: the command runs with the lock held and its exit code comes back; held by a live job, it gives up at its --timeout
        env = {**os.environ, 'SOG_HEAVY_SLOTS': '1', 'TMP': str(tmp), 'TEMP': str(tmp), 'TMPDIR': str(tmp), 'SOG_HEAVY_JOURNAL': str(tmp / 'journal.jsonl')}      # the counter writes in the temporary folder of the case, not in the journal of the computer
        tool = str(c.root / 'tests' / 'v3' / 'heavy_lock.py')
        out = sp.run([sys.executable, tool, '--label', 'tool case', '--', sys.executable, '-c', 'import sys;sys.stdout.write(open(sys.argv[1]).read())', str(tmp / 'sog-heavy.lock')],
                     capture_output=True, text=True, env=env)
        c.ok(out.returncode == 0 and '"label": "tool case"' in out.stdout, f'{out.returncode} {out.stdout[:200]} {out.stderr[:200]}', 'the command line holds the lock while the command runs')
        (tmp / 'sog-heavy.lock').write_text(json.dumps({'label': 'a pass of the other', 'pid': os.getpid(), 'start': mine, 'cwd': 'E:/other'}), encoding='utf-8')
        out = sp.run([sys.executable, tool, '--timeout', '1', '--', sys.executable, '-c', 'print("RAN")'], capture_output=True, text=True, env=env)
        c.ok(out.returncode == 3 and 'RAN' not in out.stdout and 'gave up' in out.stdout, f'{out.returncode} {out.stdout[:200]}', 'held by a live job, the command line gives up at its --timeout with a failure code and does not run the command')
    finally:
        HL.LOCK, HL.POLL, HL.SLOTS = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I111', 'TWO heavy places on this computer (the user, 20 Dec 2026: « 2 files possibles en parallèle »): two jobs hold the lock together, a third WAITS and names the two that hold the places (who, since when); a job that MEASURES time takes both places and shares the computer with nobody; two jobs of one worktree never share it (the report, the one folder of results)', 'I', static=True,
      rule="the user, 20 Dec 2026, through the relay; conditions of the ergonomist: (1) a measure of time does not share the computer (it takes BOTH places, or says in its result that it ran beside another heavy job); (2) the wait does not keep quiet: it names who holds the two places and since when; (3) two heavy jobs share neither a port nor a browser profile — each pass takes a free port of its own (run.py free_port) and launches its own browser with a throw-away profile (lib.py chromium.launch, profile_guard.isolate), and the lock keeps the one thing it cannot give them: two jobs of the SAME worktree write the same tests/v3/report.json, so the second waits. Red before: the lock had one place")
def i111(c):
    import importlib
    import json
    import os
    import time as _t
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    HL = importlib.import_module('heavy_lock')
    tmp = Path(tempfile.mkdtemp(prefix='sog-places-'))
    kept_poll, said = HL.POLL, []
    base = tmp / 'heavy.lock'
    second = tmp / 'heavy-2.lock'
    mine = HL.start_time(os.getpid())
    journal = tmp / 'journal.jsonl'
    kept_env = os.environ.get('SOG_HEAVY_JOURNAL')
    os.environ['SOG_HEAVY_JOURNAL'] = str(journal)

    def other(path, label, cwd, **more):
        # the lock of ANOTHER job, alive (this very process stands for it): what the file of a job of another worktree says
        path.write_text(json.dumps({'label': label, 'pid': os.getpid(), 'start': mine, 'cwd': cwd, **more}), encoding='utf-8')

    try:
        HL.POLL = .1
        c.eq((HL.BASE_SLOTS, HL.slots_at(HL.GRANT['until'] + 1, env=''), HL.slots_at(HL.GRANT['until'] - 1, env='')), (2, 2, HL.GRANT['slots']),
             'the computer has TWO heavy places, and the places of the user\'s grant (22 Dec 2026, 24 h) only until its end', what='places')
        c.eq((HL.slots_at(HL.GRANT['until'] - 1, env='1'), HL.slots_at(HL.GRANT['until'] - 1, env='9'), HL.slots_at(HL.GRANT['until'] + 1, env='9')), (1, HL.GRANT['slots'], 2),
             'the environment can only LOWER the places, never raise them (also under the grant)', what='environment')
        c.eq([p.name for p in HL.places(base, 4)], ['heavy.lock', 'heavy-2.lock', 'heavy-3.lock', 'heavy-4.lock'], 'four places are four lock files (`-3`, `-4`)', what='four files')
        # two jobs hold the lock at the same time: one of another worktree is there, this one takes the second place
        other(base, 'pass of the train', 'E:/other-a')
        c.eq(HL.beside(path=base, slots=2), ['pass of the train'], 'the job that runs beside is known by its label (a number taken beside another job can say so)', what='beside')
        c.eq(HL.take('cases of a session', wait=False, path=base, slots=2, say=said.append), True, 'a second job takes the second place while the first one runs', what='two together')
        c.ok(base.exists() and second.exists(), f'{base.exists()} {second.exists()}', 'the two places are two lock files, each held')
        c.eq(json.loads(second.read_text(encoding='utf-8'))['label'], 'cases of a session', 'and the second one is ours', what='second place')
        # a third waits (refused at once with --no-wait) and names the TWO that hold the places
        said.clear()
        c.eq(HL.take('a third', wait=False, path=base, slots=2, say=said.append), False, 'a third job does not run: both places are taken', what='third refused')
        c.ok(said and 'pass of the train' in said[-1] and 'cases of a session' in said[-1] and said[-1].count('since') == 2, str(said), 'and the sentence names the two that hold the places, each with since when')
        said.clear()
        c.eq(HL.take('a patient third', wait=True, path=base, slots=2, say=said.append, timeout=1), False, 'a third that waits gives up at its timeout, it never runs anyway', what='third timeout')
        c.ok(any('pass of the train' in s and 'cases of a session' in s for s in said) and any('gave up' in s and 'did NOT run' in s for s in said), str(said), 'the wait says the two holders too, and the end of the wait')
        # a job that MEASURES TIME needs the two places: with one of them held, it does not run
        said.clear()
        c.eq(HL.take('perf loop', wait=False, path=base, slots=2, exclusive=True, say=said.append), False, 'a measure does not share the computer: refused while another job holds a place', what='measure refused')
        c.ok(said and 'pass of the train' in said[-1], str(said), 'and says who is beside')
        HL.drop(base)
        c.ok(base.exists() and not second.exists(), f'{base.exists()} {second.exists()}', 'our place is given back, the other job keeps its own')
        # a place is FREE, the other one is held: a measure still does not run, and it does not keep the free place while it waits to have both and gives up
        said.clear()
        c.eq(HL.take('perf loop', wait=False, path=base, slots=2, exclusive=True, say=said.append), False, 'a measure does not run with a place free and the other held: it needs both', what='measure, one free')
        c.ok(base.exists() and not second.exists(), f'{base.exists()} {second.exists()}', 'and the free place is given back when it gives up (nobody is locked out by a measure that did not run)')
        base.unlink()
        # alone, a measure takes both places; nobody takes one beside it; the line of the journal says it
        c.eq(HL.take('perf loop', wait=False, path=base, slots=2, exclusive=True, say=said.append), True, 'alone, a measure takes the computer', what='measure alone')
        c.ok(base.exists() and second.exists() and json.loads(base.read_text(encoding='utf-8')).get('exclusive') is True, '', 'both places are held, and say that it is a measure')
        said.clear()
        c.eq(HL.take('beside a measure', wait=False, path=base, slots=2, say=said.append), False, 'no job takes a place beside a measure', what='beside a measure')
        c.ok(said and said[-1].count('perf loop') == 2, str(said), 'and both places name the measure')
        HL.drop(base)
        c.ok(not base.exists() and not second.exists(), '', 'a measure gives both places back')
        rows = [json.loads(l) for l in journal.read_text(encoding='utf-8').splitlines()] if journal.exists() else []
        c.ok(rows and rows[-1].get('exclusive') is True and rows[-1].get('label') == 'perf loop' and rows[-1].get('beside') == [], str(rows[-1:] or rows), 'the journal line of a measure says that it took the computer, with nobody beside')
        # two jobs of ONE worktree never share the computer: they write the same report
        other(base, 'pass of this worktree', str(HL.ROOT))
        said.clear()
        c.eq(HL.take('second pass here', wait=False, path=base, slots=2, say=said.append), False, 'a second job of the SAME worktree waits, a place is free', what='same worktree')
        c.ok(said and 'same worktree' in said[-1] and 'pass of this worktree' in said[-1], str(said), 'and says why (the same worktree writes the same report)')
        base.unlink()
        # a job started beside another says so in its journal line, and `beside` stays empty alone
        other(base, 'pass of the train', 'E:/other-a')
        c.eq(HL.take('one beside', wait=False, path=base, slots=2, say=said.append), True, 'one beside the other', what='beside again')
        HL.drop(base)
        c.eq(json.loads(journal.read_text(encoding='utf-8').splitlines()[-1]).get('beside'), ['pass of the train'], 'the journal line says who ran beside (a figure taken under load is declared)', what='journal beside')
        base.unlink()
    finally:
        HL.POLL = kept_poll
        if kept_env is None:
            os.environ.pop('SOG_HEAVY_JOURNAL', None)
        else:
            os.environ['SOG_HEAVY_JOURNAL'] = kept_env
        shutil.rmtree(tmp, ignore_errors=True)


@case('I112', 'The journal of a pass (tests/v3/run_journal.py; the user, 21 Dec 2026: « Ils sont passés, on les garde, on ne tue pas le process », « si un test en rouge en cours de route, on investigue… on n\'attend pas le bout du tunnel »): every run is written '
      'to a file of its own the moment it ends (head line with the SHA, the tracked changes, the selection and the plan; one line per run), a red is printed AT ONCE with measured and expected cut to 300 characters and no path of the computer, a line of '
      'progress and a partial report come every 200 runs, and `--resume` finds the journal of the SAME head, tracked changes, selection and plan only — it keeps what passed, plays the rest, and says why it refuses', 'I', static=True,
      rule="Essais, 21 Dec 2026, the relay's request on the user's words: a pass that is cut loses nothing; a red is seen while the pass goes on; a continuation never mixes two heads")
def i112(c):
    import contextlib
    import importlib
    import io
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    RJ = importlib.import_module('run_journal')
    jobs = [('A1', 390, 'standard', 'fr', 'day'), ('A1', 1280, 'standard', 'fr', 'day'), ('K9', 0, '-', '-', '-'), ('L7', 390, 'metro', 'en', 'day'), ('L7', 1280, 'metro', 'en', 'day')]
    run = lambda j, status, **kw: {'id': j[0], 'width': j[1], 'design': j[2], 'lang': j[3], 'tone': j[4], 'status': status, 'secs': 1.0, **kw}
    # the line of a red: no path of the computer, measured and expected cut, the trace of an ERROR in two pieces
    long = 'x' * 500
    red = RJ.red_line(run(jobs[0], 'FAIL', measured=f'never true: page C:\\Users\\someone\\AppData\\x\\page.html and /Users/someone/y {long}', expected='it is ' + long))
    c.ok(red.startswith('!! FAIL A1 [390/standard/fr] measured: ') and 'C:\\' not in red and '/Users/' not in red and 'someone' not in red and red.count('<path>') == 2 and len(red) < 700, red[:300],
         'a red is one line `!! FAIL <id> [<width>/<design>/<language>] measured: … | expected: …`, with no path of the computer and the two texts cut')
    err = RJ.red_line(run(jobs[3], 'ERROR', measured='Error: boom', expected='no exception', trace='File "C:\\Users\\me\\x.py", line 1\nline two\nAssertionError: last'))
    c.ok(err.startswith('!! ERROR L7 [390/metro/en] ') and err.endswith('line two / AssertionError: last') and 'C:\\' not in err, err, 'an ERROR adds the two last lines of its trace')
    c.eq(RJ.label(run(jobs[2], 'PASS')), 'static', 'a case with no browser is labelled `static`', what='label')
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td) / 'runs'
        state = ('a' * 40, 'abc123abc123')
        j = RJ.Journal(state, 'all areas | --grep A1,K9,L7', jobs, 4, folder=folder)
        j.start()
        out, calls = io.StringIO(), []
        kept_every = RJ.EVERY
        RJ.EVERY = 2
        j.on_partial = lambda played, planned: calls.append((played, planned))
        try:
            with contextlib.redirect_stdout(out):
                j.add(run(jobs[0], 'PASS'))
                j.add(run(jobs[1], 'FAIL', measured='bad', expected='good'))      # the 2nd run: a red, then the line of progress
                j.add(run(jobs[2], 'PASS'))
        finally:
            RJ.EVERY = kept_every
        said = out.getvalue().splitlines()
        c.eq(said[0], '!! FAIL A1 [1280/standard/fr] measured: bad | expected: good', 'the red is printed the moment the run ends, before the pass is over', what='red at once')
        c.ok(len(said) == 2 and re.fullmatch(r'2/5 runs · 1 FAIL · \d+ min', said[1]) is not None, str(said), 'a line of progress every EVERY runs: « 2/5 runs · 1 FAIL · n min »')
        c.eq(calls, [(2, 5)], 'and the partial report is asked for at the same moment (played, planned)', what='partial')
        files = list(folder.glob('*.jsonl'))
        c.eq((len(files), files[0].name.startswith('a' * 12 + '-')), (1, True), 'one file per pass, named by the head', what='file')
        # a line cut in the middle (the pass was killed while writing) is ignored by the reader
        with open(files[0], 'a', encoding='utf-8') as f:
            f.write('{"kind":"run","t":1,"r":{"id":"L7","wid')
        head, runs = RJ.read(files[0])
        c.eq((head['head'], head['dirty'], head['planned'], sorted((k[0], k[1], v['status']) for k, v in runs.items())),
             ('a' * 40, 'abc123abc123', 5, [('A1', 390, 'PASS'), ('A1', 1280, 'FAIL'), ('K9', 0, 'PASS')]), 'the file holds the head line and the three runs; the half line is not a run', what='read')
        # --resume: the journal of the same head, tracked changes, selection and plan
        header = 'all areas | --grep A1,K9,L7'
        c.eq(RJ.find(state, header, jobs, folder=folder), (files[0], ''), 'the continuation finds the journal of the same head, tracked changes, selection and plan', what='find')
        c.eq(RJ.find(state, header, jobs, explicit=files[0], folder=folder), (files[0], ''), 'also when the file is named', what='explicit')
        for what, args, word in (('another head', (('b' * 40, state[1]), header, jobs), 'another head'), ('tracked files changed', ((state[0], 'ffffffffffff'), header, jobs), 'tracked files have changed'),
                                 ('another selection', (state, 'all areas | --grep A1', jobs), 'selection is not the one'), ('another plan', (state, header, jobs[:4]), 'selection is not the one')):
            got, why = RJ.find(*args, folder=folder)
            c.ok(got is None and word in why, why, f'{what}: no journal is taken, and the sentence says why (nothing is mixed)')
        c.eq(RJ.find(state, header, jobs, folder=Path(td) / 'none')[0], None, 'no folder, no journal: refused', what='none')
        # the last line of a run wins: a red that passes at the second go is a pass
        later = RJ.Journal(state, header, jobs, 2, folder=folder)      # the continuation: it begins on a line of its own, though the pass was cut in the middle of one
        later.start(files[0], 2)
        later.add(run(jobs[1], 'PASS'))
        c.eq(RJ.read(files[0])[1][RJ.run_key(run(jobs[1], 'PASS'))]['status'], 'PASS', 'the last line of a run wins (a replayed red that passes is a pass), even after a line cut in the middle', what='last')
    return

@case('I147', 'A pass that no longer progresses SAYS so by itself (tests/v3/run_journal.py `Watch`, wired in run.py; the ergonomist, 25 Dec 2026, after the pass of 12:00 that froze for five hours at 13:20 and was seen at 18:40): on a frozen pass '
      '(a clock that is moved, no browser), the state file of the pass tells how many runs are played, the runs in flight and the process numbers; when no run ends for the delay (3 times the longest known run + 2 min, 10 min at least) it says « NO PROGRESS since HH:MM » ONCE, '
      'with the run in flight and the pid, and again only after half an hour; a run that ends brings it back to « progressing »; the Watch kills nothing and stops nothing (its code holds no kill, terminate or signal); the end of a pass removes ITS file only', 'I', static=True,
      rule="the ergonomist, 25 Dec 2026: « je veux que ta file le DISE toute seule » — a signal of stopped progress, written where the relay reads the state; nothing is killed by the queue itself (a pass is never killed, its results are kept: the decision stays with Essais)")
def i147(c):
    import importlib
    import inspect
    import json
    import tempfile
    import time as _time
    from pathlib import Path as P
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    RJ = importlib.import_module('run_journal')
    c.eq([RJ.stall_after({}), RJ.stall_after({'A1': 3.0, 'N83': 95.5}), RJ.stall_after({'X': 191}), RJ.stall_after({'X': 900})], [600, 600, 693, 2820],
         'the delay: 10 minutes at least, else 3 times the longest run known + 2 minutes', what='delay')
    with tempfile.TemporaryDirectory() as tmp:
        state = P(tmp) / 'state.json'
        said = []
        job1, job2 = ('K1', 390, 'standard', 'fr', 'day'), ('K2', 1280, 'standard', 'fr', 'day')
        j = RJ.Journal(('0' * 40, 'x'), 'frozen', [job1, job2, ('K3', 390, 'standard', 'fr', 'day')], 4, folder=P(tmp) / 'runs')
        j.start()
        j.workers = lambda: [4242, 4243]
        j.begin(job1)
        j.begin(job2)
        off = [0.0]
        w = RJ.Watch(j, 700, label='frozen pass', path=state, clock=lambda: _time.time() + off[0], out=said.append, pid=777)
        st = w.step()
        got = json.loads(state.read_text(encoding='utf-8'))
        c.eq([got['pid'], got['workers'], got['played'], got['planned'], got['stalled'], len(got['in_flight']), said], [777, [4242, 4243], 0, 3, False, 2, []],
             'a pass that has just begun: its state is written (pid, workers, runs played of the plan, two in flight) and it says nothing', what='state at the start')
        off[0] = 699
        w.step()
        c.eq(said, [], 'just under the delay: nothing is said', what='before the delay')
        off[0] = 701
        w.step()
        got = json.loads(state.read_text(encoding='utf-8'))
        c.eq([len(said), got['stalled'], bool(got['stalled_since']), sorted(f['run'][0] for f in got['in_flight'])], [1, True, True, ['K1', 'K2']],
             'past the delay: ONE sentence, the state says stalled, with the two runs in flight', what='stalled')
        c.ok('NO PROGRESS since' in said[0] and 'K1/390/standard/fr' in said[0] and 'pass pid 777' in said[0] and '4242' in said[0] and 'Nothing is killed' in said[0], said[0], 'the sentence names the time, the run in flight, the pid of the pass and its workers')
        c.eq(RJ.say_state(state, now=_time.time() + off[0]).startswith('NO PROGRESS since'), True, 'the command `run_journal.py --state` reads it back in the same words', what='--state')
        off[0] = 760
        w.step()
        c.eq(len(said), 1, 'a minute later: not said again', what='no repetition')
        off[0] = 701 + RJ.STALL_AGAIN
        w.step()
        c.eq(len(said), 2, 'half an hour later: said again', what='said again')
        j.add({'id': 'K1', 'width': 390, 'design': 'standard', 'lang': 'fr', 'tone': 'day', 'status': 'PASS', 'secs': 1.0})
        off[0] = 0
        w.step()
        got = json.loads(state.read_text(encoding='utf-8'))
        c.eq([got['stalled'], got['played'], [f['run'][0] for f in got['in_flight']], got['last_run'][0], len(said)], [False, 1, ['K2'], 'K1', 2],
             'a run ends: back to « progressing », one run played, only the other still in flight, nothing said', what='progressing again')
        c.ok(RJ.say_state(state, now=_time.time()).startswith('progressing: 1/3 runs'), RJ.say_state(state, now=_time.time()), 'the command says « progressing »')
        c.ok('state file is' in RJ.say_state(state, now=_time.time() + 3600), RJ.say_state(state, now=_time.time() + 3600), 'a state that has not been written for an hour says that the pass has ended or its watch is stopped')
        # the end of a pass removes ITS file, never another one's
        other = P(tmp) / 'other.json'
        other.write_text(json.dumps({'pid': 1}), encoding='utf-8')
        w2 = RJ.Watch(j, 700, path=other, pid=777)
        w2.stop()
        c.eq(other.exists(), True, 'the file of ANOTHER pass (another pid) is left alone', what='other file')
        w.stop()
        c.eq(state.exists(), False, 'the end of the pass removes its own file', what='removed')
        # a state that cannot be written stops nothing
        bad = RJ.Watch(j, 700, path=P(tmp) / 'state.json' / 'no' / 'where.json', clock=lambda: _time.time(), out=said.append, pid=777)
        c.eq(bad.step()['pid'], 777, 'a state that cannot be written does not stop the pass', what='unwritable')
    import ast
    import textwrap
    tree = ast.parse(textwrap.dedent(inspect.getsource(RJ.Watch)))      # the CODE, not the sentences that say it kills nothing
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {n.name for n in ast.walk(tree) if isinstance(n, ast.alias)}
    c.eq(sorted(names & {'kill', 'terminate', 'killpg', 'Popen', 'run', 'call', 'signal', 'SIGTERM', 'SIGKILL', '_exit', 'exit', 'abort', 'system', 'subprocess', 'os'} - {'os'}), [], 'the Watch only says: no kill, terminate, signal, exit or process call in its code (a pass is never killed by itself)', what='nothing killed')
    run_src = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8')
    c.eq([run_src.count('RJ.Watch('), run_src.count('journal.begin('), run_src.count('watch.stop()'), 'RJ.stall_after(PREV_SECS)' in run_src], [1, 3, 1, True],
         'run.py: one Watch with the delay of the longest known run, the three places where a run is given out say so, and the end of the pass stops it', what='wiring')


@case('I148', 'A worker that no longer answers does not freeze the pass (tests/v3/run_journal.py `Bound`, wired in run.py and lib.py; the ergonomist, 25 Dec 2026): after the bound (5 times the longest run known + 5 min, 15 min at least) the run gets the verdict '
      'NORESP « sans réponse » — neither FAIL nor PASS, counted and listed apart — and ONLY its worker is replaced (a real pool: the hung worker is ended, the pool starts another that answers); a late answer of a run given up is ignored; a run never begun by any '
      'worker is given up too; a pid that is not a worker of the pool is never touched; three in a row are SAID once, not one line each; a red of the product wins over a missing answer in the same case; the pass is never killed', 'I', static=True,
      rule="the ergonomist, 25 Dec 2026 (decision contestable by the user): « un navigateur disparu fige une passe sans fin » — the bound hands the hand back to ONE worker on ONE run, with a verdict of its own, replayed alone before any verdict of a train (green alone: it does not hold v3)")
def i148(c):
    import importlib
    import multiprocessing
    import types
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    RJ = importlib.import_module('run_journal')
    c.eq([RJ.noresp_bound({}), RJ.noresp_bound({'a': 95}, 114.2), RJ.noresp_bound({'a': 400})], [900, 900, 2300], 'the bound: 15 minutes at least (the longest run read was 114 s), else 5 times the longest known + 5 minutes', what='bound')
    now, killed = [0.0], []
    b = RJ.Bound(900, pool_pids=lambda: [11, 12], replace=killed.append, clock=lambda: now[0])
    j = lambda n: (n, 390, 'standard', 'fr', 'day')
    for n in ('K1', 'K2', 'K3'):
        b.dispatch(j(n))
    b.hello(j('K1'), 11, 0)
    b.hello(j('K2'), 12, 5)
    now[0] = 100
    c.eq(b.accept({'id': 'K1', 'width': 390, 'design': 'standard', 'lang': 'fr', 'tone': 'day', 'status': 'PASS'}), True, 'a run that answers in time is accepted', what='accepted')
    now[0] = 905
    got = b.expire()
    c.eq([v['id'] for v in got], ['K3'], 'at 905 s: only K3 (given out at 0 s, never begun by a worker, 905 s) is given up; K2 began at 5 s and has waited 900 s, not more', what='first expiry')
    c.ok('never begun by a worker' in got[0]['measured'] and got[0]['worker'] is None and killed == [], got[0]['measured'], 'a run no worker ever began is given up, with no worker to replace')
    now[0] = 906
    got = b.expire()
    c.eq([[v['id'], v['status'], v['worker'], v['bound'], v['secs'], v.get('noresp')] for v in got], [['K2', 'NORESP', 12, 900, 901.0, True]], 'at 906 s: K2 is given up, verdict NORESP, with its worker and the seconds', what='verdict')
    c.eq(killed, [12], 'and ONLY its worker (pid 12, a worker of the pool) is replaced', what='replaced')
    c.eq(b.accept({'id': 'K2', 'width': 390, 'design': 'standard', 'lang': 'fr', 'tone': 'day', 'status': 'PASS'}), False, 'a late answer of a run given up is ignored (never mixed with the verdict)', what='late')
    b.dispatch(j('K4'))
    b.hello(j('K4'), 999, 906)
    now[0] = 1900
    got = b.expire()
    c.ok(killed == [12] and 'could not be replaced' in got[0]['measured'], got[0]['measured'], 'a pid that is not a worker of this pool is never touched: the run is given up, the worker not replaced')
    c.eq([b.streak, bool(b.sentence()), b.sentence(), b.total], [3, True, '', 3], 'three runs in a row without answer: said ONCE (a second look says nothing)', what='streak')
    b.dispatch(j('K5'))
    c.eq(b.accept({'id': 'K5', 'width': 390, 'design': 'standard', 'lang': 'fr', 'tone': 'day', 'status': 'PASS'}), True, 'an answer', what='answer')
    c.eq(b.streak, 0, 'an answer ends the streak', what='streak ended')
    # the verdict in the results of a case: apart from the reds, and a red of the product wins in the same case
    run = importlib.import_module('run')
    case = types.SimpleNamespace(id='K9', title='t', area='K', tags=(), rule='r')
    ok = {'id': 'K9', 'width': 390, 'design': 'standard', 'lang': 'fr', 'tone': 'day', 'status': 'PASS', 'secs': 1}
    silent = {'id': 'K9', 'width': 1280, 'design': 'standard', 'lang': 'fr', 'tone': 'day', 'status': 'NORESP', 'noresp': True, 'worker': 12, 'bound': 900, 'secs': 901.0, 'measured': 'no answer', 'expected': 'an answer'}
    red = dict(ok, width=1280, status='FAIL', measured='m', expected='e')
    a1, a2 = run.aggregate(case, [ok, silent], {}), run.aggregate(case, [ok, red, silent], {})
    c.eq([a1['status'], a1['noresp'][0]['worker'], a1['noresp'][0]['secs'], a2['status']], ['NORESP', 12, 901.0, 'FAIL'], 'a case with a run without answer is NORESP (the worker and the seconds are kept); a red of the product in the same case stays a FAIL', what='aggregate')
    c.eq([run.counts([a1])['noresp'], run.counts([a1])['fail'], [f['status'] for f in run.failures_of([a1])]], [1, 0, ['NORESP']], 'it is counted apart from the fails, and a replay of the failures plays it again', what='counts')
    # a REAL pool: a worker that never answers is ended, the pool starts another that answers
    mp = multiprocessing.get_context('spawn')
    pool = mp.Pool(1)
    try:
        pool.apply_async(RJ._probe_hang)
        old = pool._pool[0].pid
        real = RJ.Bound(1, pool_pids=lambda: [p.pid for p in pool._pool], replace=lambda pid: next(p for p in pool._pool if p.pid == pid).terminate())
        import time
        real.dispatch(j('H1'))
        real.hello(j('H1'), old, time.time())
        time.sleep(2.2)
        v = real.expire()
        c.eq([x['status'] for x in v], ['NORESP'], 'a REAL worker that never answers: given up after the bound', what='real verdict')
        new = pool.apply_async(RJ._probe_pid).get(timeout=60)
        c.ok(new != old, f'old {old} new {new}', 'the pool started another worker, which answers the next run (a fresh process, so a fresh browser)')
    finally:
        pool.terminate()
    src = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8')
    c.eq([src.count('RJ.Bound('), src.count('bound.dispatch('), src.count('wait_result_bounded('), 'initargs=(base, os.getpid(), hello)' in src, src.count('hello.get()')], [1, 1, 2, True, 1],
         'run.py: one Bound on the pool, each run given out is noted, the wait looks every second, the workers say which run they begin', what='wiring')


@case('I149', 'A pass says under which Python it ran (tests/v3/run_journal.py `runtime`, `require_runtime`, `runtime_line`, wired in run.py; the ergonomist, 25 Dec 2026, for condition (c) of the Windows package): the EXACT version of Python '
      '(platform.python_version(), e.g. 3.14.7), its interpreter, the playwright package and the Chromium of the bench go to the head and resume rows of the journal, to the state of the pass, to report.json (`meta.python`) and to one line of report.md and of the start of the pass; '
      'a report without a Python version is REFUSED (ValueError: missing, empty, or not MAJOR.MINOR.PATCH)', 'I', static=True,
      rule="the ergonomist, 25 Dec 2026, on BUGS's request: nothing recorded under which Python a wide pass ran, so the pass could not establish condition (c) of the Python 3.14 embedded in the Windows package — the report carries it, and a report without it is refused")
def i149(c):
    import ast
    import importlib
    import json
    import platform
    import tempfile
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    RJ = importlib.import_module('run_journal')
    py = RJ.runtime('/x/chrome.exe')
    c.eq([py['version'], py['executable'], py['chrome'], py['implementation']], [platform.python_version(), sys.executable, '/x/chrome.exe', platform.python_implementation()],
         'the runtime is read from the interpreter that runs the pass', what='runtime')
    c.ok(RJ.require_runtime(py) is py, str(py), 'a runtime with a version is accepted')
    refused = []
    for bad in (None, {}, {'version': ''}, {'version': 'three'}, {'version': '3.14'}, {'version': 3.14}, {'python': py}, 'python 3.14.7'):
        try:
            RJ.require_runtime(bad)
            refused.append(False)
        except ValueError:
            refused.append(True)
    c.eq(refused, [True] * 8, 'a report without a Python version (none, empty, not MAJOR.MINOR.PATCH, a wrong key, a string) is refused', what='refused')
    line = RJ.runtime_line(dict(py, playwright='1.99.0'))
    c.ok(f"python {platform.python_version()} (" in line and sys.executable in line and 'playwright 1.99.0' in line and 'chrome /x/chrome.exe' in line, line, 'the line names the version, the interpreter, playwright and the Chromium')
    with tempfile.TemporaryDirectory() as tmp:
        j = RJ.Journal(('a' * 40, ''), 'sel', [], 1, folder=tmp)
        j.start()
        rows = [json.loads(l) for l in open(j.path, encoding='utf-8')]
        j2 = RJ.Journal(('a' * 40, ''), 'sel', [], 1, folder=tmp)
        j2.start(j.path, 0)
        rows2 = [json.loads(l) for l in open(j.path, encoding='utf-8')]
        w = RJ.Watch(j, 600, path=Path(tmp) / 'state.json', clock=lambda: 0.0)
        st = w.state(0.0)
    c.eq([rows[0]['kind'], rows[0]['python']['version'], rows2[-1]['kind'], rows2[-1]['python']['version'], st['python']['version']],
         ['head', platform.python_version(), 'resume', platform.python_version(), platform.python_version()], 'the head row, the resume row and the state of the pass carry the version', what='journal')
    src = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8')
    tree = ast.parse(src)
    wr = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'write_reports')
    calls = [n.func.attr for n in ast.walk(wr) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
    c.ok('require_runtime' in calls and 'runtime_line' in calls and "meta['python']" in ast.unparse(wr), str(calls), 'write_reports refuses a runtime without version (require_runtime) and writes meta.python and the line of the report')
    body = ast.unparse(wr)
    c.ok(body.index("meta['python']") < body.index('report.json'), 'order', 'meta.python is set before report.json is written')
    c.ok('journal.python = RJ.runtime(lib.CHROME)' in src and 'RJ.runtime_line(journal.python)' in src, 'wiring', 'the pass gives its Chromium and prints the runtime line at its start')


@case('I114', 'A red keeps the STACK of a page error (tests/v3/lib.py `stack_lines`, `Ctx._pageerror`; run.py, run_journal.py): the first frames (at most 4) of `error.stack`, each cut to 160 characters, the address of the suite dropped so that a frame names a path RELATIVE '
      'to the suite (`at f (/modules/maps/screen.js?v=ab12:381:20)`), every path of the computer replaced by `<path>`; the message stays in `errors` as before, the frames go under the same index; a FAIL or ERROR result carries `stacks` '
      '(the first 3 errors that had one), the report of the pass and the console print them, and the line of a red printed at once ends with « | stack: … » (no path of the computer, cut)', 'I', static=True,
      rule="the relay, 22 Dec 2026 (A284, « reading 'state' » under load: Frame has no lead without the stack, check_errors keeps only the message): the stack of a page error is kept in the record of a red, with paths relative to the suite")
def i114(c):
    import importlib
    import types
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    L = importlib.import_module('lib')
    RJ = importlib.import_module('run_journal')
    msg = "TypeError: Cannot read properties of undefined (reading 'state')"
    stack = (msg + '\n    at statusOf (http://127.0.0.1:8123/modules/maps/screen.js?v=ab12:381:20)\n    at async http://localhost:8123/frame/app.js:10:5\n'
             '    at x (C:\\Users\\someone\\AppData\\p\\a.js:1:1)\n    at y (http://127.0.0.1:8123/z.js:2:2)\n    at w (http://127.0.0.1:8123/w.js:3:3)')
    got = L.stack_lines(stack)
    c.eq(got, ['at statusOf (/modules/maps/screen.js?v=ab12:381:20)', 'at async /frame/app.js:10:5', 'at x (<path>)', 'at y (/z.js:2:2)'],
         'the message line is not a frame, the address of the suite is dropped (127.0.0.1 and localhost), a path of the computer is `<path>`, four frames at most', what='stack_lines')
    c.eq((L.stack_lines(None), L.stack_lines(''), L.stack_lines(12), len(L.stack_lines('at ' + 'f' * 400)[0])), ([], [], [], 160), 'no stack: no frame; a frame is cut to 160 characters', what='no stack')
    # the page error of a context: the message where it always was, the frames under the same index (an error without a stack leaves a hole, never a shifted index)
    ctx = L.Ctx.__new__(L.Ctx)
    ctx.errors, ctx.stacks = ['console.error: first'], {}
    err = lambda text, st: types.SimpleNamespace(stack=st, __str__=None) if False else type('E', (), {'stack': st, '__str__': lambda self: text})()
    ctx._pageerror(err("reading 'state'", stack))
    ctx._pageerror(err('no stack', None))
    ctx._pageerror(err('another', 'Error: another\n    at g (http://127.0.0.1:1/g.js:1:1)'))
    c.eq(ctx.errors, ['console.error: first', "pageerror: reading 'state'", 'pageerror: no stack', 'pageerror: another'], 'the messages of `errors` are the same as before', what='errors')
    c.eq(sorted(ctx.stacks), [1, 3], 'the frames sit under the index of their message', what='stacks index')
    c.eq(ctx.error_stacks(), [{'error': "pageerror: reading 'state'", 'stack': got}, {'error': 'pageerror: another', 'stack': ['at g (/g.js:1:1)']}],
         'error_stacks hands the first errors that had a stack, message and frames', what='error_stacks')
    c.eq(len(ctx.error_stacks(1)), 1, 'and at most k of them', what='k')
    # the line of a red printed at once: the first frames of the first error, no path of the computer, cut
    run = {'id': 'A284', 'width': 390, 'design': 'standard', 'lang': 'fr', 'tone': 'day', 'status': 'FAIL', 'measured': 'pageerror: x', 'expected': 'no JavaScript error',
           'stacks': [{'error': 'pageerror: x', 'stack': got + ['at z (C:\\Users\\someone\\q.js:1:1)']}]}
    line = RJ.red_line(run)
    c.ok(line.startswith('!! FAIL A284 [390/standard/fr] measured: pageerror: x | expected: no JavaScript error | stack: at statusOf (/modules/maps/screen.js?v=ab12:381:20) / at async /frame/app.js:10:5')
         and 'someone' not in line and 'C:\\' not in line, line, 'the line of a red ends with « | stack: » and the first frames, no path of the computer')
    c.ok('| stack:' not in RJ.red_line({**run, 'stacks': []}) and '| stack:' not in RJ.red_line({k: v for k, v in run.items() if k != 'stacks'}), 'a red without a stack keeps its line as before',
         'no « | stack: » without a stack')
    # the aggregate of a case: the stacks of the first failing run that had them; the report and the console print them
    R = importlib.import_module('run')
    case = types.SimpleNamespace(id='A284', title='t', area='A', tags=(), rule='r')
    ok_run = {'id': 'A284', 'width': 1280, 'design': 'standard', 'lang': 'fr', 'tone': 'day', 'status': 'PASS', 'secs': 1}
    bad_run = {**run, 'secs': 1, 'where': ''}
    agg = R.aggregate(case, [ok_run, {**bad_run, 'stacks': []}, bad_run], {})
    c.eq((agg['status'], agg.get('stacks')), ('FAIL', run['stacks']), 'the stacks of the first failing run that carried some reach the result of the case', what='aggregate')
    c.eq('stacks' in R.aggregate(case, [ok_run, {**bad_run, 'stacks': []}], {}), False, 'and a result without any carries none', what='no stacks')


@case('I115', 'A changed `level:` of an application in frame/app.js plays the cases that open that application (tests/v3/domains.py `app_level_cases`; `--touched` and `--changed`): the diff of frame/app.js is read, the application is the last `APPS.<name> =` above '
      'each hunk that adds, removes or changes a `level:` line, and every case whose source opens it (`app=\'company\'` in a call, `?app=company` in an address) is chosen, whatever its area; no change of level, or frame/app.js not changed: nothing more than the path rules', 'I', static=True,
      rule="the relay, 23 Dec 2026 (N89 turned red with APPS.company.level = 2, f4176b7e51: the train --touched did not play it, no file of Missions had changed)")
def i115(c):
    import importlib
    import os
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    D = importlib.import_module('domains')
    new = '\n' * 9 + '  APPS.pilot = {\n    level: 1,\n  };\n  APPS.company = {\n    id: 1,\n    level: 2,\n    modules: [{\n      level: 3,\n    }]\n  };\n  APPS.maintenance = {\n    level: 3,\n  };\n'
    hunk = lambda n, body: f'@@ -{n},1 +{n},1 @@\n{body}\n'
    c.eq(D.apps_with_level_change(hunk(15, '-    level: 1,\n+    level: 2,'), new), {'company'}, 'a changed `level:` names the application whose block it is in', what='company')
    c.eq(D.apps_with_level_change(hunk(12, '-    level: 0,\n+    level: 1,') + hunk(20, '+    level: 4,'), new), {'pilot', 'maintenance'}, 'two hunks, two applications', what='two')
    c.eq(D.apps_with_level_change(hunk(17, '-      level: 2,\n+      level: 3,'), new), {'company'}, 'a module level inside the block counts for the application', what='module')
    c.eq(D.apps_with_level_change(hunk(15, '-    id: 0,\n+    id: 1,'), new), set(), 'another line changed: nothing', what='other line')
    c.eq(D.apps_with_level_change('', new), set(), 'no diff: nothing', what='empty')
    text = "@case('X1', 'a')\ndef x1(c):\n    c.open('missions', app='company')\n\n@case('X2', 'b')\ndef x2(c):\n    c.open('fuel')\n\n@case('Y3', 'c')\ndef y3(c):\n    c.page.goto(base + '/frame/?app=company#x')\n\n@case('Z4', 'd')\ndef z4(c):\n    c.open('data', app='maintenance')\n"
    c.eq((D.cases_opening_app(text, 'company'), D.cases_opening_app(text, 'maintenance'), D.cases_opening_app(text, 'pilot')), ({'X1', 'Y3'}, {'Z4'}, set()), 'the cases that open an application, by call or by address, and no other', what='cases_opening_app')
    c.ok({'N89'} <= D.cases_opening_app('\n'.join((c.root / 'tests' / 'v3' / 'cases' / n).read_text(encoding='utf-8', errors='replace') for n in sorted(os.listdir(c.root / 'tests' / 'v3' / 'cases')) if n.endswith('.py')), 'company'),
         'N89 is not found', 'the real cases: N89 opens the company application')
    run_text = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8', errors='replace')
    c.ok('domains.app_level_cases(' in run_text and 'or c.id in applevel' in run_text, 'run.py does not choose them', 'run.py adds the cases of `app_level_cases` to the selection of --changed and --touched')
    # the whole thing on a throw-away repository: two commits, the second changes APPS.company.level
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        git = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', *a], cwd=root, capture_output=True, text=True, encoding='utf-8')
        if git('init', '-q').returncode != 0:
            return
        (root / 'frame').mkdir()
        (root / 'tests' / 'v3' / 'cases').mkdir(parents=True)
        (root / 'tests' / 'v3' / 'cases' / 'm.py').write_text("@case('N1', 'x')\ndef n1(c):\n    c.open('missions', app='company')\n\n@case('F1', 'y')\ndef f1(c):\n    c.open('fuel')\n", encoding='utf-8')
        app = "const x = 1;\n  APPS.company = {\n    level: 1,\n  };\n"
        (root / 'frame' / 'app.js').write_text(app, encoding='utf-8')
        git('add', '-A'); git('commit', '-q', '-m', 'one')
        (root / 'frame' / 'app.js').write_text(app.replace('level: 1', 'level: 2'), encoding='utf-8')
        git('add', '-A'); git('commit', '-q', '-m', 'two')
        c.eq(D.app_level_cases(str(root), ['frame/app.js'], 'HEAD~1'), {'N1': ['company']}, 'a repository whose second commit changes the level: the case that opens the application is chosen', what='repository')
        c.eq(D.app_level_cases(str(root), ['frame/other.js'], 'HEAD~1'), {}, 'frame/app.js not among the changed paths: nothing', what='not changed')
        (root / 'frame' / 'app.js').write_text(app.replace('level: 1', 'level: 2') + "const y = 2;\n", encoding='utf-8')
        git('add', '-A'); git('commit', '-q', '-m', 'three')
        c.eq(D.app_level_cases(str(root), ['frame/app.js'], 'HEAD~1'), {}, 'frame/app.js changed elsewhere than a level: nothing', what='other change')
        c.eq(D.app_level_cases(str(root / 'nowhere'), ['frame/app.js'], 'HEAD~1'), {}, 'a root that cannot be read: nothing, never an exception', what='unreadable')


@case('I113', 'The bench keeps the network CUT (Sécurisation and BUGS, 22 Dec 2026, after ten real requests to the SIA by two cases): the pass cuts the network of its process before it reads anything (run.py: lib.net_guard) and every worker cuts its own; '
      'a run that TRIED to reach a real host is an ERROR « réseau tenté : <hôte> » even if the case swallowed the exception (G2), a run that tried nothing is left as it was, and a run already red keeps what it said under `before`', 'I', static=True,
      rule="G1 and G2 of the grid of Sécurisation, asked by BUGS through the relay, 22 Dec 2026: the bench is RED at the least attempt on a real host, and nothing leaves the computer")
def i113(c):
    import socket
    import types
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    import lib as L
    # G1: this very pass is cut (run.py did it at its start): a real name is refused, this computer is not
    try:
        socket.getaddrinfo('real-host.example.invalid', 443)
        refused = False
    except OSError:
        refused = True
    try:      # the guard NOTES the host it refused (net_guard.attempts, BUGS 22 Dec): the probe is ours, not an attempt of this case: it is cleared, or the run of this very case would be red by G2
        import net_guard as _NG
        getattr(_NG, 'attempts', lambda clear=False: [])(clear=True)
    except ImportError:
        pass
    c.eq((refused, bool(socket.getaddrinfo('127.0.0.1', 80))), (True, True), 'the network of the pass is cut: a real name is refused, this computer answers', what='cut')
    # G2: the attempts of the guard end the run in ERROR; a fake guard stands for the one of BUGS (net_guard.attempts) so that the rule is kept whatever the guard says
    seen = []
    fake = types.ModuleType('net_guard')
    fake.attempts = lambda clear=False: (list(seen), seen.clear())[0] if clear else list(seen)
    kept = sys.modules.get('net_guard')
    sys.modules['net_guard'] = fake
    made = []
    try:
        def static_case(cid, fn):
            made.append(cid)
            L.REGISTRY[cid] = types.SimpleNamespace(id=cid, static=True, fn=fn, rule='', title='t', tags=())
        static_case('ZZ_QUIET', lambda ctx: None)
        static_case('ZZ_TRIED', lambda ctx: seen.extend(['www.sia.aviation-civile.gouv.fr', 'www.sia.aviation-civile.gouv.fr', 'aip.example.org']))
        static_case('ZZ_SWALLOWED', lambda ctx: (seen.append('s3.openaip.net'), [x for x in ()]) and None)

        def red(ctx):
            seen.append('a.example.org')
            raise AssertionError('the case failed by itself')
        static_case('ZZ_RED', red)
        run = lambda cid: L.run_one(None, '', cid, 0, '-', '-', '-')
        quiet, tried, swallowed, redone = run('ZZ_QUIET'), run('ZZ_TRIED'), run('ZZ_SWALLOWED'), run('ZZ_RED')
        c.eq(quiet['status'], 'PASS', 'a run that tried nothing is left as it was', what='quiet')
        c.ok(tried['status'] == 'ERROR' and tried['measured'] == 'réseau tenté : aip.example.org, www.sia.aviation-civile.gouv.fr' and 'G2' in tried['expected'], str(tried), 'a run that tried a real host is an ERROR that names the hosts (once each, in order)')
        c.eq((swallowed['status'], swallowed['measured']), ('ERROR', 'réseau tenté : s3.openaip.net'), 'even if the case went on without saying (the exception swallowed): the attempt is told by the guard, not by the case', what='swallowed')
        c.ok(redone['status'] == 'ERROR' and redone.get('before', {}).get('status') == 'ERROR' and 'a.example.org' in redone['measured'], str(redone), 'a run already red keeps what it said (`before`) and also says the network was tried')
        c.eq(seen, [], 'the list of attempts is cleared at the start of each run: the attempts of one run are never put on the next', what='cleared')
        c.eq(L.attempts_known(), True, 'the bench knows whether the guard tells its attempts (the report says it: meta.net_attempts_checked)', what='known')
    finally:
        for cid in made:
            L.REGISTRY.pop(cid, None)
        if kept is None:
            sys.modules.pop('net_guard', None)
        else:
            sys.modules['net_guard'] = kept

_CLOSE_SCRIPT = r"""
import sys, json, time
sys.path.insert(0, sys.argv[1])
import lib
from playwright.sync_api import sync_playwright
mode = sys.argv[2]
@lib.case('ZZ1', 'ends on a call that never returns', 'I', phone=False, screens=True)
def zz1(c):
    c.page.goto('about:blank')
    if mode == 'hang':
        page = c.page
        c.context.close = lambda: page.wait_for_event('download', timeout=0)   # a call that waits on the browser and never ends by itself
        c.close_cap = 3
with sync_playwright() as p:
    b = lib.BB.launch(p, executable_path=lib.CHROME, args=['--no-sandbox'])
    t = time.time()
    r = lib.run_one(b, 'http://127.0.0.1:1', 'ZZ1', 1280, 'standard', 'fr', 'day')
    print('RESULT ' + json.dumps({'status': r.get('status'), 'lost': bool(r.get('browser_lost')), 'said': str(r.get('close_hung') or ''), 'secs': round(time.time() - t, 1)}))
    try:
        b.close()
    except Exception:
        pass
"""


@case('I116', 'The end of a run is under a ceiling (tests/v3/lib.py `close_context`, `kill_browsers_below`, `run_one`): a context that does not close within CLOSE_CAP_S seconds (K2317, 23 Dec 2026: the case ended on a reload still asking its files '
      'to the routes of the bench, and ctx.close() never came back, ten minutes and more) has the browser of the run closed by force and the run says it, an ERROR that reads « the browser context did not close within … s » and `browser_lost` for the '
      'worker (it relaunches its browser), never a freeze; a context that closes is untouched. Played in a process of its own with a real browser: a throw-away case whose close is a Playwright call that waits for ever', 'I', static=True,
      rule="the relay, 23 Dec 2026 (K2317 froze a pass: no ceiling on the closing of the context)")
def i116(c):
    import lib
    if not lib.CHROME:
        raise Skip('no browser on this machine')
    here = str(Path(lib.__file__).resolve().parent)

    def play(mode):
        try:
            p = subprocess.run([sys.executable, '-W', 'ignore', '-c', _CLOSE_SCRIPT, here, mode], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90)
        except subprocess.TimeoutExpired:
            return None, 'still running after 90 s: the end of the run froze'
        lines = [ln for ln in p.stdout.splitlines() if ln.startswith('RESULT ')]
        return (json.loads(lines[-1][7:]) if lines else None), (p.stderr or p.stdout)[-300:]
    ok, why = play('ok')
    c.ok(ok is not None and ok['status'] == 'PASS' and not ok['lost'] and not ok['said'], why, 'a context that closes: PASS, no browser lost, nothing said')
    hang, why = play('hang')
    c.ok(hang is not None, why, 'a close that never returns ends the run')
    c.eq((hang['status'], hang['lost']), ('ERROR', True), 'the run is an ERROR and tells the worker its browser is gone', what='verdict')
    c.ok('did not close within 3 s' in hang['said'] and 'closed by force' in hang['said'], hang['said'], 'the sentence says the context did not close and the browser was closed by force')
    c.ok(hang['secs'] < 20, str(hang['secs']), 'it ends within seconds of the ceiling, not after minutes')
    src = (c.root / 'tests' / 'v3' / 'lib.py').read_text(encoding='utf-8', errors='replace')
    c.ok('stuck = close_context(ctx, getattr(c, \'close_cap\', CLOSE_CAP_S))' in src and "if res and res.get('browser_lost'):" in src and "_relaunch()" in src.split("if res and res.get('browser_lost'):")[1][:320],
         'not wired', 'run_one closes through close_context and worker_run gives the next run a fresh browser')


@case('I117', 'The static server of the bench does not serve what lies under data/ (tests/v3/static_server.py `send_head`; 23 Dec 2026, D297): 404 however the address is written (percent-encoding, dot segments, doubled slash, the case of the letters), judged on the '
      'file the path really names; a file whose name only begins with « data » is served', 'I', static=True,
      rule="the relay and the ergonomist, 23 Dec 2026: with a data/ beside the code (the main checkout) a request for /data/... answered on one machine and 404'd on another; the data of the workstation is not the bench's to serve (the launcher hides data/local)")
def i117(c):
    import socket
    import time
    here = c.root / 'tests' / 'v3'
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / 'data').mkdir()
        (root / 'data' / 'x.txt').write_text('secret', encoding='utf-8')
        (root / 'data2.txt').write_text('open', encoding='utf-8')
        (root / 'a').mkdir()
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
        s.close()
        srv = subprocess.Popen([sys.executable, str(here / 'static_server.py'), str(port), str(root)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                try:
                    socket.create_connection(('127.0.0.1', port), timeout=0.2).close()
                    break
                except OSError:
                    time.sleep(0.1)

            def code(path):
                import http.client
                h = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
                try:
                    h.request('GET', path)
                    r_ = h.getresponse()
                    r_.read()
                    return r_.status
                finally:
                    h.close()
            got = {x: code(x) for x in ('/data2.txt', '/data/x.txt', '/data', '/%64ata/x.txt', '/./data/x.txt', '/a/../data/x.txt', '//data/x.txt', '/DATA/x.txt', '/data/../data/x.txt')}
            # a junction (mklink /J, no privilege needed) to data/ from outside: the path names the same files, so it is refused too (Sécurisation r2); a symbolic link is not measured (skipped when mklink /D is refused)
            link = {}
            (root / 'other').mkdir()
            if sys.platform == 'win32':
                r_ = subprocess.run(['cmd', '/c', 'mklink', '/J', str(root / 'other' / 'jl'), str(root / 'data')], capture_output=True, text=True)
                link['junction'] = '/other/jl/x.txt' if r_.returncode == 0 else ''
            else:
                try:
                    os.symlink(root / 'data', root / 'other' / 'jl')
                    link['junction'] = '/other/jl/x.txt'
                except OSError:
                    link['junction'] = ''
            if link['junction']:
                got[link['junction']] = code(link['junction'])
            c.eq(got['/data2.txt'], 200, 'a file whose name only begins with « data » is served', what='lookalike')
            bad = {k: v for k, v in got.items() if k != '/data2.txt' and v == 200}
            c.eq(bad, {}, 'nothing under data/ is served, however the address is written (percent-encoding, dot segments, doubled slash, case)', what='served')
        finally:
            srv.terminate()
            try:
                srv.wait(timeout=5)
            except subprocess.TimeoutExpired:
                srv.kill()
            try:
                os.rmdir(root / 'other' / 'jl')      # the link first: the clean-up of the folder must not follow it into the files it names
            except OSError:
                pass


_DATA_GUARD_SCRIPT = r"""
import sys, os, json, glob, shutil, tempfile
sys.path.insert(0, sys.argv[1])
import lib
mode = sys.argv[2]
tmp = tempfile.mkdtemp(prefix='dg-')
data, other, look = os.path.join(tmp, 'data'), os.path.join(tmp, 'other'), os.path.join(tmp, 'data2')
for d in (data, other, look):
    os.makedirs(d)
    open(os.path.join(d, 'f.json'), 'w').write('{}')
open(os.path.join(data, 'g.json'), 'w').write('{}')
open(os.path.join(data, 'h.json'), 'w').write('{}')
os.makedirs(os.path.join(data, 'proc', 'ground'))
open(os.path.join(data, 'proc', 'ground', 'EGLL.json'), 'w').write('{}')
lib.data_guard(mode, roots=[data])
out = {}
def tries(name, fn):
    try:
        fn(); out[name] = 'passed'
    except PermissionError as e:
        out[name] = str(e)[:70]
    except Exception as e:
        out[name] = type(e).__name__
tries('read', lambda: open(os.path.join(data, 'proc', 'ground', 'EGLL.json')).read())
tries('write', lambda: open(os.path.join(data, 'new.txt'), 'w').write('x'))
tries('append', lambda: open(os.path.join(data, 'f.json'), 'a').write('x'))
tries('listdir', lambda: os.listdir(data))
tries('scandir', lambda: list(os.scandir(data)))
tries('glob', lambda: glob.glob(os.path.join(data, '*.json')))
tries('remove', lambda: os.remove(os.path.join(data, 'f.json')))
tries('mkdir', lambda: os.mkdir(os.path.join(data, 'sub')))
tries('rmtree', lambda: shutil.rmtree(os.path.join(data, 'proc')))
tries('dotdots', lambda: open(os.path.join(other, '..', 'data', 'g.json')).read())
os.chdir(tmp)
tries('relative', lambda: open('data/h.json').read())
tries('other', lambda: open(os.path.join(other, 'f.json')).read())
import threading
lib._DG_BUSY.on = True                      # while THIS thread is judging, the real access of another thread must still be judged (the flag is per thread)
_t = threading.Thread(target=lambda: tries('other_thread', lambda: open(os.path.join(data, 'g.json')).read()))
_t.start(); _t.join()
lib._DG_BUSY.on = False
# a junction (or a link) OUTSIDE data/ that points into it, and the long-path prefix of Windows: the real path is what is judged (Sécurisation, 23 Dec 2026)
import subprocess
lnk = os.path.join(other, 'jl')
if sys.platform == 'win32':
    made = subprocess.run(['cmd', '/c', 'mklink', '/J', lnk, data], capture_output=True, text=True).returncode == 0
else:
    try:
        os.symlink(data, lnk); made = True
    except OSError:
        made = False
out['junction_made'] = made
if made:
    tries('junction', lambda: open(os.path.join(lnk, 'g.json')).read())
    tries('junction_listdir', lambda: os.listdir(lnk))      # the operation ON the junction itself, not on a file under it
if sys.platform == 'win32':
    tries('longpath', lambda: open('\\\\?\\' + os.path.join(data, 'g.json')).read())
tries('lookalike', lambda: open(os.path.join(look, 'f.json')).read())
out['noted'] = sorted({tuple(x) for x in lib.data_attempts()})[:50]
# data/ that is itself a junction to another folder (a Synology disk): a read by the REAL path is seen
real = os.path.join(tmp, 'realroot'); os.makedirs(real)
open(os.path.join(real, 'x.json'), 'w').write('{}')
jroot = os.path.join(tmp, 'jroot')
if sys.platform == 'win32':
    madeR = subprocess.run(['cmd', '/c', 'mklink', '/J', jroot, real], capture_output=True, text=True).returncode == 0
else:
    try:
        os.symlink(real, jroot); madeR = True
    except OSError:
        madeR = False
out['rootlink_made'] = madeR
out['paths_relative'] = all((p == 'data' or p.startswith('data/')) and tmp not in p for k, p in lib.data_attempts())
@lib.case('ZZ2', 'swallows the refusal', 'I', static=True)
def zz2(c):
    try:
        open(os.path.join(data, 'proc', 'ground', 'EGLL.json')).read()
    except Exception:
        pass
@lib.case('ZZ3', 'reads a fixture', 'I', static=True)
def zz3(c):
    open(os.path.join(other, 'f.json')).read()
out['roots_found'] = lib.data_roots_found()
r2 = lib.run_one(None, '', 'ZZ2', 0, '-', '-', '-')
r3 = lib.run_one(None, '', 'ZZ3', 0, '-', '-', '-')
out['run_data'] = [r2['status'], r2.get('measured', '')[:90], r2.get('data_touched')]
out['run_fixture'] = [r3['status'], r3.get('data_touched')]
out['import'] = [bool(r2.get('data_import')), r3.get('data_import')]
if madeR:
    lib.data_guard(mode, roots=[jroot])
    tries('real_by_root_link', lambda: open(os.path.join(real, 'x.json')).read())
    out['real_by_root_link'] = out['real_by_root_link']
out['still_there'] = os.path.exists(os.path.join(data, 'f.json')) and os.path.exists(os.path.join(data, 'proc', 'ground', 'EGLL.json')) and not os.path.exists(os.path.join(data, 'sub'))
for _l in (lnk, jroot):
    try:
        os.rmdir(_l)
    except OSError:
        pass
shutil.rmtree(tmp, ignore_errors=True)
print('RESULT ' + json.dumps(out))
"""


@case('I118', 'The bench watches the DATA of the workstation (tests/v3/lib.py `data_guard`, `data_roots`, `data_attempts`, `run_one`; run.py `--data-guard`, report.json meta.data_guard): an audit hook sees what a case opens, lists, scans, globs, writes or removes '
      'under a protected root (<checkout>/data and <main checkout>/data). NOTE mode (the default): it records the kind and the path RELATIVE to data/, refuses nothing, the run keeps its verdict and carries `data_touched`; REFUSE mode: the access '
      'raises, and the run is an ERROR « lecture hors fixture : data/… » even if the case swallowed the exception (D297, 23 Dec 2026). A lookalike folder (data2) and a fixture stay open in both', 'I', static=True,
      rule="the relay and the ergonomist, 23 Dec 2026 (D297 read data/proc/ground/EGLL.json of the user's data repository, an author test wrote into data/local/upload): like the network, the bench watches then refuses")
def i118(c):
    import lib
    roots = [os.path.normcase(r) for r in lib.data_roots()]
    c.ok(os.path.normcase(os.path.abspath(str(c.root / 'data'))) in roots, str(roots), 'the data folder of this checkout is protected')
    rc, out, _ = c.git('rev-parse', '--path-format=absolute', '--git-common-dir')
    if rc == 0 and out.strip():
        c.ok(os.path.normcase(os.path.abspath(str(Path(out.strip()).parent / 'data'))) in roots, str(roots), 'and the data folder of the main checkout, found through the common git directory (D297)')
    here = str(Path(lib.__file__).resolve().parent)

    def play(mode):
        p = subprocess.run([sys.executable, '-W', 'ignore', '-c', _DATA_GUARD_SCRIPT, here, mode], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
        lines = [ln for ln in p.stdout.splitlines() if ln.startswith('RESULT ')]
        c.ok(bool(lines), (p.stderr or p.stdout)[-300:], f'the proof script of the guard ran ({mode})')
        return json.loads(lines[-1][7:])
    N, R = play('note'), play('refuse')
    if not N['junction_made']:
        c.skip_step('no junction or link could be made here (mklink /J, os.symlink refused): the link cases of the guard are not measured')
    ways = ('read', 'other_thread', 'write', 'append', 'listdir', 'scandir', 'glob', 'remove', 'mkdir', 'rmtree', 'dotdots', 'relative') + (('junction', 'junction_listdir') if N['junction_made'] else ()) + (('longpath',) if 'longpath' in N else ()) + (('real_by_root_link',) if N.get('rootlink_made') else ())
    c.eq({k: N[k] for k in ways}, {k: 'passed' for k in ways}, 'note mode refuses nothing: every access under the protected folder went through', what='note passed')
    c.eq((N['roots_found'], N['import'][0], N['import'][1]), (1, True, None), 'the guard tells how many folders it watches (one here), and the accesses made before the first run (the import of the case modules) are given once, on the first run', what='roots, import')
    c.ok(N['still_there'] is False, str(N['still_there']), 'and, being allowed, the writes and the removals of the script did change the folder (note mode watches, it does not protect)')
    c.eq(sorted({k for k, p in N['noted']}), ['lecture', 'écriture'], 'note mode: both kinds are recorded', what='kinds')
    c.ok(('lecture', 'data/proc/ground/EGLL.json') in [tuple(x) for x in N['noted']] and N['paths_relative'], str(N['noted'])[:300], 'the path is RELATIVE to data/ (data/proc/ground/EGLL.json), never absolute')
    c.eq((N['run_data'][0], N['run_data'][2]), ('PASS', [['lecture', 'data/proc/ground/EGLL.json']]), 'a run in note mode keeps its verdict and carries data_touched', what='note run')
    c.eq(N['run_fixture'], ['PASS', None], 'a case on a fixture carries nothing', what='note fixture')
    for k in ways:
        c.ok('hors fixture' in R[k], f'{k}: {R[k]}', f'refuse mode: {k} under the protected folder is refused')
    c.ok(R['read'].startswith('lecture') and R['write'].startswith('écriture') and R['append'].startswith('écriture') and R['remove'].startswith('écriture'), str(R), 'a read says « lecture », a write, an append or a removal says « écriture »')
    c.eq((R['other'], R['lookalike'], R['still_there']), ('passed', 'passed', True), 'a fixture and a lookalike folder (data2) stay open; nothing under data/ was changed by the refused calls', what='open')
    c.ok(R['run_data'][0] == 'ERROR' and 'lecture hors fixture : data/proc/ground/EGLL.json' in R['run_data'][1], str(R['run_data']), 'a case that swallows the refusal still ends in ERROR « lecture hors fixture : data/… » (run_one)')
    c.eq(R['run_fixture'][0], 'PASS', 'a case that reads a fixture is untouched', what='refuse fixture')
    import importlib
    _L = importlib.import_module('lib')
    c.ok(all(k in _L.REGISTRY and len(v) == 2 and all(v) for k, v in _L.DATA_READERS.items()), str(sorted(_L.DATA_READERS)), 'DATA_READERS: every case that reads the data by construction is a real case id, with the file it reads and why', what='readers')
    src = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8', errors='replace')
    c.ok("'--data-guard'" in src and "default='refuse'" in src.split("'--data-guard'")[1][:200] and 'lib.data_guard(args.data_guard)' in src and "'data_guard': {'mode'" in src and 'AT LEAST' in src and "'roots_found'" in src and "'import'" in src and 'went into the data of the workstation' in src,
         'not wired', 'run.py: --data-guard (refuse by default since 30 Dec 2026), the guard armed with it, the mode and the cases in report.json, a last line of the pass')


MESSAGE_LIMIT_FROM = 'e5769e6adf'            # the commit of CLAUDE.md that sets the limit: only the commits AFTER it are judged (the history before is not reddened)
MESSAGE_LIMIT = 600                          # signs, subject and body, the Co-Authored-By lines left out


def overlong_messages(git, marker=MESSAGE_LIMIT_FROM, head='HEAD', limit=MESSAGE_LIMIT):
    """[(sha, signs, subject)] of the commits of marker..head whose message (subject and body, without the Co-Authored-By lines) is longer than `limit`;
    None when `marker` is not an ancestor of `head` in this history (nothing to judge: say so).  `git(*args)` -> (returncode, stdout, stderr)."""
    rc, _, _ = git('merge-base', '--is-ancestor', marker, head)
    if rc != 0:
        return None
    rc, out, err = git('log', '--no-merges', '--format=%x1e%H%x1f%B', f'{marker}..{head}')
    if rc != 0:
        raise Fail(f'git log {marker}..{head} failed: {err.strip()[-200:]}', 'the commits of the range are read')
    bad = []
    for rec in out.split('\x1e'):
        if not rec.strip():
            continue
        sha, _, msg = rec.partition('\x1f')
        lines = [ln for ln in msg.replace('\r\n', '\n').split('\n') if not re.match(r'\s*co-authored-by:', ln, re.I)]
        text = '\n'.join(lines).strip()
        if len(text) > limit:
            bad.append((sha.strip()[:10], len(text), text.split('\n', 1)[0][:80]))
    return bad


@case('I119', 'One story per lot: a commit message is at most 600 signs, subject and body, the Co-Authored-By lines left out (the commits after e5769e6adf, base..head; tests/v3/cases/repo.py `overlong_messages`)', 'I', static=True,
      rule='CLAUDE.md, 23 Dec 2026 (commit e5769e6adf): one story per lot, the message is bounded at 600 signs; held by this case, not by a hook')
def i119(c):
    # the judge itself, on a throw-away history: the marker, a message of exactly 600 signs, 601 signs, a long Co-Authored-By trailer alone, a long message BEFORE the marker
    with tempfile.TemporaryDirectory() as td:
        def g(*a):
            r = subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.org', '-c', 'commit.gpgsign=false', *a], cwd=td, capture_output=True, text=True, encoding='utf-8')
            return r.returncode, r.stdout, r.stderr

        def commit(msg):
            Path(td, 'f.txt').write_text(msg[:20] + str(time.time()), encoding='utf-8')
            g('add', 'f.txt')
            rc, _, err = g('commit', '-q', '-m', msg)
            c.ok(rc == 0, err[-200:], 'the throw-away commit is made')
            return g('rev-parse', 'HEAD')[1].strip()
        g('init', '-q')
        commit('x' * 900)                                           # before the marker: not judged
        marker = commit('marker')
        ok600 = commit('S' * 20 + '\n\n' + 'b' * 578)                # 20 + 2 + 578 = 600 signs
        long_trailer = commit('ok\n\nbody\n\nCo-Authored-By: ' + 'N' * 700 + ' <n@example.org>')
        over = commit('S' * 20 + '\n\n' + 'b' * 579)                # 601
        got = overlong_messages(g, marker, 'HEAD')
        c.eq([sha for sha, _, _ in got], [over[:10]], 'only the 601-sign commit is reported: 600 passes, a long Co-Authored-By line is not counted, the history before the marker is not judged', what='reported')
        c.eq(got[0][1], 601, 'its length is the signs of subject and body', what='signs')
        c.eq(overlong_messages(g, ok600, long_trailer), [], 'a range without the long commit is clean', what='clean range')
        c.eq(overlong_messages(g, 'HEAD', marker), None, 'a marker that is not an ancestor of the head: nothing to judge (said, not green)', what='no ancestor')
        del ok600
    # the real history
    rc, _, _ = c.git('cat-file', '-e', MESSAGE_LIMIT_FROM + '^{commit}')
    bad = overlong_messages(c.git) if rc == 0 else None
    if bad is None:
        c.skip_step(f'{MESSAGE_LIMIT_FROM} is not in the history of this head: the messages cannot be judged here')
    else:
        c.ok(not bad, '; '.join(f'{s}: {n} signs ({t})' for s, n, t in bad[:6]), f'every commit after {MESSAGE_LIMIT_FROM} has a message of at most {MESSAGE_LIMIT} signs', what='long messages')


PENDING_WALL = {'frame/help/tutorial/capture.py': 'a file of Frame (the capture of the help tutorial starts Chrome with the debugging port): Frame puts BB.WALL_ARGS in its arguments (condition C1 of Securisation)'}


@case('I121', 'The network wall of the browser (tests/v3/bench_browser.py): every Chromium of the bench is launched by it, with a dead proxy, the resolver rule and the anchored route; a page cannot reach a server that is not on the loopback by a name, by digits, by a web socket or by a service worker',
      'I', static=True,
      rule='Securisation and the ergonomist, 23 Dec 2026: no test on the real network, also for the page (the tiles and Open-Meteo were read by a page of a capture script); the proof is a counting server on an address of THIS machine that is not the loopback: nothing leaves the computer')
def i121(c):
    import json
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    import bench_browser as BB
    # the forms of the address, judged on urlsplit and never on a text pattern
    yes = ['http://localhost:8000/x', 'https://127.0.0.1/x', 'http://[::1]:80/', 'ws://127.0.0.1:9/s', 'wss://localhost/s', 'data:text/html,x', 'blob:http://127.0.0.1:1/a', 'about:blank', 'HTTP://LOCALHOST/']
    no = ['https://api.open-meteo.com/v1/forecast', 'https://s3.amazonaws.com/x', 'http://93.184.216.34/', 'ws://1.2.3.4/', 'wss://example.com/s', 'http://localhost@evil.example/', 'http://127.0.0.1@evil.example/',
          'http://localhost:80@x/', 'https://localhost.example.com/x', 'https://127.0.0.1.example.com/x', 'http://127.0.0.1.nip.io/', 'http://user:pw@localhost/', 'http://localhost:pw@localhost/', 'ftp://localhost/', 'file:///etc/x',
          'http://localhost:99999999/', 'http://localhost./x', 'http://[::2]/', 'http://0.0.0.0/', 'http://2130706433/']
    c.eq([u for u in yes if not BB.allowed(u)], [], 'the local addresses pass', what='allowed')
    c.eq([u for u in no if BB.allowed(u)], [], 'the others are refused: a real host, an address in digits, a user name that makes a local name the user, a name that only begins like a local one, a web socket to the outside', what='refused')
    # the three locks and no way around them
    flags = ' '.join(BB.WALL_ARGS)
    c.ok('--proxy-server=http://127.0.0.1:9' in flags and '--proxy-bypass-list=localhost;127.0.0.1;[::1]' in flags and '<-loopback>' not in flags and '--host-resolver-rules=MAP * ~NOTFOUND' in flags,
         flags, 'the dead proxy (bypass: the loopback names only, never <-loopback>) and the resolver rule are in every launch')
    src = (c.root / 'tests' / 'v3' / 'bench_browser.py').read_text(encoding='utf-8')
    c.ok("service_workers', 'block'" in src and 'def launch_persistent' in src and 'def wall' in src, 'missing', 'service workers blocked, the persistent context, the route')
    # the way the wall is put on: a stand-in for Playwright records what it is given (nothing is launched here)
    class _Rec:
        def __init__(self): self.calls = []
        def __getattr__(self, name): return lambda *a, **k: self.calls.append((name, a, k)) or self
    rec = _Rec()
    pw = type('PW', (), {'chromium': rec})()
    BB.launch(pw, executable_path='X.exe', args=['--no-sandbox'])
    BB.launch_persistent(pw, 'home', args=['--a'], viewport={'width': 1})
    names = [n for n, a, k in rec.calls]
    c.eq(names, ['launch', 'launch_persistent_context'], 'both ways of launching go to Chromium', what='launches')
    c.ok(all(set(BB.WALL_ARGS) <= set(k['args']) for n, a, k in rec.calls) and rec.calls[0][2]['executable_path'] == 'X.exe' and rec.calls[1][2]['service_workers'] == 'block' and rec.calls[0][2]['args'][0] == '--no-sandbox',
         str(rec.calls), 'the three locks are in the arguments of every launch (the ones of the caller stay), the persistent context blocks the service workers')
    seen = []
    class _Ctx:
        def route(self, pattern, fn): seen.append(fn)
    ctx = _Ctx()
    BB.wall(ctx)
    BB.wall(ctx)
    c.eq(len(seen), 1, 'the wall puts its route ONCE on a context, whoever asks', what='routes')
    class _Route:
        def __init__(self, url): self.request = type('R', (), {'url': url})(); self.did = []
        def continue_(self): self.did.append('continue')
        def abort(self, why): self.did.append('abort:' + why)
    verdicts = {}
    for u in ('http://127.0.0.1:8000/a', 'http://localhost@evil.example/', 'https://api.open-meteo.com/x'):
        r = _Route(u)
        seen[0](r)
        verdicts[u] = r.did
    c.eq(verdicts, {'http://127.0.0.1:8000/a': ['continue'], 'http://localhost@evil.example/': ['abort:blockedbyclient'], 'https://api.open-meteo.com/x': ['abort:blockedbyclient']},
         'the route lets the local address through (to the routes registered before it) and aborts the others', what='route')
    # what the caller cannot undo (C3 of Securisation): arguments and options that change the proxy, the resolver, the WebRTC policy, the service workers
    bad_args = ['--no-proxy-server', '--host-resolver-rules=MAP * 1.2.3.4', '--proxy-pac-url=http://x/p.pac', '--proxy-auto-detect', '--proxy-server=http://evil:3128', '--proxy-bypass-list=*',
                '--force-webrtc-ip-handling-policy=default', '--host-rules=MAP a b',
                '--Proxy-Server=http://evil:3128', '-proxy-server=http://evil:3128', '--HOST-RESOLVER-RULES=MAP * 1.2.3.4', '-No-Proxy-Server', '--Webrtc-IP-Handling-Policy=default']   # R1: Chromium reads a switch without case and with one dash (measured 23 Dec 2026)
    refused_args = []
    for a in bad_args:
        try:
            BB.launch(pw, args=[a])
            refused_args.append('NOT refused: ' + a)
        except ValueError:
            pass
    for kw in ({'proxy': {'server': 'http://evil:3128'}}, {'service_workers': 'allow'}):
        for fn in (lambda: BB.launch(pw, **kw), lambda: BB.launch_persistent(pw, 'home', **kw)):
            try:
                fn()
                refused_args.append('NOT refused: ' + str(kw))
            except ValueError:
                pass
    walled_browser = BB.launch(type('PW', (), {'chromium': type('CH', (), {'launch': lambda self, **k: type('B', (), {'new_context': lambda self, **o: o, 'new_page': lambda self, **o: o})()})()})())
    for kw in ({'proxy': {'server': 'http://evil'}}, {'service_workers': 'allow'}):
        try:
            walled_browser.new_context(**kw)
            refused_args.append('NOT refused (new_context): ' + str(kw))
        except ValueError:
            pass
    c.eq(refused_args, [], 'an argument or an option that would undo the wall raises ValueError (proxy, resolver, WebRTC policy, service workers), at the launch and at the context', what='undoing options')
    c.ok('--webrtc-ip-handling-policy=disable_non_proxied_udp' in BB.WALL_ARGS, str(BB.WALL_ARGS), 'WebRTC (UDP) is held to the proxy')
    # the scan, on a tree made for it: ast (a call cut over two lines, an alias, connect_over_cdp, getattr), a process that is a browser, the launchers, the exemption by FULL path
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        T = Path(td)
        files = {
            'a_multiline.py': "def f(pw):\n    return pw.chromium.launch\\\n        (args=[])\n",
            'b_alias.py': "def f(pw):\n    go = pw.chromium.launch\n    return go(args=[])\n",
            'c_cdp.py': "def f(pw):\n    return pw.chromium.connect_over_cdp('http://x')\n",
            'd_popen.py': "import subprocess\nsubprocess.Popen([chrome, '--headless=new'])\n",
            'e_getattr.py': "def f(pw):\n    return getattr(pw, 'chromium')\n",
            'f_start.cmd': "@echo off\nstart \"\" msedge.exe --headless http://x\n",
            'g_run.sh': "#!/bin/sh\n/usr/bin/chromium --remote-debugging-port=9222 about:blank\n",
            'h_firefox.py': "def f(pw):\n    return pw.firefox.launch()\n",
            'i_inside.py': "import bench_browser as BB\nwith BB._Inside():\n    pass\n",
            'ok_comment.sh': "# chromium is started by bench_browser\necho done\n",
            'ok_path.py': "def f(p):\n    return p.chromium.executable_path\n",
            'ok_process.py': "import subprocess, sys\nsubprocess.run([sys.executable, 'probe.py', CHROME])\n",
            'sub/bench_browser.py': "def f(pw):\n    return pw.chromium.launch()\n",
            '_archives/old.py': "def f(pw):\n    return pw.chromium.launch()\n",
            'tests/v3/bench_browser.py': "def f(pw):\n    return pw.chromium.launch()\n",
        }
        for name, text in files.items():
            (T / name).parent.mkdir(parents=True, exist_ok=True)
            (T / name).write_text(text, encoding='utf-8', newline='\n')
        found = sorted({x.split(':')[0] for x in BB.unwalled_launches(T)})
        c.eq(found, ['a_multiline.py', 'b_alias.py', 'c_cdp.py', 'd_popen.py', 'e_getattr.py', 'f_start.cmd', 'g_run.sh', 'h_firefox.py', 'i_inside.py', 'sub/bench_browser.py'],
             'the scan finds a launch cut over two lines, an alias, connect_over_cdp, getattr, a Popen of a browser, a .cmd and a .sh, firefox, the door counter `_Inside`; not a comment, a path, a process that is not a browser, the archives; the file of the same NAME in another folder is NOT exempt (full path only)', what='scan')
    # the refusal at run time, in the code: a worker that took refuse_outside cannot launch a browser except through this module
    import bench_browser_selftest as ST
    outcome, went = ST.refusal(BB)
    c.eq((outcome, went), ({'chromium.launch': 'refused', 'persistent': 'refused', 'cdp': 'refused', 'firefox': 'refused'}, ['chromium.launch', 'chromium.launch_persistent_context']),
         'after refuse_outside, a launch that does not come from bench_browser is REFUSED and the ones of bench_browser go through', what='refusal at run time')
    q = subprocess.run([sys.executable, '-W', 'ignore', '-c', "import sys, subprocess; sys.path.insert(0, %r); import bench_browser as BB; BB.refuse_processes()\n"
                        "def t(a):\n    try:\n        subprocess.Popen(a); return 'started'\n    except PermissionError:\n        return 'refused'\n    except OSError:\n        return 'not found'\n"
                        "print(t([r'C:\\nowhere\\chrome.exe', '--headless']), t(['/usr/bin/msedge', 'x']), t([sys.executable, '-c', 'pass']))" % str(here_ := (c.root / 'tests' / 'v3'))],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    c.eq(q.stdout.split(), ['refused', 'refused', 'started'], 'after refuse_processes, starting a Chrome or an Edge as a process is refused (the audit hook), another process starts', what='refusal of processes')
    # no launch outside the function, in the whole repository (every .py by ast, the .cmd .bat .ps1 .sh .command by the line; the archives and data/ excepted)
    found = BB.unwalled_launches(c.root)
    mended = sorted(p for p in PENDING_WALL if not any(x.startswith(p + ':') for x in found))
    c.eq(mended, [], 'a file of PENDING_WALL that no longer starts a browser outside the wall LEAVES the list (its owner walled it)', what='mended but still pending')
    c.eq([x for x in found if x.split(':')[0] not in PENDING_WALL], [], 'no file of the repository starts a browser outside bench_browser (a Chromium started elsewhere is not walled)', what='unwalled launches')
    # the proof: the counting server on an address of this machine that is not the loopback; the control reaches it, the walled browser never
    here = c.root / 'tests' / 'v3'
    sys.path.insert(0, str(here))
    import lib
    p = subprocess.run([sys.executable, '-W', 'ignore', str(here / 'net_wall_probe.py'), lib.CHROME or ''], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=240)
    lines = [ln for ln in p.stdout.splitlines() if ln.startswith('RESULT ')]
    c.ok(bool(lines), (p.stderr or p.stdout)[-400:], 'the probe of the wall ran')
    r = json.loads(lines[-1][7:])
    if r.get('skip'):
        c.skip_step('the proof against a server of this machine is not measured: ' + r['skip'])
        return
    ctl, walled = r['control'], r['walled']
    reached = {k for k, v in ctl.items() if v in ('reached', 'open', 'registered')}
    c.ok({'digits', 'name', 'loop', 'sw'} <= reached and len(r['control_seen']) >= 2, f'{ctl} seen {r["control_seen"]}', 'the CONTROL (a browser without the wall) reaches the counting server by digits and by name, and registers a service worker: the proof can fail')
    c.eq((walled['digits'], walled['name'], walled['ws'], walled['wsname'], walled['sw'] != 'registered', walled['loop']), ('failed', 'failed', 'failed', 'failed', True, 'reached'),
         'the walled browser fails by digits, by name, by web socket (digits and name), registers no service worker, and still loads its own loopback page', what='walled')
    c.eq(r['walled_seen'], [], 'the counting server received NOTHING from the walled browser', what='connections received')
    c.ok(r.get('control_udp', 0) > 0, str(r.get('control_udp')), 'the CONTROL browser (no wall) sends its WebRTC STUN request to the UDP counter: the proof can fail')
    c.eq(r.get('walled_udp'), 0, 'the UDP counter received NOTHING (no STUN datagram) from the walled browser', what='datagrams received')


# Every host written in a literal of tools/ is either in a CLOSED table of the launcher (net_hosts, aip.sources, launch, chart_cache, proc_sia, vatspy: read at run time, never copied here) or in
# this closed list of exemptions, one line per host with its CLASS: ns (a namespace of a format), doc (a page of documentation), link (an address given to the page, in a header or a source name, nothing is
# requested by tools/), csp (the policy of a page), build (an offline tool of construction that the launcher never calls), test (a host of an essay).  Sécurisation's sweep of 23 Dec 2026 (tools/**/*.py at 5b771fa370).
HOSTS_EXEMPT = {
    'www.aixm.aero': 'ns', 'www.opengis.net': 'ns',
    'creativecommons.org': 'doc', 'www.python.org': 'doc',
    'aro.lfv.se': 'link', 'nats-uk.ead-it.com': 'link', 'www.dircam.dsae.defense.gouv.fr': 'link', 'basulm.ffplum.fr': 'link', 'tracker.ivao.aero': 'link',
    'unpkg.com': 'link', 'ais.nav.pt': 'link', 'flotte.defa-virtual.fr': 'link',
    'framagit.org': 'link',                      # tools/outbound.py PROJECT: the address in the User-Agent of the launcher, nothing is requested from it
    'server.arcgisonline.com': 'csp',            # tools/satview_page.py SCOPE: the policy of the page of the satellite view (connect-src, img-src), not a request of tools/
    'davidmegginson.github.io': 'build', 'download.geonames.org': 'build', 'cdn.jsdelivr.net': 'build', 'github.com': 'build',
}


def _hosts_written(root):
    """{host: ['file:line', ...]} of the string CONSTANTS of tools/**/*.py (by ast, docstrings out, test files out) that BEGIN with http:// or https://: the host is taken by urlsplit."""
    import ast
    import urllib.parse
    out = {}
    for f in sorted((root / 'tools').rglob('*.py')):
        rel = f.relative_to(root).as_posix()
        if f.name.startswith('test_') or 'tests' in f.relative_to(root / 'tools').parts:
            continue
        try:
            tree = ast.parse(f.read_text(encoding='utf-8', errors='replace'))
        except (SyntaxError, ValueError):
            continue
        docs = set()
        for n in ast.walk(tree):
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                    and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str):
                docs.add(id(n.body[0].value))
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs and re.match(r'https?://', n.value):
                try:
                    host = urllib.parse.urlsplit(n.value.strip().split()[0]).hostname
                except ValueError:
                    continue
                if host and re.match(r'^[a-z0-9][a-z0-9.-]*\.[a-z]{2,}$', host, re.I) and rel != 'tools/csp_policy.py':
                    out.setdefault(host.lower(), []).append(f'{rel}:{n.lineno}')       # an address written in digits is the loopback or a test; csp_policy is the table of the PAGES, not of the launcher
    return out


def _hosts_of_tables(tables):
    """The set of host names written in a table (keys and values, lists, with or without a scheme and a path)."""
    names = set()
    pat = re.compile(r'^(?:https?://)?([a-z0-9][a-z0-9.-]*\.[a-z]{2,})(?::\d+)?(?:[/?#].*)?$', re.I)

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(k)
                walk(v)
        elif isinstance(o, (list, tuple, set, frozenset)):
            for x in o:
                walk(x)
        elif isinstance(o, str):
            m = pat.match(o.strip())
            if m:
                names.add(m.group(1).lower())
    for t in tables:
        walk(t)
    return names


@case('I123', 'Every host written in a literal of tools/ is in a CLOSED table of the launcher or in the closed list of exemptions of this case (a host that is contacted but in no table has no line of usage, no limit on its redirections)', 'I', static=True, tags=('launcher',),
      rule="the ergonomist and Securisation, 23 Dec 2026 (two hosts, nomads.ncep.noaa.gov and atc-bookings.vatsim.net, were contacted and in no table): « tout hote ecrit dans tools/ est dans la table fermee »")
def i123(c):
    # LIMITS, said here: tools/ only (not frame/, modules/, shared/, AircraftDB/); only hosts written in full in a literal that BEGINS with http(s):// (a host built by an f-string, a variable or the
    # environment is not seen); the tables are read at run time (none is copied here), the test files are out.
    import importlib
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    tables, names = [], {}
    for mod, attr in (('net_hosts', 'BASE_SOURCES'), ('net_hosts', 'AIRCRAFT_DB'), ('net_hosts', 'USAGE'), ('aip.sources', 'HOSTS'), ('launch', 'NET_HOSTS'), ('chart_cache', 'HOSTS'),
                      ('proc_sia', 'SIA_HOSTS'), ('vatspy', 'HOSTS')):
        names[f'{mod}.{attr}'] = getattr(importlib.import_module(mod), attr)
    # the tables that BUGS adds beside them (a host of the world weather, of the bookings, of the EAD account, of the pip index, of the base fetch, of the RAD): by name, when they exist
    for mod in ('net_hosts',):
        m = importlib.import_module(mod)
        for attr in ('WORLD_WEATHER', 'VATSIM_BOOKINGS', 'EAD_ACCOUNT', 'PYTHON_LIBS', 'BASE_FETCH', 'RAD_HOST'):
            if hasattr(m, attr):
                names[f'{mod}.{attr}'] = getattr(m, attr)
    known = _hosts_of_tables(names.values())
    c.ok(len(known) >= 20 and all(k for k in names), f'{len(known)} hosts in {sorted(names)}', 'the tables are read and are not empty (a table that was moved would make every host look unknown)')
    written = _hosts_written(c.root)
    c.ok(len(written) >= 30, f'{len(written)} hosts written', 'the sweep reads the literals of tools/ (it saw a few dozens of hosts)')
    exempt_classes = {'ns', 'doc', 'link', 'csp', 'build', 'test'}
    c.ok(set(HOSTS_EXEMPT.values()) <= exempt_classes, str(set(HOSTS_EXEMPT.values()) - exempt_classes), 'every exemption has a class of the closed set')
    unknown = {h: v[:2] for h, v in sorted(written.items()) if h not in known and h not in HOSTS_EXEMPT}
    c.eq(unknown, {}, 'every host written in tools/ is in a table of the launcher or exempt with its class (a new host needs a line of usage and its table, or an exemption with its reason)', what='hosts in no table')
    stale = sorted(h for h in HOSTS_EXEMPT if h not in written)       # an exemption that has ENTERED a table stays tolerated: the order in which the lots reach a head is not ours
    c.eq(stale, [], 'an exemption that matches no written host any more LEAVES the list', what='stale exemptions')


@case('I28', 'Every bench is opened by a case: frame/*/test and modules/*/test', 'I', static=True,
      rule='Simplification 30 Oct (F80: Fuel\u2019s pure benches had passed unseen, no case ran them): each page of frame/*/test/ and modules/*/test/ is opened by at least one case (its path, or its file name in a case of a file that names its folder); a page that says « serve this page from the launcher » is out; the others wait in the case’s own table with their owner')
def i28(c):
    # benches no case opens yet, with the session that owns them (I28); a bench leaves this table with the case that opens it
    # (Simplification, 30 Oct: the owners; pending.html gets a minimal case from V3 Frame if Flightlog has not resumed by
    # 31 Oct evening)
    BENCH_ORPHANS = {
        'modules/atmosphere/test/weather_map.html': 'Atmosphère (cloud session, integrated by Simplification)',
        'modules/flightlog/test/pending.html': 'Flightlog (dormant session)',
    }
    # pages that measure (a time, a rate) and give no verdict: out of the check, said as such
    MEASURES = {
        'modules/atmosphere/test/weather_map_perf.html': 'Atmosphère: the weather map\u2019s drawing times',
    }
    chunks = []
    for p in sorted((c.root / 'tests' / 'v3' / 'cases').glob('*.py')):
        s = p.read_text(encoding='utf-8')
        chunks += [(s, part) for part in re.split(r'\n(?=@case\()', s) if part.startswith('@case(') and not part.startswith("@case('I28'")]
    benches = sorted(str(p.relative_to(c.root)).replace(os.sep, '/') for g in ('frame/*/test/*.html', 'modules/*/test/*.html') for p in c.root.glob(g))
    orphans = []
    for b in benches:
        if b in MEASURES or 'serve this page from the launcher' in (c.root / b).read_text(encoding='utf-8'):
            continue
        d, f = b.rsplit('/', 1)
        # its path in a case; or its file name (« x.html ») in a case of a file that names its folder (the _bench helpers); or
        # its bare name (« 'x' ») in a case that names the folder itself (a list of pages, as F80) — a bare word elsewhere
        # in a file is not a bench (31 Oct 2026: a 'pending' of another case of repo.py took the place of flightlog's bench)
        named = re.compile(r"[\'\"]" + re.escape(f) + r"[\'\"]")
        bare = re.compile(r"[\'\"]" + re.escape(f[:-5]) + r"[\'\"]")
        if not any(b in part or (d + '/' in s and named.search(part)) or (d + '/' in part and bare.search(part)) for s, part in chunks):
            orphans.append(b)
    c.ok(len(benches) > 40, str(len(benches)), 'the benches are found')
    c.eq({b: BENCH_ORPHANS.get(b, '?') for b in orphans}, BENCH_ORPHANS, 'each bench opened by a case, or waiting in BENCH_ORPHANS with its owner (a new orphan, or one now opened, changes the table)', what='benches no case opens')
    c.eq(sorted((set(BENCH_ORPHANS) | set(MEASURES)) - set(benches)), [], 'the tables name existing pages', what='stale rows')


@case('I30', 'The page’s connect-src holds the API of each known repository provider, exactly', 'I', static=True,
      rule='Simplification and Sécurisation 31 Oct (the user’s phone, served by github.io: the GitLab call blocked by the CSP before leaving): CONNECT of tools/csp_policy.py holds the API hosts of SogConfig.PROVIDER_TABLE (api.github.com for github.com; gitlab.com, framagit.org for GitLab), exact hosts, never a wildcard nor a bare https:')
def i30(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    P = importlib.import_module('csp_policy')
    cfg = (c.root / 'frame' / 'settings' / 'config.js').read_text(encoding='utf-8')
    hosts = [h for block in re.findall(r"hosts:\s*\[([^\]]*)\]", cfg) for h in re.findall(r"'([^']+)'", block)]
    api = sorted({'https://api.github.com' if h == 'github.com' else f'https://{h}' for h in hosts})
    c.eq(sorted(x for x in api if x not in P.CONNECT), [], 'each provider’s API is in CONNECT', what='missing hosts')
    c.ok({'https://gitlab.com', 'https://framagit.org'} <= set(P.CONNECT), str(P.CONNECT), 'gitlab.com and framagit.org, as hosts')
    connect = P.value(meta=True).split(';')[0]
    c.ok('https://gitlab.com' in connect and 'https://framagit.org' in connect and '*' not in connect and ' https: ' not in f'{connect} ',
         connect[:200], 'the built policy carries them, exact hosts, no wildcard')


@case('I31', 'No line-ending warning in the launcher’s log: one policy for the files the suite writes', 'I', static=True,
      rule='Simplification 31 Oct (the launcher’s log full of « LF will be replaced by CRLF the next time Git touches it »): the launcher’s git runs with core.safecrlf=false — the conversion is unchanged (the repository keeps LF), the warning is silent')
def i31(c):
    import importlib
    import os
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('data_sync')
    c.ok('core.safecrlf=false' in D.HARDEN, str(D.HARDEN), 'the hardened git of the launcher silences the line-ending warning')
    if not D.git_exe():
        return
    tmp = Path(tempfile.mkdtemp(prefix='sog-crlf-'))
    try:
        subprocess.run(D.git_cmd('init', '-q', str(tmp)), check=True, env=D.git_env())
        subprocess.run(D.git_cmd('-C', str(tmp), 'config', 'core.autocrlf', 'true'), check=True, env=D.git_env())
        (tmp / 'pilot').mkdir()
        (tmp / 'pilot' / 'current_flight.json').write_bytes(b'{\n  "a": 1\n}\n')
        r = subprocess.run(D.git_cmd('-C', str(tmp), 'add', '-A'), capture_output=True, text=True, env=D.git_env())
        c.ok(r.returncode == 0 and 'LF will be replaced' not in r.stderr, r.stderr[:200], 'git add of an LF file under autocrlf: no warning')
        blob = subprocess.run(D.git_cmd('-C', str(tmp), 'show', ':pilot/current_flight.json'), capture_output=True, env=D.git_env()).stdout
        c.ok(b'\r\n' not in blob, repr(blob[:40]), 'the repository keeps LF (the conversion is unchanged)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I32', 'The administrator’s GitLab token: its refusals named, tested, saved from the screen', 'I', static=True,
      rule='Simplification 1 Nov (the user, « Jetons des pilotes »: « GitLab a refusé : 401 Unauthorized », which rights for the administrator’s token?): a refusal carries its reason (401 refused, 403 scope or level, 404 project); « Tester » says who, scopes, expiry, role, and refuses a token without api or an account below Maintainer; the token is saved by the launcher, never handed back')
def i32(c):
    import importlib
    import io
    import json
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-admin-'))
    kept = L.SECRETS, L.NO_REDIRECT_OPEN, L._data_gitlab_project
    calls = []
    st = {'user': 200, 'scopes': ['api'], 'level': 40, 'project': 200, 'tokens': 200}

    class Resp:
        def __init__(self, body):
            self.status, self.body = 200, json.dumps(body).encode()

        def read(self):
            return self.body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def refuse(req, code, msg):
        raise urllib.error.HTTPError(req.full_url, code, 'x', {}, io.BytesIO(json.dumps({'message': msg}).encode()))

    def fake(req, timeout=0, what=''):
        url, tok = req.full_url, req.get_header('Private-token')
        calls.append((url, tok))
        if url.endswith('/api/v4/user'):
            if st['user'] != 200:
                refuse(req, st['user'], '401 Unauthorized')
            return Resp({'id': 3, 'username': 'chef', 'bot': False})
        if url.endswith('/personal_access_tokens/self'):
            return Resp({'scopes': st['scopes'], 'expires_at': '2027-06-30', 'token': 'should-not-leak'})
        if url.endswith('/projects/grp%2Fdata'):
            if st['project'] != 200:
                refuse(req, st['project'], '404 Project Not Found')
            return Resp({'id': 1, 'permissions': {'project_access': None, 'group_access': {'access_level': st['level']}}})
        if '/access_tokens' in url:
            if st['tokens'] == 403:
                refuse(req, 403, 'insufficient_scope' if 'api' not in st['scopes'] else '403 Forbidden')
            if st['tokens'] != 200:
                refuse(req, st['tokens'], f"{st['tokens']} GitLab")
            return Resp(st.get('list') or [{'id': 7, 'name': 'ABC', 'active': True, 'revoked': False}, {'id': 8, 'name': 'DEF', 'active': False, 'revoked': True},
                                           {'id': 9, 'name': 'owner-bot', 'active': True, 'revoked': False}, {'id': 10, 'name': 'GHI', 'active': True, 'revoked': False}])
        refuse(req, 404, '404 Not Found')
    try:
        L.SECRETS, L.NO_REDIRECT_OPEN = str(tmp), fake
        # the data repository’s instance and project, read from its https remote (an identity in it dropped, .git dropped)
        D = importlib.import_module('data_sync')
        kept_info = D.remote_info
        seen = {}
        try:
            for u in ('https://gitlab.com/acme/data.git', 'https://oauth2:x@gitlab.com/acme/sub/data/', 'git@gitlab.com:acme/data.git', 'http://gitlab.com/a/b'):
                D.remote_info = lambda d, u=u: {'url': u}
                seen[u] = list(L._data_gitlab_project())
        finally:
            D.remote_info = kept_info
        c.eq(list(seen.values()), [['https://gitlab.com', 'acme/data'], ['https://gitlab.com', 'acme/sub/data'], ['', ''], ['', '']],
             'the data remote gives instance and project in https only, without identity nor .git', what='data remote')
        L._data_gitlab_project = lambda: ('https://gitlab.example', 'grp/data')
        # the refusals, each with its reason (the screen translates the reason)
        c.eq([L.gitlab_tokens().get('reason'), L.gitlab_tokens_count().get('reason')], ['secret', 'secret'], 'no secret on the workstation: reason secret, for the list and the count', what='no secret')
        (tmp / 'gitlab.json').write_text(json.dumps({'instance': 'https://gitlab.example', 'project': 'grp/data', 'token': 'glpat-ADMIN-SECRET'}), encoding='utf-8')
        got = {}
        for code in (401, 403, 404):
            st['tokens'] = code
            got[code] = L.gitlab_tokens().get('reason')
        st['tokens'], st['scopes'] = 403, ['read_api']
        got['403 scope'] = L.gitlab_tokens().get('reason')
        c.eq(got, {401: 'refused', 403: 'level', 404: 'project', '403 scope': 'scope'}, 'a refusal named by its reason: 401 refused, 403 level (or scope for insufficient_scope), 404 project', what='reasons')
        st['tokens'], st['scopes'] = 200, ['api']
        # the count of active pilot tokens (Settings, the assistant’s « first pilot »): a number, never a name
        n = L.gitlab_tokens_count()
        c.eq(n, {'ok': True, 'active': 2, 'soon': 0, 'expired': 0, 'nearest': None}, 'active pilot tokens counted: neither a revoked one nor a token not named after a trigram; no name; no expiry known, none soon', what='count')
        # SOG-0277: the pilots’ tokens that expire within 30 days (soon, with the nearest date), the expired ones not revoked nor replaced by an active token of the
        # same name; numbers and one date, never a name; a token stops at 00:00 UTC of its date
        d = lambda n, name, active, revoked, end: {'id': n, 'name': name, 'active': active, 'revoked': revoked, 'expires_at': end}
        st['list'] = [d(1, 'ABC', True, False, '2026-11-20'), d(2, 'DEF', True, False, '2026-12-20'), d(3, 'GHI', False, False, '2026-10-01'), d(4, 'JKL', False, True, '2026-10-01'),
                      d(5, 'owner-bot', True, False, '2026-11-14'), d(6, 'MNO', True, False, '2026-11-12'), d(7, 'PQR', True, False, '2026-12-02T00:00:00.000Z'), d(8, 'STU', False, False, '2026-10-01'),
                      d(9, 'STU', True, False, '2027-10-01'), d(10, 'XYZ', True, False, None), d(11, 'BAD', True, False, 'not a date')]
        n = L.gitlab_tokens_count(today=datetime.date(2026, 11, 12))
        c.eq(n, {'ok': True, 'active': 7, 'soon': 2, 'expired': 1, 'nearest': '2026-11-20'},
             'ABC (8 days) and PQR (20 days) soon, GHI expired; DEF in 38 days, a revoked, the owner’s token, a token ending today still active, an expired one replaced by an active STU, no date, a bad date: not counted', what='soon and expired')
        c.ok(not any(x in json.dumps(n) for x in ('ABC', 'GHI', 'PQR', 'glpat')), json.dumps(n), 'the answer carries numbers and one date, never a name or a token')
        st.pop('list')
        # « Tester »: who, scopes, expiry, role; never the value
        v = L.gitlab_admin_test()
        c.eq([v['ok'], v['username'], v['scopes'], v['expires'], v['level'], v['problems']], [True, 'chef', ['api'], '2027-06-30', 40, []],
             'a Maintainer with api: who, scopes, expiry, role, no problem', what='test ok')
        c.ok('glpat-ADMIN-SECRET' not in json.dumps(v) and 'should-not-leak' not in json.dumps(v), json.dumps(v), 'the test never hands a token back')
        c.eq(v['where'], {'set': True, 'at': '', 'instance': 'gitlab.example', 'project': 'grp/data'}, 'the test says what is set: the host, the project, never the value', what='where')
        c.ok(all(t == 'glpat-ADMIN-SECRET' and u.startswith('https://gitlab.example/api/v4/') for u, t in calls), str(calls[-3:]), 'the administrator’s token to its instance only')
        st['scopes'], st['level'] = ['read_api', 'read_user'], 30
        v = L.gitlab_admin_test()
        c.eq([v['ok'], v['problems']], [False, ['scope', 'level']], 'without api and below Maintainer: refused, both said', what='test problems')
        st['user'] = 401
        c.eq([L.gitlab_admin_test().get(k) for k in ('ok', 'status', 'reason')], [False, 401, 'refused'], 'a token GitLab refuses: 401, refused', what='test refused')
        c.eq(L.gitlab_admin_test()['where']['set'], True, 'a refused token is still said set (the block is never « empty » while a token is there)', what='where refused')
        st['user'], st['scopes'], st['level'], st['project'] = 200, ['api'], 40, 404
        c.eq(L.gitlab_admin_test().get('reason'), 'project', 'a project out of the token’s reach: project', what='test project')
        st['project'] = 200
        # saved from the screen: instance and project of data/ when none is typed nor saved; a bad form refused, nothing written
        (tmp / 'gitlab.json').unlink()
        bad = L.gitlab_admin_save({'instance': 'http://gitlab.example', 'token': 'glpat-NEW'})
        c.ok(bad['saved'] is False and bad['reason'] == 'form' and not (tmp / 'gitlab.json').exists(), json.dumps(bad), 'an instance not in https: refused, nothing written')
        v = L.gitlab_admin_save({'token': ' glpat-NEW '})
        saved = json.loads((tmp / 'gitlab.json').read_text(encoding='utf-8'))
        c.ok(v['saved'] and v['ok'] and saved['instance'] == 'https://gitlab.example' and saved['project'] == 'grp/data' and saved['token'] == 'glpat-NEW'
             and 'glpat-NEW' not in json.dumps(v), json.dumps(v), 'the token saved with the data repository’s instance and project, then tested; never handed back')
        L.gitlab_admin_save({'token': ''})
        c.eq(json.loads((tmp / 'gitlab.json').read_text(encoding='utf-8'))['token'], 'glpat-NEW', 'an empty token field keeps the saved token', what='keep')
        w = L.gitlab_where()
        c.ok(w['set'] and w['at'][:2] == '20' and w['instance'] == 'gitlab.example' and 'glpat' not in json.dumps(w), json.dumps(w), 'saved: the date it was set, the host')
        # another instance without a token: refused, nothing written, no call (the saved token never goes to the new host)
        before, n0 = (tmp / 'gitlab.json').read_text(encoding='utf-8'), len(calls)
        v = L.gitlab_admin_save({'instance': 'https://other.example', 'project': 'a/b'})
        c.ok(v['saved'] is False and v['status'] == 400 and v['reason'] == 'token-required' and (tmp / 'gitlab.json').read_text(encoding='utf-8') == before
             and len(calls) == n0, json.dumps(v), 'another instance without its token: refused, nothing written, no network call')
        v = L.gitlab_admin_save({'instance': 'HTTPS://GITLAB.EXAMPLE/', 'project': 'grp/other'})
        c.ok(v['saved'] and json.loads((tmp / 'gitlab.json').read_text(encoding='utf-8'))['token'] == 'glpat-NEW', json.dumps(v)[:200],
             'the same instance (case, final « / ») and another project: the token kept')
    finally:
        L.SECRETS, L.NO_REDIRECT_OPEN, L._data_gitlab_project = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I33', 'The data branch of the GitLab project: said when closed to Developers, opened on demand, never left unprotected', 'I', static=True,
      rule='Simplification 1 Nov (the user: a pilot token gets « token without write access (GitLab 403) »: gitlab.com protects the default branch, push to Maintainers): the test of the administrator’s token reads the protection of the data branch; « Open the branch to Developers » sets push to Developer (30), merge and force push unchanged — PATCH, or the protection made again (the old one put back if refused)')
def i33(c):
    import importlib
    import io
    import json
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-branch-'))
    kept = L.SECRETS, L.NO_REDIRECT_OPEN
    calls = []
    st = {'prot': {'name': 'main', 'push_access_levels': [{'access_level': 40}], 'merge_access_levels': [{'access_level': 40}], 'allow_force_push': False},
          'patch': 200, 'post': 201}

    class Resp:
        def __init__(self, body, status=200):
            self.status, self.body = status, json.dumps(body).encode()

        def read(self):
            return self.body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def refuse(req, code, msg):
        raise urllib.error.HTTPError(req.full_url, code, 'x', {}, io.BytesIO(json.dumps({'message': msg}).encode()))

    def fake(req, timeout=0, what=''):
        m, url = req.get_method(), req.full_url
        body = json.loads(req.data) if req.data else None
        calls.append((m, url.split('/api/v4')[1], body))
        if url.endswith('/api/v4/user'):
            return Resp({'username': 'chef', 'bot': False})
        if url.endswith('/personal_access_tokens/self'):
            return Resp({'scopes': ['api'], 'expires_at': '2027-06-30'})
        if url.endswith('/projects/grp%2Fdata'):
            return Resp({'default_branch': 'main', 'permissions': {'project_access': {'access_level': 40}}})
        if url.endswith('/protected_branches/main') and m == 'GET':
            return Resp(st['prot']) if st['prot'] else refuse(req, 404, '404 Not found')
        if url.endswith('/protected_branches/main') and m == 'PATCH':
            if st['patch'] != 200:
                refuse(req, st['patch'], 'allowed_to_push is not allowed')
            st['prot'] = {**st['prot'], 'push_access_levels': st['prot']['push_access_levels'] + body.get('allowed_to_push', []),
                          'allow_force_push': body.get('allow_force_push', st['prot']['allow_force_push'])}
            return Resp(st['prot'])
        if url.endswith('/protected_branches/main') and m == 'DELETE':
            st['prot'] = None
            return Resp({}, 204)
        if url.endswith('/protected_branches') and m == 'POST':
            if st['post'] != 201 and body['push_access_level'] == 30:
                refuse(req, st['post'], 'refused')
            if st.get('restore', 201) != 201:
                refuse(req, st['restore'], 'refused again')
            st['prot'] = {'name': body['name'], 'push_access_levels': [{'access_level': body['push_access_level']}],
                          'merge_access_levels': [{'access_level': body['merge_access_level']}], 'allow_force_push': body['allow_force_push']}
            return Resp(st['prot'], 201)
        refuse(req, 404, '404 Not Found')
    try:
        L.SECRETS, L.NO_REDIRECT_OPEN = str(tmp), fake
        (tmp / 'gitlab.json').write_text(json.dumps({'instance': 'https://gitlab.example', 'project': 'grp/data', 'token': 'glpat-ADMIN-SECRET'}), encoding='utf-8')
        v = L.gitlab_admin_test()
        c.eq(v['branch'], {'name': 'main', 'protected': True, 'open': False, 'force': False}, 'the test says the data branch closed to Developers (push to Maintainers)', what='closed')
        # opened by PATCH: one push rule more, the merge unchanged
        r = L.gitlab_branch_open()
        c.ok(r['ok'] and r['changed'] and r['branch']['open'] and r['branch']['merge'] == 40 and any(x[0] == 'PATCH' and x[2].get('allow_force_push') is False for x in calls)
             and not any(x[0] == 'DELETE' for x in calls), json.dumps(r), 'PATCH: open to Developers, force push off, the merge level unchanged, never unprotected')
        c.eq(L.gitlab_branch_open()['changed'], False, 'already open: nothing done', what='open again')
        # an instance that refuses the PATCH (several rules: a paid tier): the protection made again, push 30, merge and force kept
        st.update(prot={'name': 'main', 'push_access_levels': [{'access_level': 40}], 'merge_access_levels': [{'access_level': 30}], 'allow_force_push': True}, patch=403)
        del calls[:]
        r = L.gitlab_branch_open()
        posted = [x[2] for x in calls if x[0] == 'POST']
        c.ok(r['ok'] and r['branch']['open'] and posted == [{'name': 'main', 'push_access_level': 30, 'merge_access_level': 30, 'allow_force_push': False}],
             json.dumps(calls), 'PATCH refused: unprotected then protected again with push 30, merge 30 kept, force push off (it would be the pilots’ too)')
        # the new protection refused: the old one is put back, the refusal said
        st.update(prot={'name': 'main', 'push_access_levels': [{'access_level': 40}], 'merge_access_levels': [{'access_level': 40}], 'allow_force_push': False}, patch=403, post=400)
        r = L.gitlab_branch_open()
        c.ok(r['ok'] is False and st['prot'] and st['prot']['push_access_levels'] == [{'access_level': 40}], json.dumps([r, st['prot']]),
             'the new protection refused: the old one put back, the branch never left unprotected; the refusal said')
        # the restoration refused too: said « unprotected », never the first refusal alone
        st.update(prot={'name': 'main', 'push_access_levels': [{'access_level': 40}], 'merge_access_levels': [{'access_level': 40}], 'allow_force_push': False}, patch=403, post=400, restore=400)
        r = L.gitlab_branch_open()
        c.ok(r['ok'] is False and r['reason'] == 'unprotected' and st['prot'] is None, json.dumps(r), 'the old protection refused again: « unprotected », said')
        st.update(post=201, restore=201)
        # force push allowed to whoever pushes: not open, and opening turns it off
        st['prot'] = {'name': 'main', 'push_access_levels': [{'access_level': 30}], 'merge_access_levels': [{'access_level': 40}], 'allow_force_push': True}
        st['patch'] = 200
        c.eq(L.gitlab_admin_test()['branch'], {'name': 'main', 'protected': True, 'open': False, 'force': True}, 'push to Developers but force push allowed: not open', what='force')
        del calls[:]
        r = L.gitlab_branch_open()
        patched = [x[2] for x in calls if x[0] == 'PATCH']
        c.ok(r['ok'] and r['branch']['open'] and patched == [{'allow_force_push': False}], json.dumps(calls), 'force push turned off; no push rule added when Developers already push')
        # not protected at all: not open; opening protects it (push 30, merge 40, no force push)
        st['prot'] = None
        c.eq(L.gitlab_admin_test()['branch'], {'name': 'main', 'protected': False, 'open': False, 'force': False}, 'an unprotected branch is not open (a Developer could force or delete it)', what='unprotected')
        del calls[:]
        r = L.gitlab_branch_open()
        posted = [x[2] for x in calls if x[0] == 'POST']
        c.ok(r['ok'] and r['branch']['open'] and posted == [{'name': 'main', 'push_access_level': 30, 'merge_access_level': 40, 'allow_force_push': False}]
             and not any(x[0] in ('DELETE', 'PATCH') for x in calls), json.dumps(calls), 'unprotected: protected with push 30, merge 40, no force push')
        c.ok(all('glpat' not in json.dumps(x[2] or {}) for x in calls), '', 'never the token in a body')
    finally:
        L.SECRETS, L.NO_REDIRECT_OPEN = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I35', 'The sync status names the paths to send: changed here and in the commits waiting, names only, 200 at most', 'I', static=True,
      rule='Simplification 1 Nov (the Synchronisation card, Réglages): GET /__setup/sync-status (data_sync.status) also gives the paths changed here and the paths of the commits to send — names only, never the content — at most 200, with their total')
def i35(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('data_sync')
    if not D.git_exe():
        raise Skip('no git here')
    tmp = Path(tempfile.mkdtemp(prefix='sog-synclist-'))
    run = lambda *a: subprocess.run(D.git_cmd(*a), check=True, capture_output=True, env=D.git_env())
    try:
        bare, data = tmp / 'bare.git', tmp / 'data'
        run('init', '-q', '--bare', str(bare))
        run('init', '-q', '-b', 'main', str(data))
        for k, v in (('user.name', 'T'), ('user.email', 't@example.invalid')):
            run('-C', str(data), 'config', k, v)
        (data / 'cr').mkdir()
        (data / 'cr' / 'a.json').write_text('{"secret-content": 1}\n', encoding='utf-8')
        run('-C', str(data), 'add', '-A')
        run('-C', str(data), 'commit', '-q', '-m', 'one')
        run('-C', str(data), 'remote', 'add', 'origin', str(bare))
        run('-C', str(data), 'push', '-q', '-u', 'origin', 'main')
        (data / 'cr' / 'b.json').write_text('{"b": 1}\n', encoding='utf-8')
        run('-C', str(data), 'add', '-A')
        run('-C', str(data), 'commit', '-q', '-m', 'two')
        (data / 'cr' / 'a.json').write_text('{"secret-content": 2}\n', encoding='utf-8')
        (data / 'disponibilites').mkdir()
        (data / 'disponibilites' / 'c.json').write_text('{}\n', encoding='utf-8')
        st = D.status(str(data))
        c.eq([st['changed'], st['changedTotal'], st['toPush'], st['toPushTotal']],
             [['cr/a.json', 'disponibilites/c.json'], 2, ['cr/b.json'], 1], 'changed here and in the commits to send, names only, with their totals', what='paths')
        c.ok('secret-content' not in json.dumps(st), '', 'never the content')
        c.eq(D.PATHS_MAX, 200, 'at most 200 names', what='cap')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I34', 'The suite’s version written once: the launcher’s status and the site’s version.json', 'I', static=True,
      rule='Simplification 1 Nov; 23 Dec 2026: the version (release.version + the short SHA, the commit date) is written by the launcher (GET /__setup/status → version) or by tools/build_pages.py (version.json at the site’s root), never by hand')
def i34(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    D = importlib.import_module('data_sync')
    if not D.git_exe() or not (c.root / '.git').exists():
        raise Skip('no git checkout here')
    v = L.suite_version()
    sha = subprocess.run(D.git_cmd('-C', str(c.root), 'rev-parse', '--short=7', 'HEAD'), capture_output=True, text=True, env=D.git_env()).stdout.strip()
    rel = importlib.import_module('outbound').release_version(str(c.root))
    c.ok(v and rel and v['version'] == f'{rel}+{sha}' and re.fullmatch(r'\d{4}-\d{2}-\d{2}', v['date']), str(v), 'the launcher’s version: release.version of config/repository_tree + the short SHA (never git describe), and the commit date')
    c.ok(v['web'] and v['web'].startswith('https://'), str(v), 'and the public address of the code repository (config: release.repository.web)')
    c.eq([L.suite_web('repository:{web:"javascript:alert(1)"}'), L.suite_web('nothing')], [None, None], 'only an https address', what='web')
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok("'version': suite_version()" in src, '', 'the status route serves it')
    b = (c.root / 'tools' / 'build_pages.py').read_text(encoding='utf-8')
    c.ok("os.path.join(out, 'version.json')" in b and 'json.dump(version_doc(), f)' in b and "'--format=%cs'" in b and 'describe' not in b.replace('`git describe`', ''), '', 'build_pages writes version.json from version_doc(), with the commit date, and never runs git describe')
    doc = importlib.import_module('build_pages').version_doc()
    c.eq(doc['version'], v['version'], 'the published site shows the very version the launcher shows: one formula (suite_update.current), no copy', what='version.json')
    c.eq([doc['date'], doc['web']], [v['date'], v['web']], 'and the same date and repository address', what='version.json')
    c.ok('launch' not in b.split('def version_doc')[1].split('def with_csp')[0] and 'outbound.release_version(root)' in (c.root / 'tools' / 'suite_update.py').read_text(encoding='utf-8'), '', 'without the launcher (the Pages job has none), and release.version has its single reader')


@case('I36', 'Launcher: GET /__setup/data/inventory on the workstation only, seven places, read only, no path or content', 'I', static=True,
      rule='SOG-0010 lot E2 (frame/settings/DATA_MAP.md § 5.1): the route is the workstation\u2019s, never a paired device\u2019s nor the relay\u2019s; it gives the seven places with their size and tracking, writes nothing, and no path or content leaves')
def i36(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    c.eq(L.ROUTES[('GET', '/__setup/data/inventory')][1:], ('poste', False), 'the workstation only, never a paired device nor the relay', what='route')
    tmp = Path(tempfile.mkdtemp(prefix='sog-inventory-'))
    kept = L.DATA, L.ROOT
    try:
        (tmp / 'data' / 'local').mkdir(parents=True)
        (tmp / 'data' / 'local' / 'cifp.txt').write_text('c' * 700, encoding='utf-8')
        L.DATA, L.ROOT = str(tmp / 'data'), str(tmp)
        before = sorted(str(p.relative_to(tmp)) for p in tmp.rglob('*'))

        def get(lan, allowed):
            h = L.Setup.__new__(L.Setup)
            h.server = type('Srv', (), {'lan': lan, 'relay': False})()
            h.client_address = ('127.0.0.1', 1)
            h._allowed = lambda: allowed
            out = []
            h._json = lambda body, code=200: out.append((code, body))
            h._get_data_inventory('/__setup/data/inventory')
            return out[0]
        c.eq([get(True, True)[0], get(False, False)[0]], [403, 403], 'refused from a paired device (the local network) and for a page that does not come from here', what='refusals')
        code, body = get(False, True)
        c.eq(code, 200, 'the workstation\u2019s own page is answered', what='ok')
        c.eq([p['id'] for p in body['places']], ['repo', 'local', 'raw', 'cache', 'suite', 'downloads', 'backup'], 'seven places, in the order of the table', what='places')
        c.eq(next(p['bytes'] for p in body['places'] if p['id'] == 'local'), 700, 'a size is read', what='size')
        c.eq(sorted({k for p in body['places'] for k in p} - {'id', 'present', 'bytes', 'files', 'truncated', 'state', 'writer', 'count'}), [],
             'only the closed list of fields leaves', what='fields')
        c.ok('cifp.txt' not in json.dumps(body) and str(tmp) not in json.dumps(body).replace('\\\\', '/'), '', 'no file name and no path in the answer')
        c.eq(sorted(str(p.relative_to(tmp)) for p in tmp.rglob('*')), before, 'read only: not a file created, changed or moved', what='read only')
    finally:
        L.DATA, L.ROOT = kept
        shutil.rmtree(tmp, ignore_errors=True)


@case('I37', 'Launcher: a data/ with thousands of changed files is committed whole, not refused for a command line too long', 'I', static=True,
      rule='SOG user report 6 Nov 2026 ([WinError 206], « réception impossible » at the launcher start): tools/data_sync.py git_paths gives the paths of add -A / reset / rm --cached to git in several commands, none over PATHS_CHUNK characters; the result does not depend on the cut')
def i37(c):
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    tmp = Path(tempfile.mkdtemp(prefix='sog-paths-'))
    try:
        remote, a = str(tmp / 'remote.git'), str(tmp / 'A')
        sh = lambda *args, cwd=str(tmp): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)
        sh('init', '--bare', '-b', 'main', remote)
        sh('clone', '-q', remote, a)
        for k, v in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            sh('config', k, v, cwd=a)
        d = Path(a, 'disponibilites', 'AAA')
        d.mkdir(parents=True)
        n = 1400                                     # 1400 paths of ~60 characters: about 84 000 characters, a Windows command line takes 32 767
        names = [f'disponibilites/AAA/2026-W{i:04d}-{"x" * 30}.json' for i in range(n)]
        for nm in names:
            Path(a, *nm.split('/')).write_text(json.dumps({'updated_at': '2026-11-06T10:00:00Z', 'dispos': {}}), encoding='utf-8')
        c.ge(sum(len(x) + 1 for x in names), 40000, 'more than a command line holds', what='characters of paths')
        r = DS.update(a, 'AAA')    # SOG-0347: more than twenty files changed by hand are asked about, not committed by the start-up pass
        c.ok('impossible' not in r.get('message', '') and r.get('committed') == 0 and (r.get('ask') or {}).get('changedTotal') == n, json.dumps(r, ensure_ascii=False)[:300],
             'the start-up pass reads the 1400 files without a command too long, and asks instead of committing them')
        r = DS.run(a, 'AAA', decision={'choice': 'send', 'ask': r['ask']['fingerprint']})
        c.ok('impossible' not in r.get('message', '') and r.get('committed') == n, json.dumps(r, ensure_ascii=False)[:300], 'on the user’s word the pass commits the 1400 files, no refusal')
        code, out = DS.git(a, 'ls-files')
        c.eq(len(out.splitlines()), n, 'every file is in the commit', what='tracked files')
        c.eq(DS.pool_changes(a), [], 'nothing left to commit', what='pool changes')
        # the cut: every chunk within the limit, every path once, in order
        seen = []
        kept = DS.git
        DS.git = lambda data, *args, **kw: (seen.append(args[args.index('--') + 1:]) or (0, ''))
        try:
            DS.git_paths(a, 'add', '-A', paths=names, env=None, check=True)
        finally:
            DS.git = kept
        c.ok(len(seen) > 1 and all(sum(len(x) + 3 for x in ch) <= DS.PATHS_CHUNK for ch in seen), str([len(ch) for ch in seen]), 'several commands, each within the limit')
        c.eq([x for ch in seen for x in ch], names, 'every path once, in order', what='paths')
        c.eq(DS.git_paths(a, 'add', '-A', paths=[], env=None), (0, ''), 'no path: nothing run', what='empty')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I38', 'Launcher: two clients rewriting a working document with the same content are not a conflict; a real difference still keeps the loser', 'I', static=True,
      rule='SOG-0043 (« beaucoup de conflits de synchro », 6 Nov 2026): tools/data_sync.py merge_raw — two versions that say the same thing once parsed and without updated_at / updatedAt (stamp only, indentation) give the newer one, no copy in _conflits/, no conflict reported; a difference of content is still a conflict with the loser kept')
def i38(c):
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    tmp = Path(tempfile.mkdtemp(prefix='sog-conf-'))
    path = 'pilot/AAA/current_flight.json'                                  # a file outside the pool: git merges it, the launcher resolves it
    doc = lambda stamp, level=100, indent=1: json.dumps({'updated_at': stamp, 'level': level, 'route': {'dep': 'LFPO', 'arr': 'LFLL'}}, indent=indent) + '\n'
    try:
        def pair(name, a_text, b_text):
            """Two clones of one remote, both starting from the same document; A writes a_text and sends; B committed b_text and receives."""
            root = tmp / name
            root.mkdir()
            remote, a, b = str(root / 'remote.git'), str(root / 'A'), str(root / 'B')
            sh = lambda *args, cwd=str(root): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)
            sh('init', '--bare', '-b', 'main', remote)
            sh('clone', '-q', remote, a)
            for k, v in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
                sh('config', k, v, cwd=a)
            Path(a, *path.split('/')).parent.mkdir(parents=True)
            Path(a, *path.split('/')).write_text(doc('2026-11-06T10:00:00Z'), encoding='utf-8', newline='\n')
            sh('add', '-A', cwd=a)
            sh('commit', '-q', '-m', 'base', cwd=a)
            sh('push', '-q', 'origin', 'HEAD:main', cwd=a)
            sh('clone', '-q', remote, b)
            for k, v in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
                sh('config', k, v, cwd=b)
            for d, text in ((a, a_text), (b, b_text)):
                Path(d, *path.split('/')).write_text(text, encoding='utf-8', newline='\n')
                sh('add', '-A', cwd=d)
                sh('commit', '-q', '-m', 'edit', cwd=d)
            sh('push', '-q', 'origin', 'HEAD:main', cwd=a)
            r = DS.run(b, 'BBB')
            return r, b, Path(b, *path.split('/')).read_text(encoding='utf-8'), list(Path(b, 'pilot', 'AAA').glob('_conflits/*'))
        # A: only the stamp changed (10:05), B: only the stamp changed (10:09): git conflicts on the line, nothing is lost
        r, b, text, copies = pair('stamp', doc('2026-11-06T10:05:00Z'), doc('2026-11-06T10:09:00Z'))
        c.ok(r.get('ok') and r.get('pushed'), json.dumps(r, ensure_ascii=False)[:300], 'the pass goes through and sends')
        c.eq([r['conflicts'], [p.name for p in copies], json.loads(text)['updated_at']], [[], [], '2026-11-06T10:09:00Z'],
             'stamp only: no conflict reported, no copy kept, the newer stamp stays', what='stamp only')
        # A rewrote the document indented by two (same content), B moved the stamp: formatting only
        r, b, text, copies = pair('format', doc('2026-11-06T10:05:00Z', indent=2), doc('2026-11-06T10:09:00Z'))
        c.eq([r.get('ok'), r['conflicts'], [p.name for p in copies], json.loads(text)['updated_at']], [True, [], [], '2026-11-06T10:09:00Z'],
             'formatting and stamp: no conflict, no copy', what='formatting')
        # a real difference of content stays a conflict, the loser kept (A: level 200 at 10:05, B: level 300 at 10:09)
        r, b, text, copies = pair('content', doc('2026-11-06T10:05:00Z', 200), doc('2026-11-06T10:09:00Z', 300))
        c.eq([len(r['conflicts']), [p.name.split('.')[1] for p in copies], json.loads(text)['level']], [1, ['distante'], 300],
             'a different level: one conflict, the older version kept in _conflits/, the newer one wins', what='content')
        # counter-test: without the guard the first case does keep a copy and report a conflict
        kept = DS.same_content
        DS.same_content = lambda *a, **k: False
        try:
            r, b, text, copies = pair('stamp-without-guard', doc('2026-11-06T10:05:00Z'), doc('2026-11-06T10:09:00Z'))
        finally:
            DS.same_content = kept
        c.ok(len(r['conflicts']) == 1 and len(copies) == 1, json.dumps(r['conflicts'], ensure_ascii=False)[:200], 'counter-test: without the guard the stamp-only case is a conflict with a copy')
        # an unreadable file is never taken for identical
        c.eq([DS.same_content(b'not json', b'not json', 'x.json'), DS.same_content(b'{"a": 1}', b'{ "a" : 1 }', 'x.json'), DS.same_content(b'{"a": 1}', b'{"a": 2}', 'x.json'),
              DS.same_content(b'{"updated_at": "1", "a": 1}', b'{"updatedAt": "2", "a": 1}', 'x.json'), DS.same_content(b'[1]', b'[2]', 'x.json')],
             [False, True, False, True, False], 'unreadable: not identical; spacing: identical; other value: different; stamps ignored; lists compared as they are', what='same_content')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I81', 'Launcher: the marker of the installation (.defa_instance) is never a document — not in the tree of data/ at any depth, not in the files of the pool, not in the paths git is asked for (SOG-0898)', 'I', static=True,
      rule='SOG-0898 (SIG-4f386039f5, 10 Dec 2026): the launcher writes .defa_instance at the root of data/ AND in missions/, cr/, planner/; only the root one was left out, so the others entered the tree of the frame, were taken for documents, and their write was refused (« chemin refusé ») and shown to the pilot as a conflict. An internal marker never appears as a conflict')
def i81(c):
    import importlib
    import subprocess
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    DS = importlib.import_module('data_sync')
    tmp = Path(tempfile.mkdtemp(prefix='sog-mark-'))
    kept = L.DATA, dict(L._frame_memo)
    try:
        data = tmp / 'data'
        for rel in ('.defa_instance', 'missions/.defa_instance', 'cr/.defa_instance', 'planner/.defa_instance', 'pilot/P00/deep/.defa_instance', 'missions/m1.json', 'planner/p1.json'):
            f = data / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b'tok\n/path\n' if rel.endswith('instance') else b'{}')
        L.DATA = str(data)
        L._frame_memo.clear()
        _, tree = L.frame_tree()
        c.eq(sorted(tree), ['missions/m1.json', 'planner/p1.json'], 'the tree of the frame holds the documents only: the marker is left out at the root AND in every sub-folder', what='tree')
        c.eq([DS.in_pool(x) for x in ('missions/.defa_instance', 'cr/.defa_instance', 'missions/m1.json')], [False, False, True], 'the files of the pool are the documents: the marker of missions/ and cr/ is not one', what='pool')
        # what git is asked for: a data/ repository, the pool and the exclusions of the synchronisation
        git = lambda *a: subprocess.run(['git', '-C', str(data), *a], capture_output=True, text=True)
        if git('init', '-q').returncode == 0:
            seen = [x.split(' ', 1)[-1].strip() for x in git('status', '--porcelain', '-uall', '--', 'missions', 'cr', *DS.EXCLUDE).stdout.splitlines()]
            c.eq(seen, ['missions/m1.json'], 'with the exclusions of the synchronisation git is not asked for any marker', what='git')
    finally:
        L.DATA = kept[0]
        L._frame_memo.clear()
        L._frame_memo.update(kept[1])
        shutil.rmtree(tmp, ignore_errors=True)


@case('I39', 'Launcher: the tree of data/ (GET /__setup/changes) is read with no system call per file when nothing has changed (SOG-0164, counted, not timed): the same heads and trees as before, no link or junction followed', 'I', static=True,
      rule='SOG-0164 (10 Nov 2026): the page Maintenance took 2.5 s to open; /__setup/changes answered in 593 ms, then 703 ms, with nothing changed: frame_tree walked data/ with os.walk and two system calls per file (islink, stat); os.scandir gives the size, the date and the reparse attribute with the listing (about 20 ms for 10 000 files against 350 ms)')
def i39(c):
    import hashlib
    import importlib
    import json
    import subprocess
    import time
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    tmp = Path(tempfile.mkdtemp(prefix='sog-tree-'))
    outside = Path(tempfile.mkdtemp(prefix='sog-tree-out-'))
    kept = L.DATA, dict(L._frame_memo)
    try:
        data = tmp / 'data'
        want = {}
        for i in range(6000):
            rel = f'pilot/P{i % 40:02d}/d{i % 7}/f{i}.json'
            body = ('{"i": %d}' % i).encode()
            f = data / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(body)
            want[rel] = hashlib.sha1(b'blob %d' % len(body) + bytes([0]) + body).hexdigest()
        for skipped in ('.git/config', 'local/a.json', 'sia/raw/x.xml', 'pilot/P00/_conflits/a.json', 'pilot/P00/_index.json', '.defa_instance'):
            f = data / skipped
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b'{}')
        (data / 'sia' / 'base' / 'fr').mkdir(parents=True)
        (data / 'sia' / 'base' / 'fr' / 'points.json').write_bytes(b'[]')
        want['sia/base/fr/points.json'] = hashlib.sha1(b'blob 2' + bytes([0]) + b'[]').hexdigest()
        (outside / 'secret.json').write_bytes(b'{"s": 1}')
        linked = False
        try:
            if os.name == 'nt':
                linked = subprocess.run(['cmd', '/c', 'mklink', '/J', str(data / 'pilot' / 'link'), str(outside)], capture_output=True).returncode == 0
            else:
                os.symlink(outside, data / 'pilot' / 'link')
                linked = True
        except OSError:
            linked = False
        L.DATA = str(data)
        L._frame_memo.clear()
        head, tree = L.frame_tree()
        c.eq((tree == want, head == hashlib.sha1(json.dumps(sorted(want.items())).encode()).hexdigest()), (True, True),
             f'the tree is the git blob hash of every file but the excluded places ({len(want)} files), the head is the hash of the tree; linked folder tried: {linked}', what='tree')
        c.ok(not any(k.startswith('pilot/link') for k in tree), str([k for k in tree if 'link' in k]), 'a link or a junction is not followed')
        # SOG-0594: what SOG-0164 protects is the NUMBER OF SYSTEM CALLS, not a wall clock (« under 50 ms » failed now and then while the machine was loaded by the
        # other cases, Windows Defender scanning a thousand files): with nothing changed, one scandir per folder, no file read, no stat / lstat / islink / walk per file
        calls = {'scandir': 0, 'open': 0, 'stat': 0}
        real = {'scandir': os.scandir, 'stat': os.stat, 'lstat': os.lstat, 'islink': os.path.islink, 'walk': os.walk}

        def count(key, fn):
            def wrapped(*a, **k):
                calls[key] += 1
                return fn(*a, **k)
            return wrapped
        def counted_open(*a, **k):
            calls['open'] += 1
            return open(*a, **k)
        import lib as _lib
        _paused = _lib.data_guard_paused()          # the guard's own lstat / islink on every folder would be counted as the launcher's (650 for 650 folders): the tree is a throw-away of the temp folder
        _paused.__enter__()
        os.scandir, os.stat, os.lstat, os.path.islink, os.walk = (count('scandir', real['scandir']), count('stat', real['stat']), count('stat', real['lstat']), count('stat', real['islink']), count('stat', real['walk']))
        L.open = counted_open
        try:
            h2, _ = L.frame_tree()
        finally:
            os.scandir, os.stat, os.lstat, os.path.islink, os.walk = real['scandir'], real['stat'], real['lstat'], real['islink'], real['walk']
            _paused.__exit__()
            del L.open
        folders = sum(1 for _ in [p for p in data.rglob('*') if p.is_dir() and not p.is_symlink()]) + 1
        c.eq(h2, head, 'nothing changed: the same head', what='same head')
        c.eq((calls['open'], calls['stat']), (0, 0), f'nothing changed: no file is read and there is no stat, lstat, islink or walk per file ({len(want)} files)', what='system calls per file')
        c.ok(0 < calls['scandir'] <= folders, f'{calls["scandir"]} scandir for {folders} folders', 'one scandir per folder at most: the listing carries the size and the date (SOG-0164)')
        t0 = time.perf_counter()
        L.frame_tree()
        c.ok((time.perf_counter() - t0) < 5, f'{(time.perf_counter() - t0) * 1000:.0f} ms for {len(want)} files', 'a GUARD, not the performance promised (the judge is the count of calls above): a read that does not give the hand back within 5 s')
        f = data / 'pilot' / 'P01' / 'd1' / 'f1.json'
        f.write_bytes(b'{"i": 1000}')
        h3, t3 = L.frame_tree()
        c.ok(h3 != head and t3['pilot/P01/d1/f1.json'] != tree['pilot/P01/d1/f1.json'], h3, 'a changed file changes the head')
    finally:
        L.DATA = kept[0]
        L._frame_memo.clear()
        L._frame_memo.update(kept[1])
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(outside, ignore_errors=True)


@case('K136', 'The launcher never freezes on a slow or failing outside service (SOG-0178): the relay of /__setup/net is short (connect 5 s, whole answer 15 s), bounded (two at a time per host, four in all: the browser keeps connections for the pages), the next is refused at once with « busy », the reason is readable, and the pages answer meanwhile', 'K', static=True,
      rule='SOG-0178 (10 Nov 2026, « Chrome freezé. je redémarre le lanceur »): the server has one thread per connection and no lock in the relay; what froze was the browser: the launcher speaks HTTP/1.0 (one connection per request), Chrome opens six connections per origin at most, and six relays waiting 20 s on a dead host take them all, so the pages and files wait behind them; the relay is now short and bounded, refuses the surplus at once (503, X-SOG-Reason busy) and says why it failed (timeout, reset, refused, http-502)')
def k136(c):
    import http.client
    import importlib
    import json
    import sys
    import threading
    import time
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    mode = {'slow': 1.2, 'raise': None, 'status': 200}
    opens = []

    class Fake:
        def open(self, req, timeout=None):
            opens.append((req.full_url, timeout))
            time.sleep(mode['slow'])
            if mode['raise'] is not None:
                raise mode['raise']
            if mode['status'] >= 400:
                import io
                raise urllib.error.HTTPError(req.full_url, mode['status'], 'x', {'Content-Type': 'text/plain'}, io.BytesIO(b'bad'))

            class R:
                status = mode['status']
                headers = {'Content-Type': 'application/json'}

                def __enter__(s):
                    return s

                def __exit__(s, *a):
                    return False

                def read(s, n=-1):
                    d = getattr(s, '_d', None)
                    if d is None:
                        s._d = d = b'{"ok":1}'
                        return d
                    return b''
            return R()
    kept = L.NET_OPENER
    L.NET_OPENER = Fake()
    srv = L.Server(('127.0.0.1', 0), L.Setup)
    port = srv.server_address[1]
    kept_port = getattr(L.Setup, 'port', None)
    L.Setup.port = port
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    hdr = {'Host': f'127.0.0.1:{port}', 'X-SOG-Setup': '1', 'Sec-Fetch-Site': 'same-origin', 'Content-Type': 'application/json'}

    def relay(host='api.open-meteo.com'):
        t = time.perf_counter()
        cn = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
        cn.request('POST', '/__setup/net', json.dumps({'url': f'https://{host}/v1/forecast', 'method': 'GET'}), hdr)
        r = cn.getresponse()
        body = r.read()
        out = (r.status, r.getheader('X-SOG-Reason'), round((time.perf_counter() - t) * 1000), body[:60])
        cn.close()
        return out

    def home():
        t = time.perf_counter()
        cn = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
        cn.request('GET', '/__setup/status', headers=hdr)
        r = cn.getresponse()
        r.read()
        cn.close()
        return r.status, round((time.perf_counter() - t) * 1000)
    try:
        # ten relays on a host that does not answer (here: 1.2 s instead of 15) and, meanwhile, the pages
        res, errs = [], []
        ts = [threading.Thread(target=lambda: res.append(relay())) for _ in range(10)]
        for t in ts:
            t.start()
        time.sleep(.3)
        h = [home() for _ in range(5)]
        for t in ts:
            t.join()
        busy = [x for x in res if x[0] == 503]
        c.eq((len(res), len(busy), len(opens)), (10, 8, 2), 'ten relays asked on one host: two leave (two at a time per host), eight are refused', what='ten')
        c.ok(all(x[1] == 'busy' and x[2] < 1000 for x in busy), str(busy[:3]), 'the refused ones are told at once (under a second, not the 15 s of a relay), « busy », with the reason in X-SOG-Reason')
        c.ok(all(s == 200 and ms < 1000 for s, ms in h), str(h), 'the launcher answers its other requests meanwhile (every one under a second)')
        c.eq(sorted(timeout for _, timeout in opens), [5, 5], 'the connection is given 5 s', what='connect')
        # the cap in all: four, not more, over several hosts
        opens.clear()
        res = []
        hosts = ['api.open-meteo.com', 'api.open-meteo.com', 'aviationweather.gov', 'aviationweather.gov', 'api.vatsim.net', 'api.vatsim.net']
        ts = [threading.Thread(target=lambda h=h: res.append(relay(h))) for h in hosts]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        c.eq((len(opens), len([x for x in res if x[0] == 503])), (4, 2), 'six relays on three hosts: four in all leave (the browser keeps two connections for the pages), two are refused', what='total')
        # the slots come back: a good answer, then the readable reasons
        mode['slow'] = 0
        r = relay()
        c.eq((r[0], r[1]), (200, None), 'once they are free a relay works again', what='freed')
        for exc, want in ((TimeoutError('timed out'), 'timeout'), (urllib.error.URLError(ConnectionResetError()), 'reset'), (urllib.error.URLError(ConnectionRefusedError()), 'refused'), (urllib.error.URLError(OSError('unreachable')), 'unreachable')):
            mode['raise'] = exc
            r = relay()
            c.eq((r[0], r[1]), (502, want), f'{type(exc).__name__}: 502 with the reason « {want} »', what=want)
        mode['raise'] = None
        mode['status'] = 502
        r = relay()
        c.eq((r[0], r[1]), (502, 'http-502'), 'an HTTP 502 of the service itself: passed on with its reason', what='http')
    finally:
        srv.shutdown()
        srv.server_close()
        L.NET_OPENER = kept
        L.Setup.port = kept_port


@case('I40', 'The Esri satellite tiles are allowed for the pelican sites tool and the satellite view only: a content policy for those pages, the general one unchanged', 'I', static=True,
      rule='SOG-0083 (the user, 10 Nov: « oui pour esri »): tools/csp_policy.py PAGES gives apps/outils/pelicandromes/index.html server.arcgisonline.com in connect-src and nothing else; script-src is the same; the general policy has no Esri host; launch.py sends the page’s policy for a path of the table only')
def i40(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    page = '/apps/outils/pelicandromes/index.html'
    c.eq(dict(L.cspmod.PAGES), {page: ['https://server.arcgisonline.com'], '/__setup/satview': ['https://server.arcgisonline.com']}, 'one page, one host: the pelican sites tool, the satellite view, and Esri', what='PAGES')
    general, mine = L.csp_policy(), L.csp_policy(page)
    c.ok('arcgisonline' not in general, general, 'the general policy has no Esri host')
    c.eq(mine.replace(' https://server.arcgisonline.com', '', 1), general, 'the page’s policy is the general one with the host added, nothing else', what='page vs general')
    cut = lambda p: p[p.index('connect-src'):p.index(';', p.index('connect-src'))]
    c.ok('https://server.arcgisonline.com' in cut(mine) and 'https://server.arcgisonline.com' not in cut(general), cut(mine)[-80:], 'the host is in the page’s connect-src, not in the general one')
    c.eq(mine[mine.index('script-src'):], general[general.index('script-src'):], 'script-src (and the rest) is the same: nothing for scripts', what='script-src')
    c.eq(L.csp_policy('/frame/index.html'), L.csp_policy(), 'a page that is not in the table gets the general policy', what='another page')
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok("csp_policy(path if path in cspmod.PAGES else '')" in src, '', 'the header uses the page’s policy for a path of the table only')


@case('K144', 'The folder of a page (« /frame/ ») is served with the same fingerprints as index.html: a forced reload no longer says « old version » (SOG-0204)', 'K', static=True,
      rule='SOG-0204 (the user: « shift + ctrl + r affiche le bouton « page pas à jour, recharger » »): a forced reload bypasses the service worker and asks the folder (/frame/), which the launcher served as a plain file (`app.js?v=0`): the page compared its stamp « 0 » with the launcher’s and said it was older; the folder is index.html, stamped the same way (the stamp of frame/app.js in /__setup/status is the one both give)')
def k144(c):
    import http.client
    import importlib
    import json
    import re as _re
    import sys
    import threading
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    srv = L.Server(('127.0.0.1', 0), L.Setup)
    port = srv.server_address[1]
    kept_port = getattr(L.Setup, 'port', None)
    L.Setup.port = port
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    hdr = {'Host': f'127.0.0.1:{port}', 'X-SOG-Setup': '1', 'Sec-Fetch-Site': 'same-origin'}

    def get(path):
        cn = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
        cn.request('GET', path, headers=hdr)
        r = cn.getresponse()
        body = r.read().decode('utf-8', 'replace')
        out = (r.status, r.getheader('ETag'), body)
        cn.close()
        return out
    try:
        stamp = lambda body: (_re.search(r'app\.js\?v=([0-9a-zA-Z]+)', body) or [None, None])[1]
        status = json.loads(get('/__setup/status')[2])
        index = get('/frame/index.html')
        folder = get('/frame/')
        query = get('/frame/?app=maintenance')
        c.ok(bool(status.get('app')) and status['app'] != '0', str(status.get('app')), 'the launcher gives the stamp of frame/app.js')
        c.eq(stamp(index[2]), status['app'], 'index.html carries the launcher’s stamp', what='index.html')
        c.eq(stamp(folder[2]), status['app'], 'the folder /frame/ carries it too (not « 0 »: a page that says it is older than the launcher)', what='folder')
        c.eq((stamp(query[2]), folder[1] == index[1]), (status['app'], True), 'the folder with a query (?app=maintenance) as well, and the same ETag as index.html', what='folder with query')
    finally:
        srv.shutdown()
        srv.server_close()
        L.Setup.port = kept_port


@case('K208', 'The « Old pages (V2) » menu holds every page of the V2 the repository carries: each page under apps/ (and the fuel phase monitor) is listed (an address stub apart); every listed page exists (SOG-0278, SOG-0249)', 'K', static=True,
      rule='SOG-0278 (the user: « les pages v2 sont toutes accessibles de la v3 »; SOG-0249: the fuel performance parser was missing): the list of frame/legacy.js is compared with the V2 pages tracked by git — apps/**/*.html and FuelDashboard/index.html. A page is accounted for when it is listed, or when it is an address stub (« Page déplacée », a redirect). Nothing else may stay out; nothing listed may be missing')
def k208(c):
    root = Path(__file__).resolve().parents[3]
    files = subprocess.run(['git', 'ls-files', 'apps', 'FuelDashboard'], cwd=root, capture_output=True, text=True, encoding='utf-8').stdout.split()
    pages = sorted(f for f in files if f.endswith('.html'))
    src = (root / 'frame' / 'legacy.js').read_text(encoding='utf-8')
    listed = set(re.findall(r"path: '([^']+)'", src))
    for d, base in re.findall(r"\['([A-Z]+)', '([a-z_]+)', '[^']*'\]", src):      # the mission families, generated from a table: a report and an operations reporting each
        listed |= {f'apps/cr/{d}/{base}_cr.html', f'apps/cr/{d}/{base}_reporting.html'}
    missing = []
    for f in pages:
        if f in listed:
            continue
        text = (root / f).read_text(encoding='utf-8', errors='replace')
        if 'Page déplacée' in text[:800]:      # an old address that redirects
            continue
        missing.append(f)
    c.eq(missing, [], 'every V2 page of the repository is listed in « Old pages (V2) » (an address stub apart)', what='pages not listed')
    routes = sorted(p for p in listed if p.startswith('__setup/'))      # a page the launcher serves (the chart review workbench of AeroDB): a route, not a file of the repository
    gone = sorted(p for p in listed if p not in routes and not (root / p).is_file())
    c.eq(gone, [], 'every listed page exists', what='listed pages missing')
    launch = (root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.eq([p for p in routes if f"'/{p.rstrip('/')}" not in launch], [], 'every listed launcher route is one the launcher serves (tools/launch.py)', what='listed launcher routes unknown')
    c.ok('FuelDashboard/index.html' in listed, None, 'the fuel performance parser (the fuel phase monitor) is in the menu (SOG-0249)')


@case('K154', 'The launcher’s content policy survives a file replaced while it is read: a failing read keeps the previous value, the request does not fail (SOG-0219)', 'K', static=True,
      rule='SOG-0219 (the ergonomist, 10 Nov: « FileNotFoundError … frame/app.js » raised in csp_policy while an alignment of E:/DEFA replaced the file): csp_policy() read the dates of the files it depends on with « exists » then « getmtime » (a race) and listed the modules from frame/app.js; any OSError there fell on the request; now a read that fails keeps the previous policy (tried again at the next call), and without a previous one the base policy with no added site')
def k154(c):
    import importlib
    import sys
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    first = L.csp_policy()
    c.ok(first.startswith('connect-src'), first[:40], 'the policy is built')
    real_mtime, real_files = L.os.path.getmtime, L.cspmod.module_files
    try:
        # the date of a file read while it is replaced
        L._csp['key'] = None
        L.os.path.getmtime = lambda p: (_ for _ in ()).throw(FileNotFoundError(p))
        try:
            got = L.csp_policy()
            ok = True
        except OSError as e:
            got, ok = str(e), False
        c.ok(ok and got == first, got[:80], 'a date that cannot be read: the previous policy, no exception')
        L.os.path.getmtime = real_mtime
        # the list of the modules (frame/app.js) read while it is replaced
        L._csp['key'] = None
        L.cspmod.module_files = lambda root: (_ for _ in ()).throw(FileNotFoundError('frame/app.js'))
        try:
            got = L.csp_policy()
            ok = True
        except OSError as e:
            got, ok = str(e), False
        c.ok(ok and got == first, got[:80], 'the list of modules cannot be read: the previous policy, no exception')
        # no previous policy at all: the base one, without any added site
        L._csp.update(key=None, value='')
        try:
            base = L.csp_policy()
            ok = True
        except OSError as e:
            base, ok = str(e), False
        c.ok(ok and base.startswith('connect-src') and 'server.arcgisonline.com' not in base, base[:80], 'no previous policy: the base policy, no exception')
    finally:
        L.os.path.getmtime, L.cspmod.module_files = real_mtime, real_files
        L._csp.update(key=None, value='')
    c.eq(L.csp_policy(), first, 'back to normal: the policy is built again from the files', what='back')


@case('K169', 'The relay of /__setup/net: the body of an ERROR answer is read under the same deadline as a good one (a slow drip no longer holds a slot), and one of the four slots is kept for the own page of the workstation (N4 of the security review)', 'K', static=True,
      rule='Security review of 10 Nov 2026, N4 (audit line 159; the relay of 4c75c1df3, SOG-0178): `e.read(NET_MAX)` on an HTTP error had no deadline, so an allowed host that answers 500 and drips its body held a slot (and the browser connection) as long as it liked; and the four slots were shared with paired devices and the company relay, which could hold them all while the page of the workstation waited. The error body is now read by _read_capped under the deadline of the relay, the status being kept; guests (a paired device of the local network, the company relay) hold three slots at most, the page of the workstation always has the fourth')
def k169(c):
    import importlib
    import io
    import sys
    import threading
    import time
    import urllib.error
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')

    class Drip(io.RawIOBase):
        """A body that gives one byte every 0.2 s for 4 s: an error answer that drips."""
        def __init__(self):
            self.n = 0

        def readinto(self, b):
            time.sleep(0.2)
            self.n += 1
            if self.n > 20:
                return 0
            b[:1] = b'x'
            return 1

        def readable(self):
            return True

    class Fake:
        def open(self, req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 500, 'x', {'Content-Type': 'text/plain'}, io.BufferedReader(Drip()))
    kept, kept_total = L.NET_OPENER, L.NET_TOTAL_S
    L.NET_OPENER = Fake()
    L.NET_TOTAL_S = 1
    try:
        t = time.perf_counter()
        try:
            code, hdrs, out = L.frame_net({'url': 'https://api.open-meteo.com/v1/forecast', 'method': 'GET'})
            got = (code, hdrs.get('X-SOG-Reason'))
        except Exception as e:  # noqa: BLE001
            got = ('raised', type(e).__name__)
        took = time.perf_counter() - t
        c.eq((got, took < 2.5), ((500, 'http-500'), True), f'an error answer that drips for 4 s is cut at the deadline of the relay (1 s here: {took:.1f} s), its status and its reason kept', what='error body')
        c.eq((L._net_slots['all'], sum(L._net_slots['host'].values())), (0, 0), 'and the slot is given back', what='released')
    finally:
        L.NET_OPENER, L.NET_TOTAL_S = kept, kept_total
    # the slots: three for the guests, the fourth is the page's
    got = []
    hosts = ['api.open-meteo.com', 'aviationweather.gov', 'api.vatsim.net', 'api.ivao.aero']
    try:
        for h in hosts[:3]:
            got.append(L.net_acquire(h, own=False))
        got.append(L.net_acquire(hosts[3], own=False))
        got.append(L.net_acquire(hosts[3], own=True))
        got.append(L.net_acquire('metar.vatsim.net', own=True))
    except TypeError as e:
        got = [f'TypeError: {e}']
    finally:
        L._net_slots.update({'all': 0, 'host': {}, 'guest': 0})
    c.eq(got, [True, True, True, False, True, False], 'three guests (a paired device, the company relay) take three slots, a fourth guest is refused, the page of the workstation takes the fourth, a fifth of anyone is refused', what='reserved')

    class Fake2:
        def __init__(self, lan, relay):
            self._lan, self._relay = (lambda: lan), (lambda: relay)
            self.sent = []
            self.wfile = io.BytesIO()

        def send_response(self, code):
            self.sent.append(code)

        def send_header(self, *a):
            pass

        def end_headers(self):
            pass
    seen = []
    kept_net = L.frame_net
    L.frame_net = lambda a, site_ok=True, own=True: (seen.append(own), (200, {}, b'{}'))[1]
    try:
        for lan, relay in ((False, False), (True, False), (False, True)):
            L.Setup._post_net(Fake2(lan, relay), '/__setup/net', b'{}')
    finally:
        L.frame_net = kept_net
    c.eq(seen, [True, False, False], 'the route marks the request: the own page of the workstation is `own`, a paired device of the local network and the company relay are guests', what='route')


@case('I89', 'The relay of /__setup/net never gives back a CUT body as a whole one (SOG-0381): 8 MiB to 12 MiB whole with X-SOG-Big, past 12 MiB a 413 toobig WITHOUT body, gzip asked and decompressed under the same cap, a bomb, a cut stream and an unknown encoding refused, the size read in the console only', 'I', static=True,
      rule='SOG-0381 (the user, Q-0375: « si on ne peut pas découper, on warn, mais on continue à lire jusqu’à 16M ; à 16M (ou moins, trouver un plafond), on bloque » ; the cap measured by Sécurisation: 12 MiB; the security rules of the same day). Before: `_read_capped` gave back the first 8 MiB with status 200 and nothing said, so a large IVAO or VATSIM feed reached the page as cut JSON whose parser failed in silence. Now: NET_HARD = 12 MiB counted twice (bytes read from the socket, bytes after decompression), more: 413, X-SOG-Reason: toobig, no body, never 200, never X-SOG-Offline; from 8 MiB (NET_BIG) to the cap: the whole body, X-SOG-Big: 1; Accept-Encoding: gzip set by the launcher alone (never a field of the page); only no encoding, identity or exactly gzip; gzip read by pieces (zlib.decompressobj, output bounded at cap + 1), an unfinished stream, bytes after its end, a second member or a stream that is not gzip: 502, X-SOG-Reason: encoding; the page gets neither Content-Encoding nor Content-Length of the remote server; the same cap and decompression on the error path; one console line per answer (host, status, bytes received, bytes decompressed, duration), never the address, a query, a header or a key. A fake opener answers: no request to IVAO nor VATSIM.')
def i89(c):
    import importlib
    import io
    import sys
    import urllib.error
    import zlib
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    MIB = 1048576
    ok = lambda cond, rule, what='': c.eq(bool(cond), True, rule, what=what)
    URL = 'https://api.vatsim.net/v3/feed?pilot=SECRETID'

    def gz(data, tail=b'', members=1, cut=0):
        out = b''
        for _ in range(members):
            z = zlib.compressobj(6, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
            out += z.compress(data) + z.flush()
        out += tail
        return out[:len(out) - cut] if cut else out

    class Resp:
        def __init__(self, body, headers=None, status=200):
            self.b, self.status, self.headers, self.closed = io.BytesIO(body), status, dict(headers or {}), False

        def read1(self, n=-1):
            return self.b.read1(n)

        def read(self, n=-1):
            return self.b.read(n)

        def close(self):
            self.closed = True

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.close()

    class Fake:
        def __init__(self, resp, error=None):
            self.resp, self.error, self.req = resp, error, None

        def open(self, req, timeout=None):
            self.req = req
            if self.error:
                raise urllib.error.HTTPError(req.full_url, self.error, 'x', self.resp.headers, io.BufferedReader(io.BytesIO(self.resp.b.getvalue())))
            return self.resp

    def play(body, headers=None, error=None, a=None):
        resp = Resp(body, headers)
        fake = Fake(resp, error)
        lines, kept, kept_emit = [], L.NET_OPENER, L.console_log.emit
        L.NET_OPENER = fake
        L.console_log.emit = lambda msg='', *x, **y: lines.append(str(msg))
        try:
            try:
                code, hdrs, out = L.frame_net(a or {'url': URL, 'method': 'GET'})
            except Exception as e:  # noqa: BLE001
                return ('raised ' + type(e).__name__, {}, 0, lines, resp, fake)
        finally:
            L.NET_OPENER, L.console_log.emit = kept, kept_emit
        return (code, hdrs, out, lines, resp, fake)

    def shape(r):
        code, hdrs, out = r[0], r[1], r[2]
        return (code, hdrs.get('X-SOG-Reason'), hdrs.get('X-SOG-Big'), len(out) if isinstance(out, (bytes, bytearray)) else out, 'X-SOG-Offline' in hdrs)
    plain = lambda n: (b'{"a":1}' * (n // 7 + 1))[:n]
    # 1. 9 MiB, then 12 MiB, then 12 MiB + 1 (no encoding)
    r9 = play(plain(9 * MIB))
    c.eq(shape(r9), (200, None, '1', 9 * MIB, False), 'a 9 MiB answer comes back WHOLE (it was cut at 8 MiB in a 200) with the mark « big »', what='9 MiB')
    r16 = play(plain(12 * MIB))
    c.eq(shape(r16), (200, None, '1', 12 * MIB, False), 'exactly 12 MiB: whole, big', what='12 MiB')
    r17 = play(plain(12 * MIB + 1))
    c.eq(shape(r17), (413, 'toobig', None, 0, False), '12 MiB + 1: 413, X-SOG-Reason: toobig, no body, not offline', what='12 MiB + 1')
    c.eq(r17[1].get('X-SOG-Cap'), str(12 * MIB), 'the 413 gives the cap in bytes (X-SOG-Cap, a whole decimal): the page says « 12 MiB » with the launcher’s figure', what='cap header')
    ok(r17[4].b.tell() <= 12 * MIB + 65536 and r17[4].closed, 'the read stops as soon as n > cap and the answer is closed (not the 12 MiB + 1 read to the end, not left open)', what='stop')
    c.eq(shape(play(plain(1000), {'Content-Length': str(13 * MIB)})), (413, 'toobig', None, 0, False), 'an announced size over the cap is refused (even if the body is short)', what='announced')
    c.eq(shape(play(plain(13 * MIB), {'Content-Length': '10'})), (413, 'toobig', None, 0, False), 'an announced SMALLER size authorises nothing: the count of what is read decides', what='announced small')
    # 2. gzip: asked by the launcher alone, whole after decompression, bomb, cut, trailing bytes, second member, not gzip, unknown encodings
    r = play(plain(3000), a={'url': URL, 'method': 'GET', 'headers': {'Accept-Encoding': 'br'}, 'acceptEncoding': 'br'})
    c.eq(r[5].req.get_header('Accept-encoding'), 'gzip', 'the launcher asks for gzip (and a field of the page cannot change it)', what='asked')
    g9 = play(gz(plain(9 * MIB)), {'Content-Encoding': 'gzip', 'Content-Length': '99'})
    c.eq(shape(g9) + (sorted(k for k in g9[1] if k in ('Content-Encoding', 'Content-Length')),), (200, None, '1', 9 * MIB, False, []),
         'a gzip of 9 MiB comes back decompressed, whole, big, and the page gets neither Content-Encoding nor Content-Length of the remote server', what='gzip 9 MiB')
    c.eq(play(gz(plain(9 * MIB)), {'Content-Encoding': 'gzip'})[2] == plain(9 * MIB), True, 'the bytes are the same after decompression', what='same bytes')
    bomb = play(gz(b'\0' * (60 * MIB)), {'Content-Encoding': 'gzip'})
    c.eq(shape(bomb), (413, 'toobig', None, 0, False), 'a gzip bomb (60 MiB of zeros in a few tens of KB) is stopped at the cap after decompression: 413 toobig', what='bomb')
    c.eq(shape(play(gz(plain(12 * MIB)), {'Content-Encoding': 'gzip'}))[:4], (200, None, '1', 12 * MIB), 'a gzip of exactly 12 MiB decompressed is whole', what='gzip 12 MiB')
    c.eq(shape(play(gz(plain(12 * MIB + 1)), {'Content-Encoding': 'gzip'}))[:4], (413, 'toobig', None, 0), 'a gzip of 12 MiB + 1 decompressed is a 413 toobig', what='gzip 12 MiB + 1')
    enc = (502, 'encoding', None, 0, False)
    c.eq(shape(play(gz(plain(100000), cut=30), {'Content-Encoding': 'gzip'})), enc, 'a cut gzip stream (not finished): 502 encoding, no partial body', what='cut')
    c.eq(shape(play(gz(plain(1000), tail=b'junk'), {'Content-Encoding': 'gzip'})), enc, 'bytes after the end of the gzip: 502 encoding', what='tail')
    c.eq(shape(play(gz(plain(1000), members=2), {'Content-Encoding': 'gzip'})), enc, 'a second gzip member: 502 encoding', what='members')
    c.eq(shape(play(b'{"not":"gzip"}', {'Content-Encoding': 'gzip'})), enc, 'a body announced gzip that is not: 502 encoding', what='not gzip')
    for e in ('br', 'deflate', 'gzip, gzip', 'x-gzip', 'compress'):
        c.eq(shape(play(plain(100), {'Content-Encoding': e})), enc, f'the encoding « {e} » is refused: 502 encoding', what=f'encoding {e}')
    c.eq(shape(play(plain(100), {'Content-Encoding': 'identity'}))[:2], (200, None), 'identity is accepted', what='identity')
    c.eq(shape(play(gz(b'{"a":1}'), {'Content-Encoding': 'GZIP '}))[:4], (200, None, None, 7), 'gzip is read whatever its case or its spaces', what='case')
    # 3. the error path: the same cap, the same decompression, but the REAL status stays (a 429 is not a broken stream): 413 and 502 are for the answers that had to succeed
    keep = lambda r: (r[0], r[1].get('X-SOG-Reason'), r[1].get('X-SOG-Big'), len(r[2]), 'X-SOG-Cap' in r[1], 'X-SOG-Offline' in r[1])
    c.eq(keep(play(gz(b'\0' * (60 * MIB)), {'Content-Encoding': 'gzip'}, error=500)), (500, 'http-500', None, 0, False, False), 'a bomb in a 500 stays a 500 http-500 with an empty body (not a 413)', what='error bomb')
    c.eq(keep(play(plain(13 * MIB), {}, error=404)), (404, 'http-404', None, 0, False, False), 'a 404 of 13 MiB stays a 404 http-404 with an empty body (not a 413)', what='error 13 MiB')
    c.eq(keep(play(gz(plain(100000), cut=30), {'Content-Encoding': 'gzip'}, error=429)), (429, 'http-429', None, 0, False, False), 'a 429 in a cut gzip stays a 429 http-429 (the page waits, it does not say « broken »)', what='error 429 cut')
    c.eq(keep(play(plain(100), {'Content-Encoding': 'br'}, error=404)), (404, 'http-404', None, 0, False, False), 'a 404 in br stays a 404 http-404 (not a 502 encoding)', what='error br')
    e = play(gz(b'{"error":"x"}'), {'Content-Encoding': 'gzip', 'Content-Type': 'application/json'}, error=500)
    c.eq((e[0], e[1].get('X-SOG-Reason'), e[2]), (500, 'http-500', b'{"error":"x"}'), 'a small gzip error body is decompressed, its status and its reason kept', what='error gzip')
    # 4. the journal: host, status, bytes received, bytes decompressed, duration; never the address, the query, a header or a key
    lines = g9[3]
    ok(len(lines) == 1 and 'api.vatsim.net' in lines[0] and '200' in lines[0] and str(9 * MIB) in lines[0], 'one console line per answer: host, status, bytes decompressed (and received)', what='journal')
    ok(not any(w in ' '.join(sum((x[3] for x in (r9, r17, g9, bomb, e)), [])) for w in ('SECRETID', '/v3/feed', '?', 'pilot', 'apiKey', 'Content-Encoding')), 'the journal never carries the address, the query, a header or a key', what='journal clean')
    ok(len(bomb[3]) == 1 and '413' in bomb[3][0], 'a refused answer is in the console too, with its status', what='journal refused')
    c.eq((L._net_slots['all'], sum(L._net_slots['host'].values())), (0, 0), 'every slot is given back', what='released')


@case('I41', 'Vocabulary (SOG-0242): the frame’s own French texts say « aéronef » for an aircraft; « appareil » stays the phone, the tablet or the computer', 'I', static=True,
      rule='SOG-0242 (the user: « 11 aéronefs »; one word per thing): in French an aeroplane or a helicopter is an « aéronef », « appareil » is the device (« Appareils connectés », « sur cet appareil »); the frame’s texts about an aircraft — the V2 page of the aircraft, the missing aircraft type, the introduction of Maintenance — never say « appareil » for it; en, de, es unchanged')
def i41(c):
    root = c.root
    ext = (root / 'frame' / 'lib' / 'external_links.js').read_text(encoding='utf-8')
    leg = (root / 'frame' / 'legacy.js').read_text(encoding='utf-8')
    intro = (root / 'frame' / 'help' / 'intro-maintenance.fr.md').read_text(encoding='utf-8')
    c.ok('pas de type d’aéronef' in ext and 'type d’appareil' not in ext, '', 'the missing aircraft type says « aéronef »')
    c.ok("L('Aéronef', 'Aircraft'" in leg and "L('Appareil', 'Aircraft'" not in leg, '', 'the V2 page of the aircraft is « Aéronef »')
    c.ok('module Appareils' not in intro and 'aéronefs' in intro, '', 'the introduction of Maintenance says « aéronefs », not « module Appareils »')


@case('I42', 'The former labs/ is archived: _archives/2026-11-11_labs/ with its DEPRECATED file, not published, not shipped, and no live page or tool reads labs/ any more (SOG-0152)', 'I', static=True,
      rule='SOG-0152 (the user: « archiver »): labs/ moved by git mv to _archives/2026-11-11_labs/ with a « DEPRECATED - 2026-11-11 » file; tools/build_pages.py (SKIP) and tools/publish_dist.py (its closed white list, NEVER_DIR) leave _archives/ out; the dispos package reads its example page from the archive; the Administration card no longer links the primitives page; no source reads labs/ (history notes and the changelog keep the old name)')
def i42(c):
    root = c.root
    c.ok(not (root / 'labs').exists(), '', 'labs/ is gone from the root')
    arch = root / '_archives' / '2026-11-11_labs'
    c.ok((arch / 'DEPRECATED - 2026-11-11.md').is_file() and (arch / 'design_primitives.html').is_file() and (arch / 'dispos_timeline.html').is_file(), str(sorted(p.name for p in arch.glob('*'))), 'the archive holds the pages and its DEPRECATED file')
    bp = (root / 'tools' / 'build_pages.py').read_text(encoding='utf-8')
    pd = (root / 'tools' / 'publish_dist.py').read_text(encoding='utf-8')
    c.ok(re.search(r"SKIP = \([^)]*'_archives/'", bp) is not None, '', 'the site is built without _archives/ (tools/build_pages.py SKIP)')
    never = re.search(r"NEVER_DIR = \([^)]*'_archives'", pd) is not None and re.search(r"ALLOW = \(\s*'_archives", pd) is None
    c.ok(never and "'_archives/2026-11-11_labs/dispos_timeline.html'" in pd, '', 'the version archive leaves _archives/ out; the dispos package reads its example from the archive')
    rc, out, err = c.git('grep', '-nE', r"labs/(design_primitives|dispos_timeline|tests_mobile)", '--', '*.py', '*.js', '*.html', '*.yml', '*.json', ':(exclude)_archives', ':(exclude)apps/aide/docs_bundle.js')
    hits = [l for l in out.splitlines() if l and '_archives' not in l]
    c.ok(not hits, f'{len(hits)} source(s) still read labs/, first: {hits[0][:160] if hits else ""}', 'no source reads labs/')
    links = (root / 'frame' / 'settings' / 'admin_links.js').read_text(encoding='utf-8')
    c.ok("id: 'primitives'" not in links, '', 'the Administration card no longer links the primitives page')


@case('K231', 'The root-only mode of build_pages.py sends the root of the site to the V3 app (v3/frame/), and nothing else moves: a V2 deep address still answers, /v3/ is untouched, the workflow runs the mode ONCE after the two builds; the presentation switch replaces that root only when the site builds cleanly (SOG-0278, Q-0039)', 'K', static=True,
      rule='SOG-0278 / Q-0039 (the user, 13 Nov: « La racine renvoie vers /v3/ ; la V3 garde son adresse ; les pages V2 gardent les leurs »; the ergonomist: the narrowest form, the root goes straight to v3/frame/ where the app is, /v3/ is not touched): `build_pages.py --root-only _site --start v3/frame/` writes ONLY _site/index.html — a redirect page (meta refresh, a visible fallback link, the page\'s own script that keeps the query and the anchor, no third-party script or resource, relative address so the site may be served under a prefix, the CSP meta) — and erases nothing; a start that is not in the built site, or not a plain relative folder, is refused; .github/workflows/pages.yml runs it once, after the two builds, and keeps its triggers (since the alpha 8, 24 Dec 2026, the workflow also holds the LFS cache, the presentation site under /site/ with its root switch and the pointer guard, and the pages and id-token permissions sit on the deploy job: this case judges the root-only step and its place, not the other steps)')
def k231(c):
    import hashlib
    import tempfile
    script = c.root / 'tools' / 'build_pages.py'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        site = Path(td) / '_site'
        files = {'index.html': b'<html>the V2 home</html>', 'apps/pilot/mes_missions.html': b'<html>V2 deep page</html>', 'manifest.webmanifest': b'{}', 'sw.js': b'//sw',
                 'v3/index.html': b'<html>old menu</html>', 'v3/frame/index.html': b'<html>the V3 app</html>', 'v3/frame/manifest.webmanifest': b'{}'}
        for rel, body in files.items():
            (site / rel).parent.mkdir(parents=True, exist_ok=True)
            (site / rel).write_bytes(body)
        digest = lambda: {str(p.relative_to(site)).replace(os.sep, '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(site.rglob('*')) if p.is_file()}
        before = digest()
        run = lambda *a: subprocess.run([sys.executable, str(script), *a], capture_output=True, text=True, encoding='utf-8', cwd=td)
        r = run('--root-only', str(site), '--start', 'v3/frame/')
        c.ok(r.returncode == 0, ((r.stdout or '') + (r.stderr or ''))[-200:], 'the root mode runs')
        after = digest()
        changed = sorted(k for k in after if after[k] != before.get(k))
        c.eq(changed, ['index.html'], 'only the root index.html is written: every other file is byte for byte what it was, nothing added, nothing erased', what='changed')
        c.eq(sorted(set(before) - set(after)), [], 'nothing erased', what='erased')
        root = (site / 'index.html').read_text(encoding='utf-8')
        c.ok('http-equiv="refresh" content="0; url=v3/frame/"' in root and '<a href="v3/frame/">' in root, root[:300], 'the root sends to v3/frame/ (meta refresh) and shows a fallback link')
        c.ok('location.replace("v3/frame/" + location.search + location.hash)' in root, root[:400], 'the query and the anchor are kept')
        c.ok('Content-Security-Policy' in root, '', 'the page carries the CSP meta like every page of the site')
        body_wo_csp = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', root)
        c.ok(not re.search(r'<script[^>]*\ssrc=|<link|<img|<iframe|https?://', body_wo_csp), body_wo_csp[:300], 'no third-party script or resource, no absolute address (the site may be served under a prefix)')
        c.eq((site / 'apps/pilot/mes_missions.html').read_bytes(), files['apps/pilot/mes_missions.html'], 'a deep V2 address still answers, unchanged', what='V2 deep')
        c.eq((site / 'v3/index.html').read_bytes(), files['v3/index.html'], '/v3/ is untouched', what='v3 untouched')
        # refusals: a start the site does not hold, a path that leaves the site or is not relative
        for bad in ('v3/nowhere/', '../x/', '/etc/', 'v3/frame/../../x', 'a b', ''):
            r = run('--root-only', str(site), '--start', bad)
            c.ok(r.returncode != 0 and digest() == after, (bad, r.returncode, (r.stderr or '')[-120:]), f'a start {bad!r} is refused and nothing is written')
        r = run('--root-only', str(site))
        c.ok(r.returncode != 0 and digest() == after, (r.stderr or '')[-120:], 'the root mode without --start is refused')
    # the workflow: the root-only step runs ONCE, after the two builds; the triggers and the permissions are still declared (the other steps are judged by their own cases)
    wf = (c.root / '.github' / 'workflows' / 'pages.yml').read_text(encoding='utf-8')
    steps = re.findall(r'^      - (?:name|uses|id): (.*)$', wf, re.M)
    c.eq(wf.count('--root-only'), 1, 'the workflow runs the root mode once', what='root-only count')
    i2, i3, ir = wf.index('python v2/tools/build_pages.py _site'), wf.index('python v3/tools/build_pages.py _site/v3'), wf.index('python v3/tools/build_pages.py --root-only _site --start v3/frame/')
    c.ok(i2 < i3 < ir, [i2, i3, ir], 'the root step comes after the two builds (the V2 build empties its folder)')
    c.ok("branches: [develop, v3]" in wf and "cron: '25 4,10,16,22 * * *'" in wf and 'workflow_dispatch:' in wf and 'pages: write' in wf and 'id-token: write' in wf and 'contents: read' in wf,
         '', 'triggers and permissions are as they were')
    c.ok(not re.search(r'\brm\b|rmtree|--force|\bcurl\b|\bwget\b|secrets\.', wf), '', 'no deletion, download or secret in the workflow')
    c.ok(steps.count("Racine du site → l'appli V3 (SOG-0278)") == 1, steps, 'the step is named')


@case('I43', 'Data sync: a pass that would delete a file, or send more than twenty hand-changed files, asks first; « Send » / « Put back as in the repository »; « Throw everything away and take the repository » never deletes an untracked file', 'I', static=True,
      rule="SOG-0347 (Q-0058, the user, 16 Nov 2026): the launcher no longer sends by itself what deletes or what is massive: a pass that would carry a DELETION of a tracked file, or more than twenty files changed by hand, stops and asks (nothing committed, received or sent), with « Send » or « Put back as in the repository »; additions and modifications go on alone; the discard gesture puts the TRACKED files back as in the repository and never deletes or overwrites an untracked file; the answer comes from the workstation only")
def i43(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('data_sync')
    tmp = Path(tempfile.mkdtemp(prefix='sog-ask-'))

    def g(cwd, *a):
        r = subprocess.run(['git', '-C', str(cwd), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
        return r.returncode, (r.stdout + r.stderr).strip()

    def put(repo, rel, text):
        f = repo / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding='utf-8')

    def remote_has(rel):
        return g(tmp / 'remote.git', 'cat-file', '-e', f'main:{rel}')[0] == 0

    try:
        bare, a, b = tmp / 'remote.git', tmp / 'a', tmp / 'b'
        g(tmp, 'init', '-q', '--bare', '-b', 'main', str(bare))
        g(tmp, 'clone', '-q', str(bare), str(a))
        for k, val in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            g(a, 'config', k, val)
        for i in range(30):
            put(a, f'cr/ABC/f{i:02d}.json', json.dumps({'v': i}) + '\n')
        put(a, 'missions/m1.json', '{"m": 1}\n')
        put(a, 'missions/m2.json', '{"m": 2}\n')
        put(a, 'sia/base/us/zone.json', '{"z": 1}\n')
        put(a, 'notes.txt', 'outside the pool\n')
        g(a, 'add', '-A')
        g(a, 'commit', '-qm', 'one')
        g(a, 'push', '-q', '-u', 'origin', 'main')
        g(tmp, 'clone', '-q', str(bare), str(b))
        for k, val in (('user.name', 'pilote'), ('user.email', 'pilote@example.invalid')):
            g(b, 'config', k, val)

        # 1. additions and modifications go on alone (as today)
        put(b, 'missions/m1.json', '{"m": 1, "edited": true}\n')
        put(b, 'missions/m3.json', '{"m": 3}\n')
        r = D.run(str(b), 'ABC')
        c.ok(r['ok'] and r['pushed'] and r['committed'] == 2 and 'ask' not in r, json.dumps(r, ensure_ascii=False)[:300],
             'a modification and an addition are sent by the pass, no question')
        c.eq(D.status(str(b))['ask'], None, 'the status holds no question', what='status ask, clean')

        # 2. a DELETION stops the pass: nothing committed, received or sent; the file stays deleted on the workstation
        (b / 'missions' / 'm2.json').unlink()
        before = g(b, 'rev-parse', 'HEAD')[1]
        st = D.status(str(b))
        c.ok(st['ask'] and st['ask']['why'] == ['delete'] and st['ask']['deleted'] == ['missions/m2.json'], json.dumps(st['ask']), 'the status says what a background pass would ask')
        r = D.run(str(b), 'ABC')
        ask = r.get('ask') or {}
        c.ok(not r['ok'] and r.get('code') == 'ask' and not r['pushed'] and r['committed'] == 0 and ask.get('deleted') == ['missions/m2.json']
             and 'attend votre réponse' in r['message'], json.dumps(r, ensure_ascii=False)[:400], 'a pass that would delete a tracked file asks and says which one')
        c.ok(g(b, 'rev-parse', 'HEAD')[1] == before and remote_has('missions/m2.json') and not (b / 'missions' / 'm2.json').exists(), '',
             'nothing committed, nothing sent, the workstation left as the user made it')
        u = D.update(str(b), 'ABC')
        c.ok(u['committed'] == 0 and u.get('ask') and 'demande' in u['message'] and g(b, 'rev-parse', 'HEAD')[1] == before, json.dumps(u, ensure_ascii=False)[:300],
             'the pass of the launcher’s start commits no deletion either, and says it')
        # a stale answer (the list has changed since the user saw it) asks again
        stale = {'choice': 'send', 'ask': ask['fingerprint']}
        put(b, 'missions/m4.json', '{"m": 4}\n')
        r = D.run(str(b), 'ABC', decision=stale)
        c.ok(r.get('code') == 'ask' and r['ask']['stale'] and not r['pushed'] and remote_has('missions/m2.json'), json.dumps(r, ensure_ascii=False)[:300],
             'an answer given for another list asks again (stale), nothing sent')
        (b / 'missions' / 'm4.json').unlink()   # the list is the same as the one the user saw
        r = D.run(str(b), 'ABC')
        c.eq(r['ask']['fingerprint'], ask['fingerprint'], 'the same list, the same fingerprint', what='fingerprint')
        r = D.run(str(b), 'ABC', decision={'choice': 'maybe', 'ask': ask['fingerprint']})
        c.ok(r.get('code') == 'ask', '', 'an unknown answer is not an answer')

        # 3. « Put back as in the repository »: the deleted file returns, the modified one is as it was, an untracked file stays and is not sent
        put(b, 'missions/m1.json', '{"m": 1, "edited again": true}\n')
        put(b, 'missions/new_by_hand.json', '{"new": 1}\n')
        r = D.run(str(b), 'ABC')
        fp = r['ask']['fingerprint']
        c.ok(r['ask']['deletedTotal'] == 1 and r['ask']['changedTotal'] == 3, json.dumps(r['ask']), 'the list: one deletion, three files')
        r = D.run(str(b), 'ABC', decision={'choice': 'restore', 'ask': fp})
        c.ok(r['ok'] and r['pushed'] and r['committed'] == 0 and r['restored'] == 2 and r['left'] == 1 and 'Remis comme dans le dépôt' in r['message'], json.dumps(r, ensure_ascii=False)[:400],
             'put back: two tracked files restored, one new file left, nothing committed')
        c.eq([(b / 'missions' / 'm2.json').read_text(encoding='utf-8'), (b / 'missions' / 'm1.json').read_text(encoding='utf-8'), (b / 'missions' / 'new_by_hand.json').exists()],
             ['{"m": 2}\n', '{"m": 1, "edited": true}\n', True], 'the deleted file is back, the changed one as the repository has it, the untracked one is never removed', what='put back')
        c.ok(not remote_has('missions/new_by_hand.json') and remote_has('missions/m2.json'), '', 'the new file was not sent, the deleted one is still on the remote')
        refs = g(b, 'for-each-ref', '--format=%(refname)', 'refs/sog/avant-remise-*')[1].split()
        saved = g(b, 'show', f'{refs[0]}:missions/m1.json') if refs else (1, '')
        c.ok(len(refs) == 1 and r.get('ref') == refs[0] and saved == (0, '{"m": 1, "edited again": true}') and refs[0] in r['message'] and g(b, 'stash', 'list')[1] == '',
             json.dumps([refs, saved, r.get('ref')]), 'what « Put back » throws away is kept first, in refs/sog/avant-remise-<date> (the stash stack untouched), and the answer says so')
        (b / 'missions' / 'new_by_hand.json').unlink()

        # 4. « Send »: the deletion goes, on the user's word, for the list he saw
        (b / 'missions' / 'm2.json').unlink()
        fp = D.run(str(b), 'ABC')['ask']['fingerprint']
        r = D.run(str(b), 'ABC', decision={'choice': 'send', 'ask': fp})
        c.ok(r['ok'] and r['pushed'] and r['committed'] == 1 and r['sentAfterAsk'] == 1 and not remote_has('missions/m2.json'), json.dumps(r, ensure_ascii=False)[:300],
             'sent on the user’s word: the deletion reaches the remote')

        # 5. more than twenty hand-changed files ask, twenty go alone; the asked list is the pool files only
        for i in range(20):
            put(b, f'cr/ABC/f{i:02d}.json', json.dumps({'v': i, 'hand': 1}) + '\n')
        r = D.run(str(b), 'ABC')
        c.ok(r['ok'] and r['pushed'] and r['committed'] == 20, json.dumps(r, ensure_ascii=False)[:200], 'twenty changed files go alone')
        for i in range(21):
            put(b, f'cr/ABC/f{i:02d}.json', json.dumps({'v': i, 'hand': 2}) + '\n')
        r = D.run(str(b), 'ABC')
        c.ok(r.get('code') == 'ask' and r['ask']['why'] == ['many'] and r['ask']['changedTotal'] == 21 and r['ask']['limit'] == 20 and not r['pushed'], json.dumps(r['ask']),
             'twenty-one changed files stop the pass and ask')
        seen = r['ask']['fingerprint']
        put(b, 'cr/ABC/f00.json', json.dumps({'v': 0, 'hand': 3, 'longer': 'x' * 50}) + '\n')   # the SAME file, modified again after the user saw the list
        r = D.run(str(b), 'ABC', decision={'choice': 'send', 'ask': seen})
        c.ok(r.get('code') == 'ask' and r['ask']['stale'] and r['ask']['fingerprint'] != seen and not r['pushed'], json.dumps(r.get('ask'))[:200],
             'the same file modified again changes the fingerprint: the answer is stale, nothing sent')
        r = D.run(str(b), 'ABC', decision={'choice': 'send', 'ask': r['ask']['fingerprint']})
        c.ok(r['ok'] and r['pushed'] and r['committed'] == 21, json.dumps(r, ensure_ascii=False)[:200], 'sent on the user’s word')
        # sia/base: without the gesture it stays on the workstation (as before), with the build’s own pass it is out of the question
        for i in range(25):
            put(b, f'sia/base/us/z{i}.json', '{"z": 1}\n')
        (b / 'sia' / 'base' / 'us' / 'zone.json').unlink()
        r = D.run(str(b), 'ABC')
        c.ok(r['ok'] and r['held'] == 26 and 'ask' not in r, json.dumps(r, ensure_ascii=False)[:200], 'a background pass keeps sia/base on the workstation: no question about it')
        r = D.run(str(b), 'ABC', gesture=True, build=True)
        c.ok(r['ok'] and r['pushed'] and r['committed'] == 26 and 'ask' not in r, json.dumps(r, ensure_ascii=False)[:200], 'the build’s own pass publishes its base, no question')

        # 6. « Throw everything away and take the repository »
        a_files = {'cr/ABC/f25.json': json.dumps({'v': 5, 'a': 1}) + '\n'}
        put(a, 'cr/ABC/f25.json', a_files['cr/ABC/f25.json'])
        put(a, 'cr/ABC/from_a.json', '{"a": 1}\n')
        g(a, 'add', '-A')
        g(a, 'commit', '-qm', 'another pilot')
        g(a, 'pull', '-q', '--no-rebase', 'origin', 'main')
        g(a, 'push', '-q', 'origin', 'main')
        put(b, 'cr/ABC/f06.json', '{"mine": 1}\n')                 # tracked, changed
        (b / 'cr' / 'ABC' / 'f07.json').unlink()                    # tracked, deleted
        put(b, 'notes.txt', 'changed outside the pool\n')           # tracked outside the pool
        put(b, 'cr/ABC/untracked_mine.json', '{"u": 1}\n')          # never tracked: never touched
        put(b, 'atelier/vac.txt', 'my workshop\n')
        put(b, 'cr/ABC/from_a.json', 'MY OWN FILE, same name as one the repository brings\n')   # untracked, in the way
        plan = D.discard_plan(str(b))
        c.ok(not plan['ok'] and plan['blocked'] == ['cr/ABC/from_a.json'] and 'écrasés' in plan['message'], json.dumps(plan, ensure_ascii=False)[:400],
             'an untracked file the repository would overwrite refuses the gesture, nothing changed')
        r = D.discard_apply(str(b), plan['fingerprint'])
        c.ok(not r['ok'] and (b / 'cr' / 'ABC' / 'from_a.json').read_text(encoding='utf-8').startswith('MY OWN') and not (b / 'cr' / 'ABC' / 'f07.json').exists(), '',
             'refused: the untracked file is intact, the tracked changes are still there')
        (b / 'cr' / 'ABC' / 'from_a.json').rename(b / 'cr' / 'ABC' / 'from_a_mine.json')
        plan = D.discard_plan(str(b))
        c.ok(plan['ok'] and plan['lostTotal'] == 3 and sorted(plan['lost']) == ['cr/ABC/f06.json', 'cr/ABC/f07.json', 'notes.txt'] and plan['kept'] >= 3,
             json.dumps(plan, ensure_ascii=False)[:400], 'the plan lists the tracked files that would be lost, and counts the untracked ones that stay')
        put(b, 'cr/ABC/f06.json', '{"mine": 1, "and more": 2}\n')       # the same file modified again after the plan
        r = D.discard_apply(str(b), plan['fingerprint'])
        c.ok(not r['ok'] and r.get('stale') and (b / 'cr' / 'ABC' / 'f06.json').exists(), '', 'a file modified again after the plan makes the confirmation stale: nothing thrown away')
        put(b, 'cr/ABC/f06.json', '{"mine": 1}\n')
        plan = D.discard_plan(str(b))
        r = D.discard_apply(str(b), 'not-the-list')
        c.ok(not r['ok'] and r.get('stale') and (b / 'cr' / 'ABC' / 'f06.json').read_text(encoding='utf-8') == '{"mine": 1}\n', '', 'a wrong confirmation throws nothing')
        r = D.discard_apply(str(b), plan['fingerprint'])
        c.ok(r['ok'] and r['discarded'] == 3 and r['ref'].startswith('refs/sog/avant-reprise-'), json.dumps(r, ensure_ascii=False)[:400], 'the gesture runs on the list the user saw')
        c.eq(g(b, 'rev-parse', 'HEAD')[1], g(b, 'rev-parse', 'origin/main')[1], 'the branch is the repository’s', what='head')
        c.eq([(b / 'cr' / 'ABC' / 'f25.json').read_text(encoding='utf-8'), (b / 'cr' / 'ABC' / 'f07.json').exists(), (b / 'notes.txt').read_text(encoding='utf-8')],
             [a_files['cr/ABC/f25.json'], True, 'outside the pool\n'], 'the tracked files are the repository’s (the other pilot’s change is there, the deleted file is back)', what='tracked')
        c.eq([(b / 'cr' / 'ABC' / 'untracked_mine.json').read_text(encoding='utf-8'), (b / 'atelier' / 'vac.txt').read_text(encoding='utf-8'),
              (b / 'cr' / 'ABC' / 'from_a_mine.json').exists()], ['{"u": 1}\n', 'my workshop\n', True], 'the untracked files are never deleted or touched', what='untracked')
        saved = g(b, 'show', f'{r["ref"]}:cr/ABC/f06.json')
        c.ok(saved[0] == 0 and saved[1] == '{"mine": 1}', saved, 'nothing is lost for good: the state before is kept in refs/sog/avant-reprise-<date>')
        c.eq(g(b, 'stash', 'list')[1], '', 'the stack of stashes (shared with the other sessions) is not touched', what='stash list')
        c.eq(D.status(str(b))['ask'], None, 'afterwards nothing is asked', what='status after')
        # an untracked file that is a COMPONENT of a path the repository brings (« cr/zz » a file, the repository wants « cr/zz/b.json ») would be replaced by a folder
        put(b, 'cr/zz', 'my own file, named like a folder of the repository\n')
        put(a, 'cr/zz/b.json', '{"b": 1}\n')
        g(a, 'add', '-A')
        g(a, 'commit', '-qm', 'a folder where the workstation has a file')
        g(a, 'pull', '-q', '--no-rebase', 'origin', 'main')
        g(a, 'push', '-q', 'origin', 'main')
        plan = D.discard_plan(str(b))
        c.ok(not plan['ok'] and plan['blocked'] == ['cr/zz/b.json'], json.dumps(plan, ensure_ascii=False)[:300], 'a file in the way as a COMPONENT of the path refuses the gesture (every prefix is tested)')
        r = D.discard_apply(str(b), plan['fingerprint'])
        c.ok(not r['ok'] and (b / 'cr' / 'zz').is_file() and (b / 'cr' / 'zz').read_text(encoding='utf-8').startswith('my own'), '', 'refused: the file is intact, not replaced by a folder')
        # a deleted file the user wants gone: the answer is « Send », not the gesture; a workstation without a remote has nothing to take up
        c.ok(not D.discard_plan(str(tmp / 'nowhere'))['ok'], '', 'not a repository: nothing to take up')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # the launcher: the answer to a question comes from the workstation only; the gesture too; the build's pass is out of the question
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    post = src[src.index("def _post_sync(self, path, body):"):src.index("@route('POST', '/__setup/aircraft-db'")]
    c.ok("decision = a.get('decision') if isinstance(a, dict) and not (self._lan() or self._relay()) else None" in post and 'sync_gesture(a), decision)' in post, '',
         'POST /__setup/sync takes an answer only from the workstation itself (never a paired device nor the relay)')
    c.ok("'deleted', 'changed', 'fingerprint'" in post, '', 'a paired device is told the figures of the question, never the paths')
    for verb in ("@route('GET', '/__setup/sync-discard', public='poste')", "@route('POST', '/__setup/sync-discard', public='poste')"):
        i = src.index(verb)
        c.ok('self._lan()' in src[i:i + 400] and 'self._allowed()' in src[i:i + 400], verb, 'the gesture is refused to a paired device: ' + verb)
    c.ok("data_sync.run(DATA, str(author or '').upper(), '', True, None, True)" in src, '', 'the build’s publication is out of the question')


# the standard modules the launcher's tools call as « name.something »: a name of this list that a file uses must be bound in that file
_STD_NAMES = ('time', 'os', 'sys', 're', 'json', 'math', 'datetime', 'shutil', 'subprocess', 'zipfile', 'io', 'csv', 'hashlib', 'base64', 'tempfile', 'threading', 'socket', 'ssl',
              'glob', 'itertools', 'collections', 'functools', 'urllib', 'zlib', 'gzip', 'html', 'struct', 'uuid', 'random', 'traceback', 'logging')


def _unbound_std(path):
    """The standard-module names a Python file reads as « name.attr » without ever binding them (no import, no assignment, no argument): [(name, line)]."""
    import ast
    tree = ast.parse(path.read_text(encoding='utf-8'), str(path))
    bound, used = set(), {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            bound |= {(a.asname or a.name).split('.')[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            bound |= {a.asname or a.name for a in n.names}
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            bound.add(n.id)
        elif isinstance(n, ast.arg):
            bound.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(n.name)
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and isinstance(n.value.ctx, ast.Load) and n.value.id in _STD_NAMES:
            used.setdefault(n.value.id, n.lineno)
    return sorted((k, v) for k, v in used.items() if k not in bound)


@case('I44', 'Launcher tools: a standard module is never called without being imported', 'I', static=True,
      rule='SOG-0368, the user\'s real taking of Iceland on 16 Nov: « name \'time\' is not defined » — the pause between two requests called time.sleep in a file that never imported time; the cases replaced the pause, so only the real network met it')
def i44(c):
    bad = []
    for p in sorted((c.root / 'tools').rglob('*.py')):
        try:
            for name, line in _unbound_std(p):
                bad.append(f'{p.relative_to(c.root).as_posix()}:{line} {name}')
        except SyntaxError as e:
            bad.append(f'{p.relative_to(c.root).as_posix()}: does not parse ({e.msg})')
    c.eq(bad, [], 'no tool of the launcher calls a standard module it did not import', what='unbound standard names')


@case('I45', 'Launcher: the kept memory of the fingerprints of data/ (data/local/frame_tree.json) is written whole and read back as an untrusted input — any defect is a cold start, nothing is half taken (SOG-0400)', 'I', static=True,
      rule='SOG-0400 (the ergonomist, 17 Nov 2026: the file is read again as an unsafe input, bounded size, shape checked, every defect = cold start; it stays in the local folder, never served or synchronised): tools/tree_memo.py')
def i45(c):
    import importlib
    import json
    import os
    import sys
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    M = importlib.import_module('tree_memo')
    sha = 'a' * 40
    with tempfile.TemporaryDirectory() as data:
        memo = {'proc/g0/f1.json': ((120, 1700000000000000000), sha), 'airline/settings.json': ((9, 5), 'b' * 40)}
        c.ok(M.save(data, memo), '', 'the memory is written')
        c.eq(M.load(data), memo, 'what was written is read back, entry for entry', what='round trip')
        p = M.path_of(data)
        c.ok(os.path.dirname(p) == os.path.join(data, 'local'), p, 'the file is in the local folder of the workstation (outside the tree given to the page)')
        c.eq([f for f in os.listdir(os.path.dirname(p)) if f.endswith('.tmp')], [], 'no temporary file is left behind', what='temp')

        def put(doc):
            with open(p, 'w', encoding='utf-8') as f:
                f.write(doc if isinstance(doc, str) else json.dumps(doc))
        good = {'v': 1, 'files': {'a/b.json': [1, 2, sha]}}
        hostile = {
            'not JSON': '{nope',
            'a list': [],
            'another version': {**good, 'v': 2},
            'files is a list': {'v': 1, 'files': []},
            'a parent path': {'v': 1, 'files': {'../x.json': [1, 2, sha]}},
            'an absolute path': {'v': 1, 'files': {'/x.json': [1, 2, sha]}},
            'a backslash': {'v': 1, 'files': {'a' + chr(92) + 'b.json': [1, 2, sha]}},
            'a control character': {'v': 1, 'files': {'a\u0000b.json': [1, 2, sha]}},
            'an empty path': {'v': 1, 'files': {'': [1, 2, sha]}},
            'a long path': {'v': 1, 'files': {'a' * 700: [1, 2, sha]}},
            'a short list': {'v': 1, 'files': {'a.json': [1, 2]}},
            'a negative size': {'v': 1, 'files': {'a.json': [-1, 2, sha]}},
            'a boolean as a number': {'v': 1, 'files': {'a.json': [True, 2, sha]}},
            'a text as a number': {'v': 1, 'files': {'a.json': ['1', 2, sha]}},
            'a fingerprint that is not 40 hex': {'v': 1, 'files': {'a.json': [1, 2, 'xyz']}},
            'forty hex and a line feed': {'v': 1, 'files': {'a.json': [1, 2, sha + chr(10)]}},
            'an upper-case fingerprint': {'v': 1, 'files': {'a.json': [1, 2, 'A' * 40]}},
            'one bad entry among good ones': {'v': 1, 'files': {'a.json': [1, 2, sha], 'b.json': [1, 2, 'bad']}},
        }
        put(good)
        c.eq(M.load(data), {'a/b.json': ((1, 2), sha)}, 'control: a well-formed file is taken', what='control')
        bad = [k for k, doc in hostile.items() if (put(doc), M.load(data))[1] != {}]
        c.eq(bad, [], 'every defect is a cold start (an empty memory): nothing of a hostile file is half taken', what='hostile files')
        for depth in (100000, 400000):
            with open(p, 'wb') as f:
                f.write(b'[' * depth + b']' * depth)   # a deeply nested file: RecursionError, not a ValueError
            try:
                got = M.load(data)
            except BaseException as e:   # the launcher must start whatever the file holds
                got = f'raised {type(e).__name__}'
            c.eq(got, {}, f'a file nested {depth} levels deep is unreadable: a cold start, never an exception', what='nested')
        with open(p, 'wb') as f:
            f.write(b'x' * (M.MAX_BYTES + 10))
        c.eq(M.load(data), {}, 'a file over the size bound is not even read', what='oversize')
        os.remove(p)
        c.eq(M.load(data), {}, 'no file: a cold start', what='absent')
        # the local folder is a link or a junction: nothing is read through it, nothing is written through it
        with tempfile.TemporaryDirectory() as elsewhere, tempfile.TemporaryDirectory() as data2:
            M.save(data2, memo)
            os.replace(M.path_of(data2), os.path.join(elsewhere, 'frame_tree.json'))   # a valid memory, elsewhere
            os.rmdir(os.path.join(data2, 'local'))
            made = False
            try:
                os.symlink(elsewhere, os.path.join(data2, 'local'), target_is_directory=True)
                made = True
            except (OSError, NotImplementedError):
                try:   # Windows without the symlink right: a junction needs none
                    import subprocess
                    made = subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(data2, 'local'), elsewhere], capture_output=True).returncode == 0
                except OSError:
                    made = False
            if not made:
                c.ok(True, '', 'no link or junction can be made on this machine: the check of the local folder is not played here')
            else:
                c.eq(M.load(data2), {}, 'a local folder that is a link or a junction: the memory behind it is not read', what='link read')
                c.eq(M.save(data2, memo), False, 'nor written through: save refuses', what='link write')
                c.eq(sorted(os.listdir(elsewhere)), ['frame_tree.json'], 'nothing was written outside data/ (no temporary file, no new file)', what='outside')
        c.eq(M.load(os.path.join(data, 'nowhere')), {}, 'no folder: a cold start', what='no folder')
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok('tree_memo.load(DATA)' in src and 'tree_memo.save(DATA' in src and "^(local|weather)(/|$)" in src, '', 'the launcher reads the memory at its start, writes it, and keeps local/ out of the tree it gives to the page')


@case('I46', 'World weather tool (SOG-0429): each forecast time is kept in a work folder as soon as it is read; a second build of the same run reads them back (as an untrusted input) and says so; a new run removes the old folder; nothing foreign is touched', 'I', static=True,
      rule='SOG-0429 (the user, 17 Nov 2026: leaving the page during a GFS rebuild loses what was downloaded): tools/build_world_weather.py held the 25 steps in memory and wrote everything at the end — an interruption lost up to two minutes of downloads; --work keeps each step when it is read (run-<run>-<step>/), the next build of the same run takes what is there, validated (size, schema, instant, exact variables, numbers only)')
def i46(c):
    import contextlib
    import importlib
    import io
    import json
    import os
    import sys
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    B = importlib.import_module('build_world_weather')
    G = importlib.import_module('grib2_lite')
    kept = (G.messages, B.get, B.time.sleep)

    def plausible(f):
        return 101300.0 if f in ('prmsl', 'psfc') else 0.0001 if f == 'prate' else 20000.0 if f == 'vis' else 283.15 if f == 't2' or (f[0] == 't' and f[1:].isdigit()) else 5.0

    def fake_messages(buf):
        return [{'category': k[0], 'number': k[1], 'surface': k[2], 'level': k[3], 'scan': 0x40, 'lat1': -80.0, 'lon1': 0.0, 'dj': 1.0, 'di': 1.0, 'ni': 360, 'nj': 161,
                 'values': [plausible(f)] * (360 * 161)} for k, f in B.FIELDS.items()]
    calls = {'n': 0, 'fail_at': 0}

    def fake_get(addr, timeout=120):
        calls['n'] += 1
        if calls['fail_at'] and calls['n'] == calls['fail_at']:
            raise RuntimeError('the network went away')
        return b'GRIB0000'
    try:
        G.messages, B.get, B.time.sleep = fake_messages, fake_get, (lambda s: None)
        now = 1_800_000_000
        run = now // 21600 * 21600
        times = [now // 10800 * 10800 + 10800 * k for k in range(4)]
        n = len(range(-B.TOP, B.TOP + 1, 5)) * len(range(-180, 180, 5))
        with tempfile.TemporaryDirectory() as td:
            work = B.work_dir(td, run, 5)
            c.eq(os.path.basename(work), f'run-{run}-5', 'the work folder is named by the run and the step', what='name')
            calls.update(n=0, fail_at=3)   # the third request fails: the network goes away
            try:
                B.read(5, now, run, times, work)
                c.ok(False, '', 'the interrupted build raised')
            except RuntimeError:
                pass
            c.eq(len([f for f in os.listdir(work) if f.endswith('.json')]), 4, 'two forecast times (a file and its altitude file each) are kept after the interruption: nothing lost but the one being read', what='kept files')
            c.eq([f for f in os.listdir(work) if f.endswith('.tmp')], [], 'no half-written file', what='no temp')
            calls.update(n=0, fail_at=0)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                idx, steps = B.read(5, now, run, times, work)
            lines = out.getvalue().split(chr(10))
            c.eq((len(steps), calls['n'], '@reprise 2/4' in lines), (4, 2, True), 'the second build reads two back, asks the NOAA for the two missing only, and says it (the line the launcher reads)', what='resume')
            calls['n'] = 0
            with contextlib.redirect_stdout(io.StringIO()):
                B.read(5, now, run, times, work)
            c.eq(calls['n'], 0, 'all kept: no request at all', what='all kept')
            # what is read back is an untrusted input: any defect = that time is read again
            first = os.path.join(work, B.name(times[0]))
            good = B.load_step(work, times[0], n)
            c.ok(good is not None, '', 'control: a good kept time is taken')
            variants = {
                'not JSON': b'{no',
                'nested 300 000 levels': b'[' * 300000 + b']' * 300000,
                'another instant': json.dumps({'schema': 1, 'time': 5, 'vars': {}}).encode(),
                'text values': json.dumps({'schema': 1, 'time': times[0], 'vars': {k: ['x'] * n for k in B.UNITS}}).encode(),
                'short lists': json.dumps({'schema': 1, 'time': times[0], 'vars': {k: [1] * 3 for k in B.UNITS}}).encode(),
                'booleans': json.dumps({'schema': 1, 'time': times[0], 'vars': {k: [True] * n for k in B.UNITS}}).encode(),
                'one variable more': json.dumps({'schema': 1, 'time': times[0], 'vars': {**{k: [1] * n for k in B.UNITS}, 'evil': [1] * n}}).encode(),
                'an absurd value (1e11 hPa)': json.dumps({**good[0], 'vars': {**good[0]['vars'], 'p': [1e11] + good[0]['vars']['p'][1:]}}).encode(),
                'an absurd altitude value (wind 9999 kt at 300 hPa)': json.dumps({**good[1], 'vars': {**good[1]['vars'], 'ws300': [9999] + good[1]['vars']['ws300'][1:]}}).encode(),
                'over the size bound': b'x' * (B.MAX_STEP_FILE + 5),
            }
            bad = []
            goodbytes = {}
            for alt in (False, True):
                with open(os.path.join(work, B.name(times[0], alt)), 'rb') as f:
                    goodbytes[alt] = f.read()
            for label, data in variants.items():
                alt = 'altitude' in label
                path = os.path.join(work, B.name(times[0], alt))
                with open(path, 'wb') as f:
                    f.write(data)
                if B.load_step(work, times[0], n) is not None:
                    bad.append(label)
                with open(path, 'wb') as f:
                    f.write(goodbytes[alt])      # the good file back for the next variant
            c.ok(B.load_step(work, times[0], n) is not None, '', 'control after the variants: the good time is still taken')
            c.eq(bad, [], 'every defect of a kept file is a time read again, never taken', what='hostile')
            # the run changes: the old folder goes, another name is never touched
            with open(os.path.join(td, 'notmine.txt'), 'w') as f:
                f.write('x')
            os.makedirs(os.path.join(td, 'other_dir'))
            B.work_dir(td, run + 21600, 5)
            c.eq(sorted(os.listdir(td)), ['notmine.txt', 'other_dir', f'run-{run + 21600}-5'], 'a new run removes the old work folder and touches nothing else', what='new run')
            c.eq(B.work_dir('', run, 5), None, 'without --work nothing is kept: the build goes on without a resume', what='no work')
    finally:
        G.messages, B.get, B.time.sleep = kept


@case('I47', 'World weather job (SOG-0429): the work folder is kept under data/local/ (never served), an interruption keeps what was read and status says it, the next build says what it took back, publishing removes it, old temporary folders are not left; through a link nothing is written', 'I', static=True,
      rule='SOG-0429: tools/regen/weather.py passes --work data/local/weather_work to the tool, reads « @reprise k/n » (logged at once as « reprise : k échéances sur n déjà là », result `resumed`/`of`), reports `partial` in status (names only), removes the kept folder once the publication is in place and the `.world-*` folders an abrupt stop left; a data/local that is a link is not used')
def i47(c):
    import importlib
    import json
    import os
    import subprocess
    import sys
    import tempfile
    import time
    sys.path.insert(0, str(c.root / 'tools'))
    RJ = importlib.import_module('regen_jobs')
    if ('weather', 'world') not in RJ.REGISTRY:
        RJ.load_verbs()
    fn, check = RJ.REGISTRY[('weather', 'world')]
    fake = (
        'import json, os, sys\n'
        'out = sys.argv[1]\n'
        'here = os.path.dirname(os.path.abspath(__file__))\n'
        'mode = open(os.path.join(here, "mode.txt")).read().strip()\n'
        'open(os.path.join(here, "args.txt"), "w").write(" ".join(sys.argv[2:]))\n'
        'work = sys.argv[sys.argv.index("--work") + 1] if "--work" in sys.argv else ""\n'
        'names = ["2027-01-15T%02d.json" % (8 + 3 * k) for k in range(3)]\n'
        'folder = os.path.join(work, "run-1799990000-5") if work else ""\n'
        'if mode == "interrupt":\n'
        '    os.makedirs(folder, exist_ok=True)\n'
        '    for n in names[:2]:\n'
        '        for x in (n, n.replace(".json", "-alt.json")): open(os.path.join(folder, x), "w").write("{}")\n'
        '    print("@etape 1/3", flush=True); print("@etape 2/3", flush=True); sys.exit(3)\n'
        'if mode == "resume" and folder and os.path.isdir(folder):\n'
        '    print("@reprise %d/3" % (len(os.listdir(folder)) // 2), flush=True)\n'
        'os.makedirs(out)\n'
        'for n in names + [x.replace(".json", "-alt.json") for x in names]: open(os.path.join(out, n), "w").write("{}")\n'
        'idx = {"schema": 1, "model": "gfs", "run": 1_799_990_000, "built": 1_700_000_000, "step": 5, "times": [1_800_000_000 + 10800 * k for k in range(3)], "files": names, "altFiles": [x.replace(".json", "-alt.json") for x in names]}\n'
        'json.dump(idx, open(os.path.join(out, "index.json"), "w"))\n'
        'for k in range(3): print("@etape %d/3" % (k + 1), flush=True)\n')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = os.path.join(td, 'data')
        os.makedirs(os.path.join(data, 'weather'))
        script = os.path.join(td, 'fake_world.py')
        with open(script, 'w', encoding='utf-8') as f:
            f.write(fake)
        # the fake publishes the run of 15 Jan 2027: the job's clock stands a day later, so that the copy is OLD and a build goes (weather on demand: a build
        # starts only when an edition newer than the copy exists, else `kept` and the tool is not run: the real date would make the link checks below play nothing)
        ctx = {'data': data, 'script': script, 'weather_clock': lambda: 1_800_100_000}
        jobs = []

        def run(mode, **a):
            with open(os.path.join(td, 'mode.txt'), 'w') as f:
                f.write(mode)
            jobs.append(RJ.Job('weather', 'world', {}))
            return fn(jobs[-1], check(a), ctx)
        old, recent = os.path.join(data, 'weather', '.world-old'), os.path.join(data, 'weather', '.world-recent')
        os.makedirs(old)
        os.makedirs(recent)
        os.utime(old, (time.time() - 3600, time.time() - 3600))
        r = run('interrupt')
        args = open(os.path.join(td, 'args.txt')).read()
        c.eq((r['ok'], r['reason']), (False, 'failed'), 'the tool is interrupted: the job fails, as before', what='interrupted')
        c.ok(args.endswith(os.path.join('local', 'weather_work').replace(chr(92), '/')) or args.split()[-1].replace(chr(92), '/').endswith('data/local/weather_work'), args, 'the job gives the tool a work folder under data/local/ (never served, never synchronised)')
        c.eq((os.path.exists(old), os.path.exists(recent)), (False, True), 'a temporary folder an abrupt stop left is not left behind; one that is being used (recent) is not touched', what='stale temp')
        r = run('interrupt', action='status')
        c.eq(r.get('partial'), {'run': 1799990000, 'have': 2, 'of': 25}, 'status says what the interruption kept: two forecast times (names only, nothing opened)', what='partial')
        r = run('resume')
        c.eq((r['ok'], r.get('resumed'), r.get('of'), r['kept']), (True, 2, 3, False), 'the next build says what it took back (resumed 2 of 3) and does not call it a reused publication', what='resumed')
        c.ok(any('reprise : 2' in x for x in jobs[-1].view()['log']), str(jobs[-1].view()['log']), 'the job logs the resume line at once (the page shows it while the build runs)')
        c.eq(os.path.exists(os.path.join(data, 'local', 'weather_work')), False, 'once published, the kept folder is removed', what='cleaned')
        c.eq(run('ok', action='status').get('partial'), None, 'status has nothing kept any more', what='no partial')
        # a data/local that is a link: the job does not use it
        with tempfile.TemporaryDirectory() as elsewhere:
            os.makedirs(os.path.join(data, 'local'), exist_ok=True)
            # a real start now notes its take in data/local/weather_auto.json (weather on demand, 24 Dec 2026): the file the job itself made goes
            # before the folder does (nothing else is there: the work folder was removed once published)
            if os.path.exists(os.path.join(data, 'local', 'weather_auto.json')):
                os.remove(os.path.join(data, 'local', 'weather_auto.json'))
            os.rmdir(os.path.join(data, 'local'))
            made = False
            try:
                os.symlink(elsewhere, os.path.join(data, 'local'), target_is_directory=True)
                made = True
            except (OSError, NotImplementedError):
                try:
                    made = subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(data, 'local'), elsewhere], capture_output=True).returncode == 0
                except OSError:
                    made = False
            if not made:
                c.ok(True, '', 'no link or junction can be made here: that check is not played')
            else:
                run('interrupt')
                c.eq(['--work' in open(os.path.join(td, 'args.txt')).read(), os.listdir(elsewhere)], [False, []], 'a data/local that is a link or a junction: no work folder is given, nothing is written through it', what='link')
        # the kept folder itself (data/local/weather_work) is a link or a junction: not used, and nothing behind it is read, written or removed
        with tempfile.TemporaryDirectory() as behind:
            os.makedirs(os.path.join(behind, 'run-1799990000-5'))
            with open(os.path.join(behind, 'run-1799990000-5', '2027-01-15T08.json'), 'w') as f:
                f.write('{}')
            if os.path.lexists(os.path.join(data, 'local')):
                try:
                    os.unlink(os.path.join(data, 'local'))
                except OSError:
                    os.rmdir(os.path.join(data, 'local'))
            os.makedirs(os.path.join(data, 'local'))
            made = False
            try:
                os.symlink(behind, os.path.join(data, 'local', 'weather_work'), target_is_directory=True)
                made = True
            except (OSError, NotImplementedError):
                try:
                    made = subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(data, 'local', 'weather_work'), behind], capture_output=True).returncode == 0
                except OSError:
                    made = False
            if made:
                st = run('interrupt', action='status')
                run('interrupt')
                c.eq(['--work' in open(os.path.join(td, 'args.txt')).read(), st.get('partial'), sorted(os.listdir(os.path.join(behind, 'run-1799990000-5')))], [False, None, ['2027-01-15T08.json']],
                     'a kept folder that is a link or a junction: not given to the tool, not counted by status, nothing behind it written or removed', what='kept link')


@case('I50', 'Launcher (SOG-0430 A2): `Document-Policy: js-profiling` on the HTML pages it serves and nowhere else — no script, stylesheet, JSON or file of data/ —, and the page of the frame says so with <meta name="sog-js-profiling">, so that a page served without the header never tries the profiler', 'I', static=True,
      rule="SOG-0430 A2 (Security review, 17 Nov 2026): the browser's JS Self-Profiling needs the header on the DOCUMENT; it only describes the code of the same origin and opens no other door; the header goes on HTML documents only (never on a script, a data file, a JSON answer, a page with its own strict policy). The same answer carries the meta: a copy of the service worker keeps both, an old copy has neither, and the page then does not even try (the browser would write an error in the console)")
def i50(c):
    import os
    import shutil
    import socket
    import subprocess
    import sys
    import tempfile
    import time
    import urllib.request
    td = tempfile.mkdtemp(prefix='sog0430h-')
    open(os.path.join(td, 'data_tree.js'), 'w').write('window.DATA_TREE = {}\n')
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    lp = subprocess.Popen([sys.executable, str(c.root / 'tools' / 'launch.py'), '--port', str(port), '--no-browser', '--no-sim', '--data', td], cwd=str(c.root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f'http://127.0.0.1:{port}'
    got = {}

    def get(path):
        try:
            with urllib.request.urlopen(urllib.request.Request(base + path, headers={'X-SOG-Setup': '1'}), timeout=5) as r:
                return r.headers.get('Document-Policy'), r.read(60000).decode('utf-8', 'replace')
        except Exception as e:
            return f'ERR {getattr(e, "code", e)}', ''
    try:
        for _ in range(100):
            if not str(get('/__setup/status')[0]).startswith('ERR'):
                break
            time.sleep(0.3)
        for path in ('/frame/index.html', '/', '/frame/app.js', '/frame/frame.css', '/frame/manifest.webmanifest', '/__setup/status', '/data/data_tree.js'):
            got[path] = get(path)
    finally:
        lp.terminate()
        time.sleep(0.5)
        shutil.rmtree(td, ignore_errors=True)
    c.eq({k: v[0] for k, v in got.items() if k in ('/frame/index.html', '/')}, {'/frame/index.html': 'js-profiling', '/': 'js-profiling'}, 'the HTML pages of the frame carry Document-Policy: js-profiling', what='html header')
    c.eq({k: v[0] for k, v in got.items() if k not in ('/frame/index.html', '/')}, {'/frame/app.js': None, '/frame/frame.css': None, '/frame/manifest.webmanifest': None, '/__setup/status': None, '/data/data_tree.js': 'ERR 403'}, 'no script, stylesheet, manifest, JSON answer or file of data/ carries it', what='nowhere else')
    c.ok('<meta name="sog-js-profiling" content="1">' in got['/frame/index.html'][1], got['/frame/index.html'][1][:200], 'the page of the frame says it (meta), in the same answer as the header')
    c.ok('sog-js-profiling' not in got['/frame/app.js'][1], '', 'only the page carries the meta')
    src = (c.root / 'frame' / 'lib' / 'long_tasks.js').read_text(encoding='utf-8')  # the profiler moved out of frame/app.js (I65, 10 Dec 2026)
    c.ok('meta[name="sog-js-profiling"]' in src and 'profilerAble()' in src, 'frame/lib/long_tasks.js', 'the page creates the profiler only when the meta is there')


@case('I48', 'Launcher, procedures (SOG-0428): ONE record per State — built, or read by hand (up to date when every aerodrome is of the cycle in force: nothing is expected of the user), stale or missing otherwise — and the « procedures » row of base/cycle derived from the same records', 'I', static=True,
      rule='SOG-0428 (the user, 17 Nov 2026: « LF ? » — the folded line said « à faire — LF : téléchargé, pas construit » while the list said « France — 14 terrains, cycle 2611 » and the map was green): proc/status looked for the State built whole in a cycle folder and ignored the 14 aerodromes read by hand; base/cycle said « à jour » for the whole set because the US CIFP was current; the page read a third source for the map. proc/status now carries `held` (aerodromes read by hand: count, newest cycle, those of a past cycle) and decides; datasets() derives from it')
def i48(c):
    import importlib
    import json
    import os
    import sys
    import tempfile
    import time
    sys.path.insert(0, str(c.root / 'tools'))
    P = importlib.import_module('regen.proc')
    B = importlib.import_module('regen.base_cycle')
    saved = (P._cycle, P._ead_states)
    try:
        P._cycle = lambda data: '2026-10-29'
        P._ead_states = lambda: ['EB']
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = os.path.join(td, 'data')

            def put(rel, doc):
                p = os.path.join(data, *rel.split('/'))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'w', encoding='utf-8') as f:
                    json.dump(doc, f)
            recs = lambda *s: P.state_records(data, list(s) or ['LF', 'K'])[1]
            rows = lambda r: {k: (v['state'], [x['code'] for x in v['reasons']]) for k, v in r.items()}
            c.eq(rows(recs()), {'LF': ('missing', ['not-fetched']), 'K': ('missing', ['not-fetched'])}, 'nothing on the workstation: missing, not fetched', what='empty')
            put('proc/manual/index.json', {'schema': 1, 'folder': 'manual', 'aerodromes': {'LFBD': {'cycle': '2026-10-29'}, 'LFPO': {'cycle': '2026-10-29'}, 'EGLL': {'cycle': '2026-10-01'}}})
            r = recs()
            c.eq((rows(r)['LF'], r['LF']['held'], r['LF']['built']), (('up-to-date', []), {'aerodromes': 2, 'cycle': '2026-10-29', 'older': 0}, None),
                 'two LF aerodromes read by hand, both of the cycle in force: the State is UP TO DATE (nothing is expected of the user), `held` says how many', what='held current')
            put('proc/manual/index.json', {'schema': 1, 'folder': 'manual', 'aerodromes': {'LFBD': {'cycle': '2026-10-29'}, 'LFPO': {'cycle': '2026-10-01'}, 'LFBO': {'cycle': '2026-10-01'}}})
            r = recs()
            c.eq((r['LF']['state'], r['LF']['reasons'], r['LF']['held']), ('stale', [{'code': 'held-older', 'count': 2, 'cycle': '2026-10-01'}], {'aerodromes': 3, 'cycle': '2026-10-29', 'older': 2}),
                 'two of three read for a past cycle: stale, « held-older » with the count and the oldest cycle', what='held older')
            put('proc/2026-10-29/index.json', {'schema': 1, 'cycle': '2026-10-29', 'aerodromes': {'LFBD': {}, 'LFPO': {}, 'KSEA': {}}})
            c.eq(rows(recs()), {'LF': ('up-to-date', []), 'K': ('up-to-date', [])}, 'built whole for the cycle in force: up to date (what is read by hand does not matter then)', what='built')
            c.eq(recs()['K']['built'], {'cycle': '2026-10-29', 'aerodromes': 1}, 'K counts what no other bulk State claims', what='K built')
            # a hostile index of hand-read aerodromes is read as nothing
            with open(os.path.join(data, 'proc', 'manual', 'index.json'), 'wb') as f:
                f.write(b'[' * 200000 + b']' * 200000)
            c.eq(P._manual_held(data), {}, 'an unreadable (deeply nested) index of hand-read aerodromes is no aerodrome, never an exception', what='hostile')
            # a cycle written with digits of another script is no cycle (the pattern is ASCII: Security review)
            with open(os.path.join(data, 'proc', 'manual', 'index.json'), 'w', encoding='utf-8') as f:
                json.dump({'schema': 1, 'folder': 'manual', 'aerodromes': {'LFBD': {'cycle': '\u0662\u0660\u0662\u0666-\u0661\u0660-\u0662\u0669'}, 'LFPO': {'cycle': '2026-10-29'}}}, f)
            c.eq(P._manual_held(data), {'LFBD': '', 'LFPO': '2026-10-29'}, 'a cycle in Arabic-Indic digits is read as no cycle, never as a date', what='non-ASCII digits')
            # a cycle written with digits of another script is no cycle (the pattern is ASCII: Security review)
            with open(os.path.join(data, 'proc', 'manual', 'index.json'), 'w', encoding='utf-8') as f:
                json.dump({'schema': 1, 'folder': 'manual', 'aerodromes': {'LFBD': {'cycle': '\u0662\u0660\u0662\u0666-\u0661\u0660-\u0662\u0669'}, 'LFPO': {'cycle': '2026-10-29'}}}, f)
            c.eq(P._manual_held(data), {'LFBD': '', 'LFPO': '2026-10-29'}, 'a cycle in Arabic-Indic digits is read as no cycle, never as a date', what='non-ASCII digits')
            # the dataset row of base/cycle follows the same records
            os.remove(os.path.join(data, 'proc', '2026-10-29', 'index.json'))
            put('proc/manual/index.json', {'schema': 1, 'folder': 'manual', 'aerodromes': {'LFBD': {'cycle': '2026-10-29'}}})
            row = lambda: next(d for d in B.datasets(data, '2026-10-29', time.time()) if d['id'] == 'procedures')
            c.eq((row()['state'], row().get('why')), ('up-to-date', None), 'France read by hand and current, nothing else: the set is up to date', what='ds held')
            os.makedirs(os.path.join(data, 'local', 'cifp', '2026-10-29'))
            with open(os.path.join(data, 'local', 'cifp', '2026-10-29', 'CIFP_261029.zip'), 'wb') as f:
                f.write(b'x')
            c.eq((row()['state'], row().get('why')), ('todo', 'absent'), 'the US CIFP downloaded and not built: to do — one State that has something and is not built makes the set to do', what='ds downloaded')
            # SOG-0864 (A3): « built for the cycle » is told by the stamps of the entries; the CIFP zip and the eAIP cache are on the disk here, so unstamped entries would be built again
            put('proc/2026-10-29/index.json', {'schema': 1, 'cycle': '2026-10-29', 'aerodromes': {'KSEA': {'reader': importlib.import_module('proc_cifp').READER['version']}, 'LFBD': {'reader': importlib.import_module('proc_sia').READER['version'], 'base': None}}})
            c.eq((row()['state'], row().get('why')), ('up-to-date', None), 'built for the cycle in force (by the current readers): up to date again', what='ds built')
            put('proc/manual/index.json', {'schema': 1, 'folder': 'manual', 'aerodromes': {'LFBD': {'cycle': '2026-10-01'}}})
            os.remove(os.path.join(data, 'proc', '2026-10-29', 'index.json'))
            put('proc/2026-10-01/index.json', {'schema': 1, 'cycle': '2026-10-01', 'aerodromes': {'KSEA': {}}})
            c.eq((row()['state'], row().get('why')), ('todo', 'older-than-cycle'), 'built for a past cycle only: to do, older than the cycle', what='ds stale')
    finally:
        P._cycle, P._ead_states = saved


@case('I49', 'Launcher, read jobs (SOG-0432 c): a read that nobody follows any more is cancelled, one that ignores it or is silent is released by the launcher itself, the place comes back; the refusal says the age of the oldest read; a writer is never touched', 'I', static=True,
      rule='SOG-0432 (c): the launcher holds at most six parallel reads (MAX_READS) and nothing released them: a read that hung (a verb that waits on a source), or whose page had gone, kept its place for good and every later read got « busy ». Now the page follows a read by asking about it (view: `polled`); without a question for read_orphan_s the read is asked to stop; if it does not stop within read_grace_s, or gives no sign of life (stuck / gone), it is released like release_job does; the refusal carries oldest_read (age, signs of life); release_job also frees a read that is stuck')
def i49(c):
    import sys
    import threading
    import time
    sys.path.insert(0, str(c.root / 'tools'))
    import regen_jobs as RJ
    gate = threading.Event()
    hold = lambda job, args, ctx: (gate.wait(30), {'ok': True})[1]
    reg = {('base', 'build'): (hold, lambda a: {}), ('base', 'status'): (hold, lambda a: a)}      # the arguments are kept: two IDENTICAL questions would join (K3271), these are different ones
    jobs = RJ.Jobs(reg, {}, read_orphan_s=0.6, read_grace_s=0.6, quiet_s=100, stale_s=100)
    try:
        c.ok(jobs.start('base', 'build', {}).get('ok'), '', 'a job that writes holds the place; the reads run beside it')
        ids = [jobs.start('base', 'status', {'n': k})['job'] for k in range(RJ.Jobs.MAX_READS)]
        r = jobs.start('base', 'status', {'n': 100})
        old = r.get('oldest_read') or {}
        c.eq((r.get('status'), r.get('reason'), sorted(k for k in ('id', 'set', 'verb', 'age', 'alive', 'silent') if k in old)), (409, 'busy', ['age', 'alive', 'id', 'set', 'silent', 'verb']), 'the seventh read is refused « busy » and the refusal says which read is the oldest, its age and its signs of life', what='refusal')
        c.ok(isinstance(old.get('age'), int) and old.get('alive') == 'alive' and old.get('id') in ids, str(old), 'the oldest read is one of the six, alive')
        t0 = time.time()
        while time.time() - t0 < 1.0:                   # the page follows ONE read only (the other five: the page is gone)
            jobs.view(ids[0])
            time.sleep(0.1)
        r = jobs.start('base', 'status', {'n': 101})
        c.eq((r.get('status'), [bool(jobs.view(i).get('cancelling')) for i in ids]), (409, [False] + [True] * 5), 'the five reads nobody asks about are asked to stop; the one that is followed is left alone; the place is not freed yet (the read may still obey)', what='orphans cancelled')
        time.sleep(0.8)
        jobs.view(ids[0])
        r = jobs.start('base', 'status', {'n': 102})
        states = [jobs.view(i).get('state') for i in ids]
        c.eq((bool(r.get('ok')), states), (True, ['running'] + ['cancelled'] * 5), 'a read that ignores the stop is released after the grace: five places come back, a new read starts, the followed read still runs', what='released')
        res = jobs.view(ids[1]).get('result') or {}
        c.eq((res.get('reason'), res.get('why')), ('released', 'cancel-ignored'), 'the released read says why', what='reason')
        c.eq(jobs.view(jobs.cur.id)['state'], 'running', 'the job that writes is never touched by the sweep', what='writer')
        # a silent read (no sign of life for stale_s) is released at once, followed or not
        jobs2 = RJ.Jobs(reg, {}, read_orphan_s=100, read_grace_s=100, quiet_s=0.2, stale_s=0.4)
        jobs2.start('base', 'build', {})
        first = jobs2.start('base', 'status', {'n': 1})['job']
        time.sleep(0.6)
        jobs2.start('base', 'status', {'n': 2})
        c.eq((jobs2.view(first).get('state'), (jobs2.view(first).get('result') or {}).get('why')), ('cancelled', 'silent'), 'a read that gives no sign of life is released by the launcher at the next start', what='silent')
        # release_job frees a stuck read by its id (it only knew the job that holds the place)
        third = jobs2.start('base', 'status', {'n': 3})['job']
        time.sleep(0.6)
        c.eq(jobs2.release_job(third).get('released'), True, 'release_job frees a stuck read by its identifier', what='release_job')
    finally:
        gate.set()


@case('I51', 'Launcher, simulator position (SOG-0447): X-Plane gives the height above the ground, « on the ground » and the true heading; what a source does not give is None (unknown), never 0 nor « in flight »; Little Navmap only what its API carries and never the true heading', 'I', static=True,
      rule='SOG-0447 (the ergonomist): tools/sim_position.py reads, in addition to the position, sim/flightmodel/position/y_agl (m → ft), sim/flightmodel/failures/onground_any (0 or 1 → false / true) and the true heading (true_psi); a dataref that this X-Plane does not know, or a value it does not give, is None — the position is still given; Little Navmap: altitude_above_ground and on_ground only when its API carries them (on_ground only if a boolean), headingDeg always None (its heading is magnetic); the cadence is not changed (one pass per second at most, the page asks every 5 s)')
def i51(c):
    import sys
    sys.path.insert(0, str(c.root / 'tools'))
    import sim_position as S
    names = S.DATAREFS
    assert 'agl' in names and 'ground' in names, 'the two datarefs are asked'
    saved = S._get

    def fake(values, known=None):
        ids = {n: i for i, n in enumerate(names.values(), 1) if known is None or n in known}
        byid = {i: v for v, i in ((values.get(k), ids.get(n)) for k, n in names.items()) if i is not None}

        def get(port, path):
            if path.startswith('/api/v2/datarefs?'):
                return {'data': [{'name': n, 'id': i} for n, i in ids.items()]}
            i = int(path.split('/')[-2])
            return {'data': byid.get(i)}
        return get
    try:
        base = {'lat': 47.1, 'lon': -1.6, 'elev': 609.6, 'hpath': 120.0, 'psi': 123.4, 'gs': 72.0}
        S._get = fake({**base, 'agl': 457.2, 'ground': 0.0})
        r = S.xplane(8086)
        c.eq((r['altFt'], r['aglFt'], r['onGround'], r['headingDeg'], r['trackDeg']), (2000, 1500, False, 123, 120), 'X-Plane in flight: altitude, height above the ground (m → ft), on the ground false, the true heading, the track', what='x-plane flight')
        S._get = fake({**base, 'agl': 0.3, 'ground': 1.0, 'gs': 0.2})
        r = S.xplane(8086)
        c.eq((r['aglFt'], r['onGround'], r['headingDeg'], r['trackDeg']), (1, True, 123, 123), 'X-Plane on the ground: on the ground true; at a stop the track is the true heading (as before)', what='x-plane ground')
        S._get = fake({**base, 'agl': 457.2, 'ground': 0.0}, known=[n for k, n in names.items() if k not in ('agl', 'ground')])
        r = S.xplane(8086)
        c.eq((r['lat'], r['aglFt'], r['onGround']), (47.1, None, None), 'an X-Plane that does not know the two datarefs: the position is still given, the two are None (unknown, not 0, not false)', what='unknown datarefs')
        S._get = fake({**base, 'agl': None, 'ground': None, 'psi': None})
        r = S.xplane(8086)
        c.eq((r['aglFt'], r['onGround'], r['headingDeg']), (None, None, None), 'a dataref without a value: None', what='no value')
        # Little Navmap
        S._get = lambda port, path: {'active': True, 'position': {'lat': 47.1, 'lon': -1.6}, 'indicated_altitude': 2000, 'ground_speed': 140, 'heading': 90, 'altitude_above_ground': 1480, 'on_ground': False}
        r = S.lnm(8965)
        c.eq((r['aglFt'], r['onGround'], r['headingDeg']), (1480, False, None), 'Little Navmap: the height above the ground and « on the ground » when its API carries them; the true heading is never given (its heading is magnetic)', what='lnm full')
        S._get = lambda port, path: {'active': True, 'position': {'lat': 47.1, 'lon': -1.6}, 'indicated_altitude': 2000, 'ground_speed': 140, 'heading': 90, 'on_ground': 'maybe'}
        r = S.lnm(8965)
        c.eq((r['aglFt'], r['onGround'], r['headingDeg']), (None, None, None), 'Little Navmap without them (or with a value that is not a boolean): None', what='lnm none')
    finally:
        S._get = saved
    src = (c.root / 'tools' / 'sim_position.py').read_text(encoding='utf-8')
    c.ok('MIN_GAP = 1.0' in src, '', 'the cadence is not changed: one pass per second at most')


@case('I52', 'The content policy restricts images to the suite itself: img-src \'self\' data: blob: and no host', 'I', static=True,
      rule='SOG-0574 (the ergonomist, 23 Nov 2026, Q-0143, hardening of the audit M2): tools/csp_policy.py gives img-src \'self\' data: blob: and NOTHING else, in the launcher\'s header AND in the meta of the site without launcher, and in the policy of a page of the table too; the five tile hosts stay in connect-src only (MapLibre loads its tiles by fetch), PROVIDER_TABLE and connect-src do not change; red before: no img-src directive at all.')
def i52(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    P = importlib.import_module('csp_policy')
    L = importlib.import_module('launch')
    want = "img-src 'self' data: blob:"
    cut = lambda pol, name: next((d.strip() for d in pol.split(';') if d.strip().startswith(name + ' ')), '')
    page = '/apps/outils/pelicandromes/index.html'
    for what, pol in (('the launcher header', L.csp_policy()), ('the meta of the site without launcher', P.value(meta=True)), ('a page of the table', L.csp_policy(page))):
        c.eq(cut(pol, 'img-src'), want, f'{what}: images from the suite, data and blob only', what=f'img-src in {what}')
        c.ok(pol.count('img-src') == 1, pol[-120:], f'{what}: exactly one img-src directive')
    img = cut(P.value(meta=True), 'img-src')
    c.ok('http' not in img and '*' not in img, img, 'no host and no wildcard in img-src')
    tiles = ['https://tiles.openfreemap.org', 'https://tiles.versatiles.org', 'https://a.tile.opentopomap.org', 'https://b.tile.opentopomap.org',
             'https://c.tile.opentopomap.org', 'https://s3.amazonaws.com/elevation-tiles-prod/']
    c.eq([h for h in tiles if h not in P.CONNECT], [], 'the tile hosts stay in connect-src (MapLibre fetches its tiles)', what='tile hosts missing from CONNECT')
    c.eq([h for h in tiles if h in img], [], 'and none of them is in img-src', what='tile hosts in img-src')
    general, mine = L.csp_policy(), L.csp_policy(page)
    c.eq(mine.replace(' https://server.arcgisonline.com', '', 1), general, 'a page of the table differs from the general policy by its connect-src host only', what='page vs general')


@case('I55', 'Tool: a wait that gives up says the state of the page, bounded (SOG-0594): the address, readyState, five errors at most, the visible text and the notifications, each cut; never the browser storage', 'I',
      screens=False, designs=('standard',), night=False,
      rule='SOG-0594 (the closed list of the unstable cases, 24 Nov): « never true within N ms » said nothing of the page, so D183, L55 and L179 could not be read; c.until now adds `snapshot()`, bounded by the ergonomist (every piece cut, no localStorage, sessionStorage or IndexedDB, no header of a request)')
def i55(c):
    c.open('fuel', flight=True)
    # a secret in the three browser stores, a long text in the page, eight errors already captured: none of it may come out whole
    c.js("""async () => { localStorage.setItem('probe', 'SECRET-LOCAL-123'); sessionStorage.setItem('probe', 'SECRET-SESSION-456');
      const d = document.createElement('p'); d.id = 'probe-text'; d.textContent = 'TEXT-' + 'x'.repeat(3000) + '-END'; document.body.prepend(d); return true }""")
    c.errors.extend(f'console.error: probe {i} ' + 'e' * 400 for i in range(8))
    try:
        c.until('() => false', timeout=300, what='the wait that gives up on purpose')
    except Fail as f:
        say = str(f.measured)
    else:
        raise Fail('the wait that cannot hold did not fail', 'a Fail')
    c.errors.clear()                                    # the probes are not errors of the page
    c.ok('the wait that gives up on purpose' in say and 'readyState' in say and 'page ' in say, say[:200], 'the failure keeps its own words and adds the state of the page')
    c.ok('SECRET-LOCAL-123' not in say and 'SECRET-SESSION-456' not in say, say[:200], 'never the content of localStorage or sessionStorage')
    c.ok(say.count('console.error: probe') <= 5 and '(+3 more)' in say, say[:300], 'five errors at most, the others counted')
    c.ok('x' * 201 not in say and 'e' * 121 not in say and len(say) < 1500, f'{len(say)} characters', 'every piece is cut: the visible text (200), each error (120), the whole under 1 500 characters')
    # `diag=`: the state a wait depends on, read when it gives up (SOG-0597 to 0599: three reds under load that could not be read), cut, and never a second failure
    def gives_up(diag):
        try:
            c.until('() => false', timeout=300, what='the wait with a state', diag=diag)
        except Fail as f:
            return str(f.measured)
        raise Fail('the wait that cannot hold did not fail', 'a Fail')
    named = gives_up("({ probe: 7, long: 'y'.repeat(900) })")
    c.ok(' · state {"probe":7,' in named and 'y' * 401 not in named, named[-300:], 'the failure says the state asked, cut to 400 characters')
    c.ok(' · state unreadable' in gives_up('(window.nope.x)'), 'throws', 'a state that cannot be read is said so, the failure stays the wait\'s own')
    c.ok(' · state' not in say, say[-200:], 'without `diag` the failure is the one it was')


@case('I56', 'The source formatter changes no string of a file that is not .js, .css or .html (SOG-0604): a « <script>x</script> » in a Python case stays on one line, said as out of scope; a real .html still has its script block formatted', 'I', static=True,
      rule='SOG-0604 (24 Nov): tools/format_sources.py treated every file named on its command line that was not .js or .css as HTML, so `<script>x</script>` inside a string of tests/v3/cases/missions.py became three lines (the VALUE of the string changed): a formatter never changes the value of a string; only .js, .css and .html are in its scope, any other named file is left as it is and said')
def i56(c):
    import importlib
    import io
    import contextlib
    sys.path.insert(0, str(c.root / 'tools'))
    try:
        FS = importlib.import_module('format_sources')
    except ImportError as e:
        raise Skip(f'the formatter needs jsbeautifier and cssbeautifier ({e})')
    # NOT under tools/ nor docs/: the formatter leaves those out of scope by name (EXCLUS) and the probe would pass even with the bug
    probe = Path(FS.ROOT) / 'tests' / 'v3' / '_i56_probe'
    probe.mkdir(parents=True, exist_ok=True)
    made = []
    try:
        src = "tag = read(b('t1', '<script>x</script>') + b('t2'))\nnote = \"<style>a{color:red}</style>\"\n"
        files = {'probe_i56.py': src, 'probe_i56.md': '<script>x</script>\n', 'probe_i56.json': '{"s": "<script>x</script>"}\n'}
        for name, body in files.items():
            (probe / name).write_text(body, encoding='utf-8', newline='')
            made.append(probe / name)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            FS.main([f'tests/v3/_i56_probe/{n}' for n in files])
        for name, body in files.items():
            c.eq((probe / name).read_text(encoding='utf-8'), body, f'{name}: the file is left as it is, not a character changed', what=name)
        c.ok(out.getvalue().count('hors champ') >= 3, out.getvalue()[:300], 'and the formatter says so for each of them')
        # the tool still works where it should: a .html with a script block is formatted
        html = probe / 'probe_i56.html'
        html.write_text('<!doctype html><script>var a=1;function f(){return a}</script>\n', encoding='utf-8', newline='')
        made.append(html)
        with contextlib.redirect_stdout(io.StringIO()):
            FS.main(['tests/v3/_i56_probe/probe_i56.html'])
        c.ok(html.read_text(encoding='utf-8') != '<!doctype html><script>var a=1;function f(){return a}</script>\n', html.read_text(encoding='utf-8')[:120], 'a .html file is still formatted')
    finally:
        for f in made:
            try:
                f.unlink()
            except OSError:
                pass
        try:
            probe.rmdir()
        except OSError:
            pass


@case('I53', 'No stylesheet of the frame reads, WITHOUT a fallback, a `--sog-` token that nothing defines (SOG-0577: `var(--sog-text)` does not exist, the frame’s token is `--sog-fg`): a read of an undefined token makes the declaration invalid and the colour falls back to whatever the parent has, so a card, a pill or a hint takes a colour the design never chose (a light card on a dark tone, dark text on dark)', 'I', static=True,
      rule='SOG-0577 (Création found it on the card of the missions workshop, 23 Nov 2026): three reads of `--sog-text` in frame/frame.css (the pills of Settings, the « Retour » line, the reason of a fold), a token no design file defines; the names are the ones the designs define (tokens.css, metro.css, swiss.css, cupertino.css, material.css, aqua.css), a read with a fallback is a choice and is left alone')
def i53(c):
    root = c.root
    exts = ('.css', '.js', '.html')
    defined = set()
    for top in ('frame', 'modules', 'shared', 'apps'):
        for dirpath, dirs, files in os.walk(root / top):
            dirs[:] = [d for d in dirs if d not in ('node_modules', '.git', 'shots')]
            for f in files:
                if not f.endswith(exts):
                    continue
                try:
                    text = open(os.path.join(dirpath, f), encoding='utf-8').read()
                except (OSError, UnicodeDecodeError):
                    continue
                defined.update(re.findall(r'(--sog-[a-z0-9-]+)\s*:', text))
                defined.update(re.findall(r"""setProperty\(\s*['"](--sog-[a-z0-9-]+)""", text))
    bare = {}
    for dirpath, dirs, files in os.walk(root / 'frame'):
        dirs[:] = [d for d in dirs if d not in ('test', 'maquette')]
        for f in files:
            if not f.endswith('.css'):
                continue
            path = os.path.join(dirpath, f)
            text = open(path, encoding='utf-8').read()
            for m in re.finditer(r'var\(\s*(--sog-[a-z0-9-]+)\s*\)', text):
                if m.group(1) not in defined:
                    bare.setdefault(os.path.relpath(path, root).replace(os.sep, '/'), []).append(f'{m.group(1)} (line {text.count(chr(10), 0, m.start()) + 1})')
    c.eq(bare, {}, 'no frame stylesheet reads an undefined --sog- token without a fallback', what='undefined tokens read bare')


@case('I54', 'Format', 'I', static=True, rule='tools/format_sources.py --check gives the same answer with and without PYTHONUTF8 (I5 read its output in the system encoding and passed on nothing)')
def i54(c):
    try:
        import cssbeautifier, jsbeautifier  # noqa: F401
    except ImportError:
        raise Skip('jsbeautifier / cssbeautifier are not installed: tools/format_sources.py cannot run') from None
    tmp = Path(tempfile.mkdtemp(prefix='sog_fmt_'))
    try:
        (tmp / 'tools').mkdir()
        shutil.copy(c.root / 'tools/format_sources.py', tmp / 'tools/format_sources.py')
        (tmp / 'shared').mkdir()
        (tmp / 'shared/unformatted.js').write_text('function a(){if(1){return "é"}}\n', encoding='utf-8', newline='\n')   # not formatted, with an accent
        (tmp / 'shared/formatted.js').write_text('function a() {\n  return 1\n}\n', encoding='utf-8', newline='\n')
        got = {u: _format_check(tmp, ['shared/unformatted.js', 'shared/formatted.js'], u) for u in ('0', '1', None)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq(got, {u: (1, ['shared/unformatted.js']) for u in ('0', '1', None)}, 'one file to reformat, named, with PYTHONUTF8=0, =1 and unset', what='format_sources --check by encoding')


@case('I57', 'The cause of a refused write is written ONCE, by the frame (SOG-0606): « le stockage de cet appareil » is in no other file of the frame\'s own code, and no notification of it shows the raw message of an error (e.message, String(e)) — the owners extend this to their files with their lots', 'I', static=True,
      rule='SOG-0606 (the ergonomist, 24 Nov): the frame writes the cause (frame/app.js T.causeFull / T.causeUnknown); each owner composes « {tête} : {cause} » and never writes the cause nor shows the browser\'s raw text; the frame\'s own files here: frame/*.js, frame/store, frame/lib (Settings and AeroDB files are their owners\')')
def i57(c):
    own = [p for g in ('frame/*.js', 'frame/store/*.js', 'frame/lib/*.js') for p in sorted(c.root.glob(g)) if '/test/' not in p.as_posix()]
    c.ok(len(own) >= 10, len(own), 'the frame\'s own files are found')
    cause, raw = [], []
    for p in own:
        text = p.read_text(encoding='utf-8')
        rel = p.relative_to(c.root).as_posix()
        if 'stockage de cet appareil' in text and rel != 'frame/app.js':
            cause.append(rel)
        for n, line in enumerate(text.splitlines(), 1):
            if re.search(r'notify\(\s*(String\()?\s*[A-Za-z]+\??\.message|notify\(\s*String\(\s*[A-Za-z]+\s*\)', line):
                raw.append(f'{rel}:{n}')
    c.eq(cause, [], 'the cause « le stockage de cet appareil » is written only in frame/app.js', what='cause elsewhere')
    c.eq(raw, [], 'no notification of the frame shows the raw message of an error', what='raw message in a notification')


@case('I59', 'Launcher, simulator position (SOG-0622): a WRONG position is worse than none — the ids are resolved by name at each pass, so an old id that answers 200 (a frozen value, no value, the value of another dataref) never makes a position; none is given while the reading is not verified; the right one is given at once after a change of place', 'I', static=True,
      rule='SOG-0622 (the ergonomist: the follow-up dies in flight after a change of place or a reload of the flight in X-Plane, X-Plane answering right when asked directly by a new process; a false position is worse than an absent one): tools/sim_position.py resolved the ids once and dropped them only on an HTTP error, so an old id that answers 200 with a FROZEN value, no value or the value of ANOTHER dataref was read for ever (the position stayed the one from before the change, or was a wrong one) and `at` was stamped « now ». Now the ids are resolved by their name at each pass: nothing is given while that resolution fails, and the right position is given at the first pass after the change. The simulator is SIMULATED (the web API of X-Plane answered by a fake `_get`); red before: the old position (or a wrong one) is given after the change, and one is given while the names cannot be resolved')
def i59(c):
    import sys
    sys.path.insert(0, str(c.root / 'tools'))
    import os
    import sim_position as S
    names = list(S.DATAREFS.values())
    saved = S._get
    # the case is isolated from the machine: ports() reads tools/.sim.json (the closed ports a test launcher is given, SOG-0757), and the fake X-Plane below answers on 8086 only:
    # without the isolation the case passes or fails with the file of the machine, not with the code
    saved_conf = S.CONF
    S.CONF = os.path.join(str(c.root), 'tests', 'v3', '.absent-sim-i59', '.sim.json')
    c.eq([os.path.exists(S.CONF), S.ports()['xplane']], [False, 8086], 'the case reads no .sim.json: the default ports (8086 for X-Plane)', what='isolated configuration')

    class Sim:
        """X-Plane's web API as far as the module uses it: ids by name, values by id; `gen` is the numbering of the ids, `old` what an id of an older numbering answers."""
        def __init__(self):
            self.gen, self.resolves, self.names_ok = 1, 0, True
            self.pos, self.alt, self.old = (46.0, 1.0), 1000.0, 'frozen'
            self.frozen = ((46.0, 1.0), 1000.0)

        def move_place(self, pos, old):
            self.frozen, self.old = (self.pos, self.alt), old     # what the ids of the old numbering go on answering
            self.gen, self.pos = self.gen + 1, pos

        def get(self, port, path):
            if port != 8086:
                raise OSError('closed')                          # Little Navmap is not running
            if path.startswith('/api/v2/datarefs?'):
                self.resolves += 1
                if not self.names_ok:                            # the dataref table is not there (the flight is reloading)
                    raise S.urllib.error.HTTPError(path, 404, 'no flight', None, None)
                return {'data': [{'name': n, 'id': self.gen * 1000 + k} for k, n in enumerate(names, 1)]}
            g, k = divmod(int(path.split('/')[-2]), 1000)
            kind = names[k - 1].split('/')[-1]
            if g != self.gen:
                if self.old == 'none':
                    return {'data': None}                        # 200 with no value
                if self.old == 'other':
                    return {'data': 12.5}                        # 200 with the value of ANOTHER dataref (the id now designates something else): a number, in range
                if self.old == 'far':
                    return {'data': 123.0}                       # …or one that cannot be a latitude
                pos, alt = self.frozen
            else:
                pos, alt = self.pos, self.alt
            return {'data': {'latitude': pos[0], 'longitude': pos[1], 'elevation': alt, 'hpath': 90.0, 'true_psi': 90.0, 'groundspeed': 60.0, 'indicated_airspeed': 110.0, 'y_agl': 500.0, 'onground_any': 0}[kind]}

    def reset(sim):
        S._down.clear()
        S._last[0], S._last[1] = -1e9, None
        S._get = sim.get

    def ask(sim):
        S._last[0] = -1e9                                        # one pass at each call (the cadence of one per second is another case)
        return S.position()
    try:
        # (1) a change of place; whatever the OLD ids answer, the first position given afterwards is the right one, and no wrong one is ever given
        for old in ('frozen', 'none', 'other', 'far'):
            sim = Sim()
            reset(sim)
            c.eq([ask(sim) is not None for _ in range(6)], [True] * 6, f'{old}: before the change, a position at each pass', what='before')
            sim.move_place((10.0, 20.0), old)
            got = [ask(sim) for _ in range(12)]
            wrong = [None if p is None else (p['lat'], p['lon']) for p in got if p is None or (round(p['lat']), round(p['lon'])) != (10, 20)]
            c.eq(wrong, [], f'old ids answering 200 ({old}): after the change of place no pass gives a wrong position, nor none: the right one at once', what='positions not right')
        # (2) not verified, no position: the names cannot be resolved (the flight is reloading) while the old ids still answer 200 with the old position
        sim = Sim()
        reset(sim)
        ask(sim)
        sim.names_ok = False
        c.eq([ask(sim) for _ in range(4)], [None] * 4, 'the names cannot be resolved: no position, even though the old ids still answer (an unverified position is not given)', what='positions given')
        sim.names_ok = True
        sim.move_place((-30.0, 150.0), 'frozen')
        back = ask(sim)
        c.eq((round(back['lat']), round(back['lon'])) if back else None, (-30, 150), 'the names resolve again: the right position comes back at the first pass', what='back')
        # (3) an aircraft at a stop is a verified read at each pass: it does not pass for lost
        sim = Sim()
        reset(sim)
        got = [ask(sim) for _ in range(30)]
        c.ok(all(p is not None and (p['lat'], p['lon']) == (46.0, 1.0) for p in got), 'a pass gave none or another position', 'an aircraft at a stop: its position at each pass')
        # (4) the cost: one resolution per pass, no more
        c.eq(sim.resolves, 30, 'resolutions for 30 passes', what='one resolution per pass')
    finally:
        S._get = saved
        S.CONF = saved_conf
        S._down.clear()
        S._last[0], S._last[1] = 0.0, None


def _notify_kind_calls(src):
    """The calls of notify( … ) whose second argument is a string literal: [(line, kind)]. A small scanner of parentheses (strings, templates and comments skipped), not a parser."""
    out = []
    n = len(src)
    for m in re.finditer(r'\bnotify\s*\??\.?\s*\(', src):
        i, depth, args, cur = m.end(), 1, [], ''
        while i < n and depth:
            ch = src[i]
            if ch in '\'"`':
                j = i + 1
                while j < n and src[j] != ch:
                    j += 2 if src[j] == '\\' else 1
                cur += src[i:j + 1]
                i = j + 1
                continue
            if src.startswith('//', i):
                i = src.find('\n', i)
                i = n if i < 0 else i
                continue
            if src.startswith('/*', i):
                i = src.find('*/', i) + 2
                continue
            if ch in '([{':
                depth += 1
            elif ch in ')]}':
                depth -= 1
                if depth == 0:
                    break
            if ch == ',' and depth == 1:
                args.append(cur.strip())
                cur = ''
            else:
                cur += ch
            i += 1
        args.append(cur.strip())
        if len(args) >= 2:
            lit = re.fullmatch(r"""['"]([A-Za-z_-]+)['"]""", args[1])
            if lit:
                out.append((src.count('\n', 0, m.start()) + 1, lit.group(1)))
    return out


# The perimeter of this case is the notify of the V3 FRAME (ctx.notify, SogFrame.notify): frame/ first, then the modules as their owners correct their lots (each one adds its folder here).
# OUT OF PERIMETER: shared/ and apps/ (apps/cpco included): they call AppFramework.notify, the V2 framework, which is frozen and promised to replacement and ALREADY aliases 'error' -> 'err'
# (shared/app_framework.js, notify): nothing to correct there. The V3 frame does NOT alias (the ergonomist's decision, 24 Nov): the chain is corrected in the modules, the frame's console says an
# unknown kind, and this case forbids it. The whole suite was red before: 25 calls of 'error' (modules/missions 9, shared 7, apps/cpco 9; the 16 of shared/ and apps/ work through the V2 alias).
NOTIFY_KIND_SCOPES = ['frame', 'modules/missions']  # modules/missions: all its kinds corrected (Création 24 Nov, Features e1658208e)


@case('I58', 'No call of notify passes a kind the frame does not know (err, warn, ok, info) in the perimeters that are corrected (frame/ first; each owner widens NOTIFY_KIND_SCOPES with its lot): « error » was shown without a sound, in the default style, and left after 6 s', 'I', static=True,
      rule='the ergonomist, 24 Nov: the workshop passed the kind \'error\' to the notify of the V3 frame; the frame says an unknown kind in the console and shows it as an information. Perimeter: the V3 frame notify only (frame/, then the modules as their lots correct them); shared/ and apps/ (apps/cpco included) are OUT of perimeter: they call AppFramework.notify, the frozen V2 framework promised to replacement, which already aliases \'error\' -> \'err\'; the V3 frame does not alias')
def i58(c):
    probe = "notify('x', 'error'); ctx.notify?.(t(a, {\n  n: 1\n}), 'warn'); S.ctx.notify(`a ${b}`, kind); notify('y', 'err', { k: 1 });"
    c.eq(_notify_kind_calls(probe), [(1, 'error'), (1, 'warn'), (3, 'err')], 'the scanner reads the second argument of notify( … ) and only a string literal (the line is the one the call starts on; a variable kind is not read)', what='scanner')
    bad = []
    for scope in NOTIFY_KIND_SCOPES:
        for p in sorted((c.root / scope).rglob('*.js')):
            rel = p.relative_to(c.root).as_posix()
            if '/test/' in rel or rel.endswith('docs_bundle.js'):
                continue
            for line, kind in _notify_kind_calls(p.read_text(encoding='utf-8')):
                if kind not in ('err', 'warn', 'ok', 'info'):
                    bad.append(f'{rel}:{line} ({kind})')
    c.eq(bad, [], 'no call of notify with an unknown kind in the corrected perimeters', what='unknown kinds')


@case('I60', 'Tests: a pass plays with four workers at most by default (the user\'s rule of 24 Nov 2026, relaxed from two to four by the ergonomist the same day); a wider pass names `--jobs N`', 'I', static=True,
      rule='the user (24 Nov 2026, after killing a process at 8 GiB): up to 11 headless browsers were open at once, the workers of ONE pass (DEFAULT_JOBS was the physical cores less two); in the daytime a pass plays targeted cases with `--jobs 4` at most (the first rule said 2, relaxed once the real leak was found), a wide pass goes in the evening queue and names its number; red before: DEFAULT_JOBS is an expression of the number of cores')
def i60(c):
    import ast
    tree = ast.parse((c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8'))
    node = next((n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'DEFAULT_JOBS' for t in n.targets)), None)
    c.ok(node is not None, 'DEFAULT_JOBS not found', 'run.py defines DEFAULT_JOBS')
    try:
        value = ast.literal_eval(node.value)
    except ValueError:
        value = None        # an expression (the number of cores): not a number written down
    c.ok(isinstance(value, int) and 1 <= value <= 4, f'DEFAULT_JOBS = {ast.unparse(node.value)}', 'DEFAULT_JOBS is a number written down, 4 at most (never a count of cores)')


@case('I61', 'Tests: a pass that ends, fails, is asked to stop or is KILLED leaves no static server and no browser behind: the server and the workers die with their parent, a stop request ends the pass by its `finally` blocks', 'I', static=True,
      rule='the user (24 Nov 2026): « 26 python, 100 chromium » — seven static servers of passes had stayed behind; run.py closed its server by try/finally and atexit, which never run when the pass is killed the hard way (on Windows nothing of Python runs then). Now the static server and the pool workers watch their parent (parent_watch.py) and exit, the worker closing its browser, when it is gone; SIGTERM and Ctrl-Break end the pass by SystemExit (install_exit_handlers); red before: the server of a killed pass lives on')
def i61(c):
    import signal
    import subprocess
    import time
    here = str(c.root / 'tests' / 'v3')
    sys.path.insert(0, here)
    import heavy_lock as HL
    left = []                                                 # every process the case starts: none may stay

    def spawn(code, *args, **kw):
        p = subprocess.Popen([sys.executable, '-c', code, *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, **kw)
        left.append(p)
        return p

    def pid_of(p):
        line = p.stdout.readline().strip()
        n = int(line) if line.isdigit() else 0
        if n:
            left.append(n)
        return n

    def gone(pids, secs=20):
        end = time.time() + secs
        while time.time() < end:
            if not any(HL.pid_alive(x) for x in pids if x):
                return True
            time.sleep(0.3)
        return not any(HL.pid_alive(x) for x in pids if x)
    pre = f'import sys, time\nsys.path.insert(0, {here!r})\nimport run\n'
    try:
        # (1) the pass is killed the hard way: its static server must not live on
        p = spawn(pre + 'proc, base = run.start_server()\nprint(proc.pid, flush=True)\ntime.sleep(300)\n')
        server = pid_of(p)
        c.ok(server > 0 and HL.pid_alive(server), f'server pid {server}', 'the pass started its static server')
        p.kill()
        p.wait()
        c.ok(gone([server]), f'the static server {server} still runs after its pass was killed', 'a killed pass leaves no static server behind')
        # (2) the pass is asked to stop (Ctrl-Break / SIGTERM): the `finally` blocks run and close the server it was told to keep alive on its own
        body = pre + 'run.install_exit_handlers()\nproc, base = run.start_server(parent=False)\ntry:\n    print(proc.pid, flush=True)\n    while True:\n        time.sleep(0.2)\nfinally:\n    run.stop_server(proc)\n'
        kw = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {}
        p = spawn(body, **kw)
        server = pid_of(p)
        c.ok(server > 0 and HL.pid_alive(server), f'server pid {server}', 'the pass started its static server')
        time.sleep(1.0)                                       # the handlers are installed before the pid is printed: this is the time to sit in sleep()
        p.send_signal(signal.CTRL_BREAK_EVENT if os.name == 'nt' else signal.SIGTERM)
        c.ok(gone([server]) and gone([p.pid]), f'server {server} / pass {p.pid} still run after a stop request', 'a pass asked to stop closes its server (its finally blocks run) and ends')
        # (3) a worker that holds a browser: it dies with its pass and closes what it holds (a sleeper stands for the browser)
        worker = (f'import subprocess, sys, time\nsys.path.insert(0, {here!r})\nimport parent_watch\n'
                  'b = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(300)"])\nprint(b.pid, flush=True)\n'
                  'parent_watch.watch(int(sys.argv[1]), b.kill)\ntime.sleep(300)\n')
        pass_ = ('import os, subprocess, sys, time\n'
                 f'w = subprocess.Popen([sys.executable, "-c", {worker!r}, str(os.getpid())], stdout=subprocess.PIPE, text=True)\n'
                 'print(w.pid, flush=True)\nprint(w.stdout.readline().strip(), flush=True)\ntime.sleep(300)\n')
        p = spawn(pass_)
        w, b = pid_of(p), pid_of(p)
        c.ok(w > 0 and b > 0 and HL.pid_alive(w) and HL.pid_alive(b), f'worker {w}, browser {b}', 'the pass started a worker and the worker its browser')
        p.kill()
        p.wait()
        c.ok(gone([w, b]), f'worker {w} / browser {b} still run after their pass was killed', 'a killed pass leaves no worker and no browser behind')
    finally:
        for x in left:
            try:
                if isinstance(x, int):
                    os.kill(x, signal.SIGTERM)
                else:
                    x.kill()
            except OSError:
                pass
    # (4) the wiring: the pool workers are given their parent, the server too
    src = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8')
    c.ok('initargs=(base, os.getpid(), hello)' in src and "['--parent', str(os.getpid())]" in src, '', 'run.py gives its pid to the pool workers and to the static server')
    lib = (c.root / 'tests' / 'v3' / 'lib.py').read_text(encoding='utf-8')
    c.ok('parent_watch.watch(parent, worker_close)' in lib, '', 'a worker watches its pass and closes its browser when it is gone')


@case('I62', 'Tool: the source formatter never leaves a .html whose module script no longer passes `node --check` (SOG-0628): a valid long string with escaped apostrophes comes out valid; an invalid script, or one the formatting would break, makes the formatting of THAT file fail — the file stays as it is and the tool says so', 'I', static=True,
      rule='SOG-0628 (Création, 24 Nov): on modules/missions/test/drawers_view.html two long strings with an apostrophe were cut, a SyntaxError in a <script type="module">, the bench N81 no longer ran and I5 stayed green (the formatted file is stable). What was established: the file was ALREADY invalid before the formatting (« l\'écran » unescaped inside a quoted string) and the formatter laid out the invalid script stably; no cut of a VALID string could be reproduced with the current jsbeautifier (strings with escaped apostrophes, non-breaking spaces, in call arguments). The guard: after the layout of a script, `node --check` (module, else classic); a script that does not pass makes the formatting of the file fail, whether the layout broke it or it was already invalid; the file stays as it is; the exit code is 1; red before: the invalid script is laid out and written. Counter-proof: with the guard switched off the invalid script IS written')
def i62(c):
    import contextlib
    import importlib
    import io
    sys.path.insert(0, str(c.root / 'tools'))
    try:
        FS = importlib.import_module('format_sources')
    except ImportError as e:
        raise Skip(f'the formatter needs jsbeautifier and cssbeautifier ({e})')
    node = shutil.which('node')
    if not node:
        raise Skip('node is not installed: the guard cannot run')

    def passes(code):
        """The script passes `node --check` as a module (the case's own check: the formatter before SOG-0628 has none)."""
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'script.mjs'
            f.write_text(code, encoding='utf-8', newline='')
            return subprocess.run([node, '--check', str(f)], capture_output=True).returncode == 0
    BS = chr(92)
    q = BS + "'"
    long_valid = ("ck('l" + q + "heure passée du tiroir 2 joue dès que le 1 s" + q + "ouvre (« ouvert à l" + q + "heure ») ; aucune note « Suite de la mission » : le bloc est à l" + q + "écran (SOG-0617, le veilleur de la page dit l" + q + "arrivée quand il n" + q + "y est pas)',\n"
                  "  q('[x]')?.dataset.open === 'time' && true);")
    long_invalid = long_valid.replace(q + "écran", "'écran").replace(q + "arrivée", "'arrivée")   # the apostrophes of the end are no longer escaped: the string ends in the middle
    page = lambda code: '<!doctype html>\n<script type="module">\nconst ck = (a, b) => b, q = s => document.querySelector(s);\n' + code + '\n</script>\n'
    probe = Path(FS.ROOT) / 'tests' / 'v3' / '_i62_probe'      # NOT under tools/ nor docs/: they are out of the formatter's scope by name
    probe.mkdir(parents=True, exist_ok=True)
    made = []

    def run(name, body, **patch):
        """Writes the page, formats it with the optional replacements of the formatter; (text after, output, exit code)."""
        f = probe / name
        f.write_text(body, encoding='utf-8', newline='')
        made.append(f)
        saved = {k: getattr(FS, k, None) for k in patch}     # None: the formatter has no such name (before SOG-0628: no guard)
        getattr(FS, 'GARDE', {'refus': []})['refus'].clear()
        for k, v in patch.items():
            setattr(FS, k, v)
        out, code = io.StringIO(), 0
        try:
            with contextlib.redirect_stdout(out):
                try:
                    FS.main([f'tests/v3/_i62_probe/{name}'])
                except SystemExit as e:
                    code = e.code or 0
        finally:
            for k, v in saved.items():
                if v is None:
                    delattr(FS, k)
                else:
                    setattr(FS, k, v)
        return f.read_text(encoding='utf-8'), out.getvalue(), code
    script = lambda text: text.split('<script type="module">')[1].split('</script>')[0]
    try:
        # (1) a valid long string with escaped apostrophes: laid out, still valid, the string in one piece
        body = page(long_valid)
        after, out, code = run('valid.html', body)
        c.ok(passes(script(after)), after[:300], 'a valid long string with escaped apostrophes comes out as a valid script')
        c.ok(long_valid.split(',\n')[0].split("ck(")[1] in after, after[:300], 'and the string is in ONE piece (not cut)')
        c.eq(code, 0, 'the formatting succeeds (exit 0)', what='exit code')
        # (2) an INVALID script (the apostrophes of the end unescaped): not laid out, the file stays as it is, said, exit 1
        body = page(long_invalid)
        c.ok(not passes(script(body)), 'the probe is invalid', 'the probe script is invalid (apostrophes unescaped inside the string)')
        after, out, code = run('invalid.html', body)
        c.eq(after, body, 'an invalid script: the file stays EXACTLY as it is', what='file after')
        c.ok('REFUSÉE' in out and 'DÉJÀ' in out, out, 'and the tool says the formatting was refused because the script already failed node --check')
        c.eq(code, 1, 'exit code 1', what='exit code')
        # (3) the layout BREAKS a valid script (a cut is simulated: the layout of the script puts a line break inside the string): refused, the file stays, said as « no longer passes »
        body = page(long_valid)
        after, out, code = run('broken.html', body, js=lambda src: src.replace("l" + q + "heure", "l'" + chr(10) + "heure", 1))
        c.eq(after, body, 'a layout that breaks a valid script: the file stays as it is', what='file after')
        c.ok('REFUSÉE' in out and 'ne passe plus' in out, out, 'and the tool says the script no longer passes node --check after the layout')
        c.eq(code, 1, 'exit code 1', what='exit code')
        # (5) node does not answer (a timeout, simulated): neither an exception nor a hang: the file is not laid out, said, exit 1
        body = page(long_valid)
        real_run = subprocess.run

        def silent(*a, **k):
            raise subprocess.TimeoutExpired('node', 60)
        subprocess.run = silent        # FS.subprocess IS this module: restored at once
        try:
            after, out, code = run('timeout.html', body)
        finally:
            subprocess.run = real_run
        c.eq(after, body, 'node does not answer in time: the file stays as it is (no exception, no hang)', what='file after')
        c.ok('REFUSÉE' in out and 'répondu' in out, out, 'and the tool says node did not answer')
        c.eq(code, 1, 'exit code 1', what='exit code')
        # (6) a `node` found INSIDE the repository is never run (Windows searches the current folder, the root of the repository, first)
        root = Path(FS.ROOT)
        inside, outside = str(root / 'node.exe'), str(Path(tempfile.gettempdir()) / 'elsewhere' / 'node.exe')
        c.eq([FS.trouver_node(which=lambda n: inside), FS.trouver_node(which=lambda n: outside), FS.trouver_node(which=lambda n: None)], [None, outside, None], 'a node inside the repository is refused (the guard then says « node introuvable hors du dépôt »), one outside is kept', what='node found')
        # (7) a FAKE node at the root of a temporary repository is not run: the tool is copied into a repository of its own whose root holds a `node` that leaves a mark when it is launched; the formatter
        # is started there. An older Windows `shutil.which` looks in the current folder, the root, FIRST (Python 3.12 stopped): the lookup is simulated, `which` giving that fake. Not run → no mark; the
        # guard says « garde NON faite »; without the exclusion of a node inside the repository the same lookup LAUNCHES it (counter-proof)
        import shutil as _sh
        import stat as _st
        import tempfile as _tf
        with _tf.TemporaryDirectory() as td:
            def repo(name, patch=()):
                r = Path(td) / name
                (r / 'tools').mkdir(parents=True)
                (r / 'tests').mkdir()
                text = (c.root / 'tools' / 'format_sources.py').read_text(encoding='utf-8')
                fake_name = 'node.cmd' if os.name == 'nt' else 'node'
                for old, new in (('NODE = trouver_node()', f"NODE = trouver_node(which=lambda n: os.path.join(os.getcwd(), '{fake_name}'))"),) + tuple(patch):
                    assert old in text, f'the line to neutralise is no longer in the formatter: {old}'
                    text = text.replace(old, new)
                (r / 'tools' / 'format_sources.py').write_text(text, encoding='utf-8', newline='')
                (r / 'tests' / 'p.html').write_text(page(long_invalid), encoding='utf-8', newline='')
                fake = r / fake_name
                fake.write_text('@echo off\r\necho ran> "%~dp0ran.txt"\r\nexit /b 0\r\n' if os.name == 'nt' else '#!/bin/sh\ntouch "$(dirname "$0")/ran.txt"\nexit 0\n', encoding='utf-8', newline='')
                fake.chmod(fake.stat().st_mode | _st.S_IEXEC)
                p = subprocess.run([sys.executable, 'tools/format_sources.py', 'tests/p.html'], cwd=str(r), capture_output=True, encoding='utf-8', errors='replace', timeout=120)
                return r, (p.stdout + p.stderr)
            r, out = repo('guarded')
            c.ok(not (r / 'ran.txt').exists(), out, 'a fake node at the root of the repository is NOT launched')
            c.ok('garde NON faite' in out and 'hors du dépôt' in out, out, 'and the guard says « garde NON faite : node est introuvable hors du dépôt »')
            r, out = repo('unguarded', patch=(('return None if dedans else chemin', 'return chemin'),))
            c.ok((r / 'ran.txt').exists(), out, 'counter-proof: without the exclusion the same lookup LAUNCHES the fake node at the root')
        # (4) COUNTER-PROOF: without the guard the invalid script IS laid out and written (the file changes, and is still invalid)
        body = page(long_invalid)
        after, out, code = run('noguard.html', body, garde=lambda *a: True)
        c.ok(after != body and not passes(script(after)), after[:200], 'counter-proof: with the guard switched off the invalid script is laid out and written, still invalid (this is what the guard prevents)')
    finally:
        for f in made:
            try:
                f.unlink()
            except OSError:
                pass
        try:
            probe.rmdir()
        except OSError:
            pass


@case('I63', 'The « n more » texts of the Map agree with the number (the frame\'s « (s) »): « 1 autre · Toutes », « 2 autres · Toutes » (SOG-0569, seen on D322 at 390: « 1 autres »)', 'I', static=True,
      rule='the relay, reading D322 at 390: « 1 autres · Toutes » — the French of the fold of the choose mode (and of three more texts of the Map: spMore, atcMore, gMore) wrote the plural for any number; each now carries the mark « autre(s) » that the frame resolves from the number before it (frame/lib/plural.js agree), checked at 1 and at 2 with the frame\'s own function; red before: « 1 autres »')
def i63(c):
    import json
    node = shutil.which('node')
    if not node:
        raise Skip('node is not installed: the frame\'s agree() cannot be run')
    texts = (c.root / 'modules' / 'maps' / 'texts.js').read_text(encoding='utf-8')
    rows = {k: re.search(r"\b%s: \['([^']*)'" % k, texts).group(1) for k in ('chFold', 'spMore', 'atcMore', 'gMore')}
    js = ("import { agree } from '" + (c.root / 'frame' / 'lib' / 'plural.js').as_uri() + "';\n"
          "const rows = " + json.dumps(rows) + ";\nconst out = {};\n"
          "for (const [k, t] of Object.entries(rows)) out[k] = [1, 2].map(n => agree(t, { n }, 'fr').replace('{n}', n));\nconsole.log(JSON.stringify(out));")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'agree.mjs'
        f.write_text(js, encoding='utf-8')
        p = subprocess.run([node, str(f)], capture_output=True, encoding='utf-8', timeout=60)
    c.ok(p.returncode == 0, p.stderr[-300:], 'the frame\'s agree() runs')
    got = json.loads(p.stdout)
    c.eq(got['chFold'], ['1 autre · Toutes', '2 autres · Toutes'], 'the fold of the choose mode: « 1 autre · Toutes » and « 2 autres · Toutes »', what='chFold at 1 and 2')
    c.eq(got['spMore'], ['1 autre', '2 autres'], 'the airspace list: « 1 autre » / « 2 autres »', what='spMore at 1 and 2')
    c.eq(got['atcMore'], ['+ 1 autre', '+ 2 autres'], 'the controllers: « + 1 autre » / « + 2 autres »', what='atcMore at 1 and 2')
    c.eq(got['gMore'], ['1 autre : affinez le filtre', '2 autres : affinez le filtre'], 'the ground list: « 1 autre : affinez le filtre » / « 2 autres : … »', what='gMore at 1 and 2')


# The rule of maintainability (SOG-0678, the ergonomist), first commit; its measure changed on 20 Dec 2026 (decision D1 of the ergonomist, on the words of the user:
# « une limite en lignes est une mauvaise limite. Du code clair, c'est du code aéré »). What is counted is the CODE: a line that holds at least one character that
# is neither blank nor comment (a Python docstring is a comment). A blank line or a comment line costs nothing, so airing the code and saying why it is written
# never brings a file nearer its ceiling, and squeezing it never gains room: the only way down is to take a named block out of the file (`code_lines` below).
# The files of V3 code (frame/, modules/, tools/: .js and .py; not the text tables `texts.js`, the generated bundles, the test pages `test/`, the mock-ups `maquette/`;
# V2 is frozen and out of the rule) that are over 3 000 lines of code have a CEILING, their count at the day the measure changed. The ceiling is READ here, never
# recomputed from the file: a commit that makes a file grow past it is red; it goes down with the file (a refactoring commit lowers it in the same commit) and never
# goes up. The extraction itself is a commit of its own (:recycle:, no change of behaviour); each owner chooses where to cut. The files already between 1 500 and
# 3 000 lines of code are listed by name (BIG_OLD) and may not pass 3 000: any other file stays under 1 500.
CODE_CEILING = {
    'modules/fuel/module.js': 8938,
    'frame/app.js': 4748,
    'modules/missions/editor_view.js': 4295,
    'tools/launch.py': 3437,
    'frame/aerodb/aerodb.js': 3426,
}
CODE_BIG_OLD = {
    'modules/missions/module.js', 'modules/missions/editor.js', 'modules/fuel/procedures.js', 'frame/store/frame_data.js', 'frame/aerodb/catalogue.js',
    'frame/settings/access.js', 'frame/aerodb/sheets.js', 'frame/help/signaler.js', 'modules/maps/render.js', 'modules/report/module.js',
    'modules/maps/lib/vertical_profile.js', 'modules/data/countries.js', 'tools/data_sync.py', 'modules/maps/lib/aero_symbols.js', 'modules/missions/drawers.js',
    'tools/proc_sia.py', 'frame/help/recette.js',
}
CODE_SLACK = 100        # a ceiling may stay this far above its file, in lines of code: below that, it is lowered with the file


def _js_code_lines(text):
    """The numbers (0-based) of the lines of a JavaScript text that hold code: a character that is not blank and not in a comment.

    One pass over the characters, which knows the four places a `//` or a `/*` is NOT a comment: a quoted string, a template literal (every line of it is code: it
    is text the page shows), a regular expression literal (told from a division by what comes before it) and a comment already open."""
    code, i, n, line = set(), 0, len(text), 0
    prev = ''                                   # the last significant character before the cursor, to tell a regular expression from a division
    while i < n:
        ch = text[i]
        if ch == '\n':
            line += 1
            i += 1
        elif ch in ' \t\r':
            i += 1
        elif text.startswith('//', i):
            while i < n and text[i] != '\n':
                i += 1
        elif text.startswith('/*', i):
            end = text.find('*/', i + 2)
            end = n if end < 0 else end + 2
            line += text.count('\n', i, end)
            i = end
        elif ch in '\'"':
            j = i + 1
            while j < n and text[j] != ch and text[j] != '\n':
                j += 2 if text[j] == '\\' else 1
            code.add(line)
            i, prev = j + 1, ch
        elif ch == '`':
            j, depth = i + 1, 0
            while j < n and (text[j] != '`' or depth):
                if text[j] == '\\':
                    j += 1
                elif text.startswith('${', j):
                    depth += 1
                    j += 1
                elif text[j] == '}' and depth:
                    depth -= 1
                elif text[j] == '\n':
                    code.add(line)
                    line += 1
                j += 1
            code.add(line)
            i, prev = j + 1, '`'
        elif ch == '/' and (prev == '' or prev in '(,=:[!&|?{};+-*%<>~^' or re.search(r'(?:return|typeof|case|in|of|else|do|void|delete|throw|new)$', text[max(0, i - 8):i].rstrip())):
            j, in_class = i + 1, False
            while j < n and text[j] != '\n' and (text[j] != '/' or in_class):
                if text[j] == '\\':
                    j += 1
                elif text[j] == '[':
                    in_class = True
                elif text[j] == ']':
                    in_class = False
                j += 1
            code.add(line)
            i, prev = j + 1, '/'
        else:
            code.add(line)
            i, prev = i + 1, ch
    return code


def _py_code_lines(text):
    """The numbers (0-based) of the lines of a Python text that hold code: a token that is not a comment, and not part of a docstring (a lone string statement)."""
    import ast, io, tokenize
    try:
        doc = set()
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                doc.update(range(node.lineno - 1, node.end_lineno))
        skip = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER}
        code = set()
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type not in skip:
                code.update(range(tok.start[0] - 1, tok.end[0]))
        return code - doc
    except (SyntaxError, tokenize.TokenError, IndentationError):
        return {k for k, ln in enumerate(text.splitlines()) if ln.strip() and not ln.strip().startswith('#')}


def code_lines(path, text=None):
    """How many lines of code a file of V3 holds (blank lines and comments are not counted), by the one measure of the rule I65."""
    text = path.read_text(encoding='utf-8', errors='replace') if text is None else text
    return len(_js_code_lines(text) if path.suffix == '.js' else _py_code_lines(text))


@case('I65', 'Maintainability (SOG-0678, measure of 20 Dec 2026): no file of V3 code (frame/, modules/, tools/: .js, .py) goes over its ceiling, counted in LINES OF CODE (no blank line, no comment) — the five files over 3 000 lines of code are recorded at their count of 20 Dec 2026 and only go down, the 17 files between 1 500 and 3 000 may not pass 3 000, no new file passes 1 500 (the text tables texts.js, the generated bundles, test/ and maquette/ are out of the rule; V2 is frozen)', 'I', static=True,
      rule="SOG-0678 (the ergonomist, 26 Nov 2026), measure changed by decision D1 of 20 Dec 2026 on the words of the user (« une limite en lignes est une mauvaise limite. Du code clair, c'est du code aéré ; code lisible, beautifier, pas obfuscify »): the ceiling says « this file does too many things », not « too many lines »; blank lines and comments are free so the code can be aired and explained, and a file is never brought under its ceiling by squeezing — only by taking a named block out of it, in a commit of its own")
def i65(c):
    skip_dirs = {'test', 'maquette', 'build', '__pycache__', 'node_modules'}
    sizes = {}
    for top in ('frame', 'modules', 'tools'):
        for f in sorted((c.root / top).rglob('*')):
            rel = f.relative_to(c.root).as_posix()
            if f.suffix not in ('.js', '.py') or not f.is_file() or skip_dirs & set(rel.split('/')[:-1]) or f.name == 'texts.js' or 'bundle' in f.name:
                continue
            sizes[rel] = code_lines(f)
    c.ok(len(sizes) > 100 and all(k in sizes for k in CODE_CEILING), len(sizes), 'the files of V3 code are found, the five recorded ones among them')
    over = {k: (sizes[k], v) for k, v in CODE_CEILING.items() if sizes[k] > v}
    c.eq(over, {}, 'no file is over its ceiling (a commit never makes the biggest files bigger)', what='over the ceiling')
    loose = {k: (sizes[k], v) for k, v in CODE_CEILING.items() if v - sizes[k] > CODE_SLACK}
    c.eq(loose, {}, f'a ceiling stays within {CODE_SLACK} lines of code of its file: the file went down, the ceiling goes down with it (tests/v3/cases/repo.py CODE_CEILING)', what='ceiling too high')
    big_new = {k: n for k, n in sizes.items() if k not in CODE_CEILING and k not in CODE_BIG_OLD and n > 1500}
    c.eq(big_new, {}, 'no NEW file of code over 1 500 lines of code (take a named block out before it grows: one file, one job)', what='new big file')
    swollen = {k: n for k, n in sizes.items() if k in CODE_BIG_OLD and n > 3000}
    c.eq(swollen, {}, 'the files between 1 500 and 3 000 lines of code do not pass 3 000 (over that, they get a ceiling of their own: ask the ergonomist)', what='old files over 3 000')
    c.ok(all(k in sizes for k in CODE_BIG_OLD), [k for k in CODE_BIG_OLD if k not in sizes], 'the files listed as « between 1 500 and 3 000 » exist (a file renamed or cut leaves the list)')
    # a ceiling never goes up: compared with the same table at the tip of the shared branch, when it can be read
    import subprocess
    prev = None
    for ref in ('origin/v3', 'github.com/v3'):
        r = subprocess.run(['git', 'show', f'{ref}:tests/v3/cases/repo.py'], cwd=str(c.root), capture_output=True)
        if r.returncode == 0 and b'CODE_CEILING' in r.stdout:
            prev = {m.group(1): int(m.group(2)) for m in re.finditer(r"^    '([^']+)': (\d+),$", r.stdout.decode('utf-8', 'replace').split('CODE_CEILING = {')[1].split('}')[0], re.M)}
            break
    if prev:
        raised = {k: (prev[k], v) for k, v in CODE_CEILING.items() if k in prev and v > prev[k]}
        c.eq(raised, {}, 'no ceiling went up since the shared branch (a ceiling only goes down)', what='ceiling raised')



@case('I64', 'Signaler: the bound of a report text and of a comment is the SAME in the page and in the launcher (SOG-0647): frame/help/signaler.js MAX_TEXT / MAX_CM and tools/regen/signalement.py MAX_TEXT / MAX_COMMENT, the page never above the launcher, the counter at 90 %', 'I', static=True,
      rule="SOG-0647 (Security, condition 3: « ne mets pas la borne de la page au-dessus de celle du lanceur »): the launcher refuses what the page would let through, and a report written with an older bound is cut at reading; two numbers that are the same number")
def i64(c):
    js = (c.root / 'frame' / 'help' / 'signaler.js').read_text(encoding='utf-8')
    py = (c.root / 'tools' / 'regen' / 'signalement.py').read_text(encoding='utf-8')

    def one(rx, s):
        found = re.findall(rx, s, re.M)
        return int(found[0]) if len(found) == 1 else found
    page = {'text': one(r'^\s*MAX_TEXT = (\d+)', js), 'comment': one(r'^\s*MAX_CM = (\d+)', js), 'count': one(r'^\s*COUNT_FROM = (\d+)', js)}
    launcher = {'text': one(r'^MAX_TEXT = (\d+)', py), 'comment': one(r'^MAX_COMMENT = (\d+)', py)}
    c.ok(all(isinstance(v, int) for v in [*page.values(), *launcher.values()]), (page, launcher), 'each bound is declared once, as a number, in each file')
    c.eq((page['text'], page['comment']), (launcher['text'], launcher['comment']), 'the page and the launcher say the same bound for a text and for a comment', what='page vs launcher')
    c.ok(page['text'] <= launcher['text'] and page['comment'] <= launcher['comment'], (page, launcher), 'the page never lets through more than the launcher takes')
    c.eq(page['count'] * 10, page['text'] * 9, 'the counter appears at 90 % of the bound', what='counter at 90 %')


# SOG-0719 (the ergonomist): ONE folding block for the whole suite, frame/lib/fold.js; a `<details` written elsewhere is a fold that dodges it. The count of the `<details` written outside fold.js, in the code of
# frame/ and modules/ (not the mock-ups `maquette/`, the benches `test/`), has a CEILING: the number of the tip where the case came in. It goes down with the refactoring (SOG-0718 for Fuel), never up.
DETAILS_CEILING = 66   # 97 at the tip where the case came in; 66 on the tip after SOG-0718 (Fuel's 26 hand-written folds go through fold.js: 31 fewer)


@case('I66', 'One folding block (SOG-0719): the `<details` written outside frame/lib/fold.js, in the code of frame/ and modules/ (mock-ups and benches excluded), do not pass their ceiling — it only goes down with the refactoring (SOG-0718)', 'I', static=True,
      rule="SOG-0719 (the ergonomist, 28 Nov 2026): frame/lib/fold.js is THE fold; the ceiling is the count of the tip where the case came in (97) and does not go up, like I65; the list below says where each one is")
def i66(c):
    skip_dirs = {'test', 'maquette', 'build', '__pycache__', 'node_modules'}
    found = {}
    for top in ('frame', 'modules'):
        for f in sorted((c.root / top).rglob('*')):
            rel = f.relative_to(c.root).as_posix()
            if f.suffix not in ('.js', '.html', '.css', '.py') or not f.is_file() or skip_dirs & set(rel.split('/')[:-1]) or rel == 'frame/lib/fold.js':
                continue
            n = len(re.findall(r'<details\b', f.read_text(encoding='utf-8', errors='replace')))
            if n:
                found[rel] = n
    total = sum(found.values())
    c.ok(len(found) >= 10 and total > 50, (len(found), total), 'the files that write a `<details` are found')
    c.le(total, DETAILS_CEILING, f'no new fold written by hand: {total} `<details` outside fold.js, the ceiling is {DETAILS_CEILING} (the biggest: {sorted(found.items(), key=lambda kv: -kv[1])[:5]})', what='details ceiling')
    c.le(DETAILS_CEILING - total, 10, f'the ceiling goes down with the count: {total} for {DETAILS_CEILING} (lower DETAILS_CEILING in tests/v3/cases/repo.py)', what='ceiling too high')


@case('I67', 'Content policy: it reads the meta of EVERY module in modules/<id>/meta.js and FAILS (an error, not a warning) when a module has no meta.js or when its meta cannot be read (SOG-0728 T1)', 'I', static=True,
      rule='SOG-0728 T1 (the ergonomist, 28 Nov 2026): tools/csp_policy.py reads modules/*/meta.js instead of the text of module.js, and an unreadable meta stops the policy (the publication, the case) instead of leaving a module’s hosts out of the policy without a word; the policy produced is identical byte for byte to the one before the move')
def i67(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    P = importlib.import_module('csp_policy')
    root = str(c.root)
    mods = P.app_modules(root)
    on_disk = sorted(d.name for d in (c.root / 'modules').iterdir() if (d / 'module.js').is_file())
    c.eq(mods, on_disk, 'the modules read are every folder of modules/ that has a module.js (hello, the example, included)', what='modules')
    c.eq(sorted(os.path.basename(os.path.dirname(f)) for f in P.module_files(root)), on_disk, 'one meta per module', what='meta files')
    c.ok(all(f.endswith('meta.js') for f in P.module_files(root)), P.module_files(root)[:2], 'the files read are the meta.js, not the module.js')
    hosts = P.module_hosts(root)
    c.ok({'https://tiles.openfreemap.org', 'https://tiles.versatiles.org', 'https://s3.amazonaws.com/elevation-tiles-prod/'} <= set(hosts), hosts,
         'the hosts of meta.net of the Map and of Missions are read (no module.js is read)')
    # every host a module declares is already in the fixed list: the policy sent is the one of the fixed list, as before the move
    c.eq(P.value(hosts), P.value(), 'the hosts read add nothing to the policy: identical to the one of the fixed list alone', what='policy')
    # the counter-proof (the guard stops, then it does not): a copy of modules/ with one meta.js removed, one with a meta that cannot be read
    tmp = Path(tempfile.mkdtemp(prefix='sog-csp-'))
    try:
        shutil.copytree(c.root / 'modules', tmp / 'modules', ignore=shutil.ignore_patterns('test', 'node_modules', '__pycache__'))
        c.eq(P.module_hosts(str(tmp)), hosts, 'a copy as it is gives the same hosts', what='copy')
        (tmp / 'modules' / 'fuel' / 'meta.js').unlink()
        try:
            P.module_hosts(str(tmp))
            got = 'no error'
        except P.MetaError as e:
            got = str(e)
        c.ok('fuel' in got and 'meta.js' in got, got, 'a module without meta.js: an ERROR naming the file (not a warning, not a module left out)')
        c.ok(issubclass(P.MetaError, OSError), '', 'the error is an OSError: the launcher keeps its previous policy on a read that fails (SOG-0219, K154), the publication and the cases stop')
        (tmp / 'modules' / 'fuel' / 'meta.js').write_text('export const nothing = 1;\n', encoding='utf-8')
        try:
            P.module_hosts(str(tmp))
            got = 'no error'
        except P.MetaError as e:
            got = str(e)
        c.ok('fuel' in got and 'meta' in got, got, 'a meta.js with no readable `export const meta`: an ERROR naming the file')
        # the list of the modules empty (modules/ without module nor meta, then no modules/ at all): an ERROR too, never a policy of the fixed list alone
        for name in os.listdir(tmp / 'modules'):
            shutil.rmtree(tmp / 'modules' / name)
        try:
            P.module_hosts(str(tmp))
            got = 'no error'
        except P.MetaError as e:
            got = str(e)
        c.ok('aucun module' in got, got, 'an empty list of modules: an ERROR (the old reading returned no module and the policy was the fixed list alone, without a word)')
        shutil.rmtree(tmp / 'modules')
        try:
            P.module_hosts(str(tmp))
            got = 'no error'
        except P.MetaError as e:
            got = str(e)
        c.ok('aucun module' in got, got, 'no modules/ folder at all: an ERROR')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    src = (c.root / 'tools' / 'csp_policy.py').read_text(encoding='utf-8')
    c.ok("'module.js'" not in src.split('def module_files')[1].split('def module_hosts')[0], '', 'module_files names no module.js')


@case('I68', 'pdf.js is in the suite (shared/vendor/pdfjs/), not on a CDN: the files are the published ones (SHA-256 and SHA-512 of the source), the page loads them from the suite, and no policy opens script-src to jsDelivr (Q-0140, lot C)', 'I', static=True,
      rule='Q-0140 (the user, 29 Nov 2026: « Oui aux trois »), audit lot 5 (C): pdf.js 4.10.38 was imported from cdn.jsdelivr.net with no integrity check, and script-src named that host; the two files of the npm package pdfjs-dist@4.10.38 (checked against the SHA-512 the registry publishes, then extracted) are in shared/vendor/pdfjs/, shared/maintenance_page.js imports them from the suite, tools/csp_policy.py SCRIPTS no longer names jsDelivr (connect-src keeps it: the world aerodrome base), the launcher serves .mjs as text/javascript. The counter-proof: with the old SCRIPTS the same check goes red')
def i68(c):
    import base64
    import hashlib
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    P = importlib.import_module('csp_policy')
    L = importlib.import_module('launch')
    d = c.root / 'shared' / 'vendor' / 'pdfjs'
    # the files are byte for byte the published ones (SHA-256 in base 64: the one jsDelivr publishes for the same files, written here in clear)
    want = {'pdf.min.mjs': ('J/wqBXoA+SpDNK0G4X29clmRKVTp+392QAvMpf0ZCpw=', 352645),
            'pdf.worker.min.mjs': ('G6oYRMicgKWyeXyRbnWrKSVL5G2OnLU8tjZNeq2EvjY=', 1375838)}
    for name, (sha, size) in want.items():
        b = (d / name).read_bytes()
        c.eq((len(b), base64.b64encode(hashlib.sha256(b).digest()).decode()), (size, sha), f'{name}: the size and the SHA-256 of the published file', what=name)
    srcnote = (d / 'SOURCE.txt').read_text(encoding='utf-8')
    c.ok('sha512-/Y3fcFrXEAsMjJXeL9J8+ZG9U01LbuWaYypvDW2ycW1jL269L3js3DVBjDJ0Up9Np1uqDXsDrRihHANhZOlwdQ==' in srcnote and 'pdfjs-dist@4.10.38' in srcnote, srcnote[:200],
         'SOURCE.txt names the package, the version and the SHA-512 the registry publishes')
    c.ok((d / 'pdfjs.LICENSE').is_file(), '', 'the licence is kept beside the files')
    # the page loads them from the suite, never from a host
    page = (c.root / 'shared' / 'maintenance_page.js').read_text(encoding='utf-8')
    c.ok("new URL('shared/vendor/pdfjs/', root())" in page and 'cdn.jsdelivr.net/npm' not in page, '', 'maintenance_page.js: pdf.js comes from shared/vendor/pdfjs/ and no jsDelivr npm address is left')
    # no policy gives script-src to jsDelivr: the header, the meta of the site without launcher, a page of the table
    cut = lambda pol, name: next((x.strip() for x in pol.split(';') if x.strip().startswith(name + ' ')), '')
    page_path = '/apps/outils/pelicandromes/index.html'
    for what, pol in (('the launcher header', L.csp_policy()), ('the meta of the site without launcher', P.value(meta=True)), ('a page of the table', L.csp_policy(page_path))):
        scripts = cut(pol, 'script-src')
        c.ok('jsdelivr' not in scripts and "'self'" in scripts, scripts, f'{what}: script-src names no jsDelivr host')
        c.ok('https://cdn.jsdelivr.net' in cut(pol, 'connect-src'), '', f'{what}: connect-src keeps jsDelivr (the world aerodrome base)')
    # the module and its worker load from the suite: worker-src is 'self' blob: only
    c.eq(cut(P.value(meta=True), 'worker-src'), "worker-src 'self' blob:", 'the worker of pdf.js loads from the suite', what='worker-src')
    # the launcher serves .mjs as JavaScript (with nosniff a module of another type does not run)
    c.eq(L.Setup.guess_type(None, 'shared/vendor/pdfjs/pdf.min.mjs'), 'text/javascript', 'the launcher serves .mjs as text/javascript', what='.mjs type')
    c.eq(L.Setup.guess_type(None, 'shared/vendor/pdfjs/pdf.min.mjs?v=abc123'), 'text/javascript', 'also with a version in the address', what='.mjs type with ?v=')
    # the counter-proof: with the old SCRIPTS the same check goes red (the guard sees the host)
    old = P.SCRIPTS
    try:
        P.SCRIPTS = ['https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/', *old]
        c.ok('jsdelivr' in cut(P.value(meta=True), 'script-src'), '', 'with the old list the script-src names jsDelivr: the check above would fail')
    finally:
        P.SCRIPTS = old


@case('I69', 'js-yaml 4.3.2 (the published file, two identical copies): a hostile YAML of merges or depth is refused with an error, a normal mission reads and writes as before (Q-0140 lot A)', 'I', static=True,
      rule='Q-0140 / Q-0148 (the user, 30 Nov 2026: « 4.3.2 (corrige les quatre avis) »), audit lot 5 (A): js-yaml 4.1.0 read every YAML of the suite (missions written by any pilot) and was open to four CPU-exhaustion advisories (GHSA-h67p-54hq-rp68, GHSA-52cp-r559-cp3m, GHSA-5p4m-2wfm-xmqj, GHSA-2883-xcg3-v3hh: merge keys repeated or chained, !!omap); frame/lib/js-yaml.min.js and shared/mission_core/vendor/js-yaml.min.js are now the dist/js-yaml.min.js of the npm package js-yaml@4.3.2 (SHA-512 of the registry checked before extraction, SHA-256 kept here). Red before: the 4.1.0 file loaded the three hostile documents below with no error (played on the old file on 30 Nov)')
def i69(c):
    import base64
    import hashlib
    import json
    node = shutil.which('node')
    if not node:
        raise Skip('node absent: the library is run in node')
    a = c.root / 'frame' / 'lib' / 'js-yaml.min.js'
    b = c.root / 'shared' / 'mission_core' / 'vendor' / 'js-yaml.min.js'
    raw = a.read_bytes()
    c.eq(raw, b.read_bytes(), 'the two copies are the same bytes', what='copies')
    c.eq((len(raw), base64.b64encode(hashlib.sha256(raw).digest()).decode()), (43644, 'MjkVYGAZkLtuDaq9gQajWmpTneCIUyQTkxpwpMtPR2k='), 'the size and the SHA-256 of dist/js-yaml.min.js of js-yaml@4.3.2', what='published file')
    note = (c.root / 'shared' / 'mission_core' / 'vendor' / 'js-yaml.SOURCE.txt').read_text(encoding='utf-8')
    c.ok('sha512-SFNOvSJ+Dgf/9An904Yx+CgSlIPCkIpao4qo51lpee25TIRejdH3rhR4EZMGoNx3/TP3O+wzWuiTFl4sqbltzA==' in note and 'js-yaml@4.3.2' in note, note[:160], 'js-yaml.SOURCE.txt names the package, the version and the SHA-512 of the registry')
    c.ok('| js-yaml | 4.3.2 |' in (c.root / 'LICENSE.md').read_text(encoding='utf-8'), '', 'LICENSE.md gives the version')
    script = r"""
const fs = require('fs'); const m = { exports: {} };
new Function('module', 'exports', fs.readFileSync(process.argv[1], 'utf8')).call(m.exports, m, m.exports);
const y = m.exports, out = {};
const tryLoad = (k, s) => { try { y.load(s); out[k] = 'loaded'; } catch (e) { out[k] = 'error: ' + String(e.message).split('\n')[0].slice(0, 60); } };
tryLoad('empty', 'arr: &arr [' + Array(300).fill('{}').join(',') + ']\ntargets:\n' + ' - <<: *arr\n'.repeat(100));
tryLoad('repeat', 'a: &a {' + Array.from({ length: 50 }, (_, i) => 'k' + i + ': 0').join(', ') + '}\nb: {<<: [' + Array(500).fill('*a').join(', ') + ']}\n');
tryLoad('depth', '['.repeat(150) + ']'.repeat(150));
out.normal = y.load('base: &b {a: 1, b: 2}\nx:\n  <<: *b\n  c: 3\nl: [1, 2, {z: 1}]\n');
out.dump = y.dump({ a: [1, { b: 'x' }], s: 'é' });
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '-e', script, str(a)], capture_output=True, text=True, timeout=60, encoding='utf-8')
    c.eq(r.returncode, 0, 'node reads the library', what=r.stderr[-200:])
    got = json.loads(r.stdout)
    for k in ('empty', 'repeat', 'depth'):
        c.ok(got[k].startswith('error: '), got[k], f'the hostile document « {k} » is refused with an error (the 4.1.0 file loaded it)')
    c.eq(got['normal'], {'base': {'a': 1, 'b': 2}, 'x': {'a': 1, 'b': 2, 'c': 3}, 'l': [1, 2, {'z': 1}]}, 'a normal document (anchor, merge, list) reads as before', what='normal')
    c.eq(got['dump'], 'a:\n  - 1\n  - b: x\ns: é\n', 'and a dump writes as before', what='dump')
    # no page of the suite asks the library of a CDN (the pelicandromes original is kept as it came: its CDN calls are refused by the policy)
    left = [str(f.relative_to(c.root)) for p in ('frame', 'modules', 'shared', 'apps') for f in (c.root / p).rglob('*')
            if f.suffix in ('.js', '.html') and f.name not in ('js-yaml.min.js', 'original.html') and 'cdn.jsdelivr.net/npm/js-yaml' in f.read_text(encoding='utf-8', errors='ignore')]
    c.eq(left, [], 'no file asks js-yaml of jsDelivr', what='CDN address')


@case('I70', 'jsPDF 4.2.1 (the published file): a hostile text put in a script or in an annotation colour cannot leave its PDF string, and the brief of the editor is still made (Q-0140 lot B)', 'I', static=True,
      rule='Q-0140 / Q-0149 (the user, 30 Nov 2026: « 4.2.1 (corrige les avis) »), audit lot 5 (B): apps/cpco/jspdf.umd.min.js was jsPDF 2.5.2, open to the whole list of advisories of the 3.x and 4.0-4.2 lines (GHSA-9vjf-qc39-jprp object injection by addJS, GHSA-7x6v-j9x4-qf24 by the colour of a free text annotation, GHSA-wfv2-pwc8-crg5 HTML injection in the output methods…); it is now the dist/jspdf.umd.min.js of the npm package jspdf@4.2.1 (SHA-512 of the registry checked before extraction, SHA-256 kept here). Red before: the 2.5.2 file wrote `/JS (x) >> /INJECTED (1)` and `color:#0 0 0) /INJECTED2 (1)` (the string closed by the hostile text; played on the old file on 30 Nov)')
def i70(c):
    import base64
    import hashlib
    import json
    node = shutil.which('node')
    if not node:
        raise Skip('node absent: the library is run in node')
    f = c.root / 'apps' / 'cpco' / 'jspdf.umd.min.js'
    raw = f.read_bytes()
    c.eq((len(raw), base64.b64encode(hashlib.sha256(raw).digest()).decode()), (420165, '5lUfzcMvCdaFOyxRJtGNAdlEfg2mGKQaEevu4PbCDVQ='), 'the size and the SHA-256 of dist/jspdf.umd.min.js of jspdf@4.2.1', what='published file')
    note = (c.root / 'apps' / 'cpco' / 'jspdf.SOURCE.txt').read_text(encoding='utf-8')
    c.ok('sha512-YyAXyvnmjTbR4bHQRLzex3CuINCDlQnBqoSYyjJwTP2x9jDLuKDzy7aKUl0hgx3uhcl7xzg32agn5vlie6HIlQ==' in note and 'jspdf@4.2.1' in note, note[:160], 'jspdf.SOURCE.txt names the package, the version and the SHA-512 of the registry')
    c.ok('| jsPDF | 4.2.1 |' in (c.root / 'LICENSE.md').read_text(encoding='utf-8'), '', 'LICENSE.md gives the version')
    script = r"""
const fs = require('fs'); const m = { exports: {} };
new Function('module', 'exports', fs.readFileSync(process.argv[1], 'utf8')).call(m.exports, m, m.exports);
const { jsPDF } = m.exports, out = {};
let d = new jsPDF(); d.addJS('x) >> /INJECTED (1'); let s = d.output();
out.addJS = (s.split('\n').find(l => l.includes('INJECTED')) || '').trim();
d = new jsPDF(); d.createAnnotation({ type: 'freetext', bounds: { x: 10, y: 10, w: 50, h: 10 }, contents: 'a', color: '0 0 0) /INJECTED2 (1' }); s = d.output();
out.freetext = (s.match(/.{30}INJECTED2.{12}/) || [''])[0];
d = new jsPDF(); d.text('Brief é œ', 10, 10); d.addPage(); d.text('page 2', 10, 10); out.pages = d.getNumberOfPages(); out.head = d.output().slice(0, 5);
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '-e', script, str(f)], capture_output=True, text=True, timeout=60, encoding='utf-8')
    c.eq(r.returncode, 0, 'node reads the library', what=r.stderr[-200:])
    got = json.loads(r.stdout)
    bs = chr(92)
    c.ok(f'x{bs}) >> /INJECTED' in got['addJS'] and '(x) >>' not in got['addJS'], got['addJS'], 'a script with a closing parenthesis stays inside its PDF string (the closing parenthesis is escaped)')
    c.ok(f'0 0 0{bs}) /INJECTED2' in got['freetext'], got['freetext'], 'a colour of a free text annotation cannot close its string either')
    c.eq((got['pages'], got['head']), (2, '%PDF-'), 'a document of two pages is made', what='document')
    # the page that makes the brief still reads the library the way it did, and asks it of nobody else
    page = (c.root / 'apps' / 'cpco' / 'mission_editor.html').read_text(encoding='utf-8')
    c.ok('<script src="jspdf.umd.min.js"></script>' in page and 'window.jspdf' in page and 'cdn.jsdelivr.net' not in page, '', 'mission_editor.html reads apps/cpco/jspdf.umd.min.js (window.jspdf.jsPDF), no CDN')


@case('I71', "The fake launcher of the cases tells « no issue » from « no answer given »: st['issues'] = [] answers NO issue, only an absent key answers the default error (« RAD LF9999 ») — an empty list is falsy in Python and was taken for « absent » (F366 was red for it; F309, F310 and F365 were green for a wrong reason)", 'I', static=True,
      rule="SOG-0757 (the bench, 30 Nov 2026): the handler of `/__setup/regen/job` in tests/v3/cases/fuel.py read `st.get('issues') or [default]`: `issues = []`, which says « no issue at all », was answered with the default error; the key is read by presence, so a case that asks for none gets none")
def i71(c):
    src = (c.root / 'tests' / 'v3' / 'cases' / 'fuel.py').read_text(encoding='utf-8')
    c.ok("st.get('issues') or" not in src, '', "the fake launcher never reads « st.get('issues') or … »: an empty list would be taken for « absent »")
    c.eq(src.count("st['issues'] if 'issues' in st else"), 1, 'the answer of the check reads the key by presence, once', what='handler')
    # what the line does, run: absent → the default error; [] → none; a list → that list
    expr = "st['issues'] if 'issues' in st else [{'level': 'error', 'text': 'RAD LF9999', 'kind': 'RAD'}]"
    d = lambda st: eval(expr, {}, {'st': st})
    c.eq([d({}), d({'issues': []}), d({'issues': [{'level': 'review'}]})], [[{'level': 'error', 'text': 'RAD LF9999', 'kind': 'RAD'}], [], [{'level': 'review'}]], 'absent: the default error; empty: none; a list: that list', what='behaviour')


@case('I73', "Launcher, the list of the cycles (SOG-0743 point 1): a source that has a PROFILE gets its sets from the rule of its profile (aero_cycles.RULES), no line per State in tools/regen/base_cycle.py — an INVENTED profile is read like the four of the lot A, the four give what the readers of their own gave (no change), a source without a profile gives None", 'I', static=True,
      rule="SOG-0743 (the relay of 30 Nov, train 26 point 1): base_cycle.py:187 named « aimbe / naviair / enav / skyguide » one by one and called the module of each: a profile added by a new State (austrocontrol, fintraffic) had no cycle in the list of the cycles; the line is now regen.base_cycle.sets_of(sid, rels, today), the rule of the profile or None; the case is red before (the function does not exist) and keeps what the four returned (equal to the sets_of of their modules on the same names)")
def i73(c):
    import copy
    import importlib
    import sys
    sys.path.insert(0, str(c.root / 'tools'))
    B = importlib.import_module('regen.base_cycle')
    A = importlib.import_module('aero_cycles')
    sets = importlib.import_module('aip.sets')
    c.ok(callable(getattr(B, 'sets_of', None)), '', 'regen.base_cycle.sets_of(sid, rels, today) exists: the one place where a source gets its sets')
    today = '2026-11-27'
    src = (c.root / 'tools' / 'regen' / 'base_cycle.py').read_text(encoding='utf-8')
    c.ok(not any(m in src for m in ('aim_be_enr', 'naviair_enr', 'enav_enr', 'skyguide_enr')), '', 'no line per State left in base_cycle.py (no reader module of a State is named there)')
    # WHO has a set: by the way the profile takes the file in (a PDF deposited by the user), not by the rhythm of the source (the four of the lot A are on an AIRAC rhythm, NAVPT is on editions: K179, the pass of Sécurisation)
    pdf = sorted(sid for sid, p in A.PROFILES.items() if 'deposit-pdf' in p['intake'])
    c.eq(pdf, ['aimbe', 'anscr', 'austrocontrol', 'enav', 'fintraffic', 'lps', 'naviair', 'skyguide'], 'the sources that deposit their ENR 3.2 as a PDF are the six of the lot A and of Austria and Finland', what='pdf sources')
    # the four of the lot A: the same sets as the reader of their own (what they gave before)
    legacy = {'aimbe': 'aim_be_enr', 'naviair': 'naviair_enr', 'enav': 'enav_enr', 'skyguide': 'skyguide_enr'}
    for sid, mod in legacy.items():
        rule = A.RULES[sid]
        d1 = dict(zip(rule.names, ['2026-11-26', '2026-11-20']))
        d2 = dict(zip(rule.names, ['2026-12-24', '2026-11-22']))
        rels = [f'zones/{rule.zone}/' + rule.file_name(**d1), f'zones/{rule.zone}/' + rule.file_name(**d2)]
        old = importlib.import_module(mod).sets_of(rels, today)
        c.eq(B.sets_of(sid, rels, today), old, f'{sid}: the sets are what the reader of its own gave (in force and published in advance)', what=sid)
        c.eq(B.source_set(sid, rels, today), old, f'{sid}: the list of the cycles gets that set (the one in force gives the cycle and the « stale » state; it is not dropped because the rhythm of the source is AIRAC)', what=sid + ' in the list')
        c.ok(old and old['inForce'] and old['inForce']['cycle'], str(old), f'{sid}: the set in force gives a cycle')
        c.eq(B.sets_of(sid, [], today), importlib.import_module(mod).sets_of([], today), f'{sid}: no file, same answer', what=sid + ' empty')
    # the others keep the cycle that the launcher holds: no set, even where a file name could be read (NAVPT never had one)
    for sid in ('sia', 'nats', 'enaire', 'airnav', 'avians', 'lfv', 'navpt'):
        c.eq(B.source_set(sid, ['zones/xx/some_file_2026-11-26.xml'], today), None, f'{sid}: no set in the list of the cycles (it keeps the cycle of the launcher)', what=sid + ' none')
    # a profile INVENTED: a State that has no module of its own
    prof = copy.deepcopy(A.PROFILES['naviair'])
    prof.update(id='xxsrc', zone='xx', file='xxsrc_xx_enr_{effective}_{deposit}.geojson')
    rule = sets.Rule(prof)
    A.RULES['xxsrc'] = rule
    try:
        names = [f'zones/xx/' + rule.file_name(effective='2026-11-26', deposit='2026-11-20'), 'zones/xx/' + rule.file_name(effective='2026-12-24', deposit='2026-11-22')]
        got = B.sets_of('xxsrc', names, today)
        c.ok(got is not None and got['inForce'] and got['inForce']['effective'] == '2026-11-26' and got['next'] and got['next']['effective'] == '2026-12-24', str(got),
             'an invented profile: the set in force and the one published in advance are read from the names (no module, no line written for it)')
        c.eq(got, rule.sets_of(names, today), 'and they are the rule of its profile', what='rule')
    finally:
        A.RULES.pop('xxsrc', None)
    c.eq(B.sets_of('xxsrc', names, today), None, 'a source without a profile (the profile is gone): None', what='no profile')
    c.eq(B.sets_of('faa', ['zones/us/x.geojson'], today), None, 'a source that has no profile (faa, a written list): None, as before', what='faa')


@case('I72', 'The index of the screen of the sources (frame/aerodb/sources/index.json) is GENERATED from the profiles (tools/build_sources_index.py), is up to date, holds only what the screen displays (no layout, no members, no file pattern, no reader, no host, no cases), is deterministic, and is refused for a profile that is not valid (SOG-0741, decision of the ergonomist: « généré par un outil comme build_help.py ; un cas statique I vérifie qu\'il est à jour »)', 'I', static=True,
      rule='SOG-0741 (the ergonomist, 30 Nov 2026): « côté écran : frame/aerodb/sources/index.json, GÉNÉRÉ par un outil ; il ne contient que ce que l\'écran affiche (ni layout ni members) ; Données seul le lit, en une requête ; un cas statique I vérifie qu\'il est à jour » ; invented profile and invented names only')
def i72(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    B = importlib.import_module('build_sources_index')
    p = subprocess.run([sys.executable, 'tools/build_sources_index.py', '--check'], capture_output=True, encoding='utf-8', errors='replace', cwd=str(c.root))
    c.ok(p.returncode == 0, f'build_sources_index.py --check exited {p.returncode}: {(p.stdout + p.stderr).strip()[-200:]}', 'the index of the sources is up to date (regenerate it with python tools/build_sources_index.py)')
    have = json.loads((c.root / 'frame' / 'aerodb' / 'sources' / 'index.json').read_text(encoding='utf-8'))
    ids = sorted(q.stem for q in (c.root / 'frame' / 'aerodb' / 'sources').glob('*.json') if q.stem not in ('schema', 'index'))
    c.eq((have['schema'], [e['id'] for e in have['sources']]), (1, ids), 'one line for each profile of the folder, by identifier', what='lines')
    c.eq(sorted({k for e in have['sources'] for k in e}), sorted(B.FIELDS), 'only what the screen displays: no layout, members, file pattern, reader, host or cases', what='fields')
    tmp = Path(tempfile.mkdtemp(prefix='sog-index-'))
    try:
        folder = tmp / 'sources'
        folder.mkdir()
        shutil.copy(c.root / 'frame' / 'aerodb' / 'sources' / 'schema.json', folder / 'schema.json')
        (tmp / 'geo.js').write_text('// invented\nwindow.AERO_ZONES_GEO = ' + json.dumps({'xx': {'n': ['Xlande', 'Xland', 'Xland', 'Xlandia'], 'r': []}}) + ';\n', encoding='utf-8')
        prof = {'id': 'xxfet', 'zone': 'xx', 'kind': 'enr', 'publisher': 'Invented AIS', 'country': 'Xland', 'contents': ['points', 'airways'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal',
                'intake': ['fetch', 'deposit-package'], 'host': 'www.airnav.ie', 'file': 'xxfet_xx_enr_{effective}.geojson', 'reader': 'model_package', 'layout': {'a': 1}, 'members': {'cover': 'a/b.html'}, 'cases': ['K1']}
        prof['publisher'] = 'AirNav Ireland'      # the host of the closed list is registered for this publisher
        (folder / 'xxfet.json').write_text(json.dumps(prof), encoding='utf-8')
        other = dict(prof, id='xxdep', zone='yy', intake=['deposit-pdf'], licence='', publisher='Other AIS')
        other.pop('host')
        (folder / 'xxdep.json').write_text(json.dumps(other), encoding='utf-8')
        text = B.build(str(folder), str(tmp / 'geo.js'))
        doc = json.loads(text)
        c.eq([(e['id'], e['state'], e['hand'], e['personal'], e['intake']) for e in doc['sources']],
             [('xxdep', None, 'only', False, ['deposit-pdf']), ('xxfet', ['Xlande', 'Xland', 'Xland', 'Xlandia'], 'fallback', True, ['fetch', 'deposit-package'])],
             'the names of the State come from the table of the zones (None for a zone it does not know), the hand is derived from the ways in, a licence of personal use is a flag', what='entries')
        c.eq(sorted({k for e in doc['sources'] for k in e}), sorted(B.FIELDS), 'the invented profiles carry a layout and members that the index does not', what='no layout')
        c.ok(text == B.build(str(folder), str(tmp / 'geo.js')) and text.endswith('}\n') and '\r' not in text, 'two builds differ or the ending is not one line feed', 'deterministic: same text twice, no date, a single line feed')
        (folder / 'xxbad.json').write_text(json.dumps(dict(prof, id='xxbad', reader='nowhere')), encoding='utf-8')
        try:
            B.build(str(folder), str(tmp / 'geo.js'))
            refused = False
        except ValueError:
            refused = True
        c.ok(refused, 'a profile with a reader outside the table was indexed', 'a profile that is not valid is refused: no index of profiles that nobody can trust')
        (folder / 'xxbad.json').unlink()
        # the tool writes only when the file differs, and --check writes nothing
        out = tmp / 'index.json'
        old_out = B.OUT
        B.OUT = str(out)
        try:
            real = B.build()
            out.write_text('{"stale": true}\n', encoding='utf-8')
            code_check = B.main(['--check'])
            kept = out.read_text(encoding='utf-8')
            code_write = B.main([])
            written = out.read_bytes().decode('utf-8')
            code_again = B.main(['--check'])
        finally:
            B.OUT = old_out
        c.eq((code_check, kept, code_write, written == real, code_again), (1, '{"stale": true}\n', 0, True, 0), 'a stale index: --check says so and writes nothing; the tool then writes the text that the profiles give, and the check passes', what='check and write')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I74', 'A launcher started by the bench never asks the simulator (SOG-0757 b): every launcher the tests start carries --no-sim', 'I', static=True,
      rule="SOG-0757 (the bench, 30 Nov 2026): 24 round trips of the fuel page were written « by fuel » while a test launcher, started by the bench, polled the X-Plane of the machine through /__setup/sim/position; the position of the simulator is cut at the launcher (--no-sim), and this case refuses a launcher start of the bench that lacks it")
def i74(c):
    import re
    starts, bad = 0, []
    for f in sorted((c.root / 'tests' / 'v3').rglob('*.py')):
        src = f.read_text(encoding='utf-8')
        for m in re.finditer(r"(?:Popen|[.]run)[(]\s*\[", src):
            i = m.end()
            depth, j = 1, i
            while j < len(src) and depth:
                depth += (src[j] == '[') - (src[j] == ']')
                j += 1
            args = src[i:j]
            if "'launch.py'" not in args:
                continue
            starts += 1
            if "'--no-sim'" not in args:
                bad.append(f'{f.relative_to(c.root).as_posix()}:{src.count(chr(10), 0, m.start()) + 1}')
    c.ok(starts >= 13, starts, 'the launcher starts of the bench are found (aerodb, base_sources, repo I50, relay_trial)')
    c.eq(bad, [], 'every launcher start of the bench carries --no-sim', what='launcher without --no-sim')


@case('I109', 'No company website is read until a company is set on the workstation; then the screen says where the fleet is read once a day', 'I', phone=False, langs4=True, screens4=True,
      rule='Securisation (14 Dec 2026), decided by the ergonomist before the alpha: a fresh workstation contacted flotte.defa-virtual.fr on its own, because the suite has a default company. '
           'The daily read starts only once a company is saved on the workstation; a workstation whose launcher already read the site keeps it')
def i109(c):
    import json
    asked, state = [], {'auto': True, 'last': '', 'pages': {}}

    def handler(route):
        req = route.request
        if not req.url.split('?')[0].endswith('/__setup/defa-site'):
            route.fulfill(status=404, content_type='application/json', body='{}')
            return
        if req.method == 'POST':
            asked.append(json.loads(req.post_data or '{}'))
        route.fulfill(status=200, content_type='application/json', body=json.dumps(state))
    c.context.route(re.compile(r'/__setup/'), handler)
    # files a clone without data nor built bases does not have: the V2 pages ask for them
    c.context.route(re.compile(r'/(data/[^?]*\.js|AircraftDB/aircraft_(db|perf)\.js)(\?|$)'), lambda r: r.fulfill(status=200, content_type='text/javascript', body=''))
    said = {'fr': ('Flotte lue une fois par jour sur flotte.defa-virtual.fr.', 'Aucune compagnie réglée sur ce poste\u202f: aucun site n’est lu automatiquement.'),
            'en': ('Fleet read once a day from flotte.defa-virtual.fr.', 'No airline set on this computer: no website is read automatically.'),
            'de': ('Flotte einmal am Tag von flotte.defa-virtual.fr gelesen.', 'Auf diesem Rechner ist keine Fluggesellschaft eingestellt: Es wird keine Website automatisch gelesen.'),
            'es': ('Flota leída una vez al día en flotte.defa-virtual.fr.', 'Ninguna aerolínea configurada en este equipo: no se lee ningún sitio automáticamente.')}[c.lang]
    # any V2 page loads the script: a light one for the reads, the first run only for its button
    url, first_run = f'{c.base}/apps/settings/profil.html', f'{c.base}/apps/settings/premier_lancement.html'

    def load(path=url):
        c.page.goto(path, wait_until='load')
        c.page.wait_for_function('!!window.DefaSite && !!window.RepositoryNav', timeout=20000)

    load()
    c.js('l => window.RepositoryNav.setLanguage(l)', c.lang)
    c.js('() => sessionStorage.clear()')       # one request per tab session: start from a new one
    asked.clear()
    load()
    c.page.wait_for_timeout(5500)      # the page asks 4 s after it is opened
    c.eq(asked, [], 'no company set: opening a page asks the launcher for no read of a company website', what=str(asked))
    c.js('() => localStorage.setItem("cpcoAccess:v1", "on")')     # the fleet set is in the Centre
    load(f'{c.base}/apps/settings/centre.html?base=fleet')
    c.until('!!document.querySelector("[data-fr-auto]")', timeout=20000, what='the fleet set shows the automatic box')
    c.eq(c.js('(() => { const b = document.querySelector("[data-fr-auto]"); return [b.checked, b.disabled, document.querySelector("[data-fr-why]")?.textContent] })()'),
         [False, True, said[1]], 'no company set: the box is not ticked and cannot be, the line says why')
    c.js('() => localStorage.removeItem("cpcoAccess:v1")')
    load(first_run)
    c.page.wait_for_timeout(4000)    # the blocks the first run embeds finish building: saving redraws them
    c.js('document.getElementById("plSaveCompany").click()')
    c.page.wait_for_timeout(3000)
    # KNOWN, older than this case: saving redraws the embedded aeronautical block twice and the first pass finds its map slot gone
    # (shared/maintenance_page.js, « replaceWith »); that error alone is set aside, reported to the relay
    c.errors[:] = [e for e in c.errors if "reading 'replaceWith'" not in e]
    c.until('w => (document.getElementById("plCompanyMsg")?.textContent || "").includes(w)', arg=said[0], timeout=8000, what='saving the airline says where the fleet is read once a day')
    load()
    c.page.wait_for_timeout(5500)
    c.eq([(a.get('auto'), str((a.get('pages') or {}).get('flotte', '')).startswith('https://flotte.defa-virtual.fr/')) for a in asked], [(True, True)],
         'company saved: the daily read is asked once', what=str(asked))
    # a workstation set before this rule: no company saved, the launcher has already read the site
    c.js('() => { localStorage.removeItem("suiteVA:v1"); localStorage.removeItem("suiteSources:v1"); sessionStorage.clear() }')
    state['pages'] = {'flotte': {'ok': True, 'at': '2026-12-01T10:00:00', 'message': 'ok'}}
    asked.clear()
    load()
    c.page.wait_for_timeout(5500)
    c.eq([a.get('auto') for a in asked], [True], 'a workstation whose launcher already reads the site keeps its daily read', what=str(asked))


@case('I75', 'The launcher started with --no-sim makes NO connection to a simulator: a fake X-Plane counts its connections, with a flight under way the count stays at 0 (SOG-0757 c)', 'I', static=True,
      rule="SOG-0757 (the bench, 30 Nov 2026): the proof of the guard; a control first (without OFF the fake X-Plane IS reached: the count works), then the same passes with sim_position.OFF: no connection at all and « no position »; then a real launcher with --no-sim answers 204 to /__setup/sim/position")
def i75(c):
    import json
    import os
    import shutil
    import socket
    import subprocess
    import sys
    import tempfile
    import threading
    import time
    import urllib.request
    sys.path.insert(0, str(c.root / 'tools'))
    import sim_position as S
    td = tempfile.mkdtemp(prefix='sog0757-')
    srv = socket.socket()
    srv.bind(('127.0.0.1', 0))
    srv.listen(8)
    srv.settimeout(0.2)
    port = srv.getsockname()[1]
    seen = []
    stop = threading.Event()

    def accept():
        while not stop.is_set():
            try:
                k, _ = srv.accept()
                seen.append(1)
                k.close()
            except OSError:
                pass
    th = threading.Thread(target=accept, daemon=True)
    th.start()
    saved = (S.CONF, S.OFF, dict(S._down), list(S._last))
    conf = os.path.join(td, '.sim.json')
    json.dump({'xplane': port, 'lnm': port}, open(conf, 'w'))
    S.CONF = conf
    try:
        c.eq(S.ports()['xplane'], port, 'the fake X-Plane is the one the module is given', what='ports')
        # control: without the guard the fake is reached (a flight under way polls once a second: one pass is enough to count)
        S.OFF = False
        S._down.clear()
        S._last[0], S._last[1] = -1e9, None
        S.position()
        time.sleep(0.4)
        reached = len(seen)
        c.ok(reached >= 1, reached, 'control: without --no-sim a pass reaches the fake X-Plane (the count works)')
        # the guard: six passes in the module's own cadence (one a second), none reaches it
        S.OFF = True
        got = []
        for _ in range(6):
            S._down.clear()
            S._last[0], S._last[1] = -1e9, None
            got.append(S.position())
        time.sleep(0.4)
        c.eq([got, len(seen) - reached], [[None] * 6, 0], 'with OFF: six passes give « no position » and make NO connection', what='passes with OFF')
    finally:
        S.CONF, S.OFF = saved[0], saved[1]
        S._down.clear()
        S._down.update(saved[2])
        S._last[:] = saved[3]
        stop.set()
        th.join(2)
        srv.close()
    # a real launcher with --no-sim: the route answers 204, whatever runs on the machine
    with open(os.path.join(td, 'data_tree.js'), 'w') as fh:
        fh.write('window.DATA_TREE = {}' + chr(10))
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    lport = s.getsockname()[1]
    s.close()
    lp = subprocess.Popen([sys.executable, str(c.root / 'tools' / 'launch.py'), '--port', str(lport), '--no-browser', '--no-sim', '--data', td], cwd=str(c.root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def get(path):
        try:
            with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{lport}' + path, headers={'X-SOG-Setup': '1'}), timeout=8) as r:
                return r.status
        except Exception as e:
            return f'ERR {getattr(e, "code", e)}'
    try:
        for _ in range(100):
            if not str(get('/__setup/status')).startswith('ERR'):
                break
            time.sleep(0.3)
        answers = [get('/__setup/sim/position') for _ in range(3)]
    finally:
        lp.terminate()
        time.sleep(0.5)
        shutil.rmtree(td, ignore_errors=True)
    c.eq(answers, [204, 204, 204], 'a launcher started with --no-sim answers 204 to /__setup/sim/position, three times', what='launcher answers')


@case('I77', 'Launcher, simulator position (SOG-0048): the INDICATED airspeed (iasKt, whole knots) comes from X-Plane alone, read by the same pass as the position; unknown is None, never 0; Little Navmap never gives it', 'I', static=True,
      rule='SOG-0048 (the ergonomist, 4 Dec): the instrument line in flight needs the indicated airspeed, which tools/sim_position.py did not read: one dataref more, sim/flightmodel/position/indicated_airspeed (taken as knots, unlike the ground speed in m/s; the unit is not confirmed: modules/data/DECISIONS.md), field iasKt of the answer, null when unknown and never 0; a reading below zero (tail wind at a stop) is 0, as on the instrument. Fake X-Plane only: _get is replaced, nothing reaches a simulator')
def i77(c):
    import sys
    sys.path.insert(0, str(c.root / 'tools'))
    import sim_position as S
    saved = S._get
    asked = []

    def fake(values, unknown=()):
        names = {'sim/flightmodel/position/latitude': 47.1, 'sim/flightmodel/position/longitude': -1.6, 'sim/flightmodel/position/elevation': 609.6,
                 'sim/flightmodel/position/hpath': 120.0, 'sim/flightmodel/position/true_psi': 123.4, 'sim/flightmodel/position/groundspeed': 72.0, **values}
        ids = {n: i for i, n in enumerate((n for n in names if n not in unknown), 1)}

        def get(port, path):
            asked.append(path)
            if path.startswith('/api/v2/datarefs?'):
                return {'data': [{'name': n, 'id': i} for n, i in ids.items()]}
            i = int(path.split('/')[-2])
            return {'data': next(names[n] for n, k in ids.items() if k == i)}
        return get
    ias = 'sim/flightmodel/position/indicated_airspeed'
    try:
        S._get = fake({ias: 117.6})
        r = S.xplane(8086)
        c.eq((r['iasKt'], r['gsKt']), (118, 140), 'X-Plane: the indicated airspeed is taken as knots, no conversion (117.6 reads 118); the ground speed is still converted from m/s (72 reads 140)', what='x-plane ias')
        c.ok('filter[name]=' + ias in asked[0], asked[0][:300], 'its id is asked by name in the same pass as the position')
        S._get = fake({ias: 0.0})
        c.eq(S.xplane(8086)['iasKt'], 0, 'a measured zero at a stop is 0', what='zero')
        S._get = fake({ias: -4.2})
        c.eq(S.xplane(8086)['iasKt'], 0, 'below zero (tail wind at a stop): 0, as the instrument shows', what='negative')
        S._get = fake({ias: 117.6}, unknown=(ias,))
        r = S.xplane(8086)
        c.eq((r['lat'], r['gsKt'], r['iasKt']), (47.1, 140, None), 'an X-Plane that does not know the dataref: the position is still given, the airspeed is None, never 0', what='unknown dataref')
        for what, value in (('no value', None), ('a text', 'fast'), ('not a number', float('nan')), ('endless', float('inf'))):
            S._get = fake({ias: value})
            r = S.xplane(8086)
            c.eq((r['lat'], r['iasKt']), (47.1, None), f'{what}: the airspeed is None, the position is still given', what=what)
        S._get = lambda port, path: {'active': True, 'position': {'lat': 47.1, 'lon': -1.6}, 'indicated_altitude': 2000, 'ground_speed': 140, 'heading': 90, 'indicated_speed': 120}
        r = S.lnm(8965)
        c.eq(('iasKt' in r, r['iasKt'], r['gsKt']), (True, None, 140), 'Little Navmap: the field is there and None, whatever else it says', what='lnm')
    finally:
        S._get = saved

@case('I78', 'Every case of the bench has at least one run: a case that is neither static, nor on the phone (390), nor on a wide screen '
      '(1280) has an empty grid, and run.py leaves it out without a word, even with --all', 'I', static=True,
      rule='Essais, pass of train 3 (7 Dec 2026): D374 and D375 (phone=False, screens=False) were never run, L250 neither; the relay: '
      'a static case so that run.py can no longer leave a case out in silence')
def i78(c):
    import lib as L
    reg = L.load_cases()  # every file of CASE_FILES, whatever a replay has imported
    c.ok(len(reg) > 1000, len(reg), 'the cases of the bench are loaded')
    empty = sorted(k for k, v in reg.items() if not v.runs())
    c.eq(empty, [], 'no case without a run (give it phone=True or screens=True, or static=True when it needs no browser)',
         what='cases with an empty grid')



@case('I79', 'The suite takes Python 3.11 to 3.14 and says so before loading anything: under 3.10 tools/launch.py says one sentence (on macOS « brew install python@3.14 », elsewhere the page of python.org) and stops with 1, before its modules and options; under 3.15 it warns (no OCR) and starts; lancer.sh tries python3.14 to python3.11 before python3 and python, names a Python too old, installs python@3.14 by Homebrew on a Mac that has it; installer_bibliotheques refuses a 3.10 and offers the OCR group only under 3.11 or 3.12', 'I', static=True,
      rule='The user, 8 Dec 2026 (through the relay): « brew install Python3.11 si 3.10 », « macOS livre 3.15 qui ne fonctionne pas non plus », « 3.12 max pour rapidocr-onnxruntime qui devient rapidocr »; facts read by the relay on PyPI and Homebrew: Pillow 13 needs 3.11, onnxruntime has no wheel for 3.15, rapidocr-onnxruntime needs <3.13, the formula python (python3) of Homebrew is 3.15, python@3.14 exists. The guard of the launcher said 3.8 and came after every module and after the options; lancer.sh took python3 whatever python3.1x was there. Now tools/python_floor.py (MIN 3.11, MAX 3.14 as a warning, OCR 3.11–3.12 until the move to rapidocr) is read at the head of tools/launch.py; red before: under a 3.10 tools/launch.py --help printed the help and loaded the suite, lancer.sh with a python3 3.10 next to a python3.11 said « Python 3 est introuvable »')
def i79(c):
    import importlib
    if str(c.root / 'tools') not in sys.path:
        sys.path.insert(0, str(c.root / 'tools'))
    F = importlib.import_module('python_floor')
    c.eq((getattr(F, 'MIN_PYTHON', None), getattr(F, 'MAX_PYTHON', None), getattr(F, 'OCR_PYTHON', None)), ((3, 11), (3, 14), ((3, 11), (3, 12))), 'Python 3.11 to 3.14; the OCR 3.11 and 3.12', what='bounds')
    old_mac, old_other = F.too_old((3, 10, 12), 'darwin'), F.too_old((3, 10, 12), 'linux')
    c.ok(old_mac and '3.10.12' in old_mac and 'brew install python@3.14' in old_mac and 'sh lancer.sh' in old_mac, old_mac, 'on macOS the sentence names the version found and the command of Homebrew (ASCII @: the user copies it)', what='3.10 macOS')
    c.ok(old_other and '3.10.12' in old_other and 'https://www.python.org/downloads/' in old_other and 'brew' not in old_other, old_other, 'elsewhere it gives the page of python.org', what='3.10 elsewhere')
    new_mac = F.too_new((3, 15, 2), 'darwin')
    c.ok(new_mac and '3.15.2' in new_mac and 'pas encore pris en charge' in new_mac and 'OCR' in new_mac and 'brew install python@3.14' in new_mac, new_mac, '3.15 is not yet supported: a warning that names the OCR and the command of Homebrew', what='3.15 macOS')
    c.eq([F.too_old((3, 11, 0)), F.too_new((3, 11, 0)), F.too_old((3, 14, 4)), F.too_new((3, 14, 4)), F.too_old((3, 15, 2))], [None] * 5, '3.11 to 3.14 pass without a word; 3.15 is not refused', what='supported')

    # tools/launch.py run under a 3.10 and a 3.15: before the modules of the suite and before the options (--help)
    def probe(v):
        code = ("import sys, runpy\n"
                "sys.version_info = %r\n"
                "sys.argv = ['launch.py', '--help']\n"
                "try:\n"
                "    runpy.run_path(%r, run_name='__main__')\n"
                "    code = 0\n"
                "except SystemExit as e:\n"
                "    code = e.code\n"
                "print('EXIT', code, 'data_sync' in sys.modules)\n") % (v, str(c.root / 'tools' / 'launch.py'))
        r = subprocess.run([sys.executable, '-X', 'utf8', '-c', code], cwd=str(c.root), capture_output=True, text=True, encoding='utf-8', timeout=120)
        out = r.stdout.strip().splitlines()
        return [out[-1] if out else r.stderr[-300:], any('est trop ancien' in l for l in out), any('pas encore pris en charge' in l for l in out), any('usage:' in l for l in out)]
    c.eq(probe((3, 10, 12, 'final', 0)), ['EXIT 1 False', True, False, False], 'under a 3.10 the launcher says the sentence and stops with 1 before loading its modules and before reading its options', what='launch.py under 3.10')
    c.eq(probe((3, 15, 2, 'final', 0)), ['EXIT 0 True', False, True, True], 'under a 3.15 it warns and goes on (here to its --help)', what='launch.py under 3.15')
    c.eq(probe((3, 12, 8, 'final', 0)), ['EXIT 0 True', False, False, True], 'under a 3.12 not a word', what='launch.py under 3.12')

    # lancer.sh with fake interpreters (only the shell's builtins and the stubs on the PATH)
    if os.name == 'nt':
        git = shutil.which('git')
        cands = [up / d / 'bash.exe' for up in Path(git).resolve().parents for d in ('usr/bin', 'bin')] if git else []
        bash = next((str(p) for p in cands if p.exists()), None)                  # Git's own bash (usr/bin: bin/bash.exe puts /usr/bin before the PATH given), never C:/Windows/System32/bash.exe (WSL)
    else:
        bash = shutil.which('bash')
    if not bash:
        c.skip('no bash on this workstation')
    sh = (c.root / 'lancer.sh').read_text(encoding='utf-8')
    find_sh = (c.root / 'tools' / 'find_python.sh').read_text(encoding='utf-8')                    # the search is ONE file, read by lancer.sh (I106)

    def run(mac, python3, others=(), brew=False):
        """python3: its version ('3.10.12', '3.15.2' or None: absent); others: the python3.1x present; brew: Homebrew present (it « installs » python3.14)."""
        with tempfile.TemporaryDirectory() as td:
            root, stubs = Path(td) / 'suite', Path(td) / 'bin'
            root.mkdir()
            stubs.mkdir()
            (root / 'lancer.sh').write_text(sh, encoding='utf-8', newline='\n')
            (root / 'tools').mkdir()
            (root / 'tools' / 'find_python.sh').write_text(find_sh, encoding='utf-8', newline='\n')
            stub = {'dirname': 'case "$1" in */*) echo "${1%/*}" ;; *) echo . ;; esac', 'uname': 'echo ' + ('Darwin' if mac else 'Linux'), 'open': 'echo "open $*"'}
            if python3:
                ok = 0 if tuple(int(x) for x in python3.split('.')[:2]) >= (3, 11) else 1
                stub['python3'] = f'case "$*" in *sys.exit*) exit {ok} ;; *print*) echo {python3} ;; *) echo "RAN python3 $*" ;; esac'
            for name in ('python3.11', 'python3.12', 'python3.13', 'python3.14'):
                mark = (Path(td) / name).as_posix()
                if name in others:
                    Path(mark).write_text('', encoding='utf-8')
                stub[name] = f'case "$*" in *sys.exit*) [ -e "{mark}" ] && exit 0; exit 1 ;; *) echo "RAN {name} $*" ;; esac'
            if brew:
                stub['brew'] = ': > "{0}"; echo "brew $*"'.format((Path(td) / 'python3.14').as_posix())
            for name, body in stub.items():
                f = stubs / name
                f.write_text('#!/bin/sh\n' + body + '\n', encoding='utf-8', newline='\n')
                f.chmod(0o755)
            env = {k: v for k, v in os.environ.items() if k.upper() not in ('PATH', 'BASH_ENV', 'ENV')}
            env['PATH'] = str(stubs)
            p = subprocess.run([bash, '--noprofile', '--norc', 'lancer.sh', '--no-browser'], cwd=str(root), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, stdin=subprocess.DEVNULL)
            return p.returncode, p.stdout + p.stderr
    code, out = run(True, '3.10.12', ('python3.11',))
    c.ok(code == 0 and 'RAN python3.11 tools/launch.py --no-browser' in out, (code, out[-300:]), 'a python3 3.10 and a python3.11: the launcher runs with python3.11', what='3.10 + 3.11')
    code, out = run(True, '3.15.2', ('python3.14', 'python3.13'))
    c.ok(code == 0 and 'RAN python3.14 tools/launch.py' in out, (code, out[-300:]), 'a python3 3.15 (Homebrew\'s python3), a python3.14 and a python3.13: python3.14, tried before python3', what='3.15 + 3.14')
    code, out = run(True, '3.13.2', ('python3.14', 'python3.12'))
    c.ok(code == 0 and 'RAN python3.12 tools/launch.py' in out, (code, out[-300:]), 'SOG-0899: a python3 3.13, a python3.14 and a python3.12: python3.12 is preferred (the OCR installs under 3.11 and 3.12 only; the installer looks in the same order)', what='3.12 preferred')
    code, out = run(True, '3.15.2')
    c.ok(code == 0 and 'RAN python3 tools/launch.py' in out, (code, out[-300:]), 'only a python3 3.15: the suite starts with it (tools/launch.py warns: no OCR)', what='3.15 alone')
    code, out = run(True, '3.10.12')
    c.ok(code == 1 and 'Python 3.10.12 est trop ancien' in out and 'brew install python@3.14' in out and 'RAN' not in out, (code, out[-400:]), 'a Mac with only a python3 3.10 and no Homebrew: the version found is named, with the command of Homebrew; nothing is run', what='Mac, too old')
    code, out = run(True, '3.10.12', brew=True)
    c.ok(code == 0 and 'brew install python@3.14' in out and 'RAN python3.14 tools/launch.py' in out, (code, out[-400:]), 'a Mac with Homebrew: python@3.14 is installed, then the launcher runs with it', what='Mac, Homebrew')
    code, out = run(False, '3.10.12')
    c.ok(code == 1 and 'Python 3.10.12 est trop ancien' in out and 'python.org' in out and 'RAN' not in out and 'sudo' not in out, (code, out[-400:]), 'Linux with a python3 3.10: the version is named, a package or python.org is suggested, nothing is installed without a word', what='Linux, too old')
    inst = (c.root / 'installer_bibliotheques.sh').read_text(encoding='utf-8')
    c.ok("sys.version_info >= (3, 11)" in find_sh and 'for c in python3.12 python3.11 python3.14 python3.13 python3 python; do' in find_sh and re.search(r'^\. tools/find_python\.sh', inst, re.M) is not None, 'installer_bibliotheques.sh', 'installer_bibliotheques.sh looks for the same versions, in the same order, through the same file as lancer.sh (tools/find_python.sh)', what='installer')

    # tools/install_libs.py: a 3.10 is refused; the OCR group is offered under 3.11 and 3.12 only (rapidocr-onnxruntime), the PDF group from 3.11 on
    IL = importlib.import_module('install_libs')

    def libs(v):
        out = []
        r = IL.main(['--lang', 'en', '--dry-run'], out=out.append, have_of=lambda names: {}, admin=False, version=v)
        cmds = [l for l in out if ' pip install ' in l]
        return [r, any('is too old' in l for l in out), any('Pillow>=' in l for l in cmds), any('rapidocr' in l for l in cmds), any('it needs Python 3.11 or 3.12 for now' in l for l in out)]
    c.eq([libs((3, 10, 12)), libs((3, 12, 8)), libs((3, 14, 4)), libs((3, 15, 2))],
         [[2, True, False, False, False], [0, False, True, True, False], [0, False, True, False, True], [0, False, True, False, True]],
         'installer_bibliotheques: a 3.10 is refused; the PDF group from 3.11 on; the OCR group under 3.11 or 3.12 only, otherwise it is said and not offered', what='install_libs')


@case('I80', 'Staged readers (SOG-0863): every tool that names a family of the base declares it in frame/aerodb/reads.json (reads, writes, gates, named); the graph « reads -> writes » has no cycle and goes up the stages; a self-reading has its stamp or its debt; no tool of the procedures, of the VFR points or of the base reads the charts — the limit: a path built by a variable or a loop is not seen', 'I', static=True,
      rule='SOG-0862 audit, then the rules of the ergonomist (9 Dec 2026): (1) a reader declares what it reads and writes by closed families; (2) the graph has no cycle; (3) a reader reads a frozen state and stamps its result; (6) a static case goes red on an undeclared read or cycle. The scan (tests/v3/reads_scan.py) cuts the path expressions made of constant parts: a path built by a variable, by a loop or by a string it does not cut is NOT seen, the declarations are the judgement of the reader of the code')
def i80(c):
    import copy
    import importlib
    import json
    if str(c.root / 'tests' / 'v3') not in sys.path:
        sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    scan = importlib.import_module('reads_scan')
    decl = json.loads((c.root / 'frame' / 'aerodb' / 'reads.json').read_text(encoding='utf-8'))
    found = scan.scan(str(c.root), scan.FOLDERS)
    exists = lambda p: (c.root / p).is_file()
    c.ok(len(found) >= 40 and 'tools/regen/proc.py' in found and 'tools/aero_charts.py' in found, len(found), 'the scan finds the files that name a family of the base (40 or more, the procedures and the charts among them)', what='scan')
    problems = scan.check(decl, found, exists)
    c.eq(problems, [], 'the declarations agree with the tools: ' + '; '.join(problems[:6]), what='declarations')

    # the guard goes red on each fault (proved on a copy of the declarations, so that a weakening of the check shows here)
    def faults(mutate):
        d = copy.deepcopy(decl)
        mutate(d)
        return scan.check(d, found, exists)
    no_decl = faults(lambda d: d['tools'].pop('tools/regen/vfr.py'))
    c.ok(any('tools/regen/vfr.py' in p and 'no declaration' in p for p in no_decl), no_decl[:2], '(a) a tool that names a family and is not declared is refused', what='undeclared tool')
    no_fam = faults(lambda d: d['tools']['tools/scope_table.py'].update(reads=[f for f in d['tools']['tools/scope_table.py']['reads'] if f != 'vfr']))
    c.ok(any('scope_table.py' in p and '`vfr`' in p and 'does not declare' in p for p in no_fam), no_fam[:2], '(a) a family that a declared tool names and does not declare is refused', what='undeclared family')
    unknown = faults(lambda d: d['tools']['tools/scope_table.py']['reads'].append('invented'))
    c.ok(any('`invented`' in p and 'closed list' in p for p in unknown), unknown[:2], '(a) a family outside the closed list is refused', what='closed list')

    def cycle(d):      # proc -> vfr (a reader of the procedures that writes the VFR points) and vfr -> proc
        d['tools']['tools/vfr_circuits.py'].update(reads=['proc'], writes=['vfr'])
        d['tools']['tools/proc_cifp.py'].update(reads=['vfr'], writes=['proc'], selfReads=[])
    cyc = faults(cycle)
    c.ok(any('a cycle between the families' in p and 'proc' in p and 'vfr' in p for p in cyc), cyc[:3], '(b) a cycle in the declared graph is refused', what='cycle')
    down = faults(lambda d: d['tools']['tools/regen/coverage.py'].update(reads=['charts'], writes=['sia_zones']))
    c.ok(any('a reading that goes down' in p for p in down), down[:2], '(b) a reading that goes from a higher stage to a lower one is refused', what='stage')
    bare = faults(lambda d: d['tools']['tools/regen/ground.py'].update(selfReads=[]))
    c.ok(any('ground.py' in p and 'does not declare it with its stamp' in p for p in bare), bare[:2], '(b) a family that a tool reads to write itself, without stamp or debt, is refused', what='self-reading')
    empty = faults(lambda d: d['tools']['tools/regen/ground.py']['selfReads'][0].update(stamp=''))
    c.ok(any('neither a stamp nor a debt' in p for p in empty), empty[:2], '(b) a self-reading with an empty stamp and no debt is refused', what='stamp')
    charts = faults(lambda d: d['tools']['tools/regen/proc.py']['parts'][1]['reads'].append('charts_manifest'))
    c.ok(any('regen/proc.py' in p and 'never reads the charts' in p for p in charts), charts[:2], '(c) a tool of the procedures that reads the manifest of the charts is refused', what='charts')
    gate = faults(lambda d: d['tools']['tools/regen/vfr.py']['parts'][1]['gates'].append({'family': 'chart_review', 'why': 'the review'}))
    c.ok(any('regen/vfr.py' in p and 'never reads the charts' in p for p in gate), gate[:2], '(c) a gate on the charts does not let the VFR points through either', what='charts gate')
    base_charts = faults(lambda d: d['tools']['tools/base_upload.py']['parts'][0]['reads'].append('charts'))
    c.ok(any('base_upload.py' in p and 'never reads the charts' in p for p in base_charts), base_charts[:2], '(c) a tool of the base that reads the charts is refused', what='base charts')
    c.ok('tools/regen/base_charts.py' in decl['tools'] and not any('base_charts.py' in p for p in problems), None, 'the verb base/charts itself reads the charts: it is the only one of the base to do so', what='exception')

    # the reading of the charts by the procedures, by a literal in the code: the scan sees it
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / 'tools'
        folder.mkdir()
        (folder / 'proc_probe.py').write_text("import os\n\ndef read(data):\n    return os.path.join(data, 'local', 'charts', 'pages.json'), open(os.path.join(data, 'local', 'local-sources.json'))\n", encoding='utf-8')
        probe = scan.scan(tmp, ['tools'])
        c.eq(probe, {'tools/proc_probe.py': {'charts': 1, 'charts_manifest': 1, 'local_other': 1}}, 'a literal path under local/charts is found by the scan', what='scan probe')
        d = copy.deepcopy(decl)
        d['tools']['tools/proc_probe.py'] = {'when': 'build', 'reads': ['local_upload'], 'writes': ['proc']}
        said = scan.check(d, probe, lambda p: True)
        c.ok(any('proc_probe.py' in p and 'never reads the charts' in p for p in said) and any('proc_probe.py' in p and '`charts`' in p for p in said), said[:3], '(c) the procedures that open local/charts in the code are refused even if the declaration does not say so', what='probe')


@case('I82', 'The sync status says when something last left, and whether the remote answered (lastPush, fetchOk)', 'I', static=True,
      rule='SOG-0911 (commits left unsent for days, with nothing anywhere to say so): tools/data_sync.py status() also gives lastPush { at, ok } kept apart from data/local/sync.json (which every pass overwrites, so a failed pass erased the last success) and fetchOk (None: no fetch asked; False: the remote did not answer, behind is the one of the last good fetch). at changes only when a push succeeded; ok says how the last pass ended; without a file, at is taken once from the reflog of the upstream branch ("update by push").')
def i82(c):
    import importlib
    import re
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('data_sync')
    if not D.git_exe():
        raise Skip('no git here')
    tmp = Path(tempfile.mkdtemp(prefix='sog-lastpush-'))
    run = lambda *a: subprocess.run(D.git_cmd(*a), check=True, capture_output=True, env=D.git_env())
    try:
        bare, data = tmp / 'bare.git', tmp / 'data'
        run('init', '-q', '--bare', str(bare))
        run('init', '-q', '-b', 'main', str(data))
        for k, v in (('user.name', 'T'), ('user.email', 't@example.invalid')):
            run('-C', str(data), 'config', k, v)
        (data / 'cr').mkdir()
        (data / 'cr' / 'a.json').write_text('{"a": 1}\n', encoding='utf-8')
        run('-C', str(data), 'add', '-A')
        run('-C', str(data), 'commit', '-q', '-m', 'one')
        run('-C', str(data), 'remote', 'add', 'origin', str(bare))
        run('-C', str(data), 'push', '-q', '-u', 'origin', 'main')
        mark = data / 'local' / 'last_push.json'
        stamp = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$')
        # (a) no file yet: the date of the last push is taken once from the reflog of origin/main, no pass has run since
        st = D.status(str(data))
        lp = st.get('lastPush') or {}
        c.ok(bool(stamp.match(str(lp.get('at')))) and lp.get('ok') is None, lp, '(a) without a file, lastPush.at comes from the reflog of the upstream branch ("update by push"), ok is unknown', what='seed')
        c.ok(mark.is_file(), '', '(a) the seed is written once (local/last_push.json), no second read of the reflog')
        c.eq(st.get('fetchOk'), None, '(a) no fetch asked: fetchOk is None, not False', what='fetchOk without a fetch')
        # (b) a pass that sent: at is the date of that pass, ok true
        (data / 'cr' / 'b.json').write_text('{"b": 1}\n', encoding='utf-8')
        r1 = D.run(str(data), 'TST')
        c.ok(r1.get('ok') is True and r1.get('pushed') is True, r1.get('message'), '(b) the pass sends the new file', what='pass 1')
        lp1 = D.status(str(data))['lastPush']
        c.eq(lp1, {'at': r1['at'], 'ok': True}, '(b) lastPush is the date of the pass that pushed, ok true', what='after a push')
        # (c) the remote becomes unreachable: the pass fails, at stays, ok goes false, and sync.json forgets the success
        run('-C', str(data), 'remote', 'set-url', 'origin', str(tmp / 'gone.git'))
        (data / 'cr' / 'c.json').write_text('{"c": 1}\n', encoding='utf-8')
        r2 = D.run(str(data), 'TST')
        c.ok(r2.get('ok') is False and not r2.get('pushed'), r2.get('message'), '(c) the pass fails: the remote is gone', what='pass 2')
        st2 = D.status(str(data), fetch=True)
        c.eq(st2['lastPush'], {'at': r1['at'], 'ok': False}, '(c) the date of the last successful push stays, ok says the last pass failed', what='after a failure')
        c.ok(st2['last'].get('ok') is False and 'lastPush' not in st2['last'], '', '(c) sync.json, overwritten by the failed pass, no longer says when something last left')
        c.eq([st2['fetchOk'], st2['fetched']], [False, False], '(c) a fetch that failed is said (fetchOk false), where behind alone would look fine', what='fetch failure')
        c.eq(st2['toPushTotal'] + st2['changedTotal'] > 0, True, '(c) what waits is still counted', what='pending')
        # (d) the remote is back: fetchOk true; a pass with nothing to send keeps the date and says ok
        run('-C', str(data), 'remote', 'set-url', 'origin', str(bare))
        st3 = D.status(str(data), fetch=True)
        c.eq(st3['fetchOk'], True, '(d) the remote answers again: fetchOk true', what='fetch back')
        before = mark.read_text(encoding='utf-8')
        D.remember_push(str(data), {'at': 'x', 'ok': False, 'pushed': False})
        c.eq(mark.read_text(encoding='utf-8'), before, '(d) a pass that changes nothing about lastPush writes nothing', what='no rewrite')
        D.remember_push(str(data), {'at': '2026-11-05T08:00:00Z', 'ok': True, 'pushed': True})
        c.eq(D.last_push(str(data)), {'at': '2026-11-05T08:00:00Z', 'ok': True}, '(d) a successful push moves the date', what='moved')
        # (e) nothing known: no file and no push in the reflog -> None, the page says nothing
        mark.unlink()
        lonely = tmp / 'lonely'
        run('init', '-q', '-b', 'main', str(lonely))
        c.eq(D.last_push(str(lonely)), None, '(e) no push ever seen here: lastPush is None (unknown), never invented', what='unknown')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I83', 'data/local/ files forged by a merge are read bounded and written without following a link (last_push.json, sync.json)', 'I', static=True,
      rule='SOG-0911, Sécurisation review: data/local/ is not safe, a merge can bring a tracked, forged local/last_push.json or sync.json. tools/data_sync.py reads them through safe_json (4096 bytes for last_push.json, 1 MiB for sync.json: a file of 200 000 "[" raised RecursionError and brought GET /__setup/sync-status down), takes at only as an exact UTC date and ok only as a boolean, and writes through a temporary next to it opened exclusively then os.replace, never through a link; the finally of run() catches any Exception so that a side file never loses the result of a pass.')
def i83(c):
    import importlib
    import json
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('data_sync')
    if not D.git_exe():
        raise Skip('no git here')
    tmp = Path(tempfile.mkdtemp(prefix='sog-forged-'))
    run = lambda *a: subprocess.run(D.git_cmd(*a), check=True, capture_output=True, env=D.git_env())
    try:
        data = tmp / 'data'
        run('init', '-q', '-b', 'main', str(data))
        for k, v in (('user.name', 'T'), ('user.email', 't@example.invalid')):
            run('-C', str(data), 'config', k, v)
        (data / 'cr').mkdir()
        (data / 'local').mkdir()
        mark, sync = data / 'local' / 'last_push.json', data / 'local' / 'sync.json'
        good = '2026-11-02T13:20:00Z'

        def seen(text):
            mark.write_text(text, encoding='utf-8')
            try:
                return D.last_push(str(data))
            except Exception as e:
                return 'raised ' + type(e).__name__

        c.eq(seen('[' * 200000), None, '(a) 200 000 "[" in last_push.json: unknown, no RecursionError', what='depth')
        c.eq(seen(json.dumps({'at': good, 'ok': True, 'pad': 'x' * 10000})), None, '(a) a last_push.json over 4096 bytes is not read', what='size')
        c.eq(seen(json.dumps({'at': '<script>alert(1)</script>', 'ok': True})), {'at': None, 'ok': True}, '(a) an "at" that is not a UTC date is unknown, never passed on', what='at')
        c.eq(seen(json.dumps({'at': good + ' ' + 'x' * 3000, 'ok': 'yes'})), None, '(a) a long "at" and an "ok" that is not a boolean: nothing taken', what='at and ok')
        c.eq(seen(json.dumps({'at': good, 'ok': False})), {'at': good, 'ok': False}, '(a) a well-formed file is read as it is', what='good')
        c.eq(seen('{"at": NaN, "ok": true}'), None, '(a) NaN makes the whole file unreadable', what='NaN')
        # (b) sync.json forged the same way: the status and the author of update() survive
        sync.write_text('[' * 200000, encoding='utf-8')
        try:
            got = D.status(str(data))['last']
        except Exception as e:
            got = 'raised ' + type(e).__name__
        c.eq(got, None, '(b) 200 000 "[" in sync.json: no last pass, no RecursionError', what='sync.json depth')
        sync.write_text('[1, 2]', encoding='utf-8')
        c.eq(D.last_sync(str(data)), None, '(b) a sync.json that is not an object is not a pass report', what='sync.json list')
        sync.write_text(json.dumps({'at': good, 'pad': 'x' * (D.LOCAL_JSON_MAX + 10)}), encoding='utf-8')
        c.eq(D.last_sync(str(data)), None, '(b) a sync.json over the bound is not read', what='sync.json size')
        # (c) the forged file does not stop a pass from writing, and a failing side file never loses the result
        mark.write_text('[' * 200000, encoding='utf-8')
        try:
            D.remember_push(str(data), {'at': good, 'ok': True, 'pushed': True})
            done = D.last_push(str(data))
        except Exception as e:
            done = 'raised ' + type(e).__name__
        c.eq(done, {'at': good, 'ok': True}, '(c) a pass writes over a forged last_push.json', what='over forged')
        kept = D.remember_push

        def broken(*a, **k):
            raise RuntimeError('boom')
        D.remember_push = broken
        try:
            res = D.run(str(data), 'TST')
        except Exception as e:
            res = {'raised': type(e).__name__}
        finally:
            D.remember_push = kept
        c.ok('raised' not in res and 'ok' in res, res, '(c) run() returns its result when the side file fails (any Exception, not only OSError)', what='finally')
        # (c2) a tracked directory where sync.json or its temporary goes (a merge can bring one): the pass still returns its result
        for name in ('sync.json.tmp', 'sync.json'):
            link = data / 'local' / name
            if link.is_symlink() or link.is_file():
                link.unlink()
            (link / 'x').mkdir(parents=True)
            try:
                res = D.run(str(data), 'TST')
            except Exception as e:
                res = {'raised': type(e).__name__}
            c.ok('raised' not in res and 'ok' in res, res, '(c2) a directory at local/' + name + ': run() still returns its result (remember() is guarded like remember_push)', what='directory ' + name)
            shutil.rmtree(link)
        # (d) a link where the file or its temporary goes: never followed (not under Windows)
        if os.name != 'nt':
            target = tmp / 'victim.txt'
            target.write_text('victim', encoding='utf-8')
            for name, write in (('last_push.json.tmp', lambda: D.remember_push(str(data), {'at': '2026-11-03T08:00:00Z', 'ok': True, 'pushed': True})),
                                ('sync.json.tmp', lambda: D.remember(str(data), {'at': good, 'ok': True})),
                                ('last_push.json', lambda: D.remember_push(str(data), {'at': '2026-11-04T08:00:00Z', 'ok': True, 'pushed': True})),
                                ('sync.json', lambda: D.remember(str(data), {'at': good, 'ok': True}))):
                link = data / 'local' / name
                if link.is_symlink() or link.exists():
                    link.unlink()
                os.symlink(str(target), str(link))
                write()
                c.eq(target.read_text(encoding='utf-8'), 'victim', '(d) a link at local/' + name + ' is not followed: its target stays as it is', what='link ' + name)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I84', 'The messages the launcher renders to the page never carry a password, a home folder or a doubled Python path', 'I', static=True,
      rule='SOG-0911c (Sécurisation, measured with invented messages): « Dernière erreur » now shows the launcher’s failure message at once and the copied diagnostic can take it, so tools/data_sync.py clean_text cleans at the source. (1) A password that contains « @ » (https://acct:p@TAIL@host) lost only its start: the identifier goes up to the LAST « @ » before the first « / ». (2) The home folder and any user folder (C:\\Users\\x, /Users/x, /c/Users/x, /home/x, with « / » or « \\ ») become « ~ » (OpenSSH: « Failed to add the host to the list of known hosts (C:\\Users\\x/.ssh/known_hosts) »), but not in the middle of an address. (3) _why gives the path of a Python error (OSError text, the representation of the path: doubled backslashes): the doubled forms of data/ and of the suite are recognised. (4) check_remote (git that does not start) and _fresh (data/ put aside) go through clean_text.')
def i84(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('data_sync')
    BS = chr(92)
    fake_home = BS.join(['C:', 'Users', 'inventeduser'])
    kept = {k: os.environ.get(k) for k in ('HOME', 'USERPROFILE')}
    os.environ['HOME'] = os.environ['USERPROFILE'] = fake_home
    bad = []

    def check(name, ok, got=''):
        if not ok:
            bad.append(f'{name}: {str(got)[:160]}')
    try:
        # (1) a password that contains « @ »
        out = D.clean_text('fatal: unable to access https://inventedacct:pw@INVENTEDTAIL@example.test/r.git/')
        check('password with @', 'INVENTEDTAIL' not in out and 'inventedacct' not in out and 'example.test/r.git' in out, out)
        out = D.clean_text('ssh://git@example.test:22/r.git and https://example.test/home/page')
        check('no identifier: the address is kept', out == 'ssh://example.test:22/r.git and https://example.test/home/page', out)
        # (2) the home folder and the folders of users
        samples = {
            'known_hosts (OpenSSH)': 'Failed to add the host to the list of known hosts (' + fake_home + '/.ssh/known_hosts).',
            'home, both slashes': fake_home.replace(BS, '/') + '/x and ' + fake_home + BS + 'y',
            '/Users': 'no such file /Users/inventeduser/x',
            '/c/Users': 'no such file /c/Users/InventedUser/x',
            '/home': 'no such file /home/inventeduser/x',
            'another account': 'no such file D:' + BS + 'Users' + BS + 'inventedother' + BS + 'y and E:/Users/inventedother/z',
        }
        for name, text in samples.items():
            out = D.clean_text(text)
            check('folder: ' + name, 'inventeduser' not in out.lower() and 'inventedother' not in out.lower() and '~' in out, out)
        # (3) the path of a Python error: doubled backslashes (the representation of the path)
        with tempfile.TemporaryDirectory(prefix='sog-clean-') as tmp:
            data = os.path.join(tmp, 'data')
            os.makedirs(data)
            for name, folder, word in (('data', data, 'data'), ('suite', D.ROOT, 'suite')):
                text = D._why(OSError(2, 'No such file or directory', os.path.join(folder, 'x.json')), data)
                forms = {os.path.abspath(folder), os.path.abspath(folder).replace(BS, BS + BS), os.path.abspath(folder).replace(BS, '/')}
                check('python path of the ' + name, not any(f.lower() in text.lower() for f in forms) and word in text, text)
            # (4) the two messages that did not go through clean_text
            if D.git_exe():
                real = D.subprocess.run

                def boom(*a, **k):
                    raise OSError(2, 'No such file or directory', fake_home + BS + 'bin' + BS + 'git.exe')
                D.subprocess.run = boom
                try:
                    out = D.check_remote('https://example.test/r.git')['message']
                finally:
                    D.subprocess.run = real
                check('check_remote, git does not start', 'inventeduser' not in out.lower(), out)
            rename = D.os.rename

            def refuse(*a, **k):
                raise PermissionError(13, 'Accès refusé', fake_home + BS + 'data', None, fake_home + BS + 'data.bak')
            D.os.rename = refuse
            try:
                out = D._fresh(data, 'https://example.test/r.git', {}, [], os.path.join(tmp, 'bak'), {})['message']
            finally:
                D.os.rename = rename
            check('_fresh, data/ put aside', 'inventeduser' not in out.lower() and 'data/ ne peut pas' in out, out)
    finally:
        for k, v in kept.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    c.eq(bad, [], 'the messages carry no password tail, no user folder and no doubled path of this workstation', what='forms that leak')


@case('I85', 'The four messages of tools/data_sync.py that rendered an error raw go through clean_text: git() that does not start, the clone, the resumption', 'I', static=True,
      rule='SOG-0911c (Sécurisation, second part): git() gave str(e) of an OSError raw when git does not start (git can be installed under the home folder: its path is in the message), adopt() gave « Clone impossible : {e} » and « Reprise interrompue … {str(e)} » raw, and the clone failure of _fresh went through _clone_message without the data folder. Each is now clean_text(str(e), data): no home folder, no path of data/.')
def i85(c):
    import importlib
    import types
    sys.path.insert(0, str(c.root / 'tools'))
    D = importlib.import_module('data_sync')
    if not D.git_exe():
        raise Skip('no git here')
    BS = chr(92)
    fake_home = BS.join(['C:', 'Users', 'inventeduser'])
    kept = {k: os.environ.get(k) for k in ('HOME', 'USERPROFILE')}
    os.environ['HOME'] = os.environ['USERPROFILE'] = fake_home
    real_run, real_rename = D.subprocess.run, D.os.rename
    bad = []

    def check(name, ok, got=''):
        if not ok:
            bad.append(f'{name}: {str(got)[:200]}')
    try:
        with tempfile.TemporaryDirectory(prefix='sog-clean2-') as tmp:
            data = os.path.join(tmp, 'data')
            os.makedirs(os.path.join(data, 'cr'))
            Path(data, 'cr', 'a.json').write_text('{}', encoding='utf-8')
            git_path = fake_home + BS + 'bin' + BS + 'git.exe'

            def no_start(*a, **k):
                raise OSError(2, 'No such file or directory', git_path)
            # (1) git() when git does not start: the text, and the error raised with check=True
            D.subprocess.run = no_start
            try:
                code, out = D.git(data, 'status')
                try:
                    D.git(data, 'status', check=True)
                    raised = ''
                except RuntimeError as e:
                    raised = str(e)
            finally:
                D.subprocess.run = real_run
            check('git() text', code == 1 and 'inventeduser' not in out.lower(), out)
            check('git() raised (check=True)', raised != '' and 'inventeduser' not in raised.lower(), raised)
            # (2) adopt(): the clone cannot start
            D.subprocess.run = no_start
            try:
                out = D.adopt(data, 'https://example.test/r.git', 'TST')['message']
            finally:
                D.subprocess.run = real_run
            check('Clone impossible', 'inventeduser' not in out.lower() and 'Clone impossible' in out, out)

            # (3) adopt(): the resumption stops after the clone (the repository received cannot take the place of .git)
            def fake_clone(cmd, *a, **k):
                if 'clone' in cmd:
                    os.makedirs(os.path.join(cmd[-1], '.git'))
                    return types.SimpleNamespace(returncode=0, stdout='', stderr='')
                return real_run(cmd, *a, **k)

            def refuse(src, dst, *a, **k):
                if str(src).endswith('.git'):
                    raise PermissionError(13, 'Accès refusé', fake_home + BS + 'data' + BS + '.git')
                return real_rename(src, dst, *a, **k)
            D.subprocess.run, D.os.rename = fake_clone, refuse
            try:
                out = D.adopt(data, 'https://example.test/r.git', 'TST')['message']
            finally:
                D.subprocess.run, D.os.rename = real_run, real_rename
            check('Reprise interrompue', 'inventeduser' not in out.lower() and 'Reprise interrompue' in out, out)
            # (4) _fresh: the clone cannot start; the message carries no path of data/ (the home folder alone does not hide it)
            fresh = os.path.join(tmp, 'fresh')
            os.makedirs(fresh)

            def clone_fails(*a, **k):
                raise OSError(2, 'No such file or directory', os.path.join(fresh, '.git'))
            D.subprocess.run = clone_fails
            try:
                out = D._fresh(fresh, 'https://example.test/r.git', {}, [], os.path.join(tmp, 'bak'), {})['message']
            finally:
                D.subprocess.run = real_run
            check('_fresh clone', os.path.basename(tmp) not in out, out)
    finally:
        D.subprocess.run, D.os.rename = real_run, real_rename
        for k, v in kept.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    c.eq(bad, [], 'the four messages carry no home folder and no path of data/', what='messages that leak')


@case('I87', 'Données › the personal-use box: the note of the unticked box speaks of « the sources of the list », never « below » (the note is shown at the bottom, the list is above)', 'I', static=True,
      rule='SOG-0883: the floating note of the unticked box appears at the bottom of the screen while the list of the sources is above it: « les sources ci-dessous » pointed the wrong way. It says « les sources de la liste » (fr), « the sources of the list » (en), « die Quellen der Liste » (de), « las fuentes de la lista » (es).')
def i87(c):
    from lib import tx_row
    row = tx_row('modules/data/texts.js', 'certifyOff')
    must = ('de la liste', 'of the list', 'der Liste', 'de la lista')
    never = ('ci-dessous', 'below', 'unten', 'de abajo')
    c.eq([lang for lang, text, m, n in zip(('fr', 'en', 'de', 'es'), row, must, never) if m not in text or n in text], [],
         'the four languages say « the sources of the list » and none says « below »', what='languages')


@case('I86', 'Vocabulary (SOG-0242): the French texts of shared/ say « aéronef » for an aircraft; « appareil » stays the phone, the tablet, the computer and the names that code reads', 'I', static=True,
      rule='SOG-0242 (user: « aéronef » everywhere, never « appareil » for an aeroplane or a helicopter), the V2 shared files read one line at a time. « appareil » stays only where it is a device (« cet appareil », « appairé », « autre appareil » in the approval of a browser), a name that code or a manual reads (« Mes appareils », « Appareils et simulateurs », appareil.html, nom_appareil, the data keys .appareil(s), the header « appareil » of the site’s fleet table, the comment written at the head of the generated fleet file, the pattern « appareil inconnu » shared by the router and the estimate). Comments are not read.')
def i86(c):
    import re
    allowed = [r'cet appareil', r'appairé', r'connectés?', r'appareil photo', r'appareil[.]html', r'nom_appareil', r'[.]appareils?\b',
               r'\bappareils?\s*:\s*[{]', r'appareil inconnu', r'appareil[|]chronologie', r'a[.]appareil', r'last[?][.]appareils', r'Mes appareils',
               r'cet ordinateur', r'appareil de page', r'Appareils et simulateurs', r'[(]appareil[|]', r'aircraft[|]appareil[|]avion',
               r'base commune des appareils connus', r'Navigateur effacé ou autre appareil', r'langue, appareils et simulateurs', r'doc[.]appareils',
               r'appareil: a[?]']
    keep = [re.compile(a) for a in allowed]
    word = re.compile(r'\b[Aa]ppareils?\b')
    bad = []
    for path in sorted((c.root / 'shared').rglob('*.js')):
        for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if line.lstrip().startswith(('//', '*', '/*')) or not word.search(line):
                continue
            if not any(k.search(line) for k in keep):
                bad.append(f'{path.relative_to(c.root).as_posix()}:{n}: {line.strip()[:110]}')
    c.eq(bad, [], 'no « appareil » for an aircraft in the French texts of shared/', what='lines that still say « appareil »')
    # the dictionary of the data pages is keyed by the French source: a text renamed in data_admin.js is renamed in its keys
    src = (c.root / 'shared' / 'data_admin.js').read_text(encoding='utf-8')
    keys = re.findall(r'^  "((?:[^"\\]|\\.)*)": [[]', (c.root / 'shared' / 'data_admin_i18n.js').read_text(encoding='utf-8'), re.M)
    # (the entry « … proposés dans les CR » has had no text using it since before this case: left as it was, renamed with the others)
    lost = [k for k in keys if 'éronef' in k and not k.startswith('Aéronefs proposés dans les CR') and k.replace('\\"', '"') not in src.replace('\\\'', "'")]
    c.eq(lost, [], 'every key of data_admin_i18n.js that says « aéronef » is a text of data_admin.js (the translation still finds it)', what='keys without their text')


@case('I88', 'Vocabulary (SOG-0912): the French texts of frame/ and modules/ (code and manuals) say « aéronef » for an aircraft; « appareil » stays the phone, the tablet, the computer, the paired device (the same rule as I86 for shared/)', 'I', static=True,
      rule='SOG-0912 (the ergonomist, 10 Dec 2026): « aéronef » everywhere in V3, never « appareil » for an aeroplane or a helicopter (SOG-0242 did the V2 shared files, case I86). « appareil » stays only where it is a device (« cet appareil », « autre appareil », « appairé », « Appareils connectés », « mes appareils » of the send of a flight); a line that says « appareil » for an aircraft is listed with its file and its number. Comments are not read; the languages other than French are not touched; apps/ (V2) is not read')
def i88(c):
    import re
    keep = [re.compile(a) for a in (
        r'[Cc]et(te)? appareil', r'[Cc]es appareils',r'autres? appareils?', r'appairé', r'appairage', r'appairer', r'appareil photo', r'[Aa]ppareils? connectés?', r'par appareil', r'aux appareils',
        r'(vos|mes|ses|leurs|tous les|les) appareils (du|de|oubliés)', r'[Oo]ublier les appareils', r'Appareils? oubliés?', r'(vos|mes|ses) (autres )?appareils', r'tous (ses|leurs|les) appareils',
        r'Seul, sur plusieurs appareils', r'Plusieurs appareils', r'Voir les appareils', r'appareils? du pilote', r'appareils des pilotes', r'[Aa]ppareils? « [{]d[}] »', r'appareil[(]s[)] révoqué', r'^\s*device: \[', r'^\s*/\^\(appareil\|', r'(un|chaque|cet|l.)\s*appareil (s.appaire|perdu|sans|seulement)',
        r'ou depuis un appareil', r'(jeton|jetons) .{0,60}appareils?', r'(Révoquer|révoqué|Revoquer).{0,30}appareils?', r'Aucun appareil pour', r'nom_appareil', r'appareil[.]html', r'[.]appareils?\b',
        r'(?<!fiche de )(?<!celle de )(?<!transfert d.)\bl.appareil\b(?! (retir|enregistr))', r'[Uu]n appareil (perdu|sans)', r'^\s*appareils? (seulement|»)', r'chaque appareil une fois', r'appaire chaque appareil', r'(?<!fiche )(?<!celle )(?<!transfert )(?<!base )(?<!types )(?<!fiches )\b(de|sur|à|dans) l.appareil\b(?! retenu)',
        r'(\b[Ll]a compagnie|stockage|position|GPS|heure locale|heure|jeton|session|sauvegarde|écritures?).{0,40}appareil', r'[Aa]ppareil remplacé', r'sauvegarde d.appareil', r'sog-appareil', r'^\s*(device|devices|iphone)\b', r'device: [[]',
        r'(un|l.|de l.|d.un) appareil (de|du|à|ne|a|n.a|est|que|appair|connect)', r'[Ll]\W?appareil (est|a|ne|n.a|du|de la|passe|ne sait|que)', r'appareil de la page',
    )]
    bad_always = re.compile(r'base des appareils|types? d.appareils?|fiches? d.appareils?|(fiche|celle) de l.appareil|lignes? appareil|transfert d.appareil|Appareils?\s*›|depuis Appareils|'
                            r'(aircraft|type): \[?[\x27"]Appareils?[\x27"]|Appareil : |appareil[(]s[)] nouveau|enregistrée : [{]n[}] appareil|Gardée : [{]n[}] appareil|, [{]n[}] appareil[(]s[)]|les appareils, leurs|d.un appareil[)]|'
                            r'un appareil de la page|Appareil \S+ introuvable|<span>Appareil</span>|[*][*]Appareils?[.][*][*]|Appareil, route|terrains, appareil|^\W*appareil,|: appareil,|liens des appareils|Ajouter l.appareil|[0-9] appareils|lignes ou appareils|ou appareils')
    word = re.compile(r'\b[Aa]ppareils?\b')
    comment = re.compile(r'\s//\s')
    bad = []
    for d in ('frame', 'modules'):
        for path in sorted((c.root / d).rglob('*.js')):
            rel = path.relative_to(c.root).as_posix()
            if '/test/' in rel or '/maquette' in rel or rel.endswith('docs_bundle.js'):
                continue
            for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
                if line.lstrip().startswith(('//', '*', '/*')):
                    continue
                text = comment.split(line)[0]
                if word.search(text) and (bad_always.search(text) or not any(k.search(text) for k in keep)):
                    bad.append(f'{rel}:{n}: {text.strip()[:110]}')
    docs = sorted(list((c.root / 'frame' / 'help').glob('*.fr.md')) + list((c.root / 'frame' / 'help' / 'tutorial').glob('*.fr.md')) + list((c.root / 'modules').glob('*/help/fr.md')))
    for path in docs:
        rel = path.relative_to(c.root).as_posix()
        for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if word.search(line) and (bad_always.search(line) or not any(k.search(line) for k in keep)):
                bad.append(f'{rel}:{n}: {line.strip()[:110]}')
    c.eq(bad, [], 'no « appareil » for an aircraft in the French texts of frame/ and modules/ (code and manuals)', what='lines that still say « appareil »')


# ----------------------------------------------------------------------------------------------------------------------- SOG-0920: the register of debt
def _debt_tree(td, texts_js, ledger=None):
    """A tree of invented files: one screen file with its texts, an optional ledger."""
    root = Path(td)
    (root / 'modules' / 'demo').mkdir(parents=True)
    (root / 'docs').mkdir()
    (root / 'modules' / 'demo' / 'texts.js').write_text(texts_js, encoding='utf-8')
    if ledger is not None:
        (root / 'docs' / 'debt.txt').write_text(ledger, encoding='utf-8')
    return root


@case('I90', 'Register of debt (SOG-0920): a text already owed in French only (no diff to judge it new) passes WITH its line in docs/debt.txt and fails WITHOUT it; a row of four entries needs no line; a line of an unknown genre or change, or one that no longer names the text (the text was changed), fails; the register of the repository is in order',
      'I', static=True, rule='the user, 12 Dec 2026: « on ne traduit plus en permanence pour défaire le commit d\'après ; on enregistre la dette de trad, de doc et de tutoriels, soldée par une session dédiée, obligatoirement avant chaque release » — since 11 Dec 2026 (I97) this is the way an EXISTING debt of translation stays valid and is settled; a NEW screen text is four languages at write. Red before: no register, a French-only text was unseen')
def i90(c):
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    import debt
    fr = "export const TX = { busy: ['Le poste est occupé : {n}'], four: ['Un texte', 'A text', 'Ein Text', 'Un texto'] };\n"
    line = 'translation | modules/demo/texts.js | new | Le poste est occupé : {n} | SOG-9999\n'
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, fr, '# empty' + chr(10))
        found = debt.french_only(str(root))
        c.eq([(f, t) for f, n, t in found], [('modules/demo/texts.js', 'Le poste est occupé : {n}')], 'one text in French only is found, the row of four entries is not', what='french only')
        c.eq(len(debt.problems(str(root))), 1, 'WITHOUT its line, the text in French only is refused (red)', what='without a line')
        c.eq(debt.state(str(root)), '1 ligne(s)', 'and the debt is counted: a text with no line counts as one', what='state without a line')
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, fr, '# comment\n\n' + line)
        c.eq(debt.problems(str(root)), [], 'WITH its line (any change: new, changed), the same text passes (green)', what='with a line')
        c.eq(debt.state(str(root)), '1 ligne(s)', 'the debt is not nil for that: the register holds one line', what='state with a line')
        c.ok(debt.has(str(root), 'modules/demo/texts.js', 'Le poste est occupé : {n}'), '', 'debt.has() tells a guard that the text has its line (the guards of four languages accept « French + line »)')
        c.ok(not debt.has(str(root), 'modules/demo/texts.js', 'Un autre texte'), '', 'and not for another text')
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, fr.replace('Le poste est occupé', 'Le lanceur est pris'), line)
        c.eq(len(debt.problems(str(root))), 1, 'a text changed after its line was written is refused again: the line names the old text (a new line says « changed »)', what='text changed')
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, fr, line.replace('translation', 'translate') + 'translation | modules/demo/texts.js | maybe | Le poste est occupé : {n}\n')
        bad = debt.problems(str(root))
        c.ok(len(bad) >= 2 and any('genre' in b for b in bad) and any('changement' in b for b in bad), f'{bad}', 'an unknown genre and an unknown change are named, per line')
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, fr)
        debt.append(str(root), 'translation', 'modules/demo/texts.js', 'new', 'Le poste est occupé : {n}', 'SOG-9999')
        debt.append(str(root), 'documentation', 'docs/MANUEL_UTILISATEUR.md', 'changed', 'section 4', '')
        debt.append(str(root), 'tutorial', 'docs/tutorial/fuel.md', 'removed', 'step 3')
        rows = debt.read(str(root))
        c.eq([(r['genre'], r['change'], r['error']) for r in rows], [('translation', 'new', ''), ('documentation', 'changed', ''), ('tutorial', 'removed', '')], '--add writes the three genres, valid', what='three genres')
        c.eq(debt.problems(str(root)), [], 'and the text written by --add has its line', what='add')
        c.eq(debt.settle(str(root), 'docs/MANUEL_UTILISATEUR.md'), 1, '--settle removes the lines of a file (the dedicated session)', what='settle')
        c.eq(len(debt.read(str(root))), 2, 'the others stay', what='settle one')
    # SOG-0920, Sécurisation: a field that would break the format is refused, a register that is absent is not a nil debt, the pattern of the rows does not block, the settle is atomic
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, "export const TX = { four: ['Un texte', 'A text', 'Ein Text', 'Un texto'] };" + chr(10), '# empty' + chr(10))
        for what, kw in (('a « | » in the file', dict(file='docs/a|b.md')), ('a line break in the file', dict(file='docs/a' + chr(10) + 'translation | x.js | new | forged')), ('a « | » in by', dict(by='SOG-1|x')),
                         ('a line break in by', dict(by='SOG-1' + chr(10) + 'x')), ('a by that is not SOG-n', dict(by='me')), ('a line break in what', dict(what='a' + chr(10) + 'tutorial | b | new | c')),
                         ('a control character in what', dict(what='a' + chr(7))), ('an empty what', dict(what=' '))):
            args = dict(genre='documentation', file='docs/x.md', change='new', what='section 1', by='SOG-1')
            args.update(kw)
            refused = False
            try:
                debt.append(str(root), **args)
            except ValueError:
                refused = True
            c.ok(refused, '', f'append refuses {what} (ValueError)')
        c.eq(len(debt.read(str(root))), 0, 'and nothing was written', what='nothing written')
        debt.append(str(root), 'documentation', 'docs/x.md', 'changed', 'section 1 | part 2', 'SOG-0920')
        c.eq([(r['what'], r['by'], r['error']) for r in debt.read(str(root))], [('section 1 / part 2', 'SOG-0920', '')], 'a « | » in what is replaced by « / » (as for a translation)', what='pipe in what')
        (Path(td) / 'docs' / 'debt.txt').write_text('# x' + chr(10) + 'documentation | docs/a|b.md | new | w' + chr(10) + 'documentation | docs/ok.md | new | w | me' + chr(10), encoding='utf-8')
        c.eq([bool(r['error']) for r in debt.read(str(root))], [True, True], 'a line by hand with a bad file or a bad by is flagged malformed', what='hand lines')
        c.eq(debt.settle(str(root), 'docs/ok.md'), 1, 'settle removes the lines of a file', what='settle')
        c.eq(sorted(os.listdir(Path(td) / 'docs')), ['debt.txt'], 'atomically: no .part left behind', what='no part file')
    for what, setup in (('absent', lambda d: None), ('replaced by a folder', lambda d: (d / 'docs' / 'debt.txt').mkdir())):
        with tempfile.TemporaryDirectory() as td:
            root = _debt_tree(td, "export const TX = { four: ['Un texte', 'A text', 'Ein Text', 'Un texto'] };" + chr(10))
            setup(Path(td))
            stopped = False
            try:
                debt.gate(str(root))
            except SystemExit as e:
                stopped = 'absent' in str(e)
            c.ok(stopped, '', f'a register {what} stops the gate: « Registre de dette absent » (a deleted register would erase the debt without a word)')
            c.ok(any('absent' in x for x in debt.problems(str(root))), '', f'and is a problem of the guard when {what}')
    import time
    for what, text in (('40 strings without a comma behind an unclosed bracket', "x = [" + " ".join(["'aaaa'"] * 40)), ('a string followed by a million blanks', "x = ['aaa'" + ' ' * 1000000),
                       ('600 strings without a comma behind an unclosed bracket', "x = [" + " ".join(["'a b'"] * 600))):
        t0 = time.time()
        debt.ROW.findall(text)
        c.ok(time.time() - t0 < 2, f'{time.time() - t0:.1f} s', f'the pattern of the rows ends at once on {what}')
    # « non confronté » is not a zero: a tutorial that nobody compared is marked, and the tool never says « nulle » while the mark stays
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, "export const TX = { four: ['Un texte', 'A text', 'Ein Text', 'Un texto'] };" + chr(10), '# empty' + chr(10))
        c.eq(debt.state(str(root)), 'nulle', 'nothing at all: nil', what='nil before the mark')
        debt.append(str(root), 'tutorial', 'docs/tutorial/first_report.en.md', 'unchecked', 'not compared by anyone', 'SOG-9999')
        c.eq(debt.read(str(root))[0]['error'], '', 'the change « unchecked » is a known change', what='unchecked valid')
        c.ok(debt.state(str(root)) != 'nulle', debt.state(str(root)), 'with the mark, the state is never « nulle »')
        shown = debt.listing(str(root))
        c.ok(any(l.startswith('tutorial : 1 ligne(s), dont 1 non confrontée(s)') for l in shown) and not any(l.startswith('tutorial : 0') for l in shown), str(shown)[:200], 'the listing says « non confrontée(s) » for the tutorials, never a bare zero')
        c.ok(shown[-1].startswith('Dette : 1 ligne(s) (dont 1 non confrontée(s))'), shown[-1], 'and the last line keeps the mark')
    # the help files whose French changed since a reference without en, de, es following (documentation; tutorial for the tutorials of the help)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)

        def git(*a):
            return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', *a], cwd=str(root), capture_output=True, text=True, encoding='utf-8')

        def put(rel, text):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding='utf-8')
        git('init', '-q')
        (root / 'docs').mkdir()
        for lang in ('fr', 'en', 'de', 'es'):
            put(f'modules/demo/help/{lang}.md', 'v1')
            put(f'frame/help/intro.{lang}.md', 'v1')
            put(f'frame/settings/help/{lang}.md', 'v1')
        put('frame/help/tutorial/step.fr.md', 'v1')
        git('add', '.')
        git('commit', '-q', '-m', 'one')
        git('tag', 'vREF')
        put('modules/demo/help/fr.md', 'v2')                     # French changed, nobody followed: late in en, de, es
        put('frame/help/intro.fr.md', 'v2')
        put('frame/help/intro.en.md', 'v2')                      # English followed: de and es are late
        put('frame/settings/help/fr.md', 'v2')
        for lang in ('en', 'de', 'es'):
            put(f'frame/settings/help/{lang}.md', 'v2')         # all followed: nothing
        put('frame/help/tutorial/step.fr.md', 'v2')              # a tutorial of the help with no translation at all
        git('add', '.')
        git('commit', '-q', '-m', 'two')
        c.eq(debt.help_lag(str(root), 'vREF'), [('frame/help/intro.fr.md', ['de', 'es']), ('frame/help/tutorial/step.fr.md', ['en', 'de', 'es']), ('modules/demo/help/fr.md', ['en', 'de', 'es'])],
             'the help files whose French changed since the reference without all of en, de, es following (a language that followed is not listed, a file that all followed is not listed)', what='help lag')
        c.eq(debt.help_lag(str(root), 'vUNKNOWN'), [], 'a reference that is not found: nothing (never a guess)', what='unknown ref')
        c.eq(debt.help_lag(str(root), '--output=' + str(Path(td) / 'out.txt')), [], 'a reference that starts with a dash is refused (it would be an option of git)', what='dash ref')
        c.ok(not (Path(td) / 'out.txt').exists(), '', 'and writes no file')
        c.eq(debt.seed_help(str(root), 'vREF', 'SOG-9999'), 3, 'the seed writes one line per file in late', what='seed help')
        rows = {(r['genre'], r['file'], r['change']) for r in debt.read(str(root))}
        c.eq(rows, {('documentation', 'frame/help/intro.fr.md', 'changed'), ('documentation', 'modules/demo/help/fr.md', 'changed'), ('tutorial', 'frame/help/tutorial/step.fr.md', 'changed')},
             'documentation for the help of the modules and of the frame, tutorial for the tutorials of the help', what='seed genres')
        c.eq(debt.seed_help(str(root), 'vREF', 'SOG-9999'), 0, 'and a second seed adds nothing (a file that has its line is not written twice)', what='seed twice')
    # the register of the repository: well formed, every text in French only has its line
    c.eq(debt.problems(str(c.root)), [], 'the register of the repository is in order: no malformed line, every text in French only has its line', what='repository register')
    p = subprocess.run([sys.executable, str(c.root / 'tools/debt.py')], capture_output=True, text=True, encoding='utf-8', cwd=str(c.root))
    c.ok(p.returncode == 0 and re.search(r'Dette : (nulle|\d+ ligne\(s\))( \(dont \d+ non confront\S+\))?\s*$', p.stdout) is not None, f'{p.stdout[-120:]!r}', 'the tool lists the debt and ends on « Dette : nulle » or « Dette : n ligne(s) »')


@case('I91', 'Debt and release (SOG-0920): a debt that is not nil blocks the published version — `debt.py --release` exits 1 with one line and 0 when nil, publish_dist.py and framagit_release.py stop on it, the commit that changes the version of config/repository_tree is refused while the debt is not nil, and two sessions adding lines at once both keep them (merge=union)',
      'I', static=True, rule='the user, 12 Dec 2026: the debt is settled by a dedicated session, compulsorily before each release. Red before: nothing stopped a release with a debt')
def i91(c):
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    import debt
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, "export const TX = { four: ['Un texte', 'A text', 'Ein Text', 'Un texto'] };\n", '# empty\n')
        c.eq(debt.state(str(root)), 'nulle', 'no line and no text in French only: the debt is « nulle »', what='nil')
        debt.gate(str(root))      # nil: no stop
        debt.append(str(root), 'tutorial', 'docs/tutorial/fuel.md', 'new', 'step 3')
        stopped = False
        try:
            debt.gate(str(root))
        except SystemExit as e:
            stopped = 'Dette non nulle' in str(e)
        c.ok(stopped, '', 'with one line, the gate of the release tools stops (SystemExit « Dette non nulle »)')
        # the tool: exit code 1 with a line, 0 without
        (root / 'tools').mkdir()      # the tool finds its repository from its own place (tools/..)
        shutil.copy(c.root / 'tools/debt.py', root / 'tools' / 'debt.py')
        run = lambda *a: subprocess.run([sys.executable, str(root / 'tools' / 'debt.py'), *a], capture_output=True, text=True, encoding='utf-8', cwd=str(root))
        c.eq(run('--release').returncode, 1, '`debt.py --release` exits 1 while the debt is not nil', what='release exit with a line')
        debt.settle(str(root), 'docs/tutorial/fuel.md')
        c.eq(run('--release').returncode, 0, 'and 0 once the lines are settled', what='release exit nil')
    # the release tools call the gate before they publish anything
    for name, before in (('tools/publish_dist.py', "refs/tags/{tag}"), ('tools/framagit_release.py', "os.environ.get('FRAMAGIT_TOKEN')")):
        src = (c.root / name).read_text(encoding='utf-8')
        i, j = src.find('debt.gate()'), src.find(before)
        c.ok(0 < i < j, f'{name}: gate at {i}, {before} at {j}', f'{name} calls debt.gate() before it tags, archives or sends anything')
    # the commit of the version: the version of config/repository_tree changes while the debt is not nil → refused
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / 'config').mkdir()
        (root / 'docs').mkdir()

        def git(*a):
            return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', *a], cwd=str(root), capture_output=True, text=True, encoding='utf-8')
        git('init', '-q')
        tree = lambda v: 'x = { release:{date:"2026-01-01",version:"%s",id:"X"} }\n' % v
        (root / 'config' / 'repository_tree').write_text(tree('6.0.0-alpha.5'), encoding='utf-8')
        git('add', '.')
        git('commit', '-q', '-m', 'one')
        (root / 'docs' / 'x.md').write_text('x', encoding='utf-8')
        git('add', '.')
        git('commit', '-q', '-m', 'two')
        c.ok(not debt.bumped(str(root)), '', 'a commit that does not change the version is not a release commit')
        (root / 'config' / 'repository_tree').write_text(tree('6.0.0'), encoding='utf-8')
        git('add', '.')
        git('commit', '-q', '-m', 'three')
        c.eq(debt.release_version(str(root), 'HEAD'), '6.0.0', 'the version of the head is read from config/repository_tree (release block)', what='head version')
        c.ok(debt.bumped(str(root)), '', 'a commit that changes it is the release commit')
    # on the repository itself: if the head is the release commit, the debt is nil
    if debt.bumped(str(c.root)):
        c.eq(debt.state(str(c.root)), 'nulle', 'the head changes the published version: the debt must be nil (the dedicated session settles it first)', what='release commit')
    attrs = (c.root / '.gitattributes').read_text(encoding='utf-8')
    c.ok(re.search(r'^docs/debt\.txt\s+merge=union\s*$', attrs, re.M) is not None, '', 'docs/debt.txt is merged by union: two sessions adding a line at the end both keep it, no conflict')


# ----------------------------------------------------------------------------------------------------------------------- SOG-0922: the gate of the trains
def _gate():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import importlib
    return importlib.import_module('train_gate')


@case('I92', 'Gate of the trains (SOG-0922): a wide pass needs a departure in course — refused before the hour, started by the first wide pass of a window (12-14, 17-19, 0-2), the same departure for a second pass of the slot, in course until the next slot, a missed midnight refused at 8:50, an urgent train only with the words of the user and valid 6 hours, the register outside the repository and the temporary folder',
      'I', static=True, rule='the user, 11 Dec 2026: « Trouves un moyen de figer les choses » ; « s\'il n\'y a pas eu de train ce matin, c\'est parce que j\'ai repris le relais au moins 6 fois ». Red before: nothing refused a wide pass')
def i92(c):
    import datetime
    import tempfile
    TG = _gate()
    D = lambda h, m=0, s=0, day=12: datetime.datetime(2026, 12, day, h, m, s)
    sentence = lambda h: f"Pas de départ en cours : prochain créneau à {h} h. Train en urgence : sur les mots de l'utilisateur."
    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / 'trains.jsonl'
        n = lambda: len(TG.read(led))
        c.eq(TG.admit(D(8, 50), led, head='abc1234'), (False, sentence(12)), 'at 8:50, no departure: refused, with the sentence of the ergonomist and the next slot (12 h)', what='8:50')
        c.eq(n(), 0, 'a refusal writes nothing', what='refusal writes nothing')
        c.eq(TG.admit(D(15, 30), led, head='abc1234'), (False, sentence(17)), 'at 15:30 (between two windows): refused, next slot 17 h', what='15:30')
        c.eq(TG.admit(D(12, 10), led, head='abc1234', cwd=td), (True, ''), 'in the window 12-14: the first wide pass starts the departure', what='12:10 departs')
        d = TG.read(led)[0]
        c.eq((n(), d['slot'], d['head'], d['urgent'], d['words'], d['until']), (1, '2026-12-12 12h', 'abc1234', False, '', '2026-12-12T17:00:00'), 'one line: the slot, the head, not urgent, no words, in course until 17 h', what='the line')
        c.eq(TG.admit(D(13, 50), led, head='abc1234'), (True, ''), 'a second wide pass of the same slot', what='13:50')
        c.eq(n(), 1, 'is the SAME departure: no second line', what='same departure')
        c.eq(TG.admit(D(15, 30), led, head='abc1234'), (True, ''), 'at 15:30 the departure of 12 h is still in course (a pass between two windows passes)', what='15:30 in course')
        c.eq(TG.admit(D(16, 59, 59), led, head='abc1234'), (True, ''), 'until the very last second before 17 h', what='16:59:59')
        c.eq(n(), 1, 'without a new line', what='no new line at 16:59')
        c.eq(TG.admit(D(17, 0, 1), led, head='def5678'), (True, ''), 'at 17:00 the departure of 12 h is over: the first pass of the window 17-19 starts the next one', what='17:00')
        c.eq([x['slot'] for x in TG.read(led)], ['2026-12-12 12h', '2026-12-12 17h'], 'two lines, one per departure', what='two departures')
        c.eq(TG.admit(D(23, 59), led, head='x'), (True, ''), 'the departure of 17 h lasts until midnight', what='23:59')
        c.eq(TG.admit(D(0, 5, day=13), led, head='x'), (True, ''), 'a pass at 0:05 starts the departure of the window 0-2', what='0:05')
        c.eq(TG.read(led)[-1]['until'], '2026-12-13T12:00:00', 'it lasts until 12 h', what='midnight departure end')
        c.eq(TG.admit(D(8, 50, day=13), led, head='x'), (True, ''), 'a morning replay on the pile of midnight passes at 8:50', what='8:50 after a midnight departure')
        c.eq(TG.admit(D(12, 0, day=13), led, head='x')[0], True, 'at 12 h the departure of midnight is over and the window opens: the next one starts', what='12:00')
        c.eq(n(), 4, 'four departures in all', what='four lines')
    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / 'trains.jsonl'
        TG.admit(D(17, 30), led, head='x')
        c.eq(TG.admit(D(8, 50, day=13), led, head='x'), (False, sentence(12)), 'midnight missed (the last departure is the one of 17 h of the day before): refused at 8:50, the train of midnight that never left cannot leave in the morning', what='midnight missed')
        c.eq(TG.admit(D(2, 0, day=13), led, head='x'), (False, sentence(12)), 'and at 2:00 sharp the window 0-2 is closed', what='2:00')
    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / 'trains.jsonl'
        for words in ('', '   ', 'ok', None):
            c.eq(TG.urgent(words, D(9), led)[0], False, f'an urgent train without his words ({words!r}) is refused', what=f'urgent {words!r}')
        c.eq(len(TG.read(led)), 0, 'and writes nothing', what='nothing written')
        ok, text = TG.urgent('  pousse le train maintenant  ', D(9), led, head='abc1234')
        c.ok(ok and 'pousse le train maintenant' in text, text, 'with his words, quoted: the urgent train opens')
        u = TG.read(led)[0]
        c.eq((u['urgent'], u['words'], u['until'], u['head']), (True, 'pousse le train maintenant', '2026-12-12T15:00:00', 'abc1234'), 'the line says it is urgent, keeps his words, lasts 6 hours', what='urgent line')
        c.eq(TG.admit(D(14, 59), led, head='x'), (True, ''), 'a wide pass outside a window passes during the 6 hours', what='urgent in course')
        c.eq(TG.admit(D(15, 0, 1), led, head='x'), (False, sentence(17)), 'and is refused after them', what='urgent over')
    # a register that is not UTF-8, a date with a time zone: never a crash, never a blocked train (Sécurisation, SOG-0922)
    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / 'trains.jsonl'
        good = json.dumps({'kind': 'slot', 'slot': 's', 'at': '2026-12-12T12:10:00', 'until': '2026-12-12T17:00:00', 'head': 'x', 'urgent': False, 'words': '', 'cwd': '.'})
        forged = [json.dumps({'kind': 'slot', 'slot': 'f', 'at': at, 'until': until, 'head': 'x', 'urgent': True, 'words': 'forged', 'cwd': '.'})
                  for at, until in (('2026-12-12T00:00:00Z', '2099-01-01T00:00:00Z'), ('2026-12-12T00:00:00+01:00', '2099-01-01T00:00:00+01:00'), ('2026-12-12T00:00:00', '2099-01-01T00:00:00+00:00'))]
        led.write_bytes(bytes([0xff, 0xfe]) + b' not utf-8 ' + bytes([0xe9, 10]) + chr(10).join(forged + [good]).encode('utf-8') + bytes([10]))
        c.eq([x['slot'] for x in TG.read(led)], ['s'], 'a line that is not UTF-8 and the lines with a time zone are skipped, the good line is read (one forged line must not block every train)', what='forged lines')
        c.eq(TG.admit(D(14, 0), led, head='x'), (True, ''), 'the gate answers (no UnicodeDecodeError, no TypeError against the naive now) and the good departure is the one in course', what='gate on a forged register')
        c.eq(TG.admit(D(20, 0), led, head='x'), (False, sentence(0)), 'and the forged « until 2099 » does not hold the gate open', what='forged until')
    # the register: outside the repository and outside the temporary folder
    old = os.environ.pop('SOG_TRAIN_LEDGER', None)
    try:
        p = TG.ledger_path().resolve()
    finally:
        if old is not None:
            os.environ['SOG_TRAIN_LEDGER'] = old
    tmp = Path(tempfile.gettempdir()).resolve()
    c.ok(c.root.resolve() not in p.parents and tmp not in p.parents, str(p), 'the register is outside the repository and outside the temporary folder (it survives a restart)')


@case('I93', 'Gate of the trains (SOG-0922): run.py names a wide pass (a family, more than 20 cases, --all, --changed, --touched, --for, --tag, --journey, no selector) and asks the gate before the heavy lock; the replay of 20 cases at most, --failed and --list stay free; the pre-push passes a push to v3 that only touches frame/help/recette.json, refuses any other without a departure, reads the REAL diff of the push, and counts an unknown diff as touching everything; the hook is installed once in the common repository and never overwrites another hook',
      'I', static=True, rule='the user, 11 Dec 2026: « figer les choses ». Red before: nothing in run.py, no hook')
def i93(c):
    import argparse
    import datetime
    import tempfile
    from types import SimpleNamespace as NS
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    import importlib
    R = importlib.import_module('run')
    TG = _gate()
    reg = {f'{a}{i}': NS(area=a) for a in 'IKL' for i in range(3)}

    def args(**kw):
        base = dict(list=False, failed=None, failed_scope=None, all=False, changed=None, touched=None, paths=None, tag=None, journey=None, grep=None)
        base.update(kw)
        return argparse.Namespace(**base)
    some = lambda n: [object()] * n
    table = [
        ('--grep I (a family)', args(grep='I'), some(40), True), ('--grep K', args(grep='K'), some(900), True), ('--grep i,k1660 (a family among ids)', args(grep='i,K1660'), some(41), True),
        ('--grep one id', args(grep='K1660'), some(1), False), ('--grep three ids', args(grep='K1660,K1661,I3'), some(3), False), ('--grep 21 ids', args(grep=','.join(f'K{i}' for i in range(21))), some(21), True),
        ('--grep a text that matches 25 cases', args(grep='launcher'), some(25), True), ('--grep a text that matches 20 cases', args(grep='launcher'), some(20), False),
        ('--all', args(all=True), some(3), True), ('--changed', args(changed=''), some(3), True), ('--changed BASE', args(changed='origin/v3'), some(3), True), ('--touched', args(touched=''), some(3), True),
        ('--for', args(paths=['frame/x.js']), some(3), True), ('--tag', args(tag='launcher'), some(3), True), ('--journey', args(journey='P1'), some(3), True),
        ('--failed-scope', args(failed_scope=''), some(3), True), ('no selector', args(), some(3), True),
        ('--failed (free)', args(failed=''), some(300), False), ('--failed ids (free)', args(failed='K1,K2'), some(300), False), ('--list (free, even --all)', args(list=True, all=True), some(300), False)]
    c.eq([(name, R.is_wide(a, cs, reg)) for name, a, cs, want in table], [(name, want) for name, a, cs, want in table], 'run.py names a wide pass: a family, more than 20 cases, --all, --changed, --touched, --for, --tag, --journey, --failed-scope, no selector; free: 20 cases at most, --failed, --list', what='wide table')
    src = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8')
    i, j, k = src.find('is_wide(args, cases, registry)'), src.find('TG.admit()'), src.find('heavy_slot(any(')
    c.ok(0 < i < j < k, f'is_wide at {i}, TG.admit at {j}, heavy_slot at {k}', 'main asks the gate for a wide pass BEFORE the heavy lock')
    c.ok(re.search(r'allowed, why = TG\.admit\(\)\n\s+if not allowed:\n\s+print\(why\)\n\s+return 3', src.replace('\r\n', '\n')) is not None, '', 'a refused wide pass prints the sentence and exits 3')
    # the pre-push
    D = lambda h, m=0: datetime.datetime(2026, 12, 12, h, m)
    line = lambda ref, remote, local='b' * 40: f'refs/heads/x {local} {ref} {remote}'
    free = lambda *names: (lambda remote, local, cwd=None: list(names))
    with tempfile.TemporaryDirectory() as td:
        led = Path(td) / 'trains.jsonl'
        only = free('frame/help/recette.json')
        c.eq(TG.check_push([line('refs/heads/v3', 'a' * 40)], D(9), led, changes=only), (True, ''), 'a push to v3 that only touches frame/help/recette.json passes without a departure', what='recette only')
        bad = TG.check_push([line('refs/heads/v3', 'a' * 40)], D(9), led, changes=free('frame/help/recette.json', 'tools/launch.py'))
        c.ok(not bad[0] and bad[1].startswith('Un push vers v3 exige un départ en cours.') and 'prochain créneau à 12 h' in bad[1], bad[1], 'any other push to v3 is refused without a departure, with the sentence')
        c.eq(TG.check_push([line('refs/heads/feature/x', 'a' * 40)], D(9), led, changes=free('tools/launch.py'))[0], True, 'a push to another branch is not the business of the gate', what='other branch')
        c.eq(TG.check_push([line('refs/heads/v3', '0' * 40)], D(9), led, changes=TG.push_changes)[0], False, 'a branch the remote does not have yet: the diff is unknown, it counts as touching everything: refused without a departure', what='new branch')
        c.eq(TG.check_push([line('refs/heads/v3', 'a' * 40, local='0' * 40)], D(9), led, changes=TG.push_changes)[0], False, 'a deletion of v3 too', what='deletion')
        TG.admit(D(12, 30), led, head='x')
        c.eq(TG.check_push([line('refs/heads/v3', 'a' * 40)], D(15), led, changes=free('tools/launch.py'))[0], True, 'with a departure in course, a push to v3 passes', what='departure in course')
    # the REAL diff: from the head of the remote to the pushed SHA, not the last commit
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)

        def git(*a):
            return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', *a], cwd=str(root), capture_output=True, text=True, encoding='utf-8')
        git('init', '-q')
        (root / 'frame' / 'help').mkdir(parents=True)
        (root / 'frame' / 'help' / 'recette.json').write_text('{}', encoding='utf-8')
        git('add', '.')
        git('commit', '-q', '-m', 'base')
        remote = git('rev-parse', 'HEAD').stdout.strip()
        (root / 'tools.py').write_text('x', encoding='utf-8')
        git('add', '.')
        git('commit', '-q', '-m', 'a file of the code')
        (root / 'frame' / 'help' / 'recette.json').write_text('{"a": 1}', encoding='utf-8')
        git('add', '.')
        git('commit', '-q', '-m', 'recette')
        local = git('rev-parse', 'HEAD').stdout.strip()
        last = git('rev-parse', 'HEAD~1').stdout.strip()
        c.eq(sorted(TG.push_changes(remote, local, root)), ['frame/help/recette.json', 'tools.py'], 'the diff of a push of two commits is the one from the head of the remote: the last commit (recette.json only) hides the other', what='real diff')
        c.eq(TG.push_changes(last, local, root), ['frame/help/recette.json'], 'and from the commit before it, recette.json alone', what='one commit diff')
        c.eq(TG.push_changes('not-a-sha', local, root), None, 'a value that is not 40 hexadecimal signs never reaches git: unknown (None)', what='bad sha')
        c.eq(TG.push_changes(remote, '--output=' + str(Path(td) / 'x'), root), None, 'an option in place of a SHA is refused the same way', what='option as sha')
        c.ok(not (Path(td) / 'x').exists(), '', 'and writes nothing')
        git('mv', 'tools.py', 'frame/help/recette2.json')
        git('mv', 'frame/help/recette2.json', 'frame/help/recette_renamed.json')
        git('commit', '-q', '-m', 'a rename of a file of the code into frame/help')
        moved = git('rev-parse', 'HEAD').stdout.strip()
        c.eq(sorted(TG.push_changes(local, moved, root)), ['frame/help/recette_renamed.json', 'tools.py'], 'a rename shows BOTH paths (--no-renames): the source of the code is not hidden behind the new name', what='rename')
        c.eq(TG.push_changes('c' * 40, local, root), None, 'a head of the remote that is not here: unknown (None), never « nothing touched »', what='unknown remote head')
        led = Path(td) / 'trains.jsonl'
        c.eq(TG.check_push([f'refs/heads/x {local} refs/heads/v3 {remote}'], D(9), led, cwd=root)[0], False, 'so the push of the two commits is refused without a departure although its last commit only touches recette.json', what='two commits refused')
        c.eq(TG.check_push([f'refs/heads/x {local} refs/heads/v3 {last}'], D(9), led, cwd=root)[0], True, 'and the push of the last commit alone passes', what='last commit alone')
        # the hook: placed once, in the common repository, never over another hook
        ok, text = TG.install(root)
        hook = root / '.git' / 'hooks' / 'pre-push'
        c.ok(ok and hook.is_file() and TG.MARK in hook.read_text(encoding='utf-8') and ' refs/heads/v3 ' in hook.read_text(encoding='utf-8'), text, 'install puts the pre-push hook in the hooks of the common repository')
        c.eq(TG.install(root)[0], True, 'a second install is the same hook (idempotent)', what='install twice')
        hook.write_text('#!/bin/sh\necho mine\n', encoding='utf-8')
        c.eq(TG.install(root)[0], False, 'a hook that is not the gate is never overwritten', what='foreign hook')
        c.ok('echo mine' in hook.read_text(encoding='utf-8'), '', 'and it is still there')
        TG.install(Path(td))      # (a no-op: the foreign hook stays)
        hook.unlink()
        TG.install(root)
        sh = shutil.which('sh')
        if sh and shutil.which('python') and os.name != 'nt' or (sh and shutil.which('python')):
            def run_hook(stdin, env_extra=None):
                env = dict(os.environ, **(env_extra or {}))
                return subprocess.run([sh, str(hook), 'origin', 'url'], cwd=str(root), input=stdin, capture_output=True, text=True, encoding='utf-8', env=env)
            c.eq(run_hook(f'refs/heads/x {local} refs/heads/other {remote}\n').returncode, 0, 'the hook: a push to another branch passes', what='hook other')
            r = run_hook(f'refs/heads/x {local} refs/heads/v3 {remote}\n')
            c.ok(r.returncode == 1 and 'rebasez' in r.stderr, r.stderr[:160], 'the hook in a worktree without tests/v3/train_gate.py refuses a push to v3 and says to rebase (it never lets one through unseen)')
            (root / 'tests' / 'v3').mkdir(parents=True)
            shutil.copy(c.root / 'tests' / 'v3' / 'train_gate.py', root / 'tests' / 'v3' / 'train_gate.py')
            led2 = Path(td) / 'real.jsonl'
            r = run_hook(f'refs/heads/x {local} refs/heads/v3 {remote}\n', {'SOG_TRAIN_LEDGER': str(led2)})
            c.ok(r.returncode == 1 and 'Un push vers v3 exige un départ en cours.' in r.stderr, r.stderr[:160], 'with the gate there and no departure, the hook refuses with the sentence')
            now = datetime.datetime.now()
            led2.write_text(json.dumps({'kind': 'slot', 'slot': 'test', 'at': (now - datetime.timedelta(hours=1)).isoformat(timespec='seconds'), 'until': (now + datetime.timedelta(hours=1)).isoformat(timespec='seconds'),
                                        'head': 'x', 'urgent': False, 'words': '', 'cwd': '.'}) + '\n', encoding='utf-8')
            c.eq(run_hook(f'refs/heads/x {local} refs/heads/v3 {remote}\n', {'SOG_TRAIN_LEDGER': str(led2)}).returncode, 0, 'and with a departure in course, it lets the push through', what='hook with a departure')


@case('I94', 'Counter of the heavy jobs (SOG-0922 follow-up): every heavy job writes ONE line at its end — who (the worktree), where (the head), how many cases it played, how long it held the lock and waited — in organisation/heavy_journal.jsonl of the main checkout, never under data/; a failing journal never stops a job; run.py says how many cases a pass played',
      'I', static=True, rule='the ergonomist, 11 Dec 2026: « le compteur qui nous manque pour parler de faits sur le coût des essais ». Red before: no journal')
def i94(c):
    import tempfile
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    import importlib
    HL = importlib.import_module('heavy_lock')
    old = os.environ.pop('SOG_HEAVY_JOURNAL', None)
    try:
        default = HL.journal_path()
    finally:
        if old is not None:
            os.environ['SOG_HEAVY_JOURNAL'] = old
    c.ok(default.name == 'heavy_journal.jsonl' and c.root.resolve() not in default.resolve().parents and 'data' not in [x.lower() for x in default.resolve().parts], str(default),
         'the journal is heavy_journal.jsonl, outside the worktree and never under a data folder')
    with tempfile.TemporaryDirectory() as td:
        j, lock = Path(td) / 'journal.jsonl', Path(td) / 'heavy.lock'
        os.environ['SOG_HEAVY_JOURNAL'] = str(j)
        try:
            os.environ['SOG_SESSION'] = 'trial session'
            c.ok(HL.take('a pass of trials', True, lock), '', 'the lock is taken')
            HL.note(cases=7)
            HL.drop(lock)
            HL.drop(lock)                                      # the job and the exit handler both drop: ONE line
            rows = [json.loads(l) for l in j.read_text(encoding='utf-8').splitlines()]
            c.eq(len(rows), 1, 'one line for one heavy job (a second drop writes nothing)', what='one line')
            r = rows[0]
            c.eq((r['who'], r['session'], r['label'], r['cases'], r['cwd']), (c.root.name, 'trial session', 'a pass of trials', 7, str(c.root)), 'it says who (the worktree, and the session when it names itself), what for, and how many cases it played', what='who and cases')
            c.ok(isinstance(r['secs'], int) and r['secs'] >= 0 and isinstance(r['waited'], int) and r['waited'] >= 0 and re.fullmatch(r'[0-9a-f]{7,12}', r['head'] or '') is not None and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', r['at']) is not None,
                 str(r), 'it says where (the head), when, how long the job held the lock and how long it waited')
            c.ok(not lock.exists(), '', 'and the lock is freed as before')
            with HL.heavy('a capture', path=lock):             # no cases to tell: a capture, a diagnostic
                pass
            rows = [json.loads(l) for l in j.read_text(encoding='utf-8').splitlines()]
            c.eq((len(rows), rows[1]['label'], rows[1]['cases']), (2, 'a capture', None), 'a capture of a mock-up writes its line too, with no number of cases (null, not zero)', what='capture')
            # never under data/, never a failure
            bad = Path(td) / 'data' / 'journal.jsonl'
            os.environ['SOG_HEAVY_JOURNAL'] = str(bad)
            c.ok(HL.take('x', True, lock), '', 'the lock is taken (journal under data/)')
            HL.drop(lock)
            c.ok(not bad.exists() and not bad.parent.exists(), str(bad), 'a journal that would be under a `data` folder is never written, nothing created')
            os.environ['SOG_HEAVY_JOURNAL'] = str(Path(td))     # a folder: the write fails
            c.ok(HL.take('y', True, lock), '', 'the lock is taken (journal that cannot be written)')
            HL.drop(lock)
            c.ok(not lock.exists(), '', 'a journal that cannot be written does not stop the job: the lock is freed, no error')
        finally:
            os.environ.pop('SOG_SESSION', None)
            if old is not None:
                os.environ['SOG_HEAVY_JOURNAL'] = old
            else:
                os.environ.pop('SOG_HEAVY_JOURNAL', None)
    src = (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8')
    c.ok(re.search(r'write_reports\(results.*\n\s+HL\.note\(cases=len\(results\)\)', src) is not None, '', 'run.py says how many cases a pass played (HL.note) when its reports are written')


@case('I96', 'Données starts its jobs with a `why` (SOG-0916 b): every `launcher.job(ROUTE, {…})` of a gesture in modules/data carries a `why` that is in the closed list of the launcher (tools/jobs_view.WHY), « construction de la base » for a build, « import de fichiers » for a package or a route file, « à votre demande » for the rest; the readings (state, coverage, circuits) say none',
      'I', static=True, rule='the ergonomist, 11 Dec 2026: the jobs of the launcher say why they start (update-data, build-base, import-files for Données). Red before: no `why` in modules/data')
def i96(c):
    sys.path.insert(0, str(c.root / 'tools'))
    import jobs_view
    d = c.root / 'modules' / 'data'
    found = {}
    for f in sorted(d.glob('*.js')):
        src = f.read_text(encoding='utf-8')
        for m in re.finditer(r"why: ('[a-z-]+'|M\.jobWhy\([a-z]+\)),? // SOG-0916 b \(c\)", src):      # the other `why` of Données (sync, failed, refused) are results of an inventory, not the reason of a job
            found.setdefault(f.name, []).append(m.group(1))
    lits = sorted({x.strip("'") for v in found.values() for x in v if x.startswith("'")})
    c.ok(lits and all(x in jobs_view.WHY for x in lits), lits, 'every literal `why` of Données is in the closed list of the launcher (a value out of the list would be ignored)')
    c.eq(sorted(found), ['collect.js', 'countries.js', 'covtable.js', 'ead.js', 'follow.js', 'package.js', 'publish.js', 'route.js', 'setstate.js', 'status.js', 'world.js', 'xplane.js'], 'the files that start a job of a gesture say why, and the readings the page starts itself (state, coverage) say `check-state` (the others say none)', what='files')
    c.eq([len(found.get(n, [])) for n in ('collect.js', 'ead.js', 'follow.js', 'countries.js')], [2, 4, 1, 1], 'one `why` per job started (collect 2, ead 4, the launch of the panels, the update of a country)', what='sites')
    c.eq([f.name for f in sorted(d.glob('model*.js')) if re.search(r'export (const|function) jobWhy\b', f.read_text(encoding='utf-8'))], ['model_busy.js'], 'the name is exported ONCE by the façade model.js (`export *` hides a name that two files export: the first run said « M.whyOf is not a function »)', what='unique name')
    src = (d / 'model_busy.js').read_text(encoding='utf-8')
    m = re.search(r"export const jobWhy = verb => ([^;]+);", src)
    c.ok(m is not None, '', 'the pure function jobWhy(verb) is exported by model_busy.js')
    got = set(re.findall(r"'([a-z-]+)'", m.group(1))) - {'build', 'package', 'pickup', 'import', 'import-rad'} if m else set()
    c.eq(sorted(got), ['build-base', 'import-files', 'update-data'], 'jobWhy says one of the three words of Données, all in the closed list', what='jobWhy')
    c.ok(got <= set(jobs_view.WHY), sorted(got), 'and every word is in the closed list')
    c.ok('data-busy-jobs' in (d / 'busy.js').read_text(encoding='utf-8') and 'B?.link?.()' in (d / 'busy.js').read_text(encoding='utf-8'), '', 'the card gives the link of the frame (ctx.launcher.busy.link())')


@case('I97', 'A NEW screen text is written in four languages (SOG-0920, decision of 11 Dec 2026): `debt.py --check` REFUSES a row of a TX block added in the diff in French only — with or without a « translation » line — and a « translation » line added to the register; it ACCEPTS a new row in four languages, the texts already owed (retouched or not), the lines of documentation and of tutorials, the translations of the help (frame/help/*.md), and a tree with no change',
      'I', static=True, rule='the user, 11 Dec 2026: « oui pour tout (plan, refonte, langues) » — the screen texts come back to four languages at write; the 180 lines already owed stay valid. Counter-proof: a diff with a new French-only TX row and a translation line is RED, the same for the help stays GREEN. Red before: --check accepted any French-only row with its line')
def i97(c):
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    import debt
    four = "export const TX = { a: ['Un texte', 'A text', 'Ein Text', 'Un texto'] };" + chr(10)
    owed = "export const TX = { a: ['Un texte', 'A text', 'Ein Text', 'Un texto'], b: ['Le poste est occupé : {n}'] };" + chr(10)
    line = 'translation | modules/demo/texts.js | new | Le poste est occupé : {n} | SOG-0680' + chr(10)

    def git(root, *a, date=None):
        r = subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'core.autocrlf=false', *a], cwd=str(root), capture_output=True, text=True, encoding='utf-8',
                           env={**os.environ, **({'GIT_AUTHOR_DATE': date, 'GIT_COMMITTER_DATE': date} if date else {})})
        c.ok(r.returncode == 0, r.stderr[:200], 'git ' + a[0])

    def tree(td, texts, ledger, help_fr='# Aide' + chr(10)):
        root = _debt_tree(td, texts, ledger)
        (root / 'frame' / 'help').mkdir(parents=True)
        (root / 'frame' / 'help' / 'pilot.fr.md').write_text(help_fr, encoding='utf-8')
        git(root, 'init', '-q')
        git(root, 'add', '-A')
        git(root, 'commit', '-q', '-m', 'base')
        return root

    def refused(root):
        return [x for x in debt.problems(str(root)) if debt.NEW_TEXT in x]
    # a tree with no change, and a base that already owes a French-only text
    with tempfile.TemporaryDirectory() as td:
        root = tree(td, owed, '# register' + chr(10) + line)
        c.eq(debt.problems(str(root)), [], 'a tree with no change, a text already owed with its line: in order', what='no change')
        (root / 'modules' / 'demo' / 'texts.js').write_text(owed.replace("a: [", "z: ['Autre', 'Other', 'Anderer', 'Otro'], a: ["), encoding='utf-8')
        c.eq(debt.problems(str(root)), [], 'a new row in FOUR languages is accepted, the text already owed too', what='four languages')
        (root / 'modules' / 'demo' / 'texts.js').write_text(owed.replace("b: [", "c: ['Une phrase neuve'], b: ["), encoding='utf-8')
        out = refused(root)
        c.ok(len(out) == 1 and 'Une phrase neuve' in out[0] and "quatre langues, dans le même commit" in out[0], out, 'a NEW French-only row is refused, with the sentence of the rule (no line of debt needed to be refused)')
        (root / 'docs' / 'debt.txt').write_text('# register' + chr(10) + line + 'translation | modules/demo/texts.js | new | Une phrase neuve | SOG-9999' + chr(10), encoding='utf-8')
        out = refused(root)
        c.ok(len(out) == 2 and any('docs/debt.txt' in x for x in out) and any('modules/demo/texts.js' in x for x in out), out, 'with a « translation » line added too: still RED, the row and the line are both named')
        # a text already owed that is retouched in French only is a NEW text: four languages at write
        (root / 'docs' / 'debt.txt').write_text('# register' + chr(10) + line, encoding='utf-8')
        (root / 'modules' / 'demo' / 'texts.js').write_text(owed.replace('Le poste est occupé', 'Le lanceur est pris'), encoding='utf-8')
        c.eq(len(refused(root)), 1, 'a text already owed, retouched in French only, is refused: the retouch is a new text', what='retouch')
        (root / 'modules' / 'demo' / 'texts.js').write_text(owed.replace("b: ['Le poste est occupé : {n}']", "b: ['Le lanceur est pris : {n}', 'The launcher is busy: {n}', 'Der Starter ist belegt: {n}', 'El lanzador está ocupado: {n}']"), encoding='utf-8')
        c.eq(refused(root), [], 'the same retouch in four languages is accepted (the old line of the register no longer names a text: it is settled, never a new debt)', what='retouch in four')
    # the freeze (`--check` against the base of the train): the lines of the register written BEFORE the rule (author date before 11 Dec 2026, 15 h) stay valid although they are new in the diff;
    # a line written after, or not yet committed, is refused.  The author date survives a rebase (the committer date does not).
    with tempfile.TemporaryDirectory() as td:
        root = tree(td, owed, '# register' + chr(10))
        base = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=str(root), capture_output=True, text=True).stdout.strip()
        (root / 'docs' / 'debt.txt').write_text('# register' + chr(10) + line, encoding='utf-8')
        git(root, 'add', '-A')
        git(root, 'commit', '-q', '-m', 'the line before the rule', date='2026-12-11T10:00:00+01:00')
        c.eq([x for x in debt.problems(str(root), base) if debt.NEW_TEXT in x], [], 'a line of the register written before the rule (author date 11 Dec, 10 h) stays valid in the diff of a freeze', what='before the rule')
        (root / 'docs' / 'debt.txt').write_text('# register' + chr(10) + line + 'translation | modules/demo/texts.js | new | Le poste est occupé : {n} deux | SOG-9999' + chr(10), encoding='utf-8')
        out = [x for x in debt.problems(str(root), base) if debt.NEW_TEXT in x]
        c.ok(len(out) == 1 and 'deux' not in line and 'docs/debt.txt:3' in out[0], out, 'a line not yet committed is of now: refused, the one before the rule is still excused')
        git(root, 'add', '-A')
        git(root, 'commit', '-q', '-m', 'a line after the rule', date='2026-12-11T16:00:00+01:00')
        out = [x for x in debt.problems(str(root), base) if debt.NEW_TEXT in x]
        c.ok(len(out) == 1 and 'docs/debt.txt:3' in out[0], out, 'a line committed after the rule (11 Dec, 16 h) is refused')
        c.ok(debt.CUTOFF == 1796997600, debt.CUTOFF, 'the cut-off is 11 Dec 2026, 15 h in Paris (14:00 UTC)')
    # the help, the documentation, the tutorials: accepted
    with tempfile.TemporaryDirectory() as td:
        root = tree(td, four, '# register' + chr(10))
        (root / 'frame' / 'help' / 'pilot.fr.md').write_text('# Aide' + chr(10) + 'Un paragraphe neuf en français seul.' + chr(10), encoding='utf-8')
        (root / 'docs' / 'debt.txt').write_text('# register' + chr(10) + 'documentation | frame/help/pilot.fr.md | changed | en, de, es: not followed since v6.0.0-alpha.5 | SOG-9999' + chr(10)
                                                + 'tutorial | frame/help/tutorial/join-airline.fr.md | changed | en, de, es: not followed | SOG-9999' + chr(10)
                                                + 'translation | frame/help/pilot.fr.md | changed | Un paragraphe neuf | SOG-9999' + chr(10), encoding='utf-8')
        c.eq(refused(root), [], 'a documentation line, a tutorial line and a translation line of the help (.md) are accepted', what='help')
    # no git, no base: nothing is judged new (a tree of the cases, a copy of the sources)
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, owed + "export const U = { c: ['Une phrase neuve'] };" + chr(10), '# register' + chr(10) + line)
        c.eq(refused(root), [], 'without a git base nothing is judged new (the guard of I3 reads the whole tree, this one reads a diff)', what='no base')
        c.ok(any('Une phrase neuve' in x for x in debt.problems(str(root))), '', 'and the French-only text without its line is still refused as before')
    c.ok('def four_or_debt' not in (c.root / 'tests' / 'v3' / 'lib.py').read_text(encoding='utf-8'), '', 'the helper « four languages or French + debt » is gone (SOG-0920, decision of 11 Dec 2026)')


@case('I98', 'The guard of the new screen texts at the freeze (SOG-0920): `debt.py --check BASE` with a BASE that does not resolve answers « BASE introuvable : rien n\'est jugé » and exits 1 (never a silent « en règle »), an argument that starts with « - » is refused with a message and exit 1, without a git repository the behaviour stays; and it is FAST: one `git diff --name-only` for the whole field, only the files that moved are read (not two git calls per file)',
      'I', static=True, rule='Sécurisation, 11 Dec 2026: a typo in the BASE gave a green light with exit 0; the guard ran 2 git processes per file of the field, 13.9 s for 400 files. Red before: exit 0 on a missing BASE, one option accepted in silence, calls proportional to the number of files')
def i98(c):
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    import debt
    owed = "export const TX = { b: ['Le poste est occupé : {n}'] };" + chr(10)

    def git(root, *a):
        r = subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'core.autocrlf=false', *a], cwd=str(root), capture_output=True, text=True, encoding='utf-8')
        c.ok(r.returncode == 0, r.stderr[:200], 'git ' + a[0])

    def run_tool(root, *args):
        r = subprocess.run([sys.executable, str(root / 'tools' / 'debt.py'), *args], cwd=str(root), capture_output=True, text=True, encoding='utf-8')
        return r.returncode, r.stdout
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, owed, '# register' + chr(10) + 'translation | modules/demo/texts.js | new | Le poste est occupé : {n} | SOG-0680' + chr(10))
        (root / 'tools').mkdir()
        shutil.copy(c.root / 'tools' / 'debt.py', root / 'tools' / 'debt.py')
        # without a git repository: as before (nothing is judged new, exit 0)
        code, out = run_tool(root, '--check', 'nonexistent-ref')
        c.eq((code, 'en règle' in out), (0, True), 'without a git repository a BASE judges nothing, as before: exit 0', what='no git')
        git(root, 'init', '-q')
        git(root, 'add', '-A')
        git(root, 'commit', '-q', '-m', 'base')
        code, out = run_tool(root, '--check')
        c.eq((code, 'en règle' in out), (0, True), 'no BASE: HEAD, in order', what='default')
        code, out = run_tool(root, '--check', 'HEAD')
        c.eq((code, 'en règle' in out), (0, True), 'a BASE that resolves: in order', what='resolves')
        for bad in ('nonexistent-ref', 'origin/v33', 'HEAD~50', 'a b', 'x;y'):
            code, out = run_tool(root, '--check', bad)
            c.ok(code == 1 and 'introuvable' in out and 'rien n' in out and 'en règle' not in out, f'{bad!r}: {code} {out[:120]}', 'a BASE that does not resolve: « BASE introuvable : rien n\'est jugé », exit 1, never a green light')
        for opt in ('--output=x', '-x', '--release'):
            code, out = run_tool(root, '--check', opt)
            c.ok(code == 1 and 'refusé' in out and 'en règle' not in out, f'{opt!r}: {code} {out[:120]}', 'an argument that starts with « - » is refused with a message, exit 1')
        c.ok(not (root / 'x').exists() and not (root / 'output=x').exists(), '', 'and writes nothing')
        c.ok(any('introuvable' in x for x in debt.problems(str(root), 'nonexistent-ref')), '', 'the library says it too (problems), not only the command line')
    # fast: the number of git processes does not depend on the number of files of the field
    with tempfile.TemporaryDirectory() as td:
        root = _debt_tree(td, owed, '# register' + chr(10) + 'translation | modules/demo/texts.js | new | Le poste est occupé : {n} | SOG-0680' + chr(10))
        for i in range(60):
            (root / 'modules' / 'demo' / f'f{i}.js').write_text(f"export const TX = {{ a: ['Texte {i}', 'Text {i}', 'Text {i}', 'Texto {i}'] }};" + chr(10), encoding='utf-8')
        git(root, 'init', '-q')
        git(root, 'add', '-A')
        git(root, 'commit', '-q', '-m', 'base')
        (root / 'modules' / 'demo' / 'f7.js').write_text("export const TX = { a: ['Texte 7', 'Text 7', 'Text 7', 'Texto 7'], z: ['Une phrase neuve'] };" + chr(10), encoding='utf-8')
        (root / 'modules' / 'demo' / 'g1.js').write_text("export const TX = { a: ['Un fichier neuf non suivi'] };" + chr(10), encoding='utf-8')
        calls = []
        real = debt.subprocess.run
        debt.subprocess.run = lambda *a, **k: (calls.append(a[0][:3]), real(*a, **k))[1]
        try:
            found = debt.new_french_only(str(root), 'HEAD')
        finally:
            debt.subprocess.run = real
        c.eq(sorted((f, t) for f, n, t in found), [('modules/demo/f7.js', 'Une phrase neuve'), ('modules/demo/g1.js', 'Un fichier neuf non suivi')],
             'the two new French-only texts are still found (a changed file, an untracked new file)', what='found')
        c.ok(len(calls) <= 8, len(calls), 'at most a handful of git processes for 62 files of the field (before: two per file)')


@case('I99', 'The guard of the logo SVG (SOG-0123) is LINEAR: the pattern of `frame/lib/company_logo.js` that refuses an SVG with active content judges a file of 512 KB that repeats « <!DOCTYPE » without ever closing one in under a second (a pattern that scanned to the end from every one took 22 s, at every load, a refused file not being kept), and still refuses what it must and lets a plain DOCTYPE through',
      'I', static=True,
      rule='Sécurisation, 11 Dec 2026 (review of SOG-0123): `<!DOCTYPE[^>]*[` (a literal bracket) rescanned to the end of the file from every `<!DOCTYPE`: 22 s of the main thread for 524 282 signs, 1.4 s for 131 Ko, measured under node (the engine of the browser). Red before: 22 s')
def i99(c):
    node = shutil.which('node')
    if not node:
        raise Skip('node is not on this computer')
    src = (c.root / 'frame' / 'lib' / 'company_logo.js').read_text(encoding='utf-8')
    m = re.search(r'SVG_ACTIVE = /(.*)/([a-z]*);', src)
    c.ok(bool(m), 'SVG_ACTIVE', 'frame/lib/company_logo.js names its pattern SVG_ACTIVE (the guard of the logo SVG; it left frame/app.js for the ceiling of I65)')
    head = '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
    must_refuse = {'script': head + '<script>x</script></svg>', 'handler': '<svg onload="x" xmlns="http://www.w3.org/2000/svg"></svg>', 'foreignObject': head + '<foreignObject/></svg>',
                   'entity': '<!DOCTYPE svg [<!ENTITY a "x">]>' + head, 'doctype subset': '<!DOCTYPE svg [ ]>' + head, 'javascript:': head + '<a href="javascript:x"/></svg>', 'iframe': head + '<iframe/></svg>'}
    must_pass = {'plain doctype': '<?xml version="1.0"?><!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">' + head + '<circle r="3"/></svg>',
                 'plain': head + '<rect width="5" height="5"/></svg>'}
    endless = head + '<!DOCTYPE' * 58000
    jobs = [['endless', endless]] + [[k, v] for k, v in must_refuse.items()] + [[k, v] for k, v in must_pass.items()]
    prog = ("const [src, fl, jobs] = JSON.parse(require('fs').readFileSync(0, 'utf8')); const re = new RegExp(src, fl);"
            "console.log(JSON.stringify(jobs.map(([k, t]) => { const t0 = process.hrtime.bigint(); const r = re.test(t); return [k, r, Number(process.hrtime.bigint() - t0) / 1e6] })))")
    r = subprocess.run([node, '-e', prog], input=json.dumps([m.group(1), m.group(2), jobs]), capture_output=True, text=True, encoding='utf-8', timeout=120)
    got = {k: (v, ms) for k, v, ms in json.loads(r.stdout)}
    c.ok(got['endless'][1] < 1000, f'{got["endless"][1]:.0f} ms for {len(endless)} signs', 'a file of 512 KB that repeats « <!DOCTYPE » without closing one is judged in under a second (red before: 22 s)')
    c.eq([k for k, (v, _) in got.items() if k in must_refuse and not v], [], 'every active content is still refused (script, handler, foreignObject, entity, doctype with a subset, javascript:, iframe)', what='refused')
    c.eq([k for k, (v, _) in got.items() if k in must_pass and v], [], 'a plain DOCTYPE (no internal subset) and a plain SVG are let through', what='passed')


@case('I100', 'A changed helper of a module of cases replays the cases that use it (PLAN.md section M): `--changed` / `--for` select, by the closure of the names, every case that mentions a helper whose syntax tree changed (or reaches one through another helper), from any file of cases; a comment or a reformatting selects nothing; `--for` takes every helper of the file',
      'I', static=True,
      rule='Relais ergonomie, 12 Dec 2026: the fake launcher (`_launcher`, cases/data.py) serves 255 cases of nine files and a change of data.py replayed only the cases I (`tests/**` -> I): « a file read elsewhere: its readers are replayed ». Red before: tests/v3/case_readers.py did not exist; the selection of data.py was the cases I')
def i100(c):
    sys.path.insert(0, str(c.root / 'tests' / 'v3'))
    import case_readers as R
    files = {
        'a': "def _h(x):\n    return x + 1\n\n\ndef _k():\n    return 2\n\n\nCONST = 3\n\n\n@case('X1', 't')\ndef x1(c):\n    return _k()\n",
        'b': "import importlib\nA = importlib.import_module('cases.a')\n\n\n@case('Y1', 't')\ndef y1(c):\n    return A._h(1)\n\n\n@case('Y2', 't')\ndef y2(c):\n    return 0\n",
        'c': "import importlib\nA = importlib.import_module('cases.a')\n\n\ndef _g():\n    return A._h(2)\n\n\n@case('Z1', 't')\ndef z1(c):\n    return _g()\n\n\n@case('Z2', 't')\ndef z2(c):\n    return A.CONST\n",
    }

    def git(root, *a):
        r = subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'core.autocrlf=false', *a], cwd=str(root), capture_output=True, text=True, encoding='utf-8')
        c.ok(r.returncode == 0, r.stderr[:200], 'git ' + a[0])
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / 'tests' / 'v3' / 'cases').mkdir(parents=True)
        for k, v in files.items():
            (root / 'tests' / 'v3' / 'cases' / f'{k}.py').write_text(v, encoding='utf-8', newline='\n')
        git(root, 'init', '-q')
        git(root, 'add', '-A')
        git(root, 'commit', '-q', '-m', 'base')
        a = root / 'tests' / 'v3' / 'cases' / 'a.py'
        path = 'tests/v3/cases/a.py'
        # a comment: no tree changed, nothing is replayed
        a.write_text(files['a'].replace('return x + 1', '# a comment\n    return x + 1'), encoding='utf-8', newline='\n')
        git(root, 'commit', '-q', '-a', '-m', 'comment')
        c.eq(sorted(R.readers(root, [path], 'HEAD~1')), [], 'a comment changes no tree: no case replayed', what='comment')
        # the body of `_h` changes: its direct reader (Y1) and the reader through `_g` (Z1); not X1 (it uses `_k`), not Y2, not Z2 (it reads CONST)
        h2 = files['a'].replace('return x + 1', 'return x + 2')
        a.write_text(h2, encoding='utf-8', newline='\n')
        git(root, 'commit', '-q', '-a', '-m', 'h')
        got = R.readers(root, [path], 'HEAD~1')
        c.eq(sorted(got), ['Y1', 'Z1'], 'a helper changed: the cases that use it, directly or through another helper, from every file', what='helper')
        c.eq(got.get('Z1'), ['_h'], 'and the changed name each one reaches is said', what='names')
        # a constant changes: its reader
        a.write_text(h2.replace('CONST = 3', 'CONST = 4'), encoding='utf-8', newline='\n')
        git(root, 'commit', '-q', '-a', '-m', 'const')
        c.eq(sorted(R.readers(root, [path], 'HEAD~1')), ['Z2'], 'a module constant changed: the case that reads it', what='const')
        # a case changed in its own file is not a helper: it selects no other case
        a.write_text(h2.replace('CONST = 3', 'CONST = 4').replace('return _k()', 'return _k() + 1'), encoding='utf-8', newline='\n')
        git(root, 'commit', '-q', '-a', '-m', 'case')
        c.eq(sorted(R.readers(root, [path], 'HEAD~1')), [], 'a changed case selects no other case', what='case')
        # no base (--for): every helper of the file; a path that is not a module of cases: nothing
        c.eq(sorted(R.readers(root, [path], None)), ['X1', 'Y1', 'Z1', 'Z2'], '--for: every helper of the file, so every case that uses one', what='for')
        c.eq(sorted(R.readers(root, ['tests/v3/run.py', 'docs/x.md'], 'HEAD~1')), [], 'a path that is not a module of cases selects nothing here', what='other path')
    # the real tree: the fake launcher serves the cases of several files, and the runner asks for the readers
    real = R.readers(c.root, ['tests/v3/cases/data.py'], None)
    c.ok({'D372', 'L102', 'L250'} <= set(real), sorted(real)[:5], 'the cases that go through the fake launcher are readers of cases/data.py')
    c.ok('case_readers.readers(' in (c.root / 'tests' / 'v3' / 'run.py').read_text(encoding='utf-8'), '', 'the runner selects them (run.py calls case_readers.readers)')


@case('I101', 'The wait of the cases refuses an async predicate (tests/v3/lib.py): `c.until("async () => …")`, an async function or an async IIFE given to wait_for_function of a page of a case fails at once with « async predicate: wait_for_function does not wait for a promise », because a promise is truthy and the wait ended without waiting; a synchronous predicate is waited for as before',
      'I', static=True,
      rule='Relais ergonomie / Features, 12 Dec 2026: F435 was unstable and N123 passed by luck for the same reason, an async predicate in c.until (lib.py, page.wait_for_function): the promise is truthy, nothing is waited. Red before: c.until("async () => …") returned at once, no Fail')
def i101(c):
    import lib as L

    class FakePage:
        """A page that records the waits it is given and ends them at once (what Playwright did for a promise)."""

        def __init__(self):
            self.waits = []

        def on(self, *a):
            pass

        def wait_for_function(self, expression, arg=None, timeout=None):
            self.waits.append(expression)

        def evaluate(self, *a):
            raise RuntimeError('no page')

    class FakeContext:
        def on(self, *a):
            pass
    page = FakePage()
    ctx = L.Ctx(page, FakeContext(), 'http://x', None, 1280, 'standard', 'fr', 'day')
    refused = []
    for expr in ("async () => !!(window.__aeroDb && await window.__aeroDb.coords('XT123'))", '  async function () { return true }', '(async () => { await 1; return true })()', 'async x => x', "async () => {\n  return true }"):
        for how, wait in (('until', lambda e: ctx.until(e, timeout=50)), ('page', lambda e: page.wait_for_function(e, timeout=50))):
            try:
                wait(expr)
                refused.append((how, expr[:30], 'passed'))
            except L.Fail as e:
                refused.append((how, expr[:30], 'async predicate' in str(e)))
    c.eq([r for r in refused if r[2] is not True], [], 'an async predicate fails at once with a clear message, through c.until and through the page directly', what='refused')
    c.eq(page.waits, [], 'and no wait was started for it', what='no wait')
    for expr in ('window.__xt123 === true', '() => !document.querySelector("#x")', 'x.then(async () => 1)', '!!window.AeroSources', "document.body.textContent.includes('async')"):
        ctx.until(expr, timeout=50)
        page.wait_for_function(expr, timeout=50)
    c.eq(len(page.waits), 10, 'a synchronous predicate is waited for as before, through c.until and through the page', what='sync')
    c.ok(L.refuse_async_predicate(None) is None, '', 'something that is not a string is left to Playwright')


@case('I102', 'Every open of a case writes what the device remembers of its launcher (tests/v3/lib.py, `sog.launcher.seen`): by default what the detection returns now (the fake launcher of the case answers /__setup/status, else none), in the key order of `launcher.detect`; `launcher=` / `c.launcher(...)` say present, none, unseen, a dict or False (the case manages it); `c.slow_launcher(ms)` holds /__setup/status but not the probe of the suite',
      'I', static=True,
      rule='Relais ergonomie / Frame, 13 Dec 2026 (A503 and A506 red under load): ~500 cases of 3 320 answer /__setup/status and 10 set the memory; the others suppose a launcher that answers in under 600 ms at the first open, and a page keeps the memory of the page before it. One rule in lib.py instead of 500 lines. Red before: no launcher_args, no c.launcher, no c.slow_launcher')
def i102(c):
    import lib as L

    class FakePage:
        url = 'http://x/frame/manifest.webmanifest'

        def __init__(self):
            self.evals, self.waits = [], []

        def on(self, *a):
            pass

        def evaluate(self, js, arg=None):
            self.evals.append(arg)
            return 'late' if arg and arg[0] == 'auto' and getattr(self, 'late', False) else 'ok'

        def wait_for_timeout(self, ms):
            self.waits.append(ms)

        def wait_for_function(self, *a, **k):
            pass

    class FakeContext:
        def __init__(self):
            self.routes = []

        def on(self, *a):
            pass

        def route(self, pat, handler):
            self.routes.append((pat, handler))

    class FakeRoute:
        def __init__(self, url, headers):
            self.request = type('R', (), {'url': url, 'headers': headers})()
            self.passed = False

        def fallback(self):
            self.passed = True
    # the states of `launcher=`
    args = L.launcher_args
    c.eq([args(None), args('auto'), args('present'), args('none'), args('unseen'), args({'dataGit': True}), args(False), args('keep')],
         [('auto', {}), ('auto', {}), ('present', {}), ('none', {}), ('unseen', {}), ('present', {'dataGit': True}), None, None], 'None is the detection now; the four states; a dict replaces fields of present; False and keep touch nothing', what='states')
    try:
        args('maybe')
        c.ok(False, 'accepted', 'a state that is not one of them is refused')
    except ValueError:
        pass
    # the memory is written in the key order of launcher.detect (the frame compares JSON.stringify)
    keys = lambda src: re.findall(r'^ {8}(data|dataGit|host|lan|lnm|version|app|suite):', src, re.M)
    detect = (c.root / 'frame' / 'store' / 'transport_launcher.js').read_text(encoding='utf-8')
    detect = detect[detect.index('launcher.detect = async'):]
    mine = re.search(r'const norm = j => \(\{(.*?)\}\);', L._LAUNCHER_JS, re.S).group(1)
    c.eq(list(dict.fromkeys(re.findall(r'(?:^|[\s{,])(data|dataGit|host|lan|lnm|version|app|suite):', mine))), keys(detect[:detect.index('suite:') + 8]), 'the memory has the keys of the detection, in its order', what='key order')
    # a case: `c.launcher(state)` is written at once on a page of the origin and kept for every later open
    page, ctx = FakePage(), FakeContext()
    cx = L.Ctx(page, ctx, 'http://x', None, 1280, 'standard', 'fr', 'day')
    cx.remember_launcher()
    cx.launcher('none')
    cx.remember_launcher()
    cx.launcher(False)
    cx.remember_launcher()
    cx.remember_launcher('unseen')
    c.eq(page.evals, [['auto', {}, 3000], ['none', {}, 3000], ['none', {}, 3000], ['unseen', {}, 3000]], 'the default asks the detection; c.launcher(state) is written at once and stays for the next opens; False leaves the memory to the case; an explicit state wins', what='writes')
    page.late = True
    cx.launcher('auto')
    c.ok(any('did not answer' in w for w in cx.warnings), cx.warnings, 'a launcher that does not answer the probe leaves the memory unseen and says so in the report')
    # the delay held on /__setup/status: not the probe of the suite, not another path
    cx.slow_launcher(1500)
    held = ctx.routes[-1][1]
    for url, headers, wait in (('http://x/__setup/status', {}, True), ('http://x/__setup/status?a=1', {}, True), ('http://x/__setup/status', {'x-sog-probe': '1'}, False), ('http://x/__setup/sync-status', {}, False)):
        before = len(page.waits)
        r = FakeRoute(url, headers)
        held(r)
        c.ok(r.passed and (len(page.waits) - before == 1) == wait, (url, headers, page.waits[before:]), 'the status is held then passed on to the fake launcher; the probe and the other verbs are passed at once')
    c.eq(page.waits[-1], 1500, 'by the delay asked', what='delay')


@case('I103', 'The registration tables of the readers are GENERATED from the DECLARATION that each reader carries in its own header (tools/build_reader_tables.py → tools/aip/reader_table.py, tests/v3/reader_case_files.py): up to date on the repository; `--check` is red on a table edited by hand, on a reader without header, on a header that is not valid (key, contract, case file, not a literal, a name found twice) and writes nothing then; the header is READ (ast), the reader is never run (SOG-0741, decision of the user of 11 Dec 2026)', 'I', static=True,
      rule='SOG-0741 (the user, 11 Dec 2026: « une déclaration en en-tête des lecteurs, pour une régénération auto ») and the ergonomist (a table has one place; --check is the check of the freeze of a train, not a hook); invented readers and invented case files only')
def i103(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    B = importlib.import_module('build_reader_tables')
    real = subprocess.run([sys.executable, 'tools/build_reader_tables.py', '--check'], capture_output=True, encoding='utf-8', errors='replace', cwd=str(c.root))
    c.ok(real.returncode == 0, f'build_reader_tables.py --check exited {real.returncode}: {(real.stdout + real.stderr).strip()[-300:]}', 'the tables of the readers are up to date (regenerate them with python tools/build_reader_tables.py)', what='up to date')
    found, problems = B.read()
    from aip import readers
    c.eq((problems, sorted(readers.TABLE), all(readers.TABLE[k][0].rsplit('.', 1)[-1] == k for k in readers.TABLE)), ([], sorted(found), True), 'every header is valid, the table holds exactly the readers that declare themselves, each under the name of its file', what='table')
    for rel in ('tools/aip/reader_table.py', 'tests/v3/reader_case_files.py'):
        c.ok(('GENERATED by `python tools/build_reader_tables.py`' in (c.root / rel).read_text(encoding='utf-8').split('"""')[1]), rel, 'a generated file says in its head that it is generated and by which command', what='says')
    tmp = Path(tempfile.mkdtemp(prefix='sog-readers-'))
    try:
        (tmp / 'tools' / 'aip' / 'readers').mkdir(parents=True)
        (tmp / 'tests' / 'v3' / 'cases').mkdir(parents=True)
        shutil.copy(c.root / 'tools' / 'build_reader_tables.py', tmp / 'tools' / 'build_reader_tables.py')
        shutil.copy(c.root / 'tools' / 'safe_json.py', tmp / 'tools' / 'safe_json.py')      # the tool reads the profiles through the common bounded reader
        (tmp / 'tests' / 'v3' / 'cases' / 'aip_inv.py').write_text('# invented\n', encoding='utf-8')
        marker = tmp / 'RAN'
        good = '"""An invented reader."""\nDECLARATION = {\'contract\': \'v1\', \'cases\': [\'aip_inv\'], \'note\': \'invented\'}\nopen(%r, \'w\').write(\'x\')\n' % str(marker)
        (tmp / 'tools' / 'aip' / 'readers' / 'inv_one.py').write_text(good, encoding='utf-8')
        (tmp / 'tools' / 'lfv_eaip.py').write_text('"""An invented legacy reader."""\nDECLARATION = {\'contract\': \'legacy\'}\n', encoding='utf-8')
        (tmp / 'tools' / 'other.py').write_text('"""Not a reader: no declaration."""\nx = 1\n', encoding='utf-8')
        # the invented tree also has what `--check` holds the profiles to: the vocabulary (base_sources.py), the catalogue and a profile
        (tmp / 'tools' / 'regen').mkdir()
        (tmp / 'tools' / 'regen' / 'base_sources.py').write_text("CONTENTS = ('airspace', 'points', 'airways')\n", encoding='utf-8')
        prof = tmp / 'frame' / 'aerodb' / 'sources'
        prof.mkdir(parents=True)
        cat = tmp / 'frame' / 'aerodb' / 'catalogue.js'

        def catalogue(*lines):      # (id, group, build id): the shape of a line of frame/aerodb/catalogue.js
            return '(() => {\n  const SOURCES = [{\n' + '\n  }, {\n'.join(f"    id: '{i}',\n    rhythm: 'airac',\n    group: '{g}',\n    build: {{\n      runtime: 'worker',\n      id: '{b}'\n    }}" for i, g, b in lines) + '\n  }];\n})();\n'

        def profile(sid, contents=('points', 'airways')):
            (prof / (sid + '.json')).write_text(json.dumps({'id': sid, 'contents': list(contents)}), encoding='utf-8')
        profile('xxa')
        cat.write_text(catalogue(('xxa', 'base', 'geojson')), encoding='utf-8')
        tool = tmp / 'tools' / 'build_reader_tables.py'
        table, cases = tmp / 'tools' / 'aip' / 'reader_table.py', tmp / 'tests' / 'v3' / 'reader_case_files.py'

        def run(*a):
            r = subprocess.run([sys.executable, str(tool), *a], capture_output=True, encoding='utf-8', errors='replace', cwd=str(tmp))
            return r.returncode, (r.stdout + r.stderr).strip()
        c.eq(run('--check')[0], 1, 'a table that does not exist yet is « to regenerate »', what='absent')
        c.eq((run()[0], run('--check')[0]), (0, 0), 'the generation writes the two files, then the check is green', what='generate')
        c.eq(sorted(str(q.relative_to(tmp)) for q in tmp.rglob('*.tmp')), [], 'the two files are written through a temporary file that is put in place: none is left behind', what='no temporary')
        c.eq((marker.exists(), "'inv_one': ('aip.readers.inv_one', 'v1')," in table.read_text(encoding='utf-8'), "'lfv_eaip': ('lfv_eaip', 'legacy')," in table.read_text(encoding='utf-8'),
              "'aip_inv'," in cases.read_text(encoding='utf-8')), (False, True, True, True), 'the header is read and never run (the reader that writes a file when it is imported did not write it); the module is derived from the place of the file; the case file is named', what='read, not run')
        table.write_text(table.read_text(encoding='utf-8') + "TABLE['hand'] = ('aip.readers.hand', 'v1')\n", encoding='utf-8')
        c.eq(run('--check')[0], 1, 'a table edited by hand is red', what='hand edit')
        c.eq((run()[0], run('--check')[0]), (0, 0), 'the generation brings it back', what='back')
        before = (table.read_bytes(), cases.read_bytes())
        for name, text, why in (
                ('no_header', '"""A reader without a header."""\nx = 1\n', 'no-declaration:no_header'),
                ('bad_key', '"""x"""\nDECLARATION = {\'contract\': \'v1\', \'file\': \'a.json\'}\n', 'keys:bad_key'),
                ('bad_contract', '"""x"""\nDECLARATION = {\'contract\': \'legacy\'}\n', 'contract:bad_contract'),
                ('no_contract', '"""x"""\nDECLARATION = {}\n', 'contract:no_contract'),
                ('bad_case', '"""x"""\nDECLARATION = {\'contract\': \'v1\', \'cases\': [\'aip_nowhere\']}\n', 'cases:bad_case'),
                ('not_literal', '"""x"""\nDECLARATION = dict(contract=\'v1\')\n', 'not-a-literal:not_literal'),
                ('two', '"""x"""\nDECLARATION = {\'contract\': \'v1\'}\nDECLARATION = {\'contract\': \'v1\'}\n', 'twice:two'),
                ('inv_one', '"""x"""\nDECLARATION = {\'contract\': \'v1\'}\n', 'duplicate:inv_one'),      # `inv_one` is also a file of tools/ here: a name found twice
                ('elsewhere', '"""x"""\nDECLARATION = {\'contract\': \'legacy\'}\n', 'not-legacy:elsewhere'),      # a declaration in a file of tools/ that is not one of the LEGACY readers would inscribe it in the table
                ('deep', '"""x"""\nDECLARATION = ' + '-' * 100000 + '1\n', 'unparsable:deep')):      # the parser gives up (MemoryError / RecursionError): refused by name, never a crash
            path = tmp / 'tools' / 'aip' / 'readers' / (name + '.py') if name not in ('inv_one', 'elsewhere') else tmp / 'tools' / (name + '.py')
            path.write_text(text, encoding='utf-8')
            code, out = run('--check')
            code2, out2 = run()
            c.ok(code == 1 and code2 == 1 and why in out and why in out2 and 'Traceback' not in out + out2 and (table.read_bytes(), cases.read_bytes()) == before, (name, code, out[-160:], code2), 'a header that is not valid is refused by --check AND by the generation, with its reason (never a crash), and nothing is written', what=name)
            path.unlink()
        c.eq(run('--check')[0], 0, 'the invented tree is green again once the refused files are gone', what='green again')
        # the profiles against the vocabulary and the catalogue (the invented tree has its own, set up above)
        profile('xxa')
        cat.write_text(catalogue(('xxa', 'base', 'geojson'), ('openaip', 'base', 'openaip'), ('enr51', 'base', 'geojson')), encoding='utf-8')
        c.eq(run('--check'), (0, 'reader tables: up to date'), 'a profile with its line in the catalogue, a line of another build, a line of the two that are still written by hand: green', what='catalogue green')
        profile('xxa', ('points', 'weather'))
        c.ok(run('--check')[0] == 1 and 'contents:xxa' in run('--check')[1], run('--check'), 'a `contents` of a profile outside the vocabulary CONTENTS is refused', what='vocabulary')
        profile('xxa')
        profile('xxb')
        out = run('--check')
        c.ok(out[0] == 1 and 'no-catalogue-line:xxb' in out[1], out, 'a profile without its line in the catalogue is refused', what='no line')
        (prof / 'xxb.json').unlink()
        cat.write_text(catalogue(('xxa', 'base', 'geojson'), ('xxc', 'base', 'aixm5')), encoding='utf-8')
        out = run('--check')
        c.ok(out[0] == 1 and 'no-profile:xxc' in out[1] and 'xxa' not in out[1], out, 'a line of the catalogue that builds the data of a State and has no profile is refused (but ENR 5.1 and DFS, still written by hand)', what='no profile')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I104', 'The closed list of the hosts (`aip.sources.HOSTS`: host -> publisher) is DERIVED from the profiles (`host` and `hosts` of each), no longer written by hand: the list of today is the same, a host that two publishers claim is refused, `hosts` without `host` is refused (SOG-0741, decision of the relay of 13 Dec 2026)', 'I', static=True,
      rule='SOG-0741 (the user, 11 Dec 2026; the relay, 13 Dec 2026: « le profil est la seule place d\'un hôte »; un hôte nouveau ou changé passe par une décision écrite et la relecture de Sécurisation) — invented profiles and invented hosts only')
def i104(c):
    import importlib
    from unittest.mock import patch
    sys.path.insert(0, str(c.root / 'tools'))
    sources = importlib.import_module('aip.sources')
    c.eq(dict(sources.HOSTS), {'aim.eans.ee': 'EANS', 'aim-prod.avinor.no': 'Avinor', 'aip.enaire.es': 'ENAIRE', 'ais.lgs.lv': 'Latvijas Gaisa Satiksme', 'ais.nav.pt': 'NAV Portugal', 'eaip.avians.is': 'Avians', 'eaip.eans.ee': 'EANS', 'eaip.isavia.is': 'Avians',
                              'eaip.lvnl.nl': 'LVNL', 'www.airnav.ie': 'AirNav Ireland', 'www.ais.fi': 'FINTRAFFIC ANS', 'www.lvnl.nl': 'LVNL'}, 'the list of the hosts that the profiles give is exactly the list that was written by hand (the second hosts of Avians, EANS and LVNL are in their profiles)', what='today')
    tmp = Path(tempfile.mkdtemp(prefix='sog-hosts-'))
    try:
        folder = tmp / 'sources'
        folder.mkdir()
        shutil.copy(c.root / 'frame' / 'aerodb' / 'sources' / 'schema.json', folder / 'schema.json')
        base = {'id': 'xxfet', 'zone': 'xx', 'kind': 'enr', 'publisher': 'Invented AIS', 'country': 'Xland', 'contents': ['points', 'airways'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal',
                'intake': ['fetch'], 'host': 'www.invented-one.example', 'hosts': ['files.invented-one.example'], 'file': 'xxfet_xx_enr_{effective}.geojson', 'reader': 'model_package', 'layout': {'a': 1}, 'cases': ['K1'],
                'members': {'cover': 'a/b.html'}}

        def put(sid, **o):
            p = {**base, 'id': sid, **o}
            for k in [k for k, v in o.items() if v is None]:
                p.pop(k)
            (folder / (sid + '.json')).write_text(json.dumps(p), encoding='utf-8')
        put('xxfet')
        own = {'files.invented-one.example': 'Invented AIS', 'www.invented-one.example': 'Invented AIS'}
        c.eq(sources._derive(str(folder)), own, 'the hosts of a profile (`host`, then `hosts`) are the list, each for the publisher of the profile', what='derived')
        c.eq(sources.problems(str(folder)), ['host:xxfet'], 'a folder that is not the one of the repository can only fetch from a host that the profiles of the repository gave: an invented host is refused here', what='closed')
        with patch.dict(sources.HOSTS, own):      # the list as the repository would give it with this profile in it
            c.eq(sources.problems(str(folder)), [], 'with the host in the list the profile is loaded', what='loaded')
            put('xxtwo', publisher='Other AIS', host='files.invented-one.example', hosts=None)
            c.eq(sources.problems(str(folder)), ['host:xxtwo'], 'a host that another publisher already has is refused: the second profile is not loaded and the list keeps its first owner', what='two owners')
            c.eq(sources._derive(str(folder)), own, 'the refused profile adds nothing to the list', what='refused adds nothing')
            (folder / 'xxtwo.json').unlink()
            put('xxdep', intake=['deposit-pdf'], host=None)
            c.eq(sources.problems(str(folder)), ['schema:xxdep'], '`hosts` without `host` (a deposit with hosts) is refused by the schema', what='hosts alone')
            (folder / 'xxdep.json').unlink()
        # closed (the real list, nothing patched): EVERY host of a profile of another folder is in the list for the same publisher, `host` and each of `hosts`
        put('xxfet', publisher='LVNL', host='www.lvnl.nl', hosts=['eaip.lvnl.nl'])
        c.eq(sources.problems(str(folder)), [], 'a profile of another folder whose `host` and `hosts` are in the list for its publisher is loaded', what='closed ok')
        put('xxfet', publisher='LVNL', host='www.lvnl.nl', hosts=['files.invented-one.example'])
        c.eq(sources.problems(str(folder)), ['host:xxfet'], 'a `hosts` that the list does not give is refused even when `host` is in the list', what='closed hosts unknown')
        put('xxfet', publisher='LVNL', host='www.lvnl.nl', hosts=['www.airnav.ie'])
        c.eq(sources.problems(str(folder)), ['host:xxfet'], 'a `hosts` that the list gives to ANOTHER publisher is refused', what='closed hosts other publisher')
        # the schema: a host has a dot and is never only digits and dots (no localhost, no address)
        for bad in ('localhost', '127.0.0.1', '169.254.169.254', '10.0.0.5', 'a..b', 'a.b-', '-a.b', '0x7f.0.0.1', '0x7f.1', 'a.1', '127.0.0.0x1', '127.1.0x1', '10.0.0.0xa'):   # the last label STARTS with a letter (no top-level domain starts with a digit; « xn-- » starts with one): no address in hexadecimal or short form (13 Dec 2026, Sécurisation)
            put('xxfet', publisher='LVNL', host=bad, hosts=None)
            put('xxfeu', publisher='LVNL', host='www.lvnl.nl', hosts=[bad])
            c.eq(sources.problems(str(folder)), ['schema:xxfet', 'schema:xxfeu'], f'the host {bad!r} is refused by the schema, as `host` and as an element of `hosts`', what='host ' + bad)
            (folder / 'xxfeu.json').unlink()
        # a name that only resolves inside a machine or a network is never a publisher's site: `.localhost`, `.local`, `.internal`, `.localdomain`, as `host` and as an element of `hosts`, in the repository's own folder (open) as in another (closed); the derived list never holds it
        for suffix in ('.localhost', '.local', '.internal', '.localdomain'):
            bad = 'printer' + suffix
            put('xxfet', publisher='LVNL', host=bad, hosts=None)
            put('xxfeu', publisher='LVNL', host='www.lvnl.nl', hosts=[bad])
            c.eq(sources.problems(str(folder)), ['host:xxfet', 'host:xxfeu'], f'the host {bad!r} is refused as `host` and as an element of `hosts`', what='local ' + suffix)
            c.eq(bad in sources._derive(str(folder)), False, f'`_derive` never holds {bad!r}', what='derive ' + suffix)
            (folder / 'xxfeu.json').unlink()
        import inspect
        c.eq((list(inspect.signature(sources.hosts_of).parameters), sources.hosts_of() == dict(sources.HOSTS)), ([], True), '`hosts_of()` takes no folder: it reads the profiles of the repository and nothing else', what='no folder')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('I105', 'Every .html page that loads a classic script reading FrameEsc (directly, or through a script it loads on demand with loadOwn) also loads frame/lib/esc.js (SOG-0927, K218): a bench without it fails at the first call, « window.FrameEsc is not a function »', 'I', static=True,
      rule='SOG-0927 (K218, Essais, 13-14 Dec 2026): frame/aerodb/lnmperf.js reads window.FrameEsc at the call; aerodb.js loads it on demand (loadOwn), and no bench page of frame/aerodb/test/ loaded frame/lib/esc.js: nine pages had the hole, one fell in the midnight pass. The page must load esc.js, like frame/index.html does (first, before the others)')
def i105(c):
    root = c.root
    skip = {'node_modules', '.git', '.claude', 'data', '__pycache__', 'build'}
    pages, readers = [], set()
    for top in ('frame', 'modules', 'apps', 'shared'):
        for f in sorted((root / top).rglob('*')):
            rel = f.relative_to(root).as_posix()
            if not f.is_file() or skip & set(rel.split('/')[:-1]):
                continue
            if f.suffix == '.html':
                pages.append(rel)
            elif f.suffix == '.js' and 'window.FrameEsc' in f.read_text(encoding='utf-8', errors='replace'):
                readers.add(rel)
    c.ok(len(readers) >= 10 and len(pages) >= 50, (len(readers), len(pages)), 'the readers of FrameEsc and the pages are found')
    own = re.compile(r"loadOwn\(\s*'([\w./-]+\.js)'")
    holes = []
    for h in pages:
        t = (root / h).read_text(encoding='utf-8', errors='replace')
        loaded = []
        for s in re.findall(r'''<script\b(?![^>]*type=["']module)[^>]*\bsrc=["']([^"'?#]+)''', t):
            if not s.startswith('http'):
                loaded.append(s.lstrip('/') if s.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(h), s)).replace(os.sep, '/'))
        seen, todo = set(), list(loaded)
        while todo:
            f = todo.pop()
            if f in seen or not f.endswith('.js') or not (root / f).is_file():
                continue
            seen.add(f)
            todo += [os.path.normpath(os.path.join(os.path.dirname(f), n)).replace(os.sep, '/') for n in own.findall((root / f).read_text(encoding='utf-8', errors='replace'))]
        if seen & readers and 'frame/lib/esc.js' not in loaded:
            holes.append((h, sorted(seen & readers)))
    c.eq(holes, [], 'every page that loads a reader of FrameEsc loads frame/lib/esc.js too (add <script src=".../frame/lib/esc.js?v=0"> before the other scripts)', what='pages without esc.js')


@case('I106', 'The Python of the suite is searched by ONE function (tools/find_python.sh, read by lancer.sh and installer_bibliotheques.sh): the ACTIVE virtual environment ($VIRTUAL_ENV) comes first when its Python is 3.11 or newer, then the order of the suite; the chosen Python is said at the start, with the reason',
      'I', static=True,
      rule='Relais ergonomie, 14 Dec 2026 (the user in Git Bash: `. venv/Scripts/activate`, Python 3.12.10, then installer_bibliotheques.sh took python3.14 of another installation): the search tried python3.12, python3.11, python3.14 … before `python`, and the Windows venv has python.exe only. Red before: no tools/find_python.sh, a copy of the loop in each script')
def i106(c):
    root = c.root
    fp = (root / 'tools' / 'find_python.sh').read_text(encoding='utf-8') if (root / 'tools' / 'find_python.sh').exists() else ''
    lancer = (root / 'lancer.sh').read_text(encoding='utf-8')
    inst = (root / 'installer_bibliotheques.sh').read_text(encoding='utf-8')
    code = lambda t: '\n'.join(x for x in t.split('\n') if not x.lstrip().startswith('#'))
    c.eq([bool(fp), 'find_python() {' in fp, 'for c in python3.12 python3.11 python3.14 python3.13 python3 python; do' in fp, 'Scripts/python.exe' in fp],
         [True, True, True, True], 'tools/find_python.sh holds the search: the venv (bin/python and Scripts/python.exe of Windows), then the order of the suite', what='the file')
    c.eq([(f, 'find_python() {' in code(t), re.search(r'^\. tools/find_python\.sh', code(t), re.M) is not None, 'python3.12 python3.11' in code(t)) for f, t in (('lancer.sh', lancer), ('installer_bibliotheques.sh', inst))],
         [('lancer.sh', False, True, False), ('installer_bibliotheques.sh', False, True, False)], 'the two scripts read the file and keep no copy of the loop', what='no copy')
    bash = shutil.which('bash')
    if not bash:
        c.ok(True, 'skipped', 'SKIPPED: bash is not here: find_python was not run')
        return
    tmp = Path(tempfile.mkdtemp(prefix='i106_'))
    try:
        def fake(path, version):
            """An interpreter that answers the two questions of the script: `-c 'import sys; sys.exit(...)'` (3.11 or newer?) and `-c 'import sys; print(...)'` (its version)."""
            path.parent.mkdir(parents=True, exist_ok=True)
            ok = tuple(int(x) for x in version.split('.')[:2]) >= (3, 11)
            path.write_text('#!/bin/sh\ncase "$2" in *sys.exit*) exit %d ;; *) echo %s ;; esac\n' % (0 if ok else 1, version), encoding='utf-8', newline='\n')
            path.chmod(0o755)

        def run(path_dir, venv=None):
            env = {'PATH': str(path_dir).replace(chr(92), '/')}
            if venv:
                env['VIRTUAL_ENV'] = str(venv).replace(chr(92), '/')
            r = subprocess.run([bash, '-c', '. tools/find_python.sh; find_python; echo "rc=$?"; echo "PY=$PY"'], cwd=str(root), env=env, capture_output=True, text=True, encoding='utf-8')
            out = r.stdout.strip().split('\n')
            return {'rc': next((x[3:] for x in out if x.startswith('rc=')), None), 'py': next((x[3:] for x in out if x.startswith('PY=')), None), 'said': ' '.join(x for x in out if not x.startswith(('rc=', 'PY='))), 'err': r.stderr.strip()}
        norm = lambda p: str(p).replace(chr(92), '/')
        # the user's case: a venv 3.12 active, python3.14 of another installation on the PATH (and python3.12 too: the venv still wins)
        bin_ = tmp / 'bin'
        fake(bin_ / 'python3.14', '3.14.7')
        fake(bin_ / 'python3.12', '3.12.1')
        venv = tmp / 'venv'
        fake(venv / 'bin' / 'python', '3.12.10')
        r = run(bin_, venv)
        c.eq([r['rc'], r['py'], '3.12.10' in r['said'] and 'environnement virtuel actif' in r['said'], r['err']], ['0', norm(venv / 'bin' / 'python'), True, ''],
             'a venv 3.12 active: it is the Python chosen, before python3.12 and python3.14, and the start-up line says its version and why', what='venv first')
        # the venv of Windows (Git Bash): ONLY Scripts/python.exe, no python3.12 beside it; python3.14 of another installation first on the PATH — the user's case, red before
        win = tmp / 'winvenv'
        fake(win / 'Scripts' / 'python.exe', '3.12.10')
        only14 = tmp / 'only14'
        fake(only14 / 'python3.14', '3.14.7')
        fake(only14 / 'python', '3.14.7')
        r = run(only14, win)
        c.eq([r['rc'], r['py'], '3.12.10' in r['said'] and 'environnement virtuel actif' in r['said']], ['0', norm(win / 'Scripts' / 'python.exe'), True],
             'the Windows venv (python.exe alone in Scripts, python 3.12.10) wins over python3.14 and python of the PATH', what='windows venv')
        # no venv: the order of the suite (python3.12 before python3.14)
        r = run(bin_)
        c.eq([r['rc'], r['py'], 'premier Python' in r['said'] and '3.12.1' in r['said']], ['0', 'python3.12', True], 'without a venv: the order of the suite, and the line says so', what='order')
        # a venv too old: said once, the search goes on
        old = tmp / 'old'
        fake(old / 'bin' / 'python', '3.10.4')
        r = run(bin_, old)
        c.eq([r['rc'], r['py'], '3.10.4' in r['said'] and 'trop ancien' in r['said'], r['said'].count('trop ancien')], ['0', 'python3.12', True, 1], 'a venv in 3.10 is set aside with its version said, and the search goes on', what='old venv')
        # a venv without a readable Python, and nothing else: no Python
        ghost = tmp / 'ghost'
        ghost.mkdir()
        empty = tmp / 'empty'
        empty.mkdir()
        r = run(empty, ghost)
        c.eq([r['rc'], r['py'], "n'a pas de Python lisible" in r['said']], ['1', '', True], 'a venv with no Python and nothing on the PATH: it fails, and says why the venv was set aside', what='ghost venv')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)



@case('I107', 'The delivery package is a closed white list (tools/publish_dist.py): what the tree gives passes its own control, and a path off the list, a map, a secret, the path of a workstation or a missing module is refused', 'I', static=True,
      rule='14 Dec 2026 (the ergonomist, before the beta testers): a CLOSED white list, no exclusions; never tests/, demo, rad/, .claude/, organisation/, lab/, secrets/, data/, _archives/, a maquette folder, a PDF or a map, a token or the file of a workstation; the script says the files and the weight.')
def i107(c):
    import importlib
    import sys
    sys.path.insert(0, str(c.root / 'tools'))
    pd = importlib.import_module('publish_dist')
    tracked = set(c.git('ls-files')[1].splitlines())
    named = pd.named_tools()
    files = {p: pd.trimmed(p, (c.root / p).read_bytes()) for p in tracked if pd.listed(p, named) and not pd.forbidden(p) and (c.root / p).is_file()}
    whole = files[pd.BUNDLE]
    files[pd.BUNDLE] = pd.docs_bundle(files)  # what the archive holds: the help bundle of the shipped documents only
    got = pd.check_package(files, tracked)
    c.eq(got, [], 'the package of this tree passes its own control (a new module of the launcher is added to TOOLS)', what='control')
    c.ok(len(files) > 1000 and all(p in files for p in ('tools/launch.py', 'frame/app.js', 'lancer.cmd', 'LICENSE.md', 'docs/INSTALL.md', 'docs/VERSION.md')), len(files), 'what a pilot runs is in it')
    never = ('tests/', 'rad/', '.claude/', 'organisation/', 'lab/', 'secrets/', 'data/', '_archives/', 'tools/demo/', 'examples/', 'mobile/')
    c.eq([p for p in files if p.startswith(never) or '/maquette/' in p or '/test/' in p or p.endswith(('.pdf', '.tif', '.mbtiles'))], [], 'nothing of the forbidden folders, no map', what='never')
    c.eq([pd.listed(f'docs/tutorial/installation.{x}', named) for x in ('fr.md', 'fr.html', 'en.md', 'en.html')], [True] * 4, 'the installation tutorial leaves in French and in English', what='tutorials')
    c.ok(pd.listed('version.json', named) and "'version.json'" in (c.root / 'tools' / 'publish_dist.py').read_text(encoding='utf-8'), '', 'the archive says its version and commit', what='version')
    # what the package check cannot see: it follows Python imports, not the files a page loads nor a script started as a child process
    left = {'frame/help/recette.js', 'frame/help/roadmap.js'}  # the acceptance list and the roadmap do not leave
    tree = [p.relative_to(c.root).as_posix() for d in ('frame', 'modules') for p in (c.root / d).rglob('*') if p.suffix in ('.js', '.css')]
    shipped = ''.join((c.root / p).read_text(encoding='utf-8') for p in named if p.endswith('.py') and (c.root / p).is_file())
    tree += [p.relative_to(c.root).as_posix() for p in (c.root / 'tools').glob('pdf_*_child.py') if p.name in shipped]  # a child no shipped tool names is not run there
    tree += [f'tools/report-vfr/{n}' for n in ('vac-app.js', 'vac-app.css', 'pdf-overlay.css', 'chart-review-ui.js', 'chart-workbench.js')]
    missing = [p for p in tree if p not in left and not {'test', 'maquette', 'demo', 'rad'} & set(p.split('/')) and not pd.listed(p, named)]
    c.eq(sorted(missing), [], 'every script and style the pages load, and every PDF child process, is named in the white list', what='served files')
    drive = b'E' + b':\\'
    refused = [
        ('a folder that is not listed', {'modules/x/captures/a.js': b''}, 'hors liste'),
        ('a PDF', {'docs/a.pdf': b''}, 'interdit'),
        ('the settings of the author’s workstation (tracked in git)', {'tools/report-vfr/config.json': b'{}'}, 'interdit'),
        ('a screen of the project', {'frame/help/roadmap.json': b'{}'}, 'ne porte pas'),
        ('the page that does not say the screens are absent', {'frame/index.html': (c.root / 'frame' / 'index.html').read_bytes()}, 'pas dit'),
        ('the sample data set', {'tools/jeu_essai.py': b''}, 'hors liste'),
        ('the service worker that still asks for them', {'frame/sw.js': (c.root / 'frame' / 'sw.js').read_bytes()}, 'encore demand'),
        ('the help bundle of the whole repository (security audits, specifications)', {pd.BUNDLE: whole}, 'hors du paquet'),
        ('a token', {'frame/x.js': b"t = '" + b'gh' + b'p_' + b'a' * 36 + b"'"}, 'secret probable'),
        ('the folder of a user', {'frame/y.js': b'C:' + b'\\Users\\' + b'someone\\x'}, 'chemin d\u2019un poste'),
        ('a drive path written as a default', {'tools/launch.py': files['tools/launch.py'] + b"\nX = r'" + drive + b"thing'\n"}, 'en dur'),
    ]
    for what, extra, word in refused:
        out = pd.check_package({**files, **extra}, tracked)
        c.ok(any(word in x for x in out), out[:3], f'refused: {what}', what=what)
    for gone, word in (('tools/safe_json.py', 'import absent'), ('tools/regen/vfr.py', 'verbe du lanceur absent'), ('modules/fuel/model.js', 'fichier appel\u00e9 absent')):
        out = pd.check_package({p: d for p, d in files.items() if p != gone}, tracked)
        c.ok(any(word in x and gone in x for x in out), out[:3], f'a missing {gone} is said', what=gone)


@case('I110', 'A pass never sees the profile of the machine (tests/v3/profile_guard.py): USERPROFILE, HOME, APPDATA, LOCALAPPDATA and XDG_* are a throw-away folder, for the pass and for '
              'the reduced environment of a job of the launcher; the browser, the train register and the user site of Python stay the real ones; git has a test identity',
      'I', static=True, rule='security, 16 Dec 2026: a test launcher (--no-sim) read the real Downloads of the user. Red before: run.py moved nothing')
def i110(c):
    import train_gate as TG
    sys.path.insert(0, str(c.root / 'tools'))
    import regen_jobs
    mark = os.environ.get('SOG_TEST_PROFILE')
    c.ok(bool(mark), str(mark), 'the pass is isolated (run.py calls profile_guard.isolate before the cases are imported)')
    base = Path(mark).resolve()
    c.ok(base.parent == Path(tempfile.gettempdir()).resolve(), str(base), 'the profile is a folder of the temporary directory')
    under = lambda p: base == Path(p).resolve() or base in Path(p).resolve().parents
    keys = ('USERPROFILE', 'HOME', 'APPDATA', 'LOCALAPPDATA', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_STATE_HOME', 'XDG_CACHE_HOME', 'GIT_CONFIG_GLOBAL')
    c.eq([k for k in keys if not (os.environ.get(k) and under(os.environ[k]))], [], 'every variable of the profile points into it', what='variables')
    c.ok(under(os.path.expanduser('~')), os.path.expanduser('~'), '~ (the Downloads the launcher reads) is in the profile')
    # a job of the launcher: the reduced environment of regen_jobs (no GIT_CONFIG_GLOBAL)
    code = 'import json, os, site, subprocess, sys\nprint(json.dumps([os.path.expanduser("~"), site.getusersitepackages(), sys.path, site.getuserbase(), ' \
           'subprocess.run(["git", "config", "--global", "user.email"], capture_output=True, text=True).stdout.strip()]))'
    p = subprocess.run([sys.executable, '-c', code], env=regen_jobs.child_env(), capture_output=True, text=True, encoding='utf-8', timeout=60)
    home, child_site, paths, child_base, email = json.loads(p.stdout.strip().splitlines()[-1])
    c.ok(under(home), home, 'the child sees the profile too')
    c.eq(email, 'essais@example.invalid', 'and the test identity of git, not the one of the machine', what='git identity')
    # no credential store, no prompt, no OneDrive (Sécurisation)
    with tempfile.TemporaryDirectory() as td:
        helpers = subprocess.run(['git', 'config', '--get-all', 'credential.helper'], cwd=td, capture_output=True, text=True, encoding='utf-8', timeout=30).stdout.split('\n')[:-1]
    c.eq(helpers[-1:], [''], 'the last credential helper of git is empty: the one of the system configuration (the Windows store) is reset', what='credential helper')
    c.eq([os.environ.get('GIT_TERMINAL_PROMPT'), sorted(k for k in os.environ if k.upper().startswith('ONEDRIVE'))], ['0', []], 'git never prompts, no OneDrive variable', what='prompt, OneDrive')
    c.ok(under(child_base), child_base, 'a --user install of a test would land in the profile')
    real = os.environ.get('SOG_REAL_USER_SITE', '')
    if os.path.isdir(real):
        c.eq(os.path.normcase(child_site), os.path.normcase(real), 'the user site a child is told is the real one (pdf_guard hands it to its -I child)', what='getusersitepackages')
        c.ok(any(os.path.normcase(x) == os.path.normcase(real) for x in paths), str(paths), 'the packages of the real user site stay importable in the child', what='user site')
    # pip never sees the real user site: it could uninstall the user's own packages (read-only commands, no network)
    if os.path.isdir(real):
        look = 'import json, os, site, sys\nprint(json.dumps([os.path.normcase(site.getusersitepackages()), [os.path.normcase(x) for x in sys.path]]))'
        told, paths = json.loads(subprocess.run([sys.executable, '-c', look, 'pip'], capture_output=True, text=True, encoding='utf-8', timeout=60).stdout.strip().splitlines()[-1])
        c.eq([told == os.path.normcase(real), os.path.normcase(real) in paths], [False, False], 'a command that names pip is told nothing of the real user site', what='pip guard')
        for argv in (['-m', 'pip'], ['-mpip']):
            out = subprocess.run([sys.executable, *argv, 'list', '-v', '--format=json', '--disable-pip-version-check'], capture_output=True, text=True, encoding='utf-8', timeout=120).stdout
            seen = [d['name'] for d in json.loads(out.strip().splitlines()[-1]) if os.path.normcase(d.get('location', '')) == os.path.normcase(real)]
            c.eq(seen, [], f'pip ({" ".join(argv)}) lists no package of the real user site: it can uninstall none', what='pip list')
    # what stays real: the browser and the register of the trains
    old = os.environ.pop('SOG_TRAIN_LEDGER', None)
    try:
        ledger = TG.ledger_path()
    finally:
        if old is not None:
            os.environ['SOG_TRAIN_LEDGER'] = old
    c.ok(not under(ledger), str(ledger), 'the register of the trains is outside the throw-away profile (a departure counts across passes)')
    import lib
    c.ok(not lib.CHROME or (not under(lib.CHROME) and os.path.isfile(lib.CHROME)), str(lib.CHROME), 'the browser is the real one')
@case('K1872', 'A test launcher (--no-sim) reads NOTHING of the user profile: no registry, no real Downloads, no root of the suite, no Little Navmap folder — only data/local/upload, or a fake profile said by --profile (read with --no-sim only); the guard is inside the functions, so the jobs are covered',
      'K', static=True, tags=('launcher',),
      rule='Sécurisation, 16 Dec 2026 (a --no-sim launcher of a case read the user\'s real Downloads through the registry key « User Shell Folders » and copied the eAIP package into the temporary folder of the case: read only, nothing sent, forbidden); counter-proof: a witness in a fake profile is seen only with --profile, winreg is trapped and never opened')
def k1820(c):
    import argparse
    import importlib
    import socket
    import time
    import types
    import urllib.request
    tools = str(c.root / 'tools')      # the case runs alone too: no other case has to have put tools/ on the path
    if tools not in sys.path:
        sys.path.insert(0, tools)
    L = importlib.import_module('launch')
    N = importlib.import_module('nosim_dirs')
    witness, decoy = 'export_xml_bd_SIA_2026-11-26.zip', 'export_xml_bd_SIA_1999-01-01.zip'
    opened = []
    class Trap(types.ModuleType):
        def __getattr__(self, name):
            opened.append(name)
            raise AssertionError('winreg opened: ' + name)
    class Ap:
        def error(self, msg):
            raise SystemExit(msg)
    def set_up(root, name, zip_name):
        """A profile: Downloads with a witness zip, a Little Navmap folder in Documents and a database folder."""
        prof = os.path.join(root, name)
        for sub in (('Downloads',), ('Documents', 'Little Navmap Files'), ('AppData', 'Roaming', 'ABarthel', 'little_navmap_db')):
            os.makedirs(os.path.join(prof, *sub))
        Path(prof, 'Downloads', zip_name).write_bytes(b'PK')
        Path(prof, 'AppData', 'Roaming', 'ABarthel', 'little_navmap_db', 'little_navmap_navigraph.sqlite').write_bytes(b'x')
        return prof
    saved = {k: os.environ.get(k) for k in ('USERPROFILE', 'HOME', 'APPDATA', 'HOMEDRIVE', 'HOMEPATH')}
    old = (L.DATA, L.LNMPERF_STATE, N._on, N._profile, sys.modules.get('winreg'))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        fake = set_up(td, 'fake', witness)
        real = set_up(td, 'real', decoy)      # what the launcher would see if it read the « real » profile (the environment says so): never
        data = os.path.join(td, 'data')
        os.makedirs(os.path.join(data, 'local', 'upload'))
        state = os.path.join(td, 'lnmperf.json')
        try:
            os.environ.update({'USERPROFILE': real, 'HOME': real, 'APPDATA': os.path.join(real, 'AppData', 'Roaming')})
            os.environ.pop('HOMEDRIVE', None)
            os.environ.pop('HOMEPATH', None)
            sys.modules['winreg'] = Trap('winreg')
            L.DATA, L.LNMPERF_STATE = data, state
            upload = os.path.join(data, 'local', 'upload')
            def seen(profile):
                N.start(Ap(), argparse.Namespace(no_sim=True, profile=profile))
                z = L.sia_zip()
                Path(state).write_text(json.dumps({'folder': os.path.join(real, 'Documents', 'Little Navmap Files')}), encoding='utf-8')      # the REAL setting of the workstation: never read under --no-sim
                Path(N.state(state)).write_text(json.dumps({'folder': os.path.join(real, 'Documents', 'Little Navmap Files')}), encoding='utf-8')
                outside = L.lnmperf_folder()
                Path(N.state(state)).write_text(json.dumps({'folder': os.path.join(fake, 'Documents', 'Little Navmap Files')}), encoding='utf-8')
                return {'dirs': L.downloads_dirs(), 'sia': os.path.basename(z) if z else None, 'matching': [os.path.basename(p) for p in L.downloads_matching('export_xml_bd_SIA_*.zip')],
                        'lnm': L.lnm_db_folder(), 'kinds': L.lnm_db_kinds(), 'suggest': L.lnmperf_suggestions(), 'outside': outside, 'inside': L.lnmperf_folder(),
                        'folders': {r['id']: r['path'] for r in L.folders() if r['id'] in ('downloads', 'lnmdb', 'lnmperf')}}
            got = seen('')
            c.eq(got, {'dirs': [upload], 'sia': None, 'matching': [], 'lnm': '', 'kinds': [], 'suggest': [], 'outside': '', 'inside': '', 'folders': {'downloads': upload, 'lnmdb': '', 'lnmperf': ''}},
                 'without --profile: data/local/upload only, no zip of anyone, no Little Navmap folder', what='closed')
            got = seen(fake)
            c.eq(got, {'dirs': [upload, os.path.join(fake, 'Downloads')], 'sia': witness, 'matching': [witness], 'lnm': os.path.join(fake, 'AppData', 'Roaming', 'ABarthel', 'little_navmap_db'),
                       'kinds': ['navigraph'], 'suggest': [os.path.join(fake, 'Documents', 'Little Navmap Files')], 'outside': '', 'inside': os.path.join(fake, 'Documents', 'Little Navmap Files'),
                       'folders': {'downloads': upload, 'lnmdb': os.path.join(fake, 'AppData', 'Roaming', 'ABarthel', 'little_navmap_db'), 'lnmperf': os.path.join(fake, 'Documents', 'Little Navmap Files')}},
                 'with --profile: the witness of the fake profile, its folders, nothing above it', what='open')
            c.eq(opened, [], 'winreg is never opened under --no-sim', what='registry')
            # PUT lnmperf-folder writes the setting of the workstation (tools/.lnmperf.json): under --no-sim it is neither written nor cleared, except for a folder under the fake profile (Sécurisation, 16 Dec 2026)
            kept = {'folder': 'the setting of the pilot'}

            def put(profile, folder):
                N.start(Ap(), argparse.Namespace(no_sim=True, profile=profile))
                Path(state).write_text(json.dumps(kept), encoding='utf-8')
                me = types.SimpleNamespace(_allowed=lambda: True, path='/__setup/lnmperf-folder', command='PUT', _json=lambda d, code=200: (code, d))
                code, d = L.Setup._lnmperf(me, json.dumps({'folder': folder}).encode('utf-8'))
                return code, d.get('error'), json.loads(Path(state).read_text(encoding='utf-8')) == kept
            sheets = os.path.join(real, 'Documents', 'Little Navmap Files')
            mine = os.path.join(fake, 'Documents', 'Little Navmap Files')
            c.eq([put('', sheets), put('', ''), put(fake, sheets), put(fake, '')], [(403, 'nosim', True)] * 4, 'refused, the setting untouched: an existing folder of the « real » profile, and clearing it, with or without --profile', what='PUT refused')
            c.eq(put(fake, mine), (200, None, True), 'a folder under the fake profile is accepted, and the REAL setting is intact', what='PUT fake')
            c.eq((N.state(state), json.loads(Path(N.state(state)).read_text(encoding='utf-8')), L.lnmperf_folder()), (os.path.join(fake, os.path.basename(state)), {'folder': mine}, mine),
                 'the setting of the test is kept under the fake profile, and read from there', what='kept under profile')
            N.start(Ap(), argparse.Namespace(no_sim=True, profile=''))
            c.ok(os.path.dirname(N.state(state)) == tempfile.gettempdir() and N.state(state) != state, N.state(state), 'without --profile the setting of a test is in the temporary folder, never the real file')
            Path(N.state(state)).unlink(missing_ok=True)
            opened.clear()
            try:
                N.start(Ap(), argparse.Namespace(no_sim=False, profile=fake))
                c.ok(False, '', '--profile without --no-sim is refused')
            except SystemExit as e:
                c.ok('--no-sim' in str(e), str(e), '--profile without --no-sim is refused at start')
            # counter-proof: with the guard off the trap bites (the guard, not the environment, keeps the registry closed)
            N._on, N._profile = False, ''
            if os.name == 'nt':
                try:
                    L.downloads_dirs()
                    c.ok(False, '', 'without the guard the registry is opened')
                except AssertionError:
                    c.eq(opened[:1], ['OpenKey'], 'without the guard the registry is opened: the trap is live', what='counter-proof')
        finally:
            L.DATA, L.LNMPERF_STATE, N._on, N._profile = old[:4]
            if old[4] is None:
                sys.modules.pop('winreg', None)
            else:
                sys.modules['winreg'] = old[4]
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        # the real launcher, only once the guard above holds: without --profile it sees no zip, with it the witness. The environment of the child points to the decoy too.
        if opened != ['OpenKey'] and os.name == 'nt':      # the guard of the in-process part did not hold: never start a real launcher (it would read the real registry)
            return
        def ask(extra):
            s = socket.socket()
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
            s.close()
            d = tempfile.mkdtemp(prefix='k1820-')
            Path(d, 'data_tree.js').write_text('window.DATA_TREE = {}\n', encoding='utf-8')
            env = {**os.environ, 'USERPROFILE': real, 'HOME': real, 'APPDATA': os.path.join(real, 'AppData', 'Roaming')}
            p = subprocess.Popen([sys.executable, str(c.root / 'tools' / 'launch.py'), '--port', str(port), '--no-browser', '--no-sim', '--data', d, *extra], cwd=str(c.root), env=env,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            out = None
            try:
                for _ in range(100):
                    try:
                        with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/__setup/sia-zip?info', headers={'X-SOG-Setup': '1'}), timeout=5) as r:
                            out = json.loads(r.read())
                        break
                    except OSError:
                        time.sleep(0.3)
            finally:
                p.terminate()
                p.wait(10)
                shutil.rmtree(d, ignore_errors=True)
            return out
        a, b = ask([]), ask(['--profile', fake])
        c.eq(((a or {}).get('found'), (b or {}).get('found'), (b or {}).get('name')), (False, True, witness), 'the real test launcher: no zip without --profile, the witness with it', what='launcher')


@case('K2830', 'The two builders (tools/build_pages.py: the GitHub Pages site; tools/publish_dist.py: the delivery archive) never carry a trial module (hello, keepdemo, keepmap): their plan holds no file of them and every file of the other modules; a module added enters, the table of trial modules is one (tools/trial_modules.py)', 'K', static=True,
      rule='the ergonomist, 23 Dec 2026: the demonstration modules of the V3 frame leave the published site and the packages (a module that is not in the published catalogue is not in the build); their files stay in the repository, the sources are never deleted')
def k2830(c):
    import importlib
    import inspect
    sys.path.insert(0, str(c.root / 'tools'))
    bp = importlib.import_module('build_pages')
    pd = importlib.import_module('publish_dist')
    trial = ('hello', 'keepdemo', 'keepmap')
    mine = lambda ps, mods: sorted(p for p in ps if p.split('/')[:1] == ['modules'] and p.split('/')[1:2] and p.split('/')[1] in mods)
    tracked = c.git('ls-files')[1].splitlines()
    on_disk = sorted(p.name for p in (c.root / 'modules').iterdir() if p.is_dir())
    others = [m for m in on_disk if m not in trial]
    c.ok(all(m in on_disk for m in trial) and len(others) >= 5, on_disk, 'the repository keeps the sources of the trial modules (never deleted) beside the others')
    # the real tree, through the plan the builders run (build_pages.main and publish_dist.build call them)
    site = bp.planned(tracked)
    c.eq(mine(site, trial), [], 'the plan of the site holds no file of a trial module', what='site, trial')
    c.eq(mine(set(tracked) - set(site), others), [], 'every file of the other modules is in the plan of the site', what='site, others')
    every = [(p, '100644', '0' * 40) for p in tracked]
    archive = [p for p, _, _ in pd.selection(every)]
    c.eq(mine(archive, trial), [], 'the plan of the archive holds no file of a trial module', what='archive, trial')
    named = pd.named_tools()
    would = [p for p in tracked if pd.listed(p, named) and not pd.forbidden(p)]
    c.eq(mine(set(would) - set(archive), others), [], 'every file of the other modules that the white list lets through is in the plan of the archive', what='archive, others')
    c.ok(len(mine(would, others)) >= 20 and len(mine(archive, others)) == len(mine(would, others)), len(mine(archive, others)), 'the other modules do ship (the plan is not empty)')
    # a catalogue with one more module: it enters; a trial module never does, whatever it holds
    fake = [*tracked, 'modules/extra/meta.js', 'modules/extra/module.js', 'modules/extra/lib/x.js', 'modules/hello/lib/x.js', 'modules/keepdemo/extra.js', 'modules/keepmap/extra.js']
    c.eq(mine(bp.planned(fake), ('extra',)), ['modules/extra/lib/x.js', 'modules/extra/meta.js', 'modules/extra/module.js'], 'a module added to the catalogue is in the plan of the site', what='site, added')
    c.eq(mine(bp.planned(fake), trial), [], 'a trial module holding more files stays out of the site', what='site, more')
    chosen = [p for p, _, _ in pd.selection([(p, '100644', '0' * 40) for p in fake])]
    c.eq(mine(chosen, ('extra',)), ['modules/extra/lib/x.js', 'modules/extra/meta.js', 'modules/extra/module.js'], 'a module added to the catalogue is in the plan of the archive', what='archive, added')
    c.eq(mine(chosen, trial), [], 'a trial module holding more files stays out of the archive', what='archive, more')
    # the package control refuses one that slipped in (a plan written by hand)
    out = pd.check_package({'modules/hello/module.js': b'', 'modules/keepdemo/meta.js': b''}, set(tracked))
    c.ok(any('modules/hello/module.js' in x and 'interdit' in x for x in out) and any('modules/keepdemo/meta.js' in x and 'interdit' in x for x in out), out[:4], 'the control of the package refuses a file of a trial module')
    # ONE table, written once, shared by both builders; the two builders really use the plans above
    TM = importlib.import_module('trial_modules')
    c.eq(list(TM.TRIAL_MODULES), list(trial), 'the table of trial modules is the decided one', what='table')
    c.ok(bp.trial_modules is TM and pd.trial_modules is TM, '', 'both builders read the same table (one module, not two lists)')
    src = {n: (c.root / 'tools' / f'{n}.py').read_text(encoding='utf-8') for n in ('build_pages', 'publish_dist')}
    c.ok(not any(re.search(r"keepdemo|keepmap|'hello'", s) for s in src.values()), '', 'no builder writes the name of a trial module itself')
    c.ok('planned(' in inspect.getsource(bp.main) and 'selection(' in inspect.getsource(pd.build), '', 'the builders run the plans tested here')
    # the table agrees with the frame: every trial module is one the frame adds to the menu on a development workstation only
    app = (c.root / 'frame' / 'app.js').read_text(encoding='utf-8')
    dev = app.split("getItem('sogFrame:dev') === '1'", 1)[1].split('} catch', 1)[0]
    c.ok(all(re.search(r"id: '%s'" % m, dev) for m in trial), '', 'the trial modules are the ones frame/app.js adds for a development workstation only')


@case('K3009', 'The installation tutorial names, in its four languages (.md and .html), EXACTLY the sites that the script of the aircraft types can reach: the '
      'list of `python AircraftDB/update_aircraft_db.py --hosts` (the closed table AIRCRAFT_DB of tools/net_hosts.py, read without network)', 'I', static=True,
      rule="Sécurisation's condition T1, accepted by the ergonomist, 24 Dec 2026: the sentence « Ce script télécharge la liste des types d'aéronefs depuis ces "
           "sites, et eux seuls : … » is true only while its list is the table of the code; red when a site is missing or added in any language")
def k3009(c):
    r = subprocess.run([sys.executable, '-I', str(c.root / 'AircraftDB' / 'update_aircraft_db.py'), '--hosts'], cwd=str(c.root / 'AircraftDB'),
                       capture_output=True, timeout=60)
    c.eq(r.returncode, 0, 'the script answers --hosts without network', what='--hosts')
    table = sorted(h['host'] for h in json.loads(r.stdout.decode('utf-8')))
    c.ok(len(table) >= 1, table, 'the closed table is not empty', what='table')
    host = re.compile(r'(?<![\w.-])(?:[a-z0-9-]+\.)+(?:int|org|com|net|fr|eu|io)(?![\w-])')
    for lang in ('fr', 'en', 'de', 'es'):
        md = (c.root / 'docs' / 'tutorial' / f'installation.{lang}.md').read_text(encoding='utf-8')
        # the bullet of « Pour aller plus loin » that names the sites (the ergonomist: « la suite », never the script): its first line and its indented lines
        lines = md.splitlines()
        title = {'fr': "- **Des types d'aéronefs de plus**", 'en': '- **More aircraft types**', 'de': '- **Weitere Luftfahrzeugmuster**',
                 'es': '- **Más tipos de aeronave**'}[lang]
        at = [i for i, l in enumerate(lines) if l.startswith(title)]
        c.ok(len(at) == 1, lang, f'installation.{lang}.md has ONE bullet of the aircraft types', what=f'{lang} bullet')
        if not at:
            continue
        i = at[0]
        while i > 0 and not lines[i].startswith('- '):
            i -= 1
        j = i + 1
        while j < len(lines) and lines[j].startswith('  '):
            j += 1
        said = sorted(set(host.findall('\n'.join(lines[i:j]))))
        c.eq(said, table, f'installation.{lang}.md: the sites of the sentence are the table of the script, none missing, none added', what=f'{lang} md')
        html = (c.root / 'docs' / 'tutorial' / f'installation.{lang}.html').read_text(encoding='utf-8')
        c.eq([h for h in table if h not in html], [], f'installation.{lang}.html carries every site (regenerated by build_html.py)', what=f'{lang} html')


@case('K2686', 'tools/safe_json.loads_strict, the fast way (no predicate, no float overflow): the depth is judged level by level at C speed, and the '
      'verdict is the very one of the value-by-value walk: same value, same code, same order of the refusals, on a corpus of forms at and around '
      'each depth bound (scalars, empty and full containers, objects), -0, 1E400, 1e-999, Infinity and NaN inside strings, escaped quotes and '
      'backslashes before a bracket, a BOM, a repeated key at depth 64 and 65, an overflow mixed with a repeated key or a deep nesting, and '
      '20 000 random trees', 'K', static=True, tags=('launcher',),
      rule='Optimisation, 23 Dec 2026 (the walk cost ~0.5 s at each build of the route context); Sécurisation\'s conditions C1–C3: the same codes, '
           'values and order, json.loads first, the hostile worst case no slower (measured outside the case)')
def k2686(c):
    import importlib
    import random
    sys.path.insert(0, str(c.root / 'tools'))
    SJ = importlib.import_module('safe_json')
    calls = []
    fast = SJ._depth_only
    SJ._depth_only = lambda v, d: calls.append(d) or fast(v, d)
    try:
        def nest(n, inner, o='[', e=']'):
            return o * n + inner + e * n

        def dnest(n, inner):
            s = inner
            for i in range(n):
                s = '{"k%d":%s}' % (i, s)
            return s
        forms = []
        for depth in (0, 1, 2, 32, 64):
            for n in range(max(depth - 1, 0), depth + 3):
                for inner in ('0', '"s"', '[]', '{}', '1.5', 'null', '[1]', '{"a":1}'):
                    forms += [(nest(n, inner), depth), (nest(n, inner, '{"a":', '}'), depth), (dnest(n, inner), depth)]
        forms += [(dnest(n, '{"x":1,"x":2}'), 64) for n in (63, 64, 65)]
        forms += [(x, 32) for x in ['-0', '[-0]', '1E400', '[1E400]', '-1e999', '1e-999', '[1e-999]', '"Infinity"', '["NaN"]', '{"Infinity":"NaN"}', 'NaN',
                                    '[Infinity]', '[-Infinity]', '["\\\\"]', '["\\"]"]', '["\\\\\\"[["]', '{"a\\\\":"]"}', '\ufeff[1]', '[1,]', '[1',
                                    '{"a":1,"a":1}', '[1e999, {"a":1,"a":2}]', '[{"a":1,"a":2}, 1e999]', nest(40, '1e999', '[', ']'),
                                    '[' + nest(40, '1') + ', 1e999]', '[1e999, ' + nest(40, '1') + ']', '[]', '{}', '""', '0', 'true', '[0.1, 2.5e10, -3E-5]']]
        forms += [(b'\xff[1]', 32), (b'\xef\xbb\xbf[1]', 32)]
        rnd = random.Random(2686)

        def tree(d):
            r = rnd.random()
            if d > 12 or r < 0.25:
                return rnd.choice(['0', '1.5', '"a"', 'null', 'true', '[]', '{}', '"]["', '1e999' if rnd.random() < 0.02 else '2'])
            if r < 0.6:
                return '[' + ','.join(tree(d + 1) for _ in range(rnd.randint(0, 4))) + ']'
            return '{' + ','.join('"k%d":%s' % (rnd.randint(0, 5), tree(d + 1)) for _ in range(rnd.randint(0, 4))) + '}'
        forms += [(tree(0), rnd.choice([0, 1, 3, 5, 8, 12, 64])) for _ in range(20000)]
        walk = lambda s: False      # a predicate that refuses nothing: the value-by-value walk, the reference
        differ = []
        for raw, depth in forms:
            a = SJ.loads_strict(raw, 1 << 20, depth=depth)
            b = SJ.loads_strict(raw, 1 << 20, depth=depth, refuse_text=walk)
            if a[1] != b[1] or json.dumps(a[0], sort_keys=True) != json.dumps(b[0], sort_keys=True):
                differ.append((str(raw)[:50], depth, a[1], b[1]))
        c.eq((len(forms) > 20000, differ[:5]), (True, []), 'the fast way and the value-by-value walk give the same value and the same code on every form', what='corpus')
        c.ok(len(calls) > 8000, str(len(calls)), 'the fast way is the one taken without a predicate and without an overflow (a repeated key or a bad form is refused before)', what='taken')
        calls.clear()
        SJ.loads_strict('[1e999]', 1 << 20)
        SJ.loads_strict('["x"]', 1 << 20, refuse_text=walk)
        c.eq(calls, [], 'an overflow or a predicate keeps the value-by-value walk (the order of the refusals of always)', what='kept')
    finally:
        SJ._depth_only = fast


@case('K3200', 'A launcher of the archive never names a script the archive does not carry (tools/publish_dist.py, check_package): « a remedy that is shown exists, or it is not shown » — the old '
      'comment of lancer.cmd and lancer.sh sent a pilot to tools\\route_core\\compiler_coeur, which only the development repository holds',
      'K', tags=('delivery',), static=True,
      rule='SOG-0977, the ergonomist 25 Dec 2026: the archive carries no tools/route_core; the Rust core is built where the sources are. Red before: check_package said nothing about a launcher')
def k3200(c):
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    pd = importlib.import_module('publish_dist')
    named = lambda out: [x for x in out if 'nomme' in x]
    # the two comments as they were delivered in alpha 8, written out here (never read from the history)
    old_cmd = (b'@echo off\r\nrem Moteur de route : Python par defaut. Pour le coeur Rust, plus rapide, le compiler une fois :\r\n'
               b'rem tools\\route_core\\compiler_coeur.cmd, Rust installe sur le poste. Pour choisir ou revoir le moteur :\r\n'
               b'rem tools\\route_core\\choisir_moteur.cmd python ou rust, sans argument : l\'etat.\r\n')
    old_sh = (b'#!/usr/bin/env bash\n# sh tools/route_core/compiler_coeur.sh, Rust installe sur le poste. Pour choisir ou revoir le moteur :\n'
              b'# sh tools/route_core/choisir_moteur.sh python ou rust, sans argument : l\'etat.\n')
    base = {'tools/launch.py': b'', 'tools/install_libs.py': b'', 'tools/find_python.sh': b'', 'tools/python_floor.py': b''}
    got = named(pd.check_package({**base, 'lancer.cmd': old_cmd}, set(base)))
    c.eq(sorted(x.split(',')[0] for x in got), ['lancer.cmd nomme tools/route_core/choisir_moteur.cmd', 'lancer.cmd nomme tools/route_core/compiler_coeur.cmd'],
         'the comment of alpha 8 (backslashes) is refused: both scripts it names are absent from the archive', what='cmd old')
    got = named(pd.check_package({**base, 'lancer.sh': old_sh}, set(base)))
    c.eq(sorted(x.split(',')[0] for x in got), ['lancer.sh nomme tools/route_core/choisir_moteur.sh', 'lancer.sh nomme tools/route_core/compiler_coeur.sh'],
         'the same in lancer.sh (slashes)', what='sh old')
    ok = {**base, 'lancer.cmd': b'rem tools\\launch.py, tools\\install_libs.py\r\n', 'lancer.sh': b'# tools/find_python.sh, tools/python_floor.py\n',
          'lancer.command': b'# the executable bit comes from tools/publish_dist.py\n'}
    c.eq(named(pd.check_package(ok, set(ok))), [], 'a launcher that names only scripts the archive carries passes, and publish_dist.py (named for the executable bit) is the one allowed mention', what='kept')
    shipped = {n: (c.root / n).read_bytes() for n in pd.LAUNCHERS}
    c.eq([x for x in named(pd.check_package({**base, **shipped}, set(base))) if 'route_core' in x], [],
         'the launchers of this tree name no script of tools/route_core', what='tree')


@case('K3203', 'The address the launcher opens keeps the application asked for: `--page frame/?app=company` opens frame/?app=company&t=<stamp> (a second « ? » made « ?app=company?t= » and Pilote opened instead), a page without « ? » '
      'gets « ?t= » as before, and both places that open the browser use the one function',
      'K', tags=('launcher',), static=True,
      rule='the farm, 25 Dec 2026: the menu entries Missions and Maintenance of the Linux packages pass --page frame/?app=company and --page frame/?app=maintenance. Red before: the address was `<page>?t=` whatever the page held')
def k3203(c):
    import importlib
    import sys as _sys
    _sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    c.eq(L.page_url(8000, 'frame/', 5), 'http://127.0.0.1:8000/frame/?t=5', 'a page without « ? »: « ?t= », as before', what='plain')
    c.eq(L.page_url(8001, 'frame/?app=company', 7), 'http://127.0.0.1:8001/frame/?app=company&t=7', 'the Missions entry keeps its application', what='company')
    c.eq(L.page_url(8000, 'frame/?app=maintenance', 9), 'http://127.0.0.1:8000/frame/?app=maintenance&t=9', 'the Maintenance entry keeps its application', what='maintenance')
    c.eq(L.page_url(8000, 'apps/settings/premier_lancement.html', 1), 'http://127.0.0.1:8000/apps/settings/premier_lancement.html?t=1', 'a V2 page is as before', what='v2')
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.eq([src.count('page_url(p, a.page)'), src.count('page_url(port, a.page)'), src.count('{a.page}')], [1, 1, 0], 'both places that open the browser ask page_url, none builds the address by hand', what='sites')


@case('K3204', 'The delivery archive can carry the `route_core` key of version.json (tools/publish_dist.py, option --route-core SYSTEM=SHA256, SOG-0976): without the option version.json is the same bytes as before; with it the key '
      'holds exactly the systems given, sorted, 64 lowercase hexadecimals each; a system off the closed list (macOS is not in it yet), a repeated one, a short, upper-case or non-hexadecimal digest, or a form without « = » refuses everything',
      'K', tags=('delivery',), static=True,
      rule='Sécurisation 25 Dec 2026 (A1, A2): the key comes from the bytes built in the SAME run, never copied from a manifest; closed list of names; no key = no delivered module = Python. Red before: no such option')
def k3204(c):
    import importlib
    import json
    import sys as _sys
    _sys.path.insert(0, str(c.root / 'tools'))
    pd = importlib.import_module('publish_dist')
    when = (2026, 12, 25, 10, 0, 0)
    h = lambda ch: ch * 64
    c.eq(pd.version_json('6.0.0', '0123456789', when), b'{"version": "6.0.0-g0123456789", "date": "2026-12-25"}\n', 'without the option version.json is the bytes of before', what='unchanged')
    c.eq(pd.route_core_table([]), None, 'no option, no table', what='empty')
    table = pd.route_core_table([f'linux-x86_64={h("b")}', f'windows-x86_64={h("a")}'])
    c.eq(table, {'linux-x86_64': h('b'), 'windows-x86_64': h('a')}, 'the table keeps the systems given', what='table')
    doc = json.loads(pd.version_json('6.0.0', '0123456789', when, table))
    c.eq(list(doc), ['version', 'date', 'route_core'], 'the key comes after version and date', what='keys')
    c.eq(list(doc['route_core']), ['linux-x86_64', 'windows-x86_64'], 'sorted by system name', what='sorted')
    c.eq(pd.ROUTE_SYSTEMS, ('windows-x86_64', 'linux-x86_64'), 'the closed list: Windows and Linux; macOS is not delivered until it has been built, loaded and replayed on a real Mac', what='closed list')
    for what, bad in (('macOS', [f'macos-universal2={h("a")}']), ('an unknown system', [f'freebsd-x86_64={h("a")}']), ('a repeated system', [f'linux-x86_64={h("a")}', f'linux-x86_64={h("b")}']),
                      ('a short digest', ['linux-x86_64=' + 'a' * 63]), ('an upper-case digest', ['linux-x86_64=' + 'A' * 64]), ('a non-hexadecimal digest', ['linux-x86_64=' + 'g' * 64]),
                      ('a form without « = »', ['linux-x86_64']), ('a long digest', ['linux-x86_64=' + 'a' * 65]), ('a digest with a line end', ['linux-x86_64=' + 'a' * 64 + '\n'])):
        try:
            pd.route_core_table(bad)
            got = 'accepted'
        except SystemExit:
            got = 'refused'
        c.eq(got, 'refused', f'{what}: refused, nothing written', what=what)
    src = (c.root / 'tools' / 'publish_dist.py').read_text(encoding='utf-8')
    c.ok("'--route-core'" in src and src.count('build(version, tag, out_zip, route_core)') == 2, '', 'the option is read once and given to both builds of the archive', what='option')


@case('K3206', 'A second click finds the suite that is already running BEFORE it updates anything (tools/launch.py main): the search for a launcher already there comes before the update of the data and the LFS checks, so '
      'switching from Pilote to Missions opens the page of the running suite at once and never touches the data repository the first launcher holds',
      'K', tags=('launcher',), static=True,
      rule='the farm and the ergonomist, 25 Dec 2026: the three menu entries of the Linux packages use the same port; the second one must open the running suite. Red before: ours(p) was asked after ensure_data and ensure_lfs')
def k3206(c):
    import ast
    tree = ast.parse((c.root / 'tools' / 'launch.py').read_text(encoding='utf-8'))
    main = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'main')
    first = {}
    for n in ast.walk(main):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('ours', 'ensure_data', 'ensure_lfs'):
            first[n.func.id] = min(first.get(n.func.id, 10 ** 9), n.lineno)
    c.eq(sorted(first), ['ensure_data', 'ensure_lfs', 'ours'], 'main() calls the three', what='calls')
    c.ok(first['ours'] < first['ensure_data'] and first['ours'] < first['ensure_lfs'], first, 'the running suite is looked for before the update of the data and the LFS checks', what='order')


@case('K3201', 'Where the launcher keeps its state (tools/state_roots.py): the ZIP form (no marker) is the paths of today, the INSTALLED form (marker installed.txt) puts the kept state of the user '
      'under one folder « sog-suite » and the evictable cache in the cache folder of the system, per system; a marker that is present but off the list, too long, not UTF-8 or a link stops the launcher; a missing, '
      'empty or relative variable of the system is a refusal, never a temporary folder; a link in place of a folder is refused',
      'K', tags=('delivery', 'launcher'), static=True,
      rule='SOG-0978, the ergonomist 25 Dec 2026 and Sécurisation: closed failure, one folder of the user, 0700, no migration, no absolute path on screen. Red before: the module did not exist')
def k3201(c):
    import importlib
    import os
    import shutil
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    sr = importlib.import_module('state_roots')
    tmp = tempfile.mkdtemp(prefix='k3201_')
    try:
        root = os.path.join(tmp, 'suite')
        os.makedirs(root)
        j = lambda *p: os.path.join(*p)
        c.eq([sr.data(root), sr.secrets(root), sr.launcher(root), sr.cache(root), sr.small_file(root, '.devices.json'), sr.route_core(root)],
             [j(root, 'data'), j(root, 'secrets'), j(root, '.launcher'), j(root, '.launcher'), j(root, 'tools', '.devices.json'), j(root, 'tools', 'route_core', 'shipped')],
             'ZIP form (no marker): exactly the places of before, whatever the environment says', what='zip form')
        c.eq(sr.form(root), None, 'no marker, no installed form', what='no marker')
        mark = j(root, 'installed.txt')
        env = {'win32': {'LOCALAPPDATA': j(tmp, 'L')}, 'darwin': {'HOME': j(tmp, 'H')}, 'linux': {'HOME': j(tmp, 'H')},
               'linux2': {'HOME': j(tmp, 'H'), 'XDG_DATA_HOME': j(tmp, 'XD'), 'XDG_CACHE_HOME': j(tmp, 'XC')}}
        expect = {
            'win32': (j(tmp, 'L', 'sog-suite'), j(tmp, 'L', 'sog-suite', 'Cache')),
            'darwin': (j(tmp, 'H', 'Library', 'Application Support', 'sog-suite'), j(tmp, 'H', 'Library', 'Caches', 'sog-suite')),
            'linux': (j(tmp, 'H', '.local', 'share', 'sog-suite'), j(tmp, 'H', '.cache', 'sog-suite')),
            'linux2': (j(tmp, 'XD', 'sog-suite'), j(tmp, 'XC', 'sog-suite'))}
        for word in sr.FORMS:
            open(mark, 'wb').write(word.encode() + b'\r\n')
            c.eq(sr.form(root), word, f'marker « {word} » read, line end removed', what=word)
        c.eq(sr.FORMS, ('windows', 'deb', 'rpm', 'macos'), 'the closed list is the four forms of the installers', what='forms')
        for system, (kept, cached) in expect.items():
            platform = 'linux' if system == 'linux2' else system
            got = [sr.keep(root, env[system], platform), sr.data(root, env[system], platform), sr.secrets(root, env[system], platform),
                   sr.launcher(root, env[system], platform), sr.cache(root, env[system], platform), sr.small_file(root, '.sim.json', env[system], platform), sr.route_core(root, env[system], platform)]
            c.eq(got, [kept, j(kept, 'data'), j(kept, 'secrets'), j(kept, 'launcher'), cached, j(kept, 'launcher', '.sim.json'), j(root, 'tools', 'route_core', 'shipped')],
                 f'{system}: the folders of the table, the delivered module of the engine in the tree of the suite (never a folder of the user)', what=system)
        for what, system, bad in (('Windows without LOCALAPPDATA', 'win32', {}), ('Windows, LOCALAPPDATA empty', 'win32', {'LOCALAPPDATA': ''}),
                                  ('Windows, LOCALAPPDATA relative', 'win32', {'LOCALAPPDATA': 'x'}), ('macOS without HOME', 'darwin', {}),
                                  ('Linux without HOME nor XDG_DATA_HOME', 'linux', {}), ('Linux, HOME relative', 'linux', {'HOME': 'h'})):
            try:
                sr.keep(root, bad, system)
                got = 'no refusal'
            except sr.StateRefused as x:
                got = x.code
            c.eq(got, 'env', f'{what}: refused with the closed code, never a temporary folder', what=what)
            try:
                sr.route_core(root, bad, system)
                got = 'no refusal'
            except sr.StateRefused as x:
                got = x.code
            c.eq(got, 'env', f'{what}: the folder of the delivered module is refused too, the check of the installed form is kept', what=f'{what}, module')
        c.eq(sr.keep(root, {'HOME': j(tmp, 'H'), 'XDG_DATA_HOME': 'relative'}, 'linux'), j(tmp, 'H', '.local', 'share', 'sog-suite'),
             'a relative XDG_DATA_HOME is ignored (as the XDG rule says), HOME gives the default', what='xdg relative')
        for what, blob in (('a word off the list', b'portable'), ('two words', b'deb rpm'), ('empty', b''), ('too long', b'deb' + b' ' * 70),
                           ('not UTF-8', b'\xff\xfe'), ('a word with a BOM', b'\xef\xbb\xbfdeb')):
            open(mark, 'wb').write(blob)
            try:
                sr.keep(root, env['linux'], 'linux')
                got = 'no refusal'
            except sr.StateRefused as x:
                got = x.code
            c.eq(got, 'mark', f'marker {what}: the launcher does not start, it never falls back to the ZIP form', what=what)
            try:
                sr.route_core(root, env['linux'], 'linux')
                got = 'no refusal'
            except sr.StateRefused as x:
                got = x.code
            c.eq(got, 'mark', f'marker {what}: no delivered module is looked for in the tree either (damaged marker = refusal)', what=f'{what}, module')
        os.remove(mark)
        os.mkdir(mark)
        try:
            sr.form(root)
            got = 'no refusal'
        except sr.StateRefused as x:
            got = x.code
        c.eq(got, 'mark', 'a folder where the marker should be is refused', what='marker folder')
        os.rmdir(mark)
        for name in ('', '../x', 'a/b', '.', '..'):
            try:
                sr.small_file(root, name)
                got = 'accepted'
            except ValueError:
                got = 'refused'
            c.eq(got, 'refused', f'a small file is a plain name: « {name} » refused', what=f'name {name}')
        base = j(tmp, 'sog-suite')
        made = sr.ensure(j(base, 'secrets', 'users'))
        c.ok(os.path.isdir(made), made, 'ensure makes the folder and its parents', what='ensure')
        if os.name == 'posix':
            c.eq(oct(os.stat(made).st_mode & 0o777), '0o700', 'the folders made are 0700', what='0700')
        real = os.path.islink
        try:
            os.path.islink = lambda p: os.path.normcase(os.path.normpath(p)) == os.path.normcase(base)
            try:
                sr.ensure(j(base, 'data'))
                got = 'no refusal'
            except sr.StateRefused as x:
                got = x.code
            c.eq(got, 'link', 'a link in place of the sog-suite folder is refused, whatever the leaf', what='link')
        finally:
            os.path.islink = real
        c.eq(sr.ensure(j(root, 'data'), private=False), j(root, 'data'), 'the ZIP form tree is made with the usual rights', what='private false')
        pd = importlib.import_module('publish_dist')
        c.ok(pd.forbidden(sr.MARKER) and sr.MARKER == 'installed.txt', sr.MARKER, 'the delivery archive never carries the marker (the zip form is the one without it)', what='archive')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3271', 'The launcher: the SAME question (same set, verb and arguments) asked while it still runs JOINS it (tools/regen_jobs.py Jobs._start_read): one job for all, no place more '
      '(five « Base · Relever le cycle » at once), a stop by one page does not cut the others and the last one cuts it; a different question still starts its own; a question signs nothing '
      '(no author) when it comes without a cause or from the opening of a screen, a gesture with its own cause keeps its author; a verb that is not a question is never joined',
      'K', static=True, tags=('launcher',),
      rule='the relay (31 Dec 2026, the screen seen by the user): « une lecture identique déjà en cours se REJOINT […] une lecture lancée par un écran ne doit pas dire « Vous » »')
def k3271(c):
    import threading
    import tempfile
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as J
    from cases.regen_reads import _locks_empty
    gate, runs = threading.Event(), []

    def slow(job, a, ctx):
        runs.append(dict(a))
        gate.wait(10)
        return {'ok': True}
    ok = lambda a: a if isinstance(a, dict) else None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = os.path.join(td, 'data')
        os.makedirs(data)
        jobs = J.Jobs({('base', 'cycle'): (slow, ok), ('base', 'status'): (slow, ok), ('gesture', 'run'): (slow, ok)}, ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        try:
            five = [jobs.start('base', 'cycle', {'personal': ['x']}, author='RBR') for _ in range(5)]
            ids = {r.get('job') for r in five}
            c.eq([[r.get('ok') for r in five], len(ids), [r.get('joined') for r in five]], [[True] * 5, 1, [None, True, True, True, True]],
                 'five identical questions: ONE job, the four others join it', what='join')
            other = jobs.start('base', 'cycle', {'personal': ['y']})
            status = jobs.start('base', 'status', {'personal': ['x']})
            c.eq([other.get('job') in ids, status.get('job') in ids, other.get('joined'), status.get('joined')], [False, False, None, None],
                 'other arguments or another verb start their own job', what='distinct')
            running = sum(1 for r in jobs.reads.values() if r.data['state'] == 'running')
            c.eq(running, 3, 'three jobs run (the joined ones take no place)', what='running')
            (first,) = ids
            c.eq(jobs.reads[first].data['author'], '', 'a question signs nothing: no author', what='author')
            nine = [jobs.start('base', 'status', {'n': n}, author='RBR') for n in range(J.Jobs.MAX_READS + 2)]
            c.eq([r.get('ok') for r in nine], [True] * (J.Jobs.MAX_READS - 3) + [False] * 5, 'the bound MAX_READS still holds for different questions (the joined ones took no place)', what='bound')
            jobs.cancel(first, by='pilot', author='RBR', leaving=True)      # one page leaves: the four others still follow it
            still = jobs.reads[first]
            c.eq([still.data['state'], still.joined, still._cancel.is_set()], ['running', 3, False], 'the stop of one page does not cut the job the others follow', what='cancel one')
            for _ in range(3):
                jobs.cancel(first, by='pilot', author='RBR', leaving=True)
            c.eq([still.joined, still._cancel.is_set()], [0, False], 'down to the starter alone', what='cancel others')
            r = jobs.cancel(first, by='pilot', author='RBR', leaving=True)
            c.eq([r.get('ok'), still._cancel.is_set()], [True, True], 'the last page cuts it', what='cancel last')
            during = jobs.start('base', 'cycle', {'personal': ['x']})
            c.eq([during.get('joined'), during.get('job') == first], [None, False], 'a question that is being stopped is never joined', what='stopping')
            gate.set()
            for j in list(jobs.reads.values()):
                if j.thread is not None:
                    j.thread.join(5)
            again = jobs.start('base', 'cycle', {'personal': ['x']})
            c.eq([again.get('ok'), again.get('job') in ids, again.get('joined')], [True, False, None], 'a question that ended is not joined: a new job', what='ended')
            # the stop of the LIST of the jobs (via: 'list') and « Tout annuler » cut at once, for every page that follows
            import jobs_view
            gate.clear()
            sh = [jobs.start('base', 'cycle', {'personal': ['s']}, author='RBR') for _ in range(4)]
            sid = sh[0]['job']
            c.eq([r.get('joined') for r in sh], [None, True, True, True], 'four pages follow ONE read', what='shared')
            v = jobs_view.cancel(jobs, {'id': sid, 'via': 'list', 'author': 'RBR'})
            c.eq([v.get('ok'), jobs.reads[sid]._cancel.is_set()], [True, True], 'the stop of the list cuts it at once, whatever the pages that follow it', what='list stop')
            sh2 = [jobs.start('base', 'cycle', {'personal': ['t']}, author='RBR') for _ in range(3)]
            tid = sh2[0]['job']
            v = jobs_view.cancel(jobs, {'id': tid, 'author': 'RBR'})
            c.eq([jobs.reads[tid]._cancel.is_set(), jobs.reads[tid].joined], [False, 1], 'a bare { id } is a page that leaves: one share withdrawn', what='page leaves')
            jobs_view.cancel(jobs, {'all': True, 'author': 'RBR'})
            c.eq(jobs.reads[tid]._cancel.is_set(), True, '« Tout annuler » cuts a shared read at once', what='cancel all')
            gate.set()
            for j in list(jobs.reads.values()):
                if j.thread is not None:
                    j.thread.join(5)
            # a read that started BEFORE a write began or ended is never joined (it would give the state of before)
            gate.clear()
            reg = jobs.registry
            reg[('base', 'build')] = (slow, ok)
            r1 = jobs.start('base', 'cycle', {'personal': ['w']})
            r1b = jobs.start('base', 'cycle', {'personal': ['w']})
            w = jobs.start('base', 'build', {})
            r2 = jobs.start('base', 'cycle', {'personal': ['w']})
            c.eq([r1b.get('joined'), w.get('ok'), r2.get('joined'), r2.get('job') == r1.get('job')], [True, True, None, False], 'once a write has begun, a new question starts its own read', what='write began')
            gate.set()
            for j in [jobs.cur, *jobs.reads.values()]:
                if j is not None and j.thread is not None:
                    j.thread.join(5)
            gate.clear()
            r3 = jobs.start('base', 'cycle', {'personal': ['u']})
            jobs.touch()      # a write outside the jobs (a deposit, a setting): said by its caller
            r4 = jobs.start('base', 'cycle', {'personal': ['u']})
            c.eq([r4.get('joined'), r4.get('job') == r3.get('job')], [None, False], 'a write outside the jobs, once said (touch), ends the joining of the reads that began before', what='touch')
            gate.set()
            for j in list(jobs.reads.values()):
                if j.thread is not None:
                    j.thread.join(5)
            # a read that began DURING a write is not joined once that write has ended either
            wgate = threading.Event()
            jobs.registry[('base', 'build')] = (lambda job, a, ctx: (wgate.wait(10), {'ok': True})[1], ok)
            wj = jobs.start('base', 'build', {})
            gate.clear()
            d1 = jobs.start('base', 'cycle', {'personal': ['v']})
            d1b = jobs.start('base', 'cycle', {'personal': ['v']})
            wgate.set()
            jobs.cur.thread.join(5) if jobs.cur is not None and jobs.cur.thread is not None else None
            time.sleep(0.2)
            d2 = jobs.start('base', 'cycle', {'personal': ['v']})
            c.eq([wj.get('ok'), d1b.get('joined'), d2.get('joined'), d2.get('job') == d1.get('job')], [True, True, None, False], 'during the write the read is shared; once the write has ended a new question starts its own read', what='write ended')
            gate.set()
            for j in list(jobs.reads.values()):
                if j.thread is not None:
                    j.thread.join(5)
            # a gesture with its own cause keeps its author; a screen that opens does not sign; a verb that is not a question is never joined
            gate.clear()
            a1 = jobs.start('base', 'status', {'g': 1}, author='RBR', why='check-state')
            a2 = jobs.start('base', 'status', {'g': 2}, author='RBR', why='screen-open')
            c.eq([jobs.reads[a1['job']].data['author'], jobs.reads[a2['job']].data['author']], ['RBR', ''], 'a read with its own cause keeps its author; one from the opening of a screen has none', what='why')
            g1 = jobs.start('gesture', 'run', {}, author='RBR')
            g2 = jobs.start('gesture', 'run', {}, author='RBR')
            c.eq([g1.get('ok'), g2.get('joined')], [True, None], 'a verb that holds the place is never joined', what='gesture')
            # a parallel verb that is not a pure question (none today) is not joined either
            J.PARALLEL.add(('base', 'probe'))
            jobs.registry[('base', 'probe')] = (slow, ok)
            p1, p2 = jobs.start('base', 'probe', {'a': 1}), jobs.start('base', 'probe', {'a': 1})
            c.eq([p1.get('ok'), p2.get('joined'), p2.get('job') == p1.get('job')], [True, None, False], 'a parallel verb that is not in READ_ONLY is never joined', what='not a question')
        finally:
            J.PARALLEL.discard(('base', 'probe'))
            gate.set()
            time.sleep(0.3)
            for j in [jobs.cur, *jobs.reads.values()]:
                if j is not None and j.thread is not None:
                    j.thread.join(5)


@case('K3272', 'Données: a read that is refused for want of a PLACE (409 busy with `max_reads` and no named job) is not an operation in progress (modules/data/busy.js refuseBusy): nothing is switched off (S.other stays unset, no gesture greyed); a busy that names a running job, or a busy without it, is still an operation',
      'K', static=True, tags=('launcher', 'data'),
      rule='the relay (31 Dec 2026, the sheet of Belgium seen by the user): « un manque de place pour une LECTURE ne doit jamais éteindre un geste »')
def k3272(c):
    import json
    import re
    import shutil
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    src = (c.root / 'modules' / 'data' / 'busy.js').read_text(encoding='utf-8').replace('\r\n', '\n')
    m = re.search(r'\nexport function refuseBusy\(r, place\) \{\n.*?\n\}\n', src, re.S)
    c.ok(m is not None, 'refuseBusy found', 'refuseBusy found')
    fn = m.group(0).replace('export function', 'function')
    url = (c.root / 'modules' / 'data' / 'model_results.js').as_uri()
    script = f"const {{ noPlace }} = await import({json.dumps(url)});\n" + fn + r"""
const S = { at: '', other: null, busy: null, following: false }, calls = [];
const M = { runningOf: r => (r && r.id ? r : null), noPlace };
const showBusy = (...a) => calls.push(['showBusy', a[1]]);
const renderBuild = () => calls.push(['render']);
const follow = () => calls.push(['follow']);
const out = {};
const run = (name, r) => { S.other = null; S.busy = null; calls.length = 0; const v = refuseBusy(r, 'head'); out[name] = [v, S.other, S.busy, calls.map(x => x[0])]; };
run('places', { status: 409, reason: 'busy', reads: 6, max_reads: 6, oldest_read: { id: 'a' } });
run('places and a job', { status: 409, reason: 'busy', max_reads: 6, running: { id: 'abc', set: 'base', verb: 'update' } });
run('busy without a job', { status: 409, reason: 'busy' });
run('a job', { status: 409, reason: 'busy', running: { id: 'abc', set: 'base', verb: 'update' } });
run('updating', { status: 409, reason: 'updating' });
run('not a 409', { status: 500, reason: 'busy', max_reads: 6 });
run('hostile', { status: 409, reason: 'busy', max_reads: '6' });
run('fast lane full', { status: 409, reason: 'busy', waiting: 8, max_waiting: 8 });
run('fast lane hostile', { status: 409, reason: 'busy', max_waiting: 'x' });
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-500:], 'the function runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq(out['places'], [False, None, None, []], 'no place for a READ: not an operation, nothing set, nothing drawn', what='places')
    c.eq([out['places and a job'][0], out['places and a job'][3]], [True, ['showBusy']], 'a job that is named stays an operation, whatever the reads', what='named job')
    c.eq(out['busy without a job'], [True, {}, None, ['render', 'follow']], 'a busy that names no job and carries no read bound is still the unknown operation (followed)', what='unknown')
    c.eq(out['a job'][0], True, 'a busy with its job', what='job')
    c.eq([out['fast lane full'], out['fast lane hostile'][0]], [[False, None, None, []], True], 'the lane of the charts full (max_waiting, no job named) is no operation either; a hostile number is not trusted', what='fast lane')
    c.eq([out['updating'][0], out['not a 409'][0], out['hostile'][0]], [False, False, True], 'updating and a non-409 are not read as busy; a `max_reads` that is not a whole number is not trusted', what='untrusted')


@case('K3273', 'Données: a read refused for want of a place is asked again by itself, without a sentence (state.js untilPlace, used by the state read and readJob), at most five times; any other answer is rendered at once; '
      'the line « Une autre opération est en cours : … » is never drawn without the NAME of the operation (panels.js): no colon followed by dots',
      'K', static=True, tags=('launcher', 'data'),
      rule='the ergonomist (31 Dec 2026, capture of the Données screen of the user): « une lecture refusée faute de place se redemande seule, sans phrase » ; « jamais de : … »')
def k3273(c):
    import json
    import re
    import shutil
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const ST = await import('./modules/data/state.js');
ST.PLACE_RETRY.ms = 1;
const NOPLACE = { status: 409, reason: 'busy', reads: 6, max_reads: 6 }, LANE = { status: 409, reason: 'busy', waiting: 8, max_waiting: 8 };
const run = async answers => { let n = 0; const r = await ST.untilPlace(async () => answers[Math.min(n++, answers.length - 1)]); return [r, n]; };
const out = {};
out.free = await run([{ ok: true, job: 'a' }]);
out.twice = await run([NOPLACE, LANE, { ok: true, job: 'b' }]);
out.always = await run([NOPLACE]);
out.busyJob = await run([{ status: 409, reason: 'busy', running: { id: 'x' } }]);
out.other = await run([{ status: 429, reason: 'too-soon' }]);
out.tries = ST.PLACE_RETRY.tries;
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(c.root), capture_output=True, text=True, encoding='utf-8', timeout=60,
                       env={**os.environ})
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-500:], 'the function runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq([out['free'][1], out['twice'], out['always'][1], out['always'][0]['max_reads'], out['busyJob'][1], out['other'][1], out['tries']],
         [1, [{'ok': True, 'job': 'b'}, 3], 5, 6, 1, 1, 5], 'a free read goes at once; a refusal for want of a place is asked again (twice here, then it goes); it stops after five and gives the last refusal; a busy that names a job, or any other refusal, is never asked again', what='retry')
    panels = (c.root / 'modules' / 'data' / 'panels.js').read_text(encoding='utf-8')
    c.eq([re.findall(r"S\.other\.step \|\| ", panels), len(re.findall(r"\(S\.otherAt \|\| 'head'\) === place && S\.other\.step", panels))], [[], 2], 'the line of an operation that is not named is not drawn (no « : … »): the two places that drew it test the name', what='no dots')
    for f in ('status.js', 'countries.js'):
        s = (c.root / 'modules' / 'data' / f).read_text(encoding='utf-8')
        c.ok('untilPlace(' in s, f, f'{f} asks its reads through untilPlace')


@case('K3274', 'The launcher: a read that began BEFORE a file deposit (POST /__setup/base/upload, answer ok) or before the read of a chart in the fast channel is not joined by the question asked after it '
      '(tools/regen_jobs.py deposited(), Jobs.touch(); tools/regen_fast.py): the state read after a deposit is never the state of before; a refused deposit counts for nothing; the upload handler goes through deposited()',
      'K', static=True, tags=('launcher',),
      rule='the relay (31 Dec 2026): « un fichier déposé pendant un relevé de 15 s, puis l\'écran qui relit l\'état, rend l\'état d\'avant le dépôt » ; the security session: the fast channel writes a chart read without counting')
def k3274(c):
    import re
    import threading
    import tempfile
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as J
    from cases.regen_reads import _locks_empty
    gate = threading.Event()

    def slow(job, a, ctx):
        gate.wait(10)
        return {'ok': True}
    ok = lambda a: a if isinstance(a, dict) else None
    c.eq([J.deposited(None, {'ok': True}, 200), J.deposited(object(), {'ok': False}, 415), J.deposited(object(), 'x', 400)], [200, 415, 400], 'deposited() hands the status code back unchanged, with no launcher or a refusal', what='code')
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.eq(len(re.findall(r'return self\._json\(out, regen_jobs\.deposited\(REGEN, out, code\)\)', src)), 1, 'the upload handler answers through deposited()', what='wired')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, _locks_empty():
        data = os.path.join(td, 'data')
        os.makedirs(data)
        key = ('base', 'charts-build')
        jobs = J.Jobs({('base', 'status'): (slow, ok), key: (lambda job, a, ctx: {'ok': True}, ok)}, ctx={'data': data, 'secrets': data}, min_gap={}, auto_resume=False)
        try:
            first = jobs.start('base', 'status', {'personal': ['x']})
            c.eq(jobs.start('base', 'status', {'personal': ['x']}).get('joined'), True, 'before any write, the same question joins', what='join')
            before = jobs.writes
            J.deposited(jobs, {'ok': False}, 400)
            c.eq(jobs.writes, before, 'a refused deposit counts for nothing', what='refused')
            J.deposited(jobs, {'ok': True, 'source': 'x'}, 200)
            after = jobs.start('base', 'status', {'personal': ['x']})
            c.eq([after.get('joined'), after.get('job') == first.get('job')], [None, False], 'a deposit made while the read runs: the next question starts its OWN read', what='deposit')
            gate.set()
            for j in list(jobs.reads.values()):
                if j.thread is not None:
                    j.thread.join(5)
            gate.clear()
            second = jobs.start('base', 'status', {'personal': ['y']})
            mark = jobs.chart_writes
            lane = jobs.start('base', 'charts-build', {'kept': True, 'again': 'a' * 64})
            for _ in range(100):
                if not jobs.fast.running and not jobs.fast.waiting:
                    break
                time.sleep(0.05)
            c.eq([lane.get('ok'), jobs.chart_writes - mark], [True, 2], 'a chart read of the fast channel counts as a write of ITS counter (chart_writes: one at its start, one at its end), which outdates a question that depends on charts (K3283 says which)', what='lane')
            late = jobs.start('base', 'status', {'personal': ['y']})
            c.eq([late.get('joined'), late.get('job') == second.get('job')], [None, False], 'a status read begun before the chart read is not joined after it', what='lane join')
        finally:
            gate.set()
            for j in list(jobs.reads.values()):
                if j.thread is not None:
                    j.thread.join(5)


@case('K3275', 'Data, the sheet of a country read with the EAD (Belgium): the reason « source-old » of an EAD source says it is TO BE READ AGAIN with the EAD (never « un fichier plus récent est à déposer »), in the four languages, and with no EAD access configured it ends on the sentence of the regime already written (TX.ead.regimeNone); a source named by the reasons of the state of the zone is one of the sources of the country (sourcesOfZone), whether or not the catalogue knows it; '
      'the grey « Mettre à jour ce pays » of the sheet always carries its cause: the busy reason is written in the sheet too (the head may say it as well), with the NAME of the operation (greyBusyHtml), and an access not yet known says the reading',
      'K', static=True, tags=('data',),
      rule='the ergonomist (31 Dec 2026, the Belgium sheet seen by the user): a source read with the EAD does not say « à déposer »; the source of the country is always among « Sources de ce pays »; a grey button carries its cause, by the same function as « Tout mettre à jour »')
def k3275(c):
    import json
    import re
    import shutil
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const ST = await import('./modules/data/state.js');
const SS = await import('./modules/data/status.js');
const M = await import('./modules/data/model.js');
M.setEadSources(['aimbe']);
const out = { text: {}, none: {}, hand: {}, src: {} };
const L = ['fr', 'en', 'de', 'es'];
const ctx = lang => ({ lang: () => lang, t: (row, v) => (Array.isArray(row) ? row.length === 1 ? row[0] : row[L.indexOf(lang)] : String(row)).replace(/\{(\w+)\}/g, (m, k) => v && k in v ? v[k] : m) });
const r = { code: 'source-old', source: 'aimbe', cycle: '2026-11-26', current: '2026-12-24', names: [] };
for (const lang of ['fr', 'en', 'de', 'es']) {
  ST.setState({ ctx: ctx(lang), ead: { upd: { configured: true } }, d: { cat: null } });
  out.text[lang] = SS.reasonText(r);
  ST.setState({ ctx: ctx(lang), ead: { upd: { configured: false } }, d: { cat: null } });
  out.none[lang] = SS.reasonText(r);
  ST.setState({ ctx: ctx(lang), ead: { upd: { configured: true } }, d: { cat: null } });
  out.hand[lang] = SS.reasonText({ ...r, source: 'sia' });
}
const status = { zones: { eb: { reasons: [r] }, lf: { reasons: [{ code: 'inputs-changed', source: 'openaip' }] } } };
const cat = { SOURCES: [{ id: 'openaip', group: 'base', zones: ['eb'] }] };
out.src.catalogue = M.sourcesOfZone('eb', cat, status, null);
out.src.nocat = M.sourcesOfZone('eb', null, status, null);
out.src.zoneView = M.sourcesOfZone('eb', cat, status, { zoneView: { zone: 'eb', order: ['openaip'] } });
out.src.none = M.sourcesOfZone('xx', cat, status, null);
const cat2 = { SOURCES: [{ id: 'openaip', group: 'base', zones: ['eb'] }, { id: 'lfv', group: 'base', zones: ['se'] }] };
out.src.known = M.sourcesOfZone('eb', cat2, { zones: { eb: { reasons: [{ code: 'source-old', source: 'lfv' }, r] } } }, null);
out.src.knownView = M.sourcesOfZone('eb', cat2, { zones: { eb: { reasons: [{ code: 'source-old', source: 'lfv' }] } } }, { zoneView: { zone: 'eb', order: ['openaip'] } });
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(c.root), capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-600:], 'the page code runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    tails = {'fr': 'à relire avec l’EAD', 'en': 'read again with the EAD', 'de': 'erneut mit dem EAD lesen', 'es': 'releer con el EAD'}
    for lg, tail in tails.items():
        c.ok(out['text'][lg].endswith(tail) and '{' not in out['text'][lg], out['text'][lg], f'{lg}: an EAD source of a past cycle ends on « {tail} »')
        c.ok(not re.search(r'dépos|dropped|ablegen|depositar|drop', out['text'][lg], re.I), out['text'][lg], f'{lg}: no word of a file to drop')
    for lg, begin in {'fr': 'Se lit avec un accès EAD Basic', 'en': 'Read with an EAD Basic access', 'de': 'Wird mit einem EAD-Basic-Zugang gelesen', 'es': 'Se lee con un acceso EAD Basic'}.items():
        c.ok(begin in out['none'][lg] and tails[lg] not in out['none'][lg], out['none'][lg], f'{lg}: with no EAD access the end is the sentence of the regime, no new phrase')
    c.ok(all('plus récent' in out['hand']['fr'] or 'déposer' in out['hand']['fr'] for _ in [0]), out['hand']['fr'], 'a source that is not read with the EAD keeps « à déposer »')
    c.eq([out['src']['catalogue'], out['src']['nocat'], out['src']['zoneView'], out['src']['none']], [['openaip', 'aimbe'], ['aimbe'], ['openaip', 'aimbe'], []],
         'a source named by the reasons of the state AND unknown to the catalogue is among the sources of the country: after the catalogue ones, alone when the catalogue is missing, after the launcher list; a country with no state gets none', what='sources')
    c.eq([out['src']['known'], out['src']['knownView']], [['openaip', 'aimbe'], ['openaip']], 'a source the catalogue KNOWS is listed by its own zones, not by being named: the United Kingdom gets no gesture of Downloads without a file seen (L171)', what='known sources')
    src = (c.root / 'modules' / 'data' / 'countries.js').read_text(encoding='utf-8')
    c.eq([len(re.findall(r"greyOnce\(gate\.reason, 'base', 'sheet', true\)", src)), len(re.findall(r"gate\.reason === 'busy' &&\s*!S\.pkg\?\.job \? greyBusyHtml\('sheet'\)", src)), len(re.findall(r"tt\(TX\.stateReading\)\]\]", src))], [1, 1, 1],
         'the sheet writes the busy reason itself (the head may say it as well), names the operation, and says the reading when the EAD access is not known yet', what='grey cause')


@case('K3279', 'The launcher: registry/import (tools/regen/registry_import.py) takes the French aircraft registry from Downloads — the most recent « export.csv » (or « export (1).csv ») recognised by its header, derived to five columns by the same code as a chosen file, '
      'the file of Downloads read in place and never changed, no path and no content in the answer; no file, a file without the header, a file too large: a closed reason, nothing written; no argument',
      'K', static=True, tags=('launcher', 'security'),
      rule='the user (31 Dec 2026): the registry file is in Downloads and the suite does not take it; the ergonomist: the same four ways as every source, « Prendre le fichier téléchargé », read by its header, five columns, never an owner; Sécurisation rereads (a file read from Downloads)')
def k3279(c):
    import hashlib
    import json
    import tempfile
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as J
    import registry_fr
    from regen import registry_import as RI
    head = 'IMMATRICULATION;CONSTRUCTEUR;MODELE;NUMERO_SERIE;AERODROME_ATTACHE;PROPRIETAIRE;ADRESSE_PROPRIETAIRE'
    canary = 'CANARYMARTIN'
    good = '\ufeff' + '\n'.join([head, f'F-AAAA;ACME;AB 1;111;LFXX;{canary} A;1 RUE {canary}', f'F-AAAB;ACME;AB 1;112;LFXY;{canary} B;2 RUE {canary}']) + '\n'
    other = 'a;b;c\n1;2;3\n'
    c.eq([RI.check(a) for a in ({}, None, {'dry': True}, {'file': {'name': 'export.csv', 'size': 1}}, 'x', [])], [{}, None, None, None, None, None], 'no argument at all: the file is chosen by its name and its header, never by the page', what='check')
    c.eq([bool(RI.NAME.match(n)) for n in ('export.csv', 'EXPORT.CSV', 'export (1).csv', 'export (12).csv', 'export(1).csv', 'export (1234).csv', 'export.csv.bak', 'my export.csv', 'export-old.csv', 'exports.csv', '../export.csv', 'export.csv\n')],
         [True, True, True, True, False, False, False, False, False, False, False, False], 'the names taken: export.csv and the renames of a browser, nothing else', what='names')
    class Link:      # a link (no symlink on every workstation: a stub): never taken, whatever it points to
        name, path = 'export.csv', 'link-export.csv'
        is_file = lambda self, follow_symlinks=True: follow_symlinks
        is_symlink = lambda self: True
        stat = lambda self, follow_symlinks=True: os.stat(__file__)
    class Scan:
        __enter__ = lambda self: iter([Link()])
        __exit__ = lambda self, *a: False
    real_scandir = os.scandir
    os.scandir = lambda d: Scan()
    try:
        links = RI._candidates(['x'])
    finally:
        os.scandir = real_scandir
    c.eq(links, [], 'a link named export.csv is never taken', what='link')
    keep = registry_fr.MIN_MAKER, registry_fr.MAX_BYTES
    registry_fr.MIN_MAKER = 1           # the fixture has few aircraft per maker: the threshold is tested in K205
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            dl, data = os.path.join(td, 'dl'), os.path.join(td, 'data')
            os.makedirs(dl)
            os.makedirs(data)
            run = lambda: RI.run(J.Job('registry', 'import', {}, author='TST'), {}, {'data': data, 'downloads': lambda: [dl]})
            derived = os.path.join(data, 'local', 'registry', 'fr_immat.json')
            r = run()
            c.eq([r['ok'], r['reason'], r['expected'], r['file'], os.path.exists(derived)], [False, 'no-file', ['export.csv'], None, False], 'no export.csv in Downloads: said with the name expected, nothing written', what='no file')
            for n, body in (('notes.csv', good), ('export.csv.bak', good), ('export-old.csv', good)):
                open(os.path.join(dl, n), 'w', encoding='utf-8').write(body)
            c.eq(run()['reason'], 'no-file', 'files that do not carry the name are not looked at, whatever they hold', what='other names')
            wrong = os.path.join(dl, 'export (1).csv')
            open(wrong, 'w', encoding='utf-8').write(other)
            r = run()
            c.eq([r['ok'], r['reason'], r['file'], os.path.exists(derived)], [False, 'unrecognised', None, False], 'an export.csv without the header of the register: refused, nothing written, the file not named', what='no header')
            src = os.path.join(dl, 'export.csv')
            open(src, 'w', encoding='utf-8').write(good)
            os.utime(src, (1_700_000_000, 1_700_000_000))
            os.utime(wrong, (1_700_000_500, 1_700_000_500))        # the newest file is not the register: the older one that is, is taken
            before = hashlib.sha256(open(src, 'rb').read()).hexdigest()
            r = run()
            doc = json.load(open(derived, encoding='utf-8'))
            c.eq([r['ok'], r['source'], r['file'], r['rows'], r['skipped'], doc['columns'], [x[0] for x in doc['rows']]],
                 [True, 'registry_fr', {'name': 'export.csv', 'size': os.path.getsize(src)}, 2, 0, list(registry_fr.WHITELIST), ['F-AAAA', 'F-AAAB']], 'the most recent file that carries the header is taken: five columns, two registrations', what='taken')
            c.ok(canary not in json.dumps(r) and canary not in open(derived, encoding='utf-8').read() and td not in json.dumps(r) and dl not in json.dumps(r), r, 'no owner, no address, no path in the answer nor in the derived file')
            c.eq([hashlib.sha256(open(src, 'rb').read()).hexdigest() == before, sorted(os.listdir(dl))], [True, ['export (1).csv', 'export-old.csv', 'export.csv', 'export.csv.bak', 'notes.csv']], 'the files of Downloads are read in place: none changed, none deleted, none added', what='downloads intact')
            c.eq([r['published'], os.path.exists(os.path.join(data, 'registry'))], [False, False], 'a data/ that is not a repository: kept on this workstation only, nothing shared', what='not published')
            newer = os.path.join(dl, 'export (2).csv')
            open(newer, 'w', encoding='utf-8').write(good + 'F-AAAC;ACME;AB 2;113;LFXZ;x;y\n')
            os.utime(newer, (1_700_000_300, 1_700_000_300))        # two files of the register: the most recent one is taken
            r = run()
            c.eq([r['ok'], r['file']['name'], r['rows']], [True, 'export (2).csv', 3], 'two files that carry the header: the most recent one is taken', what='most recent')
            c.eq(r['older'], None, 'no register in place with a later date: nothing to say', what='older none')
            doc = json.load(open(derived, encoding='utf-8'))
            doc['date'] = '2030-01-01'      # a register in place with LATER data than the file of Downloads
            json.dump(doc, open(derived, 'w', encoding='utf-8'))
            r = run()
            c.eq([r['ok'], r['older'], r['rows']], [True, '2030-01-01', 3], 'older data than the register in place: TAKEN all the same (a gesture is never refused), the date of the register replaced is said', what='older')
            doc = json.load(open(derived, encoding='utf-8'))
            c.eq(doc['date'], r['date'], 'and the register in place is the file taken', what='replaced')
            doc['date'] = r['date']
            json.dump(doc, open(derived, 'w', encoding='utf-8'))
            c.eq(run()['older'], None, 'the same date: nothing to say', what='same date')
            open(derived, 'w', encoding='utf-8').write('not json')
            r = run()
            c.eq([r['ok'], r['older']], [True, None], 'a register in place that cannot be read: taken, nothing to compare', what='unreadable held')
            doc = json.load(open(derived, encoding='utf-8'))
            doc['date'] = '2031-02-03'
            json.dump(doc, open(derived, 'w', encoding='utf-8'))
            registry_fr.publish(os.path.dirname(derived), data)      # a register PUBLISHED by another workstation, with later data
            os.remove(derived)
            r = run()
            c.eq([r['ok'], r['older']], [True, '2031-02-03'], 'only a published register in place (another workstation): older data are said too', what='published held')
            registry_fr.MAX_BYTES = 10
            os.remove(derived)
            r = run()
            c.eq([r['ok'], r['reason'], r['file']['name'], os.path.exists(derived)], [False, 'too-large', 'export (2).csv', False], 'a file over the cap: refused with a closed reason, nothing written', what='too large')
    finally:
        registry_fr.MIN_MAKER, registry_fr.MAX_BYTES = keep
    errs = J.load_verbs()
    c.eq([e for e in errs if 'registry_import' in str(e)], [], 'tools/regen/registry_import.py loads with the other sets', what='load')
    c.ok(('registry', 'import') in J.REGISTRY and ('registry', 'import') not in J.READ_ONLY and ('registry', 'import') not in J.PARALLEL, sorted(k for k in J.REGISTRY if k[0] == 'registry'), 'a verb that writes: not read-only, not parallel (the launcher runs it alone)')


@case('K3280', 'Données › the fold « Registre français des aéronefs » (modules/data/registry.js) has the common line of the four ways: the link « Ouvrir la page de l\'éditeur » (the DGAC page fixed in the code), « Prendre le fichier téléchargé » (the job registry/import, no argument, '
      'nothing of the workstation passes through the page), « Choisir le fichier… »; each grey button has its written cause; a take says the registrations read and the date, or « Aucun fichier « export.csv » dans Téléchargements. », or a closed refusal; four languages',
      'K', static=True, tags=('launcher', 'data'),
      rule='the user (31 Dec 2026): the registry file is in Downloads and the suite does not take it; the ergonomist: every source has the SAME four ways (24 Dec), the existing words, no automatic way in this lot')
def k3280(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const ST = await import('./modules/data/state.js');
const RG = await import('./modules/data/registry.js');
const WL = await import('./modules/data/ways_line.js');
const L = ['fr', 'en', 'de', 'es'];
const out = { langs: {} };
let jobs, notes, answer;
const NOFILE = f => [`Aucun fichier « ${f} » dans Téléchargements.`, `No “${f}” file in Downloads.`, `Keine Datei „${f}“ im Download-Ordner.`, `Ningún archivo «${f}» en Descargas.`];
WL.setAerodbWords({ handPage: ['Ouvrir la page de l’éditeur', 'Open the publisher’s page', 'Seite des Herausgebers öffnen', 'Abrir la página del editor'], noFile: NOFILE });
const mkS = (lang, { launcher = true, known = ['registry/import'], busy = false, taking = false } = {}) => ({
  ctx: { launcher: launcher ? { job: async (route, body) => { jobs.push([route, body]); return answer; }, upload: async () => null } : null,
    level: 3, lang: () => lang, t: (row, v) => (Array.isArray(row) ? (row.length === 1 ? row[0] : row[L.indexOf(lang)]) : String(row)).replace(/\{(\w+)\}/g, (m, k) => v ? (v[k] ?? '') : m), notify: (t, k) => notes.push([t, k]) },
  known, certified: false, certSources: [], pub: {}, busy: busy ? { running: true } : null,
  body: { querySelector: () => null, querySelectorAll: () => [] },
  cw: { lc: { reg: { ...RG.regInit(), taking } }, todo: { state: 'ready', data: { local: [] }, dirty: false }, older: new Map(), cycle: { dirty: false }, last: { dirty: false } }
});
const parts = html => ({
  link: [...html.matchAll(/<a[^>]*data-way="manual"[^>]*href="([^"]*)"[^>]*target="([^"]*)"[^>]*rel="([^"]*)"[^>]*>([^<]*)</g)].map(m => m.slice(1)),
  buttons: [...html.matchAll(/<button[^>]*data-act="(reg-[a-z]+)"[^>]*?( disabled)?>([^<]*)</g)].map(m => [m[1], !!m[2], m[3]]),
  why: [...html.matchAll(/data-reg-why="([\w-]+)"/g)].map(m => m[1]),
  taking: /data-reg-taking/.test(html)
});
// 1. the line, the four languages, every state of the gate
for (const lang of L) {
  const o = {};
  ST.setState(mkS(lang)); o.free = parts(RG.registryBody());
  ST.setState(mkS(lang, { launcher: false })); o.none = parts(RG.registryBody());
  ST.setState(mkS(lang, { known: [] })); o.unknown = parts(RG.registryBody());
  const s = mkS(lang); s.cw.lc.reg.taking = true; ST.setState(s); o.taking = parts(RG.registryBody());
  out.langs[lang] = o;
}
// 2. the take
const run = async (name, ans, lang = 'fr', opts) => {
  jobs = []; notes = []; answer = ans;
  const s = mkS(lang, opts); ST.setState(s);
  await RG.takeRegistry();
  out[name] = { jobs, notes: notes.map(n => [n[0], n[1]]), msg: s.cw.lc.reg.msg, taking: s.cw.lc.reg.taking, done: s.cw.lc.reg.done };
};
await run('ok', { state: 'done', result: { ok: true, source: 'registry_fr', file: { name: 'export.csv', size: 9 }, rows: 40689, skipped: 3, date: '2026-12-30', published: false } });
await run('older', { state: 'done', result: { ok: true, source: 'registry_fr', file: { name: 'export (2).csv', size: 9 }, rows: 5, skipped: 0, date: '2026-11-01', older: '2026-12-30', published: false } });
await run('older_en', { state: 'done', result: { ok: true, source: 'registry_fr', file: { name: 'export.csv', size: 9 }, rows: 5, skipped: 0, date: '2026-11-01', older: '2026-12-30' } }, 'en');
await run('newer', { state: 'done', result: { ok: true, source: 'registry_fr', file: { name: 'export.csv', size: 9 }, rows: 5, skipped: 0, date: '2026-12-31', older: '2026-12-30' } });
await run('badolder', { state: 'done', result: { ok: true, source: 'registry_fr', file: { name: 'export.csv', size: 9 }, rows: 5, skipped: 0, date: '2026-11-01', older: 'hier' } });
await run('dirty', { state: 'done', result: { ok: true, source: 'registry_fr', file: { name: 'ex\u0000p\nort.csv', size: 9 }, rows: 5, skipped: 0, date: '2026-11-01', older: '2026-12-30' } });
await run('nofile', { state: 'done', result: { ok: false, source: 'registry_fr', file: null, reason: 'no-file', expected: ['export.csv'] } });
await run('unrecognised', { state: 'done', result: { ok: false, reason: 'unrecognised' } });
await run('toolarge', { state: 'done', result: { ok: false, reason: 'too-large', file: { name: 'export.csv', size: 1 } } });
await run('hostile', { state: 'done', result: { ok: true, source: 'other', rows: 'x' } });
await run('busy', { ok: false, status: 409, reason: 'busy', running: { set: 'base', verb: 'build' } });
await run('offline', { ok: false, offline: true });
await run('grey', null, 'fr', { launcher: true, known: [] });
await run('nolauncher', null, 'fr', { launcher: false });
await run('again', null, 'fr', { taking: true });
for (const lang of ['en', 'de', 'es']) await run('nofile_' + lang, { state: 'done', result: { ok: false, reason: 'no-file' } }, lang);
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(c.root), capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-900:], 'the page code runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    pick = {'fr': 'Prendre le fichier téléchargé', 'en': 'Take the downloaded file', 'de': 'Heruntergeladene Datei übernehmen', 'es': 'Tomar el archivo descargado'}
    choose = {'fr': 'Choisir le fichier…', 'en': 'Choose the file…', 'de': 'Datei wählen…', 'es': 'Elegir el archivo…'}
    page = {'fr': 'Ouvrir la page de l’éditeur', 'en': 'Open the publisher’s page', 'de': 'Seite des Herausgebers öffnen', 'es': 'Abrir la página del editor'}
    dgac = 'https://immat.aviation-civile.gouv.fr/immat/servlet/aeronef_liste.html'
    for lg, v in out['langs'].items():
        f = v['free']
        c.eq([f['link'], f['buttons'], f['why'], f['taking']], [[[dgac, '_blank', 'noopener noreferrer', page[lg]]], [['reg-take', False, pick[lg]], ['reg-choose', False, choose[lg]]], [], False],
             f'{lg}: the page of the publisher (a real link, a new tab), « Prendre le fichier téléchargé », « Choisir le fichier… », in that order, all live', what=f'free {lg}')
        c.eq([[b[1] for b in v['none']['buttons']], v['none']['why']], [[True, True], ['no-launcher']], f'{lg}: no launcher: both greyed, ONE written cause', what=f'none {lg}')
        c.eq([[b[1] for b in v['unknown']['buttons']], v['unknown']['why']], [[True, False], ['unknown-verb']], f'{lg}: a launcher that does not know the job: only the take is greyed, with its written cause', what=f'unknown {lg}')
        c.eq([v['taking']['taking'], v['taking']['buttons'], v['taking']['link']], [True, [], []], f'{lg}: while the job runs the line is replaced by one reading line', what=f'taking {lg}')
    J = {'set': 'registry', 'verb': 'import', 'args': {}}
    for k in ('ok', 'nofile', 'unrecognised', 'toolarge', 'hostile', 'busy', 'offline'):
        c.eq(out[k]['jobs'], [['regen/job', J]], f'{k}: ONE job registry/import with NO argument: no path, no name, nothing of the workstation', what=f'job {k}')
        c.eq([out[k]['taking'], len(out[k]['notes'])], [False, 1], f'{k}: the take is over and ONE notification says the end', what=f'end {k}')
    c.eq([out['ok']['msg']['level'], out['ok']['done'], out['ok']['notes'][0][1]], ['ok', {'at': '2026-12-30'}, 'ok'], 'taken: said in green, the register shows as deposited on the date of the data', what='ok')
    c.ok('40' in out['ok']['msg']['text'] and '689' in out['ok']['msg']['text'], out['ok']['msg'], 'taken: the number of registrations read is said')
    c.ok('export (2).csv' in out['older']['msg']['text'] and out['older']['msg']['level'] == 'ok' and out['older']['msg']['text'].count('2026') >= 2 and out['older']['msg']['text'] != out['ok']['msg']['text'], out['older']['msg'], 'older data replaced the register in place: the success says it, with the name and the two dates (never a refusal)')
    c.ok(out['older']['msg']['text'].startswith(out['ok']['msg']['text'].split('.')[0][:12]) and 'plus anciennes' not in out['ok']['msg']['text'], out['ok']['msg'], 'and an ordinary take says nothing of it')
    c.ok('older than the data it replaced' in out['older_en']['msg']['text'] and 'in place' not in out['older_en']['msg']['text'], out['older_en']['msg'], 'en: the sentence in the language, and it says what was REPLACED (the data are no longer « in place »)')
    # the words, written out (31 Dec 2026, the ergonomist, after the capture): the label of the fold says the date of the DATA (it is the date of the file, not the day of the deposit), the sentence of the replacement says « replaced »
    txt = (c.root / 'modules' / 'data' / 'texts.js').read_text(encoding='utf-8')
    want = ["pillOn: ['données du {d}', 'data of {d}', 'Daten vom {d}', 'datos del {d}']",
            'données du {d1}, plus anciennes que celles qu’il a remplacées ({d2}).',
            'older than the data it replaced ({d2}).', 'älter als die ersetzten Daten ({d2}).', 'más antiguos que los que ha reemplazado ({d2}).']
    c.ok(all(w in txt for w in want) and 'que celles en place' not in txt and 'older than those in place' not in txt, '', 'the label of the fold says « données du … » and the sentence of the replacement says what the data replaced, in the four languages')
    c.eq(['plus anciennes' not in out['newer']['msg']['text'], 'plus anciennes' not in out['badolder']['msg']['text']], [True, True], 'newer data, or a date that is not a date: nothing said', what='no note')
    c.ok('plus anciennes' in out['older']['msg']['text'] and not re.search(r'[\x00-\x1f]', out['dirty']['msg']['text']) and 'export.csv' in out['dirty']['msg']['text'].replace(' ', '') or 'ex port.csv' in out['dirty']['msg']['text'], out['dirty']['msg'], 'a name with control characters is cleaned before it is said')
    c.eq(out['nofile']['msg'], {'level': 'err', 'text': 'Aucun fichier « export.csv » dans Téléchargements.'}, 'no export.csv in Downloads: the sentence of AeroDB, with the name expected', what='no file')
    for lg in ('en', 'de', 'es'):
        c.ok('export.csv' in out['nofile_' + lg]['msg']['text'] and out['nofile_' + lg]['msg']['text'] != out['nofile']['msg']['text'], out['nofile_' + lg]['msg'], f'{lg}: the same sentence in the language')
    c.eq([out['unrecognised']['msg']['level'], out['toolarge']['msg']['level'], out['hostile']['msg']['level'], out['busy']['msg']['level'], out['offline']['msg']['level']], ['err'] * 5, 'every refusal is said in red', what='refusals')
    c.ok(len({out['unrecognised']['msg']['text'], out['toolarge']['msg']['text']}) == 2 and out['hostile']['msg']['text'] == out['unrecognised']['msg']['text'], [out[k]['msg']['text'] for k in ('unrecognised', 'toolarge', 'hostile')], 'a file that is not the register and a file too large are told apart; an answer of another source is a refusal')
    c.eq([[out[k]['jobs'], out[k]['notes'], out[k]['taking']] for k in ('grey', 'nolauncher')], [[[], [], False]] * 2, 'a grey take does nothing: no job, nothing said', what='grey')
    c.eq([out['again']['jobs'], out['again']['notes']], [[], []], 'a take while a take runs starts nothing', what='again')


@case('K3277', 'The launcher, the choice box of the X-Plane folder (tools/xplane_choose.py, route POST /__setup/xplane/choose, capability `choose` of GET /__setup/xplane): the box is opened in a BOUNDED CHILD (-I, -X utf8, the bytecode flags of the suite, a constant script, no input, 300 s), '
      'ONE box at a time (the second request: 409 already-open), the answer is a closed code or the path in `path` only (never in a reason, TimeoutExpired included), the output is decoded strictly (a repaired path is no longer the chosen one: refused), '
      'the capability asks for the COMPILED `_tkinter` and a display, the route refuses the local network and reads nothing in the folder',
      'K', static=True, tags=('launcher', 'security'),
      rule='the user (31 Dec 2026): « pas de bouton, seulement un champ. je veux un bouton de choix » ; the ergonomist: lot A; Securisation: three conditions (child_flags and -X utf8 and strict decoding; _tkinter; no path in a log, trace or error)')
def k3277(c):
    import re
    import subprocess
    import threading
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import state_roots
    import xplane_choose as X
    real_spec, real_run, real_avail, real_script, real_platform = X.importlib.util.find_spec, X.subprocess.run, X.available, X.SCRIPT, X.sys.platform
    seen = []
    try:
        # 1. the capability
        have = {'_tkinter', 'tkinter'}
        X.importlib.util.find_spec = lambda n: object() if n in have else None
        X.sys.platform = 'win32'
        w = X.available()
        why_ok = X.why()
        X.sys.platform = 'linux'
        saved = {k: os.environ.pop(k, None) for k in ('DISPLAY', 'WAYLAND_DISPLAY')}
        try:
            bare = X.available()
            why_bare = X.why()
            os.environ['DISPLAY'] = ':0'
            disp = X.available()
            os.environ.pop('DISPLAY')
            os.environ['WAYLAND_DISPLAY'] = 'wayland-0'
            way = X.available()
            os.environ.pop('WAYLAND_DISPLAY')
        finally:
            for k, v in saved.items():
                if v is not None:
                    os.environ[k] = v
        have.discard('_tkinter')      # the package is there, its compiled module is not
        X.sys.platform = 'win32'
        nocomp = X.available()
        why_nocomp = X.why()
        have.discard('tkinter')
        have.add('_tkinter')
        nopkg = X.available()
        why_nopkg = X.why()
        c.eq([w, bare, disp, way, nocomp, nopkg], [True, False, True, True, False, False], 'choose: the compiled _tkinter AND the package AND a display (Linux: DISPLAY or WAYLAND_DISPLAY; Windows, macOS: yes)', what='available')
        c.eq([why_bare, why_nocomp, why_nopkg, why_ok], ['no-display', 'no-tkinter', 'no-tkinter', None], 'why: the CLOSED cause when the box cannot open (no-tkinter before no-display), None when it can', what='why')
        X.importlib.util.find_spec, X.sys.platform = real_spec, real_platform
        # 2. the child and the answers (a fake subprocess.run: what the box gave)
        X.available = lambda: True

        def fake(out=b'', code=0, exc=None, hold=None):
            def run(args, **kw):
                seen.append((list(args), dict(kw)))
                if hold is not None:
                    hold.wait(10)
                if exc is not None:
                    raise exc
                return subprocess.CompletedProcess(args, code, stdout=out, stderr=None)
            return run
        answers = {}
        for name, kw in {'ok': {'out': 'C:/X-Plane 12'.encode()}, 'accent': {'out': 'C:/Simulateur é'.encode()}, 'cancelled': {'out': b''}, 'timeout': {'exc': subprocess.TimeoutExpired(['secret', 'C:/Users/x/path'], 300)},
                         'oserror': {'exc': OSError('C:/Users/x/secret')}, 'failed': {'out': b'', 'code': 1}, 'badutf8': {'out': b'C:/X\xff'}, 'newline': {'out': b'C:/X\nC:/Y'}, 'nul': {'out': b'C:/X\0'},
                         'big': {'out': b'C:/' + b'a' * 5000}}.items():
            X.subprocess.run = fake(**kw)
            answers[name] = X.run()
        c.eq(answers['ok'], ({'ok': True, 'path': 'C:/X-Plane 12'}, 200), 'the chosen folder is rendered in `path`', what='ok')
        c.eq(answers['accent'][0].get('path'), 'C:/Simulateur é', 'a path with an accent is decoded as UTF-8', what='accent')
        c.eq([answers[k] for k in ('cancelled', 'timeout', 'oserror', 'failed')], [({'ok': False, 'reason': 'cancelled'}, 200), ({'ok': False, 'reason': 'timeout'}, 200), ({'ok': False, 'reason': 'no-dialog'}, 200), ({'ok': False, 'reason': 'no-dialog'}, 200)],
             'closed codes: a cancelled box, a timeout, an interpreter that cannot start, a child that fails', what='codes')
        c.eq([answers[k] for k in ('badutf8', 'newline', 'nul', 'big')], [({'ok': False, 'reason': 'refused'}, 200)] * 4, 'a path that is not strict UTF-8, holds a line break or a NUL, or is over 4 KiB is refused, never repaired', what='strict')
        c.ok(not any(re.search(r'secret|C:/|Users', json.dumps(a)) for k, a in answers.items() if k not in ('ok', 'accent')), answers, 'no path and no text of an error in any other answer, TimeoutExpired included')
        args, kw = seen[0]
        flags = state_roots.child_flags()
        c.eq([args[0] == sys.executable, args[1:4], args[4:4 + len(flags)], args[-2], args[-1] == X.SCRIPT, kw.get('timeout'), kw.get('stdin') == subprocess.DEVNULL, kw.get('check')],
             [True, ['-I', '-X', 'utf8'], flags, '-c', True, 300, True, False], 'the child: -I, -X utf8, the bytecode flags of the suite, a constant script, no input, 300 s', what='child')
        c.ok(not re.search(r'argv|environ|input\(|open\(|os\.|subprocess', X.SCRIPT), X.SCRIPT, 'the script of the child reads nothing: no argument, no environment, no file')
        # 3. ONE box at a time
        hold = threading.Event()
        X.subprocess.run = fake(out=b'C:/X', hold=hold)
        first = []
        th = threading.Thread(target=lambda: first.append(X.run()))
        th.start()
        for _ in range(100):
            if len(seen) > 10:
                break
            threading.Event().wait(0.05)
        second = X.run()
        hold.set()
        th.join(10)
        c.eq([second, first[0][0].get('ok')], [({'ok': False, 'reason': 'already-open'}, 409), True], 'a second request while the box is open is refused (409 already-open), the first goes on; the lock is given back', what='one at a time')
        c.eq(X.run()[1], 200, 'the box can be asked again after the first has answered', what='again')
        # 4. a REAL child, without Tk: the flags and the strict reading work with the real interpreter
        X.subprocess.run, X.SCRIPT = real_run, "import sys\nsys.stdout.buffer.write('C:/Simulateur é'.encode('utf-8'))\n"
        c.eq(X.run(), ({'ok': True, 'path': 'C:/Simulateur é'}, 200), 'a real child started with these flags gives its line back', what='real child')
    finally:
        X.importlib.util.find_spec, X.subprocess.run, X.available, X.SCRIPT, X.sys.platform = real_spec, real_run, real_avail, real_script, real_platform
    # 5. the route
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    m = re.search(r"@route\('POST', '/__setup/xplane/choose', public='poste'\)\n    def _post_xplane_choose\(self, path, body\):\n(.*?)\n\n", src, re.S)
    c.ok(m is not None, 'route', 'the route exists, of this workstation only (public=poste)')
    body = m.group(1) if m else ''
    c.eq([body.count('self._lan()'), "403" in body, 'xplane_choose.run()' in body, 'body' in re.sub(r'#.*', '', body.split('\n', 1)[1] if '\n' in body else '')], [1, True, True, False], 'the handler refuses the local network and never reads the body', what='route')
    c.ok("'choose': xplane_choose.why() is None, 'chooseWhy': xplane_choose.why() or ''" in src, 'get', 'GET /__setup/xplane says `choose` and the closed cause `chooseWhy` (empty when the box can open)')
    c.ok('xplane_choose.py' in (c.root / 'tools' / 'publish_dist.py').read_text(encoding='utf-8'), 'dist', 'the module is delivered with the suite')


@case('K3278', 'Données › X-Plane card, the button « Choisir le dossier… » (modules/data/xplane.js xplaneChoose): drawn ONLY when the launcher says it can open the box (`choose`), greyed with ONE line while the box is open (« La fenêtre de choix est ouverte sur ce poste… »), '
      'choosing is saving (the folder given goes through the same gesture as « Enregistrer », the field shows it), a box cancelled, closed by the delay or already open says nothing and changes nothing, a refusal says the closed sentence; the four languages',
      'K', static=True, tags=('launcher', 'data'),
      rule='the user (31 Dec 2026): « pas de bouton, seulement un champ. je veux un bouton de choix, comme partout ailleurs » ; the ergonomist: choosing is saving, no button without the box, one line while it is open')
def k3278(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const ST = await import('./modules/data/state.js');
const XP = await import('./modules/data/xplane.js');
const { TX } = await import('./modules/data/texts.js');
const { xplaneOf } = await import('./modules/data/model_setstate.js');
const L = ['fr', 'en', 'de', 'es'];
const out = { langs: {}, runs: {} };
let calls, notes, boxAnswer, input;
const mkS = (choose, lang = 'fr', choosing = false, why = null) => ({
  ctx: { launcher: { call: async (route, body) => { calls.push([route, body]); return route === 'xplane/choose' ? boxAnswer : { ok: true, configured: true, state: 'ok' }; }, job: async () => null },
    level: 3, lang: () => lang, t: (row, v) => (Array.isArray(row) ? (row.length === 1 ? row[0] : row[L.indexOf(lang)]) : String(row)).replace(/\{(\w+)\}/g, (m, k) => v ? (v[k] ?? '') : m), notify: (t, k) => notes.push([t, k]) },
  known: [], certified: false, certSources: [], pub: {},
  body: { querySelector: sel => sel === '[data-xplane-path]' ? input : null, querySelectorAll: () => [] },
  xp: { state: 'ready', data: { configured: false, state: null, cycle: '', zones: null, path: '', output: null, outputRoot: false, custom: null, resources: null, choose, chooseWhy: why }, dirty: false, reading: false, sending: false, choosing, typed: null, build: { state: 'idle', cycle: '', segs: 0, reason: '' } }
});
const buttons = html => [...html.matchAll(/<button[^>]*data-act="(xplane-[a-z]+)"([^>]*)>([^<]*)</g)].map(m => [m[1], / disabled/.test(m[2]), m[3]]);
const whyOf = html => [...html.matchAll(/data-xplane-choose-why="([^"]*)"[^>]*>([^<]*)</g)].map(m => [m[1], m[2]]);
// 1. the parse of the launcher answer: only `true` counts
out.parse = [xplaneOf({ ok: true, choose: true }).choose, xplaneOf({ ok: true, choose: 'yes' }).choose, xplaneOf({ ok: true }).choose];
out.parseWhy = ['no-tkinter', 'no-display', 'x', 7, null, undefined, '__proto__'].map(w => xplaneOf({ ok: true, choose: false, chooseWhy: w }).chooseWhy);
// 2. the drawing, the four languages
for (const lang of L) {
  ST.setState(mkS(true, lang)); const on = XP.xplaneRowHtml(false);
  ST.setState(mkS(false, lang)); const off = XP.xplaneRowHtml(false);
  ST.setState(mkS(true, lang, true)); const open = XP.xplaneRowHtml(false);
  const grey = {};
  for (const w of ['no-tkinter', 'no-display']) { ST.setState(mkS(false, lang, false, w)); const h = XP.xplaneRowHtml(false); grey[w] = { buttons: buttons(h), why: whyOf(h), described: /aria-describedby="xplane-choose-why"/.test(h) && /id="xplane-choose-why"/.test(h) }; }
  ST.setState(mkS(true, lang, false, 'no-tkinter')); const both = whyOf(XP.xplaneRowHtml(false));
  out.langs[lang] = { grey, both, on: buttons(on), off: buttons(off), open: buttons(open), line: /data-xplane-choosing/.test(on), lineOpen: (/data-xplane-choosing[^>]*>([^<]*)</.exec(open) || [])[1] || '' };
}
// 3. the gesture
const run = async (name, answer, choose = true) => {
  calls = []; notes = []; boxAnswer = answer; input = { value: '' };
  const s = mkS(choose); ST.setState(s);
  await XP.xplaneChoose();
  out.runs[name] = { calls: calls.map(([r, b]) => [r, b]), notes: notes.length, choosing: s.xp.choosing, typed: s.xp.typed, value: input.value };
};
await run('chosen', { ok: true, path: 'C:/X-Plane 12' });
await run('cancelled', { ok: false, reason: 'cancelled' });
await run('timeout', { ok: false, reason: 'timeout' });
await run('already', { ok: false, reason: 'already-open' });
await run('nodialog', { ok: false, reason: 'no-dialog' });
await run('refused', { ok: false, reason: 'refused' });
await run('offline', null);
await run('hostile', { ok: true, path: 12 });
await run('liar', { ok: false, reason: 'refused', path: 'C:/X' });
await run('no box', { ok: true, path: 'C:/X' }, false);
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(c.root), capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.ok(r.returncode == 0 and r.stdout.strip() != '', r.stderr[-700:], 'the page code runs in node')
    out = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq(out['parse'], [True, False, False], 'the capability is read as a boolean only: `true`, nothing else', what='parse')
    c.eq(out['parseWhy'], ['no-tkinter', 'no-display', None, None, None, None, None], 'the cause is one of the two closed codes, nothing else', what='parse why')
    label = {'fr': 'Choisir le dossier…', 'en': 'Choose the folder…', 'de': 'Ordner wählen…', 'es': 'Elegir la carpeta…'}
    line = {'fr': 'La fenêtre de choix est ouverte sur ce poste ; elle peut être derrière le navigateur.', 'en': 'The choice window is open on this workstation; it may be behind the browser.',
            'de': 'Das Auswahlfenster ist auf diesem Rechner geöffnet; es kann hinter dem Browser liegen.', 'es': 'La ventana de elección está abierta en este equipo; puede estar detrás del navegador.'}
    for lg, v in out['langs'].items():
        c.eq([v['on'][0], [b[0] for b in v['off']], v['open'][0], v['line'], v['lineOpen']], [['xplane-choose', False, label[lg]], ['xplane-save'], ['xplane-choose', True, label[lg]], False, line[lg]],
             f'{lg}: the button before « Enregistrer » when the launcher can open the box, none when it cannot, greyed with its ONE line while the box is open', what=f'draw {lg}')
    cause = {'no-tkinter': {'fr': 'Fenêtre de choix indisponible : le Python de ce poste n’a pas son module de fenêtres. Écrivez le chemin dans le champ.', 'en': 'Choose window unavailable: the Python on this computer lacks its window module. Type the path in the field.',
                            'de': 'Auswahlfenster nicht verfügbar: Dem Python auf diesem Rechner fehlt das Fenstermodul. Schreiben Sie den Pfad ins Feld.', 'es': 'Ventana de elección no disponible: al Python de este equipo le falta su módulo de ventanas. Escriba la ruta en el campo.'},
             'no-display': {'fr': 'Fenêtre de choix indisponible : ce poste n’a pas d’écran. Écrivez le chemin dans le champ.', 'en': 'Choose window unavailable: this computer has no screen. Type the path in the field.',
                            'de': 'Auswahlfenster nicht verfügbar: Dieser Rechner hat keinen Bildschirm. Schreiben Sie den Pfad ins Feld.', 'es': 'Ventana de elección no disponible: este equipo no tiene pantalla. Escriba la ruta en el campo.'}}
    for lg, v in out['langs'].items():
        for w, g in v['grey'].items():
            c.eq([g['buttons'][0], g['why'], g['described']], [['xplane-choose', True, label[lg]], [[w, cause[w][lg]]], True],
                 f'{lg} {w}: the button is drawn GREYED (never a click without effect) with its written cause, the field and « Enregistrer » stay', what=f'grey {lg} {w}')
            c.eq([b[0] for b in g['buttons']], ['xplane-choose', 'xplane-save'], f'{lg} {w}: « Enregistrer » is still there', what=f'save {lg} {w}')
        c.eq(v['both'], [], f'{lg}: a launcher that CAN open the box says no cause', what=f'no cause {lg}')
        c.ok(all('tkinter' not in cause[w][lg] for w in cause), '', f'{lg}: the name of the module is for the manual, never under the button')
    R = out['runs']
    c.eq(R['chosen']['calls'][0:2], [['xplane/choose', {}], ['xplane', {'path': 'C:/X-Plane 12'}]], 'a folder chosen goes through the gesture of « Enregistrer » (POST xplane { path }): choosing is saving', what='chosen')
    c.eq([R['chosen']['choosing'], R['chosen']['notes']], [False, 0], 'the box is closed again, nothing is said', what='chosen end')
    for k in ('cancelled', 'timeout', 'already'):
        c.eq([R[k]['calls'], R[k]['notes'], R[k]['choosing'], R[k]['typed'], R[k]['value']], [[['xplane/choose', {}]], 0, False, None, ''], f'{k}: nothing is said, nothing is sent, the field is not changed', what=k)
    for k in ('nodialog', 'refused', 'offline', 'hostile', 'liar'):
        c.eq([R[k]['calls'], R[k]['notes'], R[k]['choosing']], [[['xplane/choose', {}]], 1, False], f'{k}: ONE closed sentence, nothing is sent', what=k)
    c.eq([R['no box']['calls'], R['no box']['notes']], [[], 0], 'a launcher that cannot open the box: the gesture does nothing', what='no box')


@case('K3202', 'The folder of the data follows the form of the suite (tools/data_root.py asks tools/state_roots.py): the ZIP form is `<suite>/data` byte for byte, the installed form (marker installed.txt) is `data` of the folder of '
      'the user, `--data` goes before the marker (the marker is not even read), and `is_default` is true for the folder the function gives and false for any other',
      'K', tags=('launcher',), static=True,
      rule='SOG-0978; Optimisation: « the override --data passes before everything », the marker is an untrusted input. Red before: data_root composed `<root>/data` alone')
def k3202(c):
    import importlib
    import os
    import shutil
    import sys as _sys
    import tempfile
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    dr = importlib.import_module('data_root')
    tmp = tempfile.mkdtemp(prefix='k3202_')
    try:
        root = os.path.join(tmp, 'suite')
        os.makedirs(root)
        env = {'LOCALAPPDATA': os.path.join(tmp, 'L'), 'HOME': os.path.join(tmp, 'H'), 'USERPROFILE': os.path.join(tmp, 'H')}
        kept = {'win32': os.path.join(tmp, 'L', 'sog-suite'), 'darwin': os.path.join(tmp, 'H', 'Library', 'Application Support', 'sog-suite')}.get(
            _sys.platform, os.path.join(tmp, 'H', '.local', 'share', 'sog-suite'))
        with mock.patch.dict(os.environ, env), mock.patch.dict(os.environ, {'XDG_DATA_HOME': ''}):
            c.eq(dr.default(root), os.path.join(root, 'data'), 'ZIP form: `<suite>/data`, as before', what='zip')
            c.eq(dr.resolve(root), os.path.join(root, 'data'), 'resolve without override is the default', what='resolve zip')
            open(os.path.join(root, 'installed.txt'), 'wb').write(b'deb\n')
            c.eq(dr.default(root), os.path.join(kept, 'data'), 'installed form: `data` of the folder of the user', what='installed')
            c.ok(dr.is_default(root, os.path.join(kept, 'data')), '', 'is_default is true for that folder', what='is_default')
            c.ok(not dr.is_default(root, os.path.join(root, 'data')), '', 'and false for `<suite>/data`, which an installed suite no longer uses', what='not default')
            c.eq(dr.resolve(root, os.path.join(tmp, 'copy')), os.path.abspath(os.path.join(tmp, 'copy')), 'the override --data goes before the marker', what='override')
            open(os.path.join(root, 'installed.txt'), 'wb').write(b'nonsense')
            c.eq(dr.resolve(root, os.path.join(tmp, 'copy')), os.path.abspath(os.path.join(tmp, 'copy')), 'with an override the marker is not even read (a bad marker changes nothing)', what='override bad marker')
            try:
                dr.default(root)
                got = 'no refusal'
            except Exception as x:
                got = getattr(x, 'code', type(x).__name__)
            c.eq(got, 'mark', 'without an override a bad marker is refused (closed), never the ZIP form', what='bad marker')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3205', 'An INSTALLED suite serves its data: the server maps `/data/…` to the folder of the user when that folder is not the data/ inside the suite (tools/launch.py translate_path, data_root.is_in_suite), and does not map it '
      'when it is (the ZIP form: the server finds it under the suite by itself); the mark of the installation is written in the folder of the user and never in the read-only suite',
      'K', tags=('launcher',), static=True,
      rule='Sécurisation 25 Dec 2026 (reading of B): translate_path asked « DATA is not the default », false once the default is the folder of the user: no page would have read any data. Red before')
def k3205(c):
    import importlib
    import os
    import shutil
    import sys as _sys
    import tempfile
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    dr = importlib.import_module('data_root')
    im = importlib.import_module('instance_mark')
    tmp = tempfile.mkdtemp(prefix='k3205_')
    try:
        suite = os.path.join(tmp, 'suite')
        env = {'LOCALAPPDATA': os.path.join(tmp, 'L'), 'HOME': os.path.join(tmp, 'H'), 'USERPROFILE': os.path.join(tmp, 'H'), 'XDG_DATA_HOME': ''}
        kept = {'win32': os.path.join(tmp, 'L', 'sog-suite'), 'darwin': os.path.join(tmp, 'H', 'Library', 'Application Support', 'sog-suite')}.get(
            _sys.platform, os.path.join(tmp, 'H', '.local', 'share', 'sog-suite'))
        mine = os.path.join(kept, 'data')
        os.makedirs(suite)
        os.makedirs(mine)
        open(os.path.join(suite, 'installed.txt'), 'wb').write(b'deb\n')      # the suite IS installed: the default folder of the data is the one of the user
        stub = object.__new__(L.Setup)
        stub.directory = suite
        with mock.patch.dict(os.environ, env), mock.patch.object(L, 'ROOT', suite), mock.patch.object(L, 'DATA', mine):
            c.ok(dr.is_default(suite, mine), mine, 'the folder of the user IS the default of an installed suite (the old test of translate_path was « not the default »)', what='default')
            c.eq(L.Setup.translate_path(stub, '/data/sia/x.json?v=1'), os.path.join(mine, 'sia', 'x.json'), 'installed: /data/… is the folder of the user', what='installed')
            c.eq(L.Setup.translate_path(stub, '/data/../../etc/x'), mine, 'a path that climbs out is brought back to the data folder', what='climb')
        with mock.patch.object(L, 'ROOT', suite), mock.patch.object(L, 'DATA', os.path.join(suite, 'data')):
            c.eq(L.Setup.translate_path(stub, '/data/sia/x.json'), os.path.join(suite, 'data', 'sia', 'x.json'), 'ZIP form: the server finds it under the suite, as before', what='zip')
        c.ok(dr.is_in_suite(suite, os.path.join(suite, 'data')) and not dr.is_in_suite(suite, mine), '', 'is_in_suite: the literal data/ of the suite and nothing else', what='is_in_suite')
        c.eq(im.dirs(suite, mine)[0], mine, 'installed: the mark goes to the folder of the user, never to the suite folder (read-only)', what='mark installed')
        c.ok(suite in im.dirs(suite, os.path.join(suite, 'data')), im.dirs(suite, os.path.join(suite, 'data'))[:1], 'ZIP form: the suite folder still carries it', what='mark zip')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3207', 'ONE writer of the secrets (tools/state_roots.py write_secret, SOG-0978): the file is made through a temporary one in the same folder with the rights 0600 from the start, flushed, then put in place; the old content survives a failure and no '
      'temporary file is left; a link or a folder in place of the file is refused; and every write under the folder of the secrets in tools/launch.py goes through it (a write of its own is refused, as K2570 does for the data)',
      'K', tags=('launcher',), static=True,
      rule='Sécurisation 25 Dec 2026: no instant at 0644 (never write then chmod), the old content is never lost before the new one is complete, a case lists ALL the writers of SECRETS. Red before: no such function, _write_json made the file with the default rights')
def k3207(c):
    import ast
    import importlib
    import os
    import shutil
    import stat
    import sys as _sys
    import tempfile
    _sys.path.insert(0, str(c.root / 'tools'))
    sr = importlib.import_module('state_roots')
    tmp = tempfile.mkdtemp(prefix='k3207_')
    try:
        folder = os.path.join(tmp, 'secrets')
        target = os.path.join(folder, 'ead.json')
        sr.write_secret(target, b'{"a": 1}')
        c.eq(open(target, 'rb').read(), b'{"a": 1}', 'the content is written (the folder is made)', what='content')
        c.eq(sorted(os.listdir(folder)), ['ead.json'], 'no temporary file is left', what='no temp')
        if os.name == 'posix':
            c.eq(stat.S_IMODE(os.stat(target).st_mode), 0o600, 'the file is 0600', what='file mode')
            c.eq(stat.S_IMODE(os.stat(folder).st_mode), 0o700, 'the folder made is 0700', what='folder mode')
        seen = []

        def spy(src, dst):
            seen.append((os.path.dirname(src) == os.path.dirname(dst), os.path.basename(src) != os.path.basename(dst), open(src, 'rb').read(), os.stat(src).st_mode & 0o077 if os.name == 'posix' else 0))
            os.replace(src, dst)
        sr.write_secret(target, b'{"a": 2}', replace=spy)
        c.eq(seen, [(True, True, b'{"a": 2}', 0)], 'the temporary file is in the same folder, complete, and private BEFORE it replaces the old one', what='temp before replace')

        def broken(src, dst):
            raise PermissionError('busy')
        try:
            sr.write_secret(target, b'{"a": 3}', replace=broken)
            got = 'written'
        except OSError:
            got = 'OSError'
        c.eq((got, open(target, 'rb').read(), sorted(os.listdir(folder))), ('OSError', b'{"a": 2}', ['ead.json']), 'a failed replacement keeps the old content and leaves no temporary file', what='failure')
        os.mkdir(os.path.join(folder, 'as_folder.json'))
        try:
            sr.write_secret(os.path.join(folder, 'as_folder.json'), b'{}')
            got = 'written'
        except sr.StateRefused as refused:
            got = refused.code
        c.eq(got, 'io', 'a folder in place of the file is refused', what='folder')
        try:
            os.symlink(target, os.path.join(folder, 'link.json'))
            linked = True
        except (OSError, NotImplementedError):
            linked = False       # no link right here (Windows without the privilege): stubbed below
        if linked:
            try:
                sr.write_secret(os.path.join(folder, 'link.json'), b'{}')
                got = 'written'
            except sr.StateRefused as refused:
                got = refused.code
            c.eq((got, open(target, 'rb').read()), ('link', b'{"a": 2}'), 'a link in place of the file is refused and its target is untouched', what='link')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # every writer of the secrets in launch.py goes through it
    tree = ast.parse((c.root / 'tools' / 'launch.py').read_text(encoding='utf-8'))
    plain, secret = [], []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ('_write_json', '_write_secret') and n.args:
            (plain if n.func.id == '_write_json' else secret).append(ast.unparse(n.args[0]))
    c.eq(plain, ['nosim_dirs.state(LNMPERF_STATE)'], 'the only plain JSON write left is the setting of the folder of the .lnmperf sheets (not a secret): nothing under SECRETS is written by _write_json', what='plain writers')
    c.eq(sorted(secret), ['SITES_FILE', 'SITES_FILE', 'path'], 'the writers of the secrets folder: the secrets themselves and the sites file', what='secret writers')
    others = [p.relative_to(c.root).as_posix() for p in sorted((c.root / 'tools').rglob('*.py')) if p.name not in ('launch.py', 'state_roots.py')
              and 'state_roots.secrets(' in p.read_text(encoding='utf-8', errors='replace')]
    c.eq(others, [], 'no other file composes the folder of the secrets', what='composers')


@case('K3208', 'The suite already running is THE ONE of this folder of state (SOG-0979, Sécurisation 25 Dec 2026): the server publishes a stable identity of its folder of state (header X-SOG-State, 16 hexadecimals of a hash of the real path, never the path); '
      'two users of one computer (two keep folders) have two identities and so two ports, the same folder the same one; ours() is true only for the same identity; a server that publishes none is accepted in the ZIP form and foreign in the installed one',
      'K', tags=('launcher',), static=True,
      rule='Sécurisation 25 Dec 2026: a Linux package is installed for the machine and the state is per user, the port is common: the click of account B must not open the suite of account A. The token .defa_instance is drawn at each start, it cannot be compared. Red before: ours() asked only for REPOSITORY_TREE')
def k3208(c):
    import http.server
    import importlib
    import os
    import shutil
    import sys as _sys
    import tempfile
    import threading
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    sr = importlib.import_module('state_roots')
    L = importlib.import_module('launch')
    tmp = tempfile.mkdtemp(prefix='k3208_')
    try:
        suite = os.path.join(tmp, 'suite')
        os.makedirs(suite)
        open(os.path.join(suite, 'installed.txt'), 'wb').write(b'deb\n')

        def env_of(user):
            home = os.path.join(tmp, user)
            return {'LOCALAPPDATA': home, 'HOME': home, 'USERPROFILE': home, 'XDG_DATA_HOME': os.path.join(home, 'share')}
        a, a2, b = (sr.identity(suite, env_of(u)) for u in ('alice', 'alice', 'bob'))
        c.ok(a == a2 and a != b and len(a) == 16 and all(ch in '0123456789abcdef' for ch in a), (a, a2, b), 'the same folder of state, the same identity; two users, two; 16 lowercase hexadecimals', what='identity')
        c.ok(tmp not in a and 'alice' not in a, a, 'the identity carries no path', what='no path')
        zip_a = sr.identity(os.path.join(tmp, 'zip1'), env_of('alice'))
        c.ok(zip_a != sr.identity(os.path.join(tmp, 'zip2'), env_of('alice')), zip_a, 'ZIP form: two suite folders, two identities', what='zip')

        class Serve(http.server.BaseHTTPRequestHandler):
            header = None

            def do_GET(self):
                self.send_response(200)
                if Serve.header is not None:
                    self.send_header('X-SOG-State', Serve.header)
                self.end_headers()
                self.wfile.write(b'REPOSITORY_TREE')

            def log_message(self, *x):
                pass
        srv = http.server.HTTPServer(('127.0.0.1', 0), Serve)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        port = srv.server_address[1]
        try:
            with mock.patch.object(L, 'STATE_ID', 'aaaaaaaaaaaaaaaa'):
                for form, header, want in (('installed', 'aaaaaaaaaaaaaaaa', True), ('installed', 'bbbbbbbbbbbbbbbb', False), ('installed', None, False)):
                    Serve.header = header
                    with mock.patch.object(L, 'ROOT', suite):
                        c.eq(L.ours(port), want, f'{form}: a server that publishes {header} is {"ours" if want else "not ours"}', what=f'{form} {header}')
                Serve.header = None
                with mock.patch.object(L, 'ROOT', os.path.join(tmp, 'zip1')):
                    c.eq(L.ours(port), True, 'ZIP form: a server of an older launcher, which publishes nothing, is accepted as before', what='zip older')
                Serve.header = 'bbbbbbbbbbbbbbbb'
                with mock.patch.object(L, 'ROOT', os.path.join(tmp, 'zip1')):
                    c.eq(L.ours(port), False, 'ZIP form: another folder of state is not ours either', what='zip other')
        finally:
            srv.shutdown()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    gate = "if not self._relay() and not self._lan():"
    at = src.index("self.send_header('X-SOG-State', STATE_ID)")
    c.ok(src.count("self.send_header('X-SOG-State', STATE_ID)") == 1 and src.rfind(gate, 0, at) != -1 and at - src.rfind(gate, 0, at) < 400, '', 'end_headers sets the identity only behind « not the relay and not the local network »: the server of the interface alone publishes it', what='header')


@case('K3209', 'The card « Dossiers » gives the NAME of each folder (SOG-0981, the ergonomist 25 Dec 2026): `folders()` rows carry `name`, the last element of the folder (the root of a drive as it is, nothing for an unknown folder), never a separator, '
      'so the screen shows a name and « Ouvrir » shows the folder in the explorer; `id` and `exists` are unchanged and `path` stays in the answer until the settings screen stops reading it',
      'K', tags=('launcher',), static=True,
      rule='the ergonomist 25 Dec 2026 (b): one rule for the ZIP and the installed form, the name and « Ouvrir », never a path on the screen. Red before: no `name` in the rows')
def k3209(c):
    import importlib
    import os
    import sys as _sys
    _sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    dc = importlib.import_module('data_carry')
    c.eq((dc.folder_name(''), dc.folder_name(os.path.join('x', 'Documents')), dc.folder_name(os.path.join('x', 'Documents') + os.sep), dc.folder_name(os.path.join(os.sep, 'a', 'sog-suite', 'data'))),
         ('', 'Documents', 'Documents', 'data'), 'the last element, with or without a trailing separator; nothing for an unknown folder', what='folder_name')
    if os.name == 'nt':
        c.eq(dc.folder_name('C:\\'), 'C:', 'the root of a drive is its letter', what='drive')
    rows = L.folders()
    c.eq([r['id'] for r in rows], list(L.FOLDER_IDS), 'one row per known folder, in order', what='ids')
    c.ok(all(set(r) >= {'id', 'name', 'path', 'exists', 'from'} for r in rows), [sorted(r) for r in rows][:1], 'each row carries id, name, path, exists, from', what='keys')
    c.ok(all(r['name'] == dc.folder_name(r['path']) and '/' not in r['name'] and '\\' not in r['name'] for r in rows), [r['name'] for r in rows], 'the name is the last element of the path and carries no separator', what='names')


@case('K3210', 'Taking over the data of an old installation, the disk route (tools/data_carry.py, SOG-0978): the old folder is never modified; what is copied is a plain data file (never a link, `.git`, a program, a page, a script off the data format, the mark of the launcher, '
      'a name the destination refuses); a ceiling reached or a file left aside is SAID by code and name, never a path; the free space is checked before the first file; a failure, a cancel or a lack of room leaves the destination as it was and no temporary folder; '
      'a file already there is never replaced; the secrets are a gesture of their own, by name, in the known shape only',
      'K', tags=('launcher',), static=True,
      rule='the ergonomist 25 Dec 2026: « source locale avant téléchargement », caps sized so that a real data/ passes whole, no silent cut, nothing half-done, the old installation never modified, secrets in a separate gesture. Red before: no such module')
def k3210(c):
    import hashlib
    import importlib
    import json
    import os
    import shutil
    import sys as _sys
    import tempfile
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    dc = importlib.import_module('data_carry')
    tmp = tempfile.mkdtemp(prefix='k3210_')

    def put(base, rel, data=b'x'):
        path = os.path.join(base, *rel.split('/'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'wb').write(data if isinstance(data, bytes) else data.encode('utf-8'))
        return path

    def tree(base):
        out = {}
        for folder, dirs, names in os.walk(base):
            for n in names + dirs:
                p = os.path.join(folder, n)
                out[os.path.relpath(p, base)] = hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.isfile(p) else 'dir'
        return out
    try:
        old = os.path.join(tmp, 'old')
        put(old, 'tools/launch.py', b'# the old launcher')
        put(old, 'data/sia/base.json', b'{"a": 1}')
        put(old, 'data/compiled/aero.bin.gz', b'\x1f\x8bcompiled' * 50)
        put(old, 'data/data_tree.js', 'window.DATA_TREE = {};\n')
        put(old, 'data/evil.js', 'alert(1)\n')
        put(old, 'data/.git/config', b'[core]')
        put(old, 'data/run.exe', b'MZ')
        put(old, 'data/blob.dat', b'MZ\x90\x00')
        put(old, 'data/hook', b'#!/bin/sh\n')
        put(old, 'data/page.html', b'<script>1</script>')
        put(old, 'data/drawing.svg', b'<svg/>')
        put(old, 'data/page.xht', b'<html/>')
        put(old, 'data/mod.mjs', b'export {}')
        put(old, 'data/m.wasm', b'\x00asm')
        put(old, 'data/.defa_instance', b'token\n')
        put(old, 'data/NUL.txt', b'x') if os.name != 'nt' else None
        put(old, 'data/big.json', b'0' * 5000)
        linked = False
        try:
            os.symlink(os.path.join(old, 'tools', 'launch.py'), os.path.join(old, 'data', 'link.json'))
            linked = True
        except (OSError, NotImplementedError):
            pass
        before = tree(old)
        c.ok(dc.looks_like_suite(old) and not dc.looks_like_suite(os.path.join(old, 'data')), '', 'an installation is a folder with tools/launch.py and data/', what='looks like')
        p = dc.plan(old, {'file': 4000})
        names = sorted(f[0] for f in p['files'])
        c.eq(names, ['compiled/aero.bin.gz', 'data_tree.js', 'sia/base.json'], 'a plain data file is taken: data, compiled bases, a script of the data format', what='files')
        why = {s['name']: s['why'] for s in p['skipped']}
        want = {'.git': 'git', 'run.exe': 'program', 'blob.dat': 'program', 'hook': 'type', 'page.html': 'page', 'drawing.svg': 'page', 'page.xht': 'page', 'mod.mjs': 'page', 'm.wasm': 'page', 'evil.js': 'script', 'big.json': 'size'}
        if os.name != 'nt':
            want['NUL.txt'] = 'name'
        if linked:
            want['link.json'] = 'link'
        c.eq(why, want, 'what is left aside is said by name and by closed code: nothing is cut in silence', what='skipped')
        c.ok('.defa_instance' not in why and p['partial'] and p['skipped_n'] == len(want), (p['partial'], p['skipped_n']), 'the mark of the launcher is not data (not said); a ceiling reached is « partial »', what='partial')
        c.ok(all(os.sep not in s['name'] and '/' not in s['name'] for s in p['skipped']), '', 'a name, never a path', what='no path')
        c.eq(dc.plan(os.path.join(old, 'data')), {'ok': False, 'code': 'folder'}, 'a folder that is not an installation is refused', what='not a suite')
        # the copy
        dest = os.path.join(tmp, 'new', 'data')
        progress = {}
        r = dc.carry(old, dest, {'file': 4000}, progress=progress, clock=lambda f: 'T')
        c.ok(r['ok'] and r['copied'] == 3 and r['partial'] and r['present'] == 0, {k: r[k] for k in ('ok', 'copied', 'partial', 'present')}, 'the copy is made and says it is partial', what='carried')
        c.eq(sorted(tree(dest)), sorted(['sia', os.path.join('sia', 'base.json'), 'compiled', os.path.join('compiled', 'aero.bin.gz'), 'data_tree.js']), 'the destination holds what the plan said', what='dest')
        c.eq(tree(old), before, 'the old installation is not modified (every file, every folder, byte for byte)', what='old untouched')
        c.eq(sorted(os.listdir(os.path.join(tmp, 'new'))), ['data'], 'no temporary folder is left', what='no stage')
        c.eq((progress['state'], progress['files_done'], progress['files_total']), ('done', 3, 3), 'the progress says what was done', what='progress')
        c.eq(int(os.stat(os.path.join(dest, 'sia', 'base.json')).st_mtime), int(os.stat(os.path.join(old, 'data', 'sia', 'base.json')).st_mtime), 'a copied file keeps its date', what='mtime')
        if os.name == 'posix':
            c.eq(os.stat(os.path.join(dest, 'sia', 'base.json')).st_mode & 0o111, 0, 'a copied file has no execution right', what='no exec')
        # C1: a file that is not the one the plan saw is never copied
        real_plan = dc.plan
        victim = os.path.join(old, 'data', 'sia', 'base.json')

        def swapped(o, caps=None):
            result = real_plan(o, caps)
            open(victim, 'ab').write(b' ')      # grew between the plan and the copy
            return result
        trap = os.path.join(tmp, 'c1', 'data')
        with mock.patch.object(dc, 'plan', swapped):
            c.eq(dc.carry(old, trap, {'file': 4000})['code'], 'io', 'C1: a file that changed size between the plan and the copy fails the copy', what='c1 size')
        open(victim, 'wb').write(b'{"a": 1}')      # back to what it was
        c.ok(not os.path.exists(trap) and os.listdir(os.path.join(tmp, 'c1')) == [], '', 'C1: nothing is left', what='c1 clean')
        try:
            dc._copy_one(victim, os.path.join(tmp, 'c1', 'x'), 8, (1, 10 ** 9), os.path.join(old, 'data'), dc.CAPS, {}, lambda: False)
            got = 'copied'
        except OSError:
            got = 'refused'
        c.eq(got, 'refused' if os.stat(victim).st_ino else 'copied', 'C1: another identity (device, inode) than the plan saw is refused where the system gives one', what='c1 identity')
        # C1b (Sécurisation): the plan itself carries the REAL identity (scandir gives (0, 0) on Windows), and a file replaced by ANOTHER of the SAME size between the plan and the copy is refused, on the real file system
        c.ok(all(ident[1] for rel, size, ident in dc.plan(old)['files']) if os.stat(victim).st_ino else True, '', 'C1b: every file of the plan carries its real inode where the system gives one', what='c1b plan')
        other = os.path.join(old, 'data', 'sia', 'other.tmp')

        def replaced(o, caps=None):
            result = real_plan(o, caps)
            with open(other, 'wb') as f:
                f.write(b'{"a": 2}')      # same size as the victim, another file
            os.replace(other, victim)
            return result
        trap2 = os.path.join(tmp, 'c1b', 'data')
        os.makedirs(os.path.dirname(trap2))
        with mock.patch.object(dc, 'plan', replaced):
            out = dc.carry(old, trap2, {'file': 4000})
        c.ok(out.get('code') == 'io' and not os.path.exists(trap2) and os.listdir(os.path.dirname(trap2)) == [], out.get('code'), 'C1b: a file replaced by another of the same size between the plan and the copy is refused (io), nothing is left', what='c1b replaced')
        open(victim, 'wb').write(b'{"a": 1}')
        # C2: no type that a browser runs is ever copied (the whole table of mimetypes), and an unknown type is not data
        import mimetypes
        runs = sorted(ext for ext, kind in mimetypes.types_map.items() if any(t in kind.lower() for t in ('html', 'xhtml', 'svg', '/xml', '+xml', 'xsl', 'javascript', 'ecmascript', 'wasm')) and ext != '.js')
        leaks = [ext for ext in runs if ext in dc.DATA_EXT]
        c.eq(leaks, [], 'C2: every suffix of the table of types that a browser runs is refused by the copy (.js only through the control of the data format)', what='c2 mimetypes')
        c.ok(all(e not in dc.DATA_EXT for e in ('.xht', '.mjs', '.cjs', '.wasm', '.hta', '.html', '.svg', '.xml', '.exe')) and '.json' in dc.DATA_EXT, '', 'C2: the list of what is data is closed and holds no page, script or program', what='c2 list')
        # C3: nothing is deleted when the destination is not empty any more
        racy = os.path.join(tmp, 'c3', 'data')
        os.makedirs(racy)
        put(racy, 'mine.json', b'{"mine": true}')
        with mock.patch.object(dc, '_empty', lambda folder: True):      # the test said « empty », then the launcher wrote
            r4 = dc.carry(old, racy, {'file': 4000}, clock=lambda f: 'T')
        c.ok(r4['ok'] and json.load(open(os.path.join(racy, 'mine.json'))) == {'mine': True} and os.path.isfile(os.path.join(racy, 'sia', 'base.json')), r4['code'], 'C3: a file written between the test and the placing is kept, the rest is merged, nothing is deleted', what='c3')
        # a destination that already has files: none replaced
        put(os.path.join(tmp, 'new'), 'data/sia/base.json', b'{"mine": true}')
        r2 = dc.carry(old, dest, {'file': 4000}, clock=lambda f: 'T')
        c.ok(r2['ok'] and r2['present'] == 3 and r2['copied'] == 0 and json.load(open(os.path.join(dest, 'sia', 'base.json'))) == {'mine': True}, {k: r2[k] for k in ('ok', 'copied', 'present')}, 'a file already there is never replaced, and counted', what='merge')
        shutil.rmtree(os.path.join(dest, 'compiled'))
        r3 = dc.carry(old, dest, {'file': 4000}, clock=lambda f: 'T')
        c.ok(r3['ok'] and r3['copied'] == 1 and r3['present'] == 2 and os.path.isfile(os.path.join(dest, 'compiled', 'aero.bin.gz')) and json.load(open(os.path.join(dest, 'sia', 'base.json'))) == {'mine': True},
             {k: r3[k] for k in ('ok', 'copied', 'present')}, 'a file that is missing is added next to the ones already there', what='merge adds')
        # failures leave the destination as it was
        fresh = os.path.join(tmp, 'f1', 'data')
        c.eq(dc.carry(old, fresh, {'file': 4000}, free=lambda p: 10)['code'], 'space', 'no room: refused before the first file', what='space')
        c.ok(not os.path.exists(fresh) and os.listdir(os.path.join(tmp, 'f1')) == [], '', 'and nothing is made', what='space clean')
        seen = []
        c.eq(dc.carry(old, fresh, {'file': 4000}, cancelled=lambda: len(seen.append(1) or seen) > 2)['code'], 'cancelled', 'a cancel stops the copy', what='cancel')
        c.ok(not os.path.exists(fresh) and os.listdir(os.path.join(tmp, 'f1')) == [], os.listdir(os.path.join(tmp, 'f1')), 'and leaves neither destination nor temporary folder', what='cancel clean')
        with mock.patch.object(dc, '_copy_one', side_effect=OSError('disk full')):
            c.eq(dc.carry(old, fresh, {'file': 4000})['code'], 'io', 'a write that fails ends in « io »', what='io')
        c.ok(not os.path.exists(fresh) and os.listdir(os.path.join(tmp, 'f1')) == [], '', 'and leaves nothing', what='io clean')
        c.eq(dc.carry(old, os.path.join(old, 'data'), {'file': 4000})['code'], 'same', 'the old data folder as destination is refused', what='same')
        c.eq(dc.carry(old, os.path.join(old, 'data', 'inner'), {'file': 4000})['code'], 'same', 'a destination inside the old installation is refused', what='inside')
        # the ceilings are said
        small = dc.plan(old, {'file': 4000, 'total': 100})
        c.ok(small['partial'] and any(s['why'] == 'total' for s in small['skipped']), small['skipped_by'], 'a total ceiling reached says which files were left', what='total')
        # candidates
        home = os.path.join(tmp, 'home')
        shutil.copytree(old, os.path.join(home, 'Downloads', 'suite-5.4'), symlinks=True)
        put(home, 'Documents/notes/readme.txt')
        found = dc.candidates([home], skip=[os.path.join(tmp, 'nothing')])
        c.eq([f['name'] for f in found], ['suite-5.4'], 'the old installations found by NAME, two levels below the user folders', what='candidates')
        c.eq(dc.candidates([home], skip=[os.path.join(home, 'Downloads', 'suite-5.4')]), [], 'the running suite is never offered', what='skip')
        # the secrets: a gesture of their own
        services = {'ead': {'user': True, 'password': True}, 'ivao': {'apiKey': True}}
        users = {'ivao': {'clientId': False, 'clientSecret': True}}
        put(old, 'secrets/ead.json', json.dumps({'user': 'u', 'password': 'p', 'evil': 'x', 'savedAt': {'user': '2026-01-01T00:00:00Z', 'other': 'x'}}))
        put(old, 'secrets/sites.json', json.dumps({'sites': ['https://x.example']}))
        put(old, 'secrets/users/ABC.json', json.dumps({'ivao': {'clientId': 'i', 'clientSecret': 's', 'extra': 'x'}, 'other': {}}))
        put(old, 'secrets/ivao.json', b'not json')
        put(old, 'secrets/users/bad name.json', b'{}')
        c.eq(dc.offered_secrets(old, services), ['ead.json', 'users/ABC.json'], 'the secrets offered by NAME: the known services and the users, readable only; not the sites, not a file that does not read', what='offered')
        sdest, written = os.path.join(tmp, 'newsecrets'), {}
        got = dc.carry_secrets(old, sdest, ['ead.json', 'users/ABC.json', 'sites.json', '../x'], services, users, lambda path, data: written.update({os.path.relpath(path, sdest).replace(os.sep, '/'): json.loads(data)}))
        c.eq(got['copied'], ['ead.json', 'users/ABC.json'], 'the named secrets are copied', what='copied')
        c.eq(sorted((s['name'], s['why']) for s in got['skipped']), [('../x', 'unknown'), ('sites.json', 'unknown')], 'a name that was not offered is refused', what='unknown')
        c.eq(written, {'ead.json': {'user': 'u', 'password': 'p', 'savedAt': {'user': '2026-01-01T00:00:00Z'}}, 'users/ABC.json': {'ivao': {'clientId': 'i', 'clientSecret': 's'}}}, 'only the known fields are written', what='shape')
        put(sdest, 'ead.json', b'{"user": "keep"}')
        again = dc.carry_secrets(old, sdest, ['ead.json'], services, users, lambda path, data: written.update({'again': 1}))
        c.eq((again['copied'], again['skipped'], 'again' in written), ([], [{'name': 'ead.json', 'why': 'exists'}], False), 'a secret already there is not replaced without a confirmation', what='exists')
        c.eq(dc.carry_secrets(old, sdest, ['ead.json'], services, users, lambda path, data: written.update({'again': 1}), overwrite=['ead.json'])['copied'], ['ead.json'], 'with the confirmation of that name it is', what='overwrite')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3211', 'The launcher answers the gesture « take over the data of an old installation » (POST /__setup/carry, GET /__setup/carry; tools/data_carry.answer): this workstation only, never a device that is paired or the relay; find lists the old installations by NAME and an '
      'identifier, plan says what would be copied without writing, start copies in one thread at a time and reports its progress, cancel stops it; a folder is designated by an identifier or typed, a trial launcher (--data) writes nothing; no answer ever carries a path',
      'K', tags=('launcher',), static=True,
      rule='the ergonomist 25 Dec 2026: « le débutant sans dépôt n\'a QUE cette voie », one screen two sources, never a path on the screen, progress visible, a ceiling reached is said. Red before: no route')
def k3211(c):
    import importlib
    import json
    import os
    import shutil
    import sys as _sys
    import tempfile
    import time
    _sys.path.insert(0, str(c.root / 'tools'))
    dc = importlib.import_module('data_carry')
    L = importlib.import_module('launch')
    c.eq((L.ROUTES.get(('GET', '/__setup/carry')), L.ROUTES.get(('POST', '/__setup/carry'))), (('_get_carry', 'poste', False), ('_post_carry', 'poste', False)), 'two routes, this workstation only, none for the relay or the local network', what='routes')
    tmp = tempfile.mkdtemp(prefix='k3211_')
    try:
        old = os.path.join(tmp, 'home', 'Downloads', 'old-suite')
        os.makedirs(os.path.join(old, 'tools'))
        os.makedirs(os.path.join(old, 'data', 'sia'))
        open(os.path.join(old, 'tools', 'launch.py'), 'w').write('#')
        open(os.path.join(old, 'data', 'sia', 'base.json'), 'w').write('{}')
        dest = os.path.join(tmp, 'new', 'data')
        done = []
        env = {'skip': (os.path.join(tmp, 'suite'), dest), 'data': dest, 'secrets': os.path.join(tmp, 'new', 'secrets'), 'trial': False, 'services': {'ead': {'user': True}}, 'user_fields': {}, 'write': lambda p, d: None,
               'after': done.append, 'homes': [os.path.join(tmp, 'home', 'Downloads'), os.path.join(tmp, 'home')], 'path_ok': lambda f: True, 'room': lambda d: 10 ** 12}
        g = dc.Gesture()
        r = dc.answer(g, {'action': 'find'}, env)
        c.eq([(x['name'], len(x['id'])) for x in r['candidates']], [('old-suite', 12)], 'find: the old installation by NAME and an identifier', what='find')
        ident = r['candidates'][0]['id']
        plan = dc.answer(g, {'action': 'plan', 'id': ident}, env)
        c.ok(plan['ok'] and plan['files'] == 1 and plan['name'] == 'old-suite' and plan['free'] == 10 ** 12 and plan['need'] > plan['bytes'] and not plan['partial'] and plan['empty'], {k: plan[k] for k in ('files', 'name', 'partial', 'empty')}, 'plan: what would be copied, the room, nothing written', what='plan')
        c.ok(not os.path.exists(dest), '', 'and nothing was written', what='plan writes nothing')
        c.eq(dc.answer(g, {'action': 'plan', 'id': 'nothing'}, env), {'ok': False, 'code': 'folder'}, 'an identifier that was not offered: refused', what='bad id')
        c.eq(dc.answer(g, {'action': 'plan', 'folder': os.path.join(tmp, 'home')}, env), {'ok': False, 'code': 'folder'}, 'a typed folder that is not an installation: refused', what='typed not suite')
        typed = dc.answer(g, {'action': 'plan', 'folder': old}, env)
        c.ok(typed['ok'] and typed['name'] == 'old-suite', typed.get('code'), 'a typed folder that is an installation is taken', what='typed')
        c.eq(dc.answer(g, {'action': 'plan', 'folder': old}, {**env, 'path_ok': lambda f: False}), {'ok': False, 'code': 'folder'}, 'a typed form the launcher refuses (UNC, device prefix, trial profile): refused', what='typed refused')
        c.eq(dc.answer(g, {'action': 'plan', 'folder': old}, {**env, 'skip': (old,)}), {'ok': False, 'code': 'folder'}, 'the running suite is never taken as the old one', what='skip')
        c.eq(dc.answer(g, {'action': 'start', 'id': ident}, {**env, 'trial': True}), {'ok': False, 'code': 'trial'}, 'a trial launcher writes nothing', what='trial')
        started = dc.answer(g, {'action': 'start', 'id': ident}, env)
        c.ok(started == {'ok': True, 'name': 'old-suite'}, started, 'start: the copy begins in a thread', what='start')
        for _ in range(100):
            if not g.busy():
                break
            time.sleep(0.05)
        st = g.status()
        c.ok(not st['busy'] and st['result']['ok'] and st['result']['copied'] == 1 and st['progress']['state'] == 'done' and os.path.isfile(os.path.join(dest, 'sia', 'base.json')) and len(done) == 1,
             {k: st[k] for k in ('busy', 'progress')}, 'the copy is done, the progress says it, the launcher is told (indexes)', what='done')
        g.thread = type('Alive', (), {'is_alive': lambda self: True})()
        c.eq(dc.answer(g, {'action': 'start', 'id': ident}, env), {'ok': False, 'code': 'busy'}, 'a second copy while one runs: busy', what='busy')
        g.thread = None
        c.eq(dc.answer(g, {'action': 'cancel'}, env), {'ok': True}, 'cancel is accepted', what='cancel')
        c.eq(dc.answer(g, {'action': 'nothing', 'id': ident}, env), {'ok': False, 'code': 'action'}, 'an unknown action is refused', what='action')
        text = json.dumps([r, plan, typed, st], default=str)
        c.ok(tmp not in text and os.path.dirname(old) not in text, '', 'no answer carries a path', what='no path')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3212', 'A file of data/ of a type that a browser renders with its own rules is served sandboxed WHATEVER its suffix (tools/launch.py end_headers, tools/data_carry.py page_path, by mimetypes): « .xht », « .svgz », « .xml », « .svg » come out with « sandbox »; a .json, a .csv, a data .js and a .png do not',
      'K', tags=('launcher',), static=True,
      rule='Sécurisation 25 Dec 2026 (finding while reading the carry): SANDBOXED was a list of suffixes; « .xht » (application/xhtml+xml) was served without the sandbox. Red before: no _data_page')
def k3212(c):
    import importlib
    import os
    import shutil
    import sys as _sys
    import tempfile
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    dc = importlib.import_module('data_carry')
    tmp = tempfile.mkdtemp(prefix='k3212_')
    try:
        data = os.path.join(tmp, 'data')
        os.makedirs(data)
        got = {}
        for name in ('x.xht', 'x.svgz', 'x.xml', 'x.svg', 'x.xhtml', 'x.html', 'x.json', 'x.csv', 'x.js', 'x.png', 'x.XHT', 'x.xht.'):
            open(os.path.join(data, name.rstrip('.')), 'wb').write(b'x')
            stub = object.__new__(L.Setup)
            stub.path = '/data/' + name
            stub.directory = tmp
            with mock.patch.object(L, 'DATA', data), mock.patch.object(L, 'ROOT', tmp):
                got[name] = bool(dc.page_path(stub._data_file(('',))))
        c.eq({k: v for k, v in got.items() if v}, {k: True for k in ('x.xht', 'x.svgz', 'x.xml', 'x.svg', 'x.xhtml', 'x.html', 'x.XHT', 'x.xht.')}, 'the types a browser renders are sandboxed whatever the suffix; data files are not', what='sandbox by type')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok('or data_carry.page_path(self._data_file((\'\',)))' in src, '', 'end_headers asks it', what='asked')


@case('K3213', '« Arrêter la suite » (tools/suite_stop.py and tools/suite_stop_jobs.py, the ergonomist 25-26 Dec 2026): GET /__setup/stop says what runs (port, form, the jobs by kind, age, stop class and consequence CODES, the running locks, the local network and the relay open or not); '
      'POST /__setup/stop stops ONLY for the body { "confirm": true } exactly and ONLY from the workstation, never reads the state of the jobs, and answers before it stops; the stop takes no new start (held), cancels through the ONE existing path (jobs_view.cancel_all), waits (bounded: 50 s = the 30 s '
      'grace of a cancel + the 20 s of a shielded write) for the clean and the forbidden jobs and the running locks but not for the late ones, then releases what still runs as an ignored cancel (guard, cancel-ignored, the job journal says it) and kills every process a job declared; the forced exit is armed FIRST; '
      'a launcher started while a stop is under way waits for it and says so (never two writers); both routes are declared poste-only in the table, the server is bound in main(), the modules ship in the package',
      'K', tags=('launcher',), static=True,
      rule='the ergonomist 25-26 Dec 2026 and Sécurisation 26 Dec (C1, C2, cancel_all): one mechanism, workstation only, « arrêtée » is true (nothing of the suite runs on the workstation afterwards), the screen says what runs. Red before: no tools/suite_stop.py, no /__setup/stop route')
def k3213(c):
    import importlib
    import os
    import shutil
    import subprocess
    import sys as _sys
    import tempfile
    import threading
    import time
    import types
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    ss = importlib.import_module('suite_stop')
    sj = importlib.import_module('suite_stop_jobs')
    jv = importlib.import_module('jobs_view')
    RJ = importlib.import_module('regen_jobs')
    DS = importlib.import_module('data_sync')
    L = importlib.import_module('launch')

    class H:
        def __init__(self, relay=False, lan=False):
            self.relay, self.lan, self.out, self.close_connection, self.command = relay, lan, [], False, 'GET'

        def _relay(self):
            return self.relay

        def _lan(self):
            return self.lan

        def _json(self, obj, code=200):
            self.out.append((code, obj))

    class Srv:
        def __init__(self):
            self.n = 0
            self.done = threading.Event()

        def shutdown(self):
            self.n += 1
            self.done.set()

    def until(cond, secs=5.0):
        end = time.monotonic() + secs
        while time.monotonic() < end:
            if cond():
                return True
            time.sleep(0.02)
        return bool(cond())

    def mkjobs(tmp):
        return RJ.Jobs({}, ctx={'data': tmp, 'secrets': tmp}, auto_resume=False)

    def mkjob(jobs, set_, verb, ends_after=None, on_cancel=True):
        """A running job on the place; `ends_after` seconds after its cancel is asked (on_cancel) or after its start it ends (a job that obeys, a write that ends by itself: a forbidden job is never cancelled), None: it never ends by itself."""
        job = RJ.Job(set_, verb, {})
        jobs.cur = job
        if ends_after is not None:
            def obey():
                if on_cancel:
                    job._cancel.wait(10)
                time.sleep(ends_after)
                job.data['state'] = 'done'
            threading.Thread(target=obey, daemon=True).start()
        return job

    def sleeper():
        return subprocess.Popen([_sys.executable, '-c', 'import time; time.sleep(60)'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    tmp = tempfile.mkdtemp(prefix='k3213_')
    procs = []
    try:
        # ---- what runs: the form comes from the marker; the jobs are said by CODES, never by arguments, identifiers or paths
        root = os.path.join(tmp, 'suite')
        os.makedirs(os.path.join(root, 'tools'))
        c.eq(ss.form(root), 'zip', 'no marker: the ZIP form', what='zip')
        open(os.path.join(root, 'installed.txt'), 'w').write('deb\n')
        c.eq(ss.form(root), 'deb', 'the marker word', what='deb')
        open(os.path.join(root, 'installed.txt'), 'w').write('somewhere else\n')
        c.eq(ss.form(root), 'zip', 'a marker that is not a known word is read as the ZIP form here (the launcher itself refuses it at its own gate)', what='bad mark')
        os.remove(os.path.join(root, 'installed.txt'))
        with mock.patch.object(jv.lock_watch, 'states', lambda now=None: []):
            c.eq(ss.info(8000, root, None, [], False), {'ok': True, 'port': 8000, 'form': 'zip', 'jobs': [], 'locks': [], 'lan': False, 'relay': False}, 'no job ever started: the answer, nothing else', what='info')
            jobs = mkjobs(tmp)
            c.eq(ss.info(8000, root, jobs, [], False)['jobs'], [], 'no job running: none', what='no job')
            for key, want in ((('base', 'fetch'), ('clean', 'taken-stays', '', '')), (('route', 'compute'), ('late', 'runs-to-end', '', '')), (('signalement', 'ajouter'), ('forbidden', '', '', 'report'))):
                job = mkjob(jobs, *key)
                job.data['args'] = {'zones': ['LF'], 'path': 'C:\\secret'}
                row = ss.info(8001, root, jobs, [object()], True)
                c.eq(([{k: v for k, v in r.items() if k != 'age'} for r in row['jobs']], row['lan'], row['relay']),
                     ([{'set': key[0], 'verb': key[1], 'stop': want[0], 'effect': want[1], 'also': want[2], 'cause': want[3]}], True, True),
                     f'{key}: kind, class, consequence and cause as CODES; no id, no argument, no path; the local network and the relay are said', what=f'job {key[1]}')
            c.ok('secret' not in repr(row) and 'LF' not in repr(row), row, 'nothing of the arguments leaves', what='no args')
        with mock.patch.object(jv.lock_watch, 'states', lambda now=None: [('sync', {'running': 12}), ('aero-fetch', {'waiting': [(3, None)]})]):
            c.eq(ss.info(8000, root, None, [], False)['locks'], [{'kind': 'sync', 'cause': 'sync'}], 'a running lock is said by kind and cause; a waiting one is not', what='locks')
        # ---- who may ask
        now = {'ok': True, 'x': 1}

        def said_never(*x):
            raise AssertionError(x)
        for kind, h in (('workstation', H()), ('lan', H(lan=True)), ('relay', H(relay=True))):
            ss.route(h, None, said_never, lambda: now)
            c.eq(h.out, [(200, now)] if kind == 'workstation' else [(403, {'ok': False, 'code': 'poste'})], f'GET from {kind}', what=f'get {kind}')
        # ---- the stop: only a closed body, only from the workstation, never reading the jobs
        srv = Srv()
        ss.bind(srv, root, lambda: None)
        said, exits, settled = [], [], []

        def settle(jobs_, deadline, lock_deadline=None, ceiling=None):
            settled.append((jobs_, deadline))
        bad = [b'', b'{}', b'{"confirm": false}', b'{"confirm": 1}', b'{"confirm": "true"}', b'{"confirm": true, "x": 1}', b'[true]', b'null', b'{"confirm": true, "confirm": true}', b'not json', b'\xff\xfe']
        for body in bad:
            h = H()
            ss.stop(h, body, said.append, hard_exit=exits.append, delay=0, grace=0, settle=settle)
            c.eq(h.out, [(400, {'ok': False, 'code': 'confirm'})], f'refused: {body[:30]!r}', what='bad ' + repr(body[:20]))
        for kind in ('lan', 'relay'):
            h = H(lan=kind == 'lan', relay=kind == 'relay')
            ss.stop(h, b'{"confirm": true}', said.append, hard_exit=exits.append, delay=0, grace=0, settle=settle)
            c.eq(h.out, [(403, {'ok': False, 'code': 'poste'})], f'a confirmed body from the {kind} stops nothing', what='stop ' + kind)
        c.ok(srv.n == 0 and not exits and not said and not settled and not os.path.exists(ss.mark_path(root)), [srv.n, exits, said, settled], 'none of the refusals stopped, said, settled, exited or marked anything', what='nothing')
        ss.bind(None, root, lambda: None)
        h = H()
        ss.stop(h, b'{"confirm": true}', said.append, hard_exit=exits.append, delay=0, grace=0, settle=settle)
        c.eq(h.out, [(409, {'ok': False, 'code': 'unbound'})], 'no bound server: said, not silently ignored', what='unbound')
        # C1: a confirmed POST never reads the state of the jobs
        def boom():
            raise RuntimeError('the jobs lock is held, a key is missing')
        h = H()
        try:
            ss.route(h, None, said_never, boom)
        except RuntimeError:
            h.out = ['raised']
        c.eq(h.out, ['raised'], 'the GET reads the state of the jobs and may fail with it', what='get boom')
        ss.bind(srv, root, lambda: 'THE-JOBS')
        gate = threading.Event()

        def slow(jobs_, deadline, lock_deadline=None, ceiling=None):
            settled.append((jobs_, deadline))
            gate.wait(10)
        h = H()
        h.command = 'POST'
        with mock.patch.object(ss.os, '_exit', lambda code: exits.append(code)), mock.patch.object(ss.suite_stop_jobs, 'settle', slow):
            ss.route(h, b'{"confirm": true}', said.append, boom)
            c.eq(h.out, [(200, {'ok': True})], 'C1: a confirmed POST answers and stops even when the read of the jobs would raise', what='post boom')
            c.ok(os.path.exists(ss.mark_path(root)), '', 'the mark of the stop under way is laid BEFORE the answer leaves: a launcher started right after finds it', what='mark')
            c.ok(srv.done.wait(5) and until(lambda: bool(settled)), '', 'the server stopped listening and the jobs were handed to the settlement', what='shutdown')
            c.ok(not ss.DONE.is_set(), '', 'while the settlement runs, main() is kept from leaving (finish waits)', what='kept')
            gate.set()
        c.eq(settled[0][0], 'THE-JOBS', 'the settlement gets what the launcher gave (REGEN, read at stop time)', what='given')
        until(lambda: ss.DONE.is_set() and not os.path.exists(ss.mark_path(root)))
        c.ok(ss.DONE.is_set() and not os.path.exists(ss.mark_path(root)), '', 'once settled: the mark is removed and main() may leave (finish)', what='settled')
        c.eq(ss.finish(), 0, 'finish: the exit code 0', what='finish')
        c.eq(len(said), 1, 'one console line', what='say count')
        c.ok('Arrêt demandé' in said[0] and '/' not in said[0] and '\\' not in said[0], said, 'the console line: the time, no address, no path', what='say')
        # C2: the forced exit is armed BEFORE everything else: a shutdown that never returns does not prevent it, and it removes the mark
        class Stuck:
            def __init__(self):
                self.entered = threading.Event()
                self.release = threading.Event()

            def shutdown(self):
                self.entered.set()
                self.release.wait(10)
        stuck, forced = Stuck(), []
        ss.bind(stuck, root, lambda: None)
        h = H()
        h.command = 'POST'
        ss.stop(h, b'{"confirm": true}', said.append, hard_exit=forced.append, delay=0.01, grace=0.05, bound=0.05, settle=settle)
        c.ok(stuck.entered.wait(5), '', 'the shutdown was entered and does not return', what='stuck entered')
        c.ok(until(lambda: forced == [0]), forced, 'C2: the forced exit came anyway, after the bound and the grace', what='forced')
        c.ok(not os.path.exists(ss.mark_path(root)), '', 'the forced exit removes the mark of the stop', what='forced mark')
        stuck.release.set()
        until(ss.DONE.is_set)
        # ---- a launcher started while a stop is under way waits for it and says so; never two writers (the ergonomist, point 5)
        mark_file = ss.mark_path(root)
        clock = [1000.0]
        slept, lines = [], []

        def sleep1(n):
            slept.append(n)
            clock[0] += n
            if len(slept) == 3:
                os.remove(mark_file)
        ss.mark(root, 1000 + 60)
        c.eq(ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep1), 3, 'a stop under way: the next launcher waits until the mark is gone', what='waits')
        c.ok(len(lines) == 1 and 'finit de s' in lines[0] and '/' not in lines[0], lines, 'and says so once, with no address', what='says')
        ss.mark(root, 1000 + 5)
        clock[0], slept[:], lines[:] = 1010.0, [], []
        c.eq((ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep1), lines, os.path.exists(mark_file)), (0, [], False), 'a stale mark (its date is past, the launcher that laid it died): ignored and removed, nothing said', what='stale')
        for junk in (b'not json', b'{"until": "9999999999"}', b'{"until": true}', b'{"until": 9999999999, "x": 1}', b'[1]'):
            open(mark_file, 'wb').write(junk)
            c.eq((ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep1), lines, os.path.exists(mark_file)), (0, [], False), f'a mark of an unknown shape is ignored and removed: {junk[:24]!r}', what='junk ' + repr(junk[:12]))
        c.eq(ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep1), 0, 'no mark: no wait', what='no mark')
        # ---- the jobs: ONE path to cut (cancel_all), a bounded wait, a final release, every declared process killed
        c.eq(sj.BOUND_S, RJ.READ_GRACE_S + RJ.YIELD_SHIELD_WAIT_S, 'the bound is the grace of a cancel + the wait of a shielded write, read from regen_jobs', what='bound')
        c.eq(ss.BOUND_S, sj.BOUND_S, 'one bound', what='one bound')
        with mock.patch.object(jv.lock_watch, 'states', lambda now=None: []):
            # a clean job that obeys: cut through cancel_all, waited, nothing released; the process it declared does not outlive the stop
            jobs = mkjobs(tmp)
            job = mkjob(jobs, 'base', 'fetch', ends_after=0.1)
            p = sleeper()
            procs.append(p)
            job.track(p)
            got = sj.settle(jobs, time.monotonic() + 10)
            c.eq((got, jobs.held, job.data['state'], job.data['cut_by']), ({'cut': 0}, 'stopping', 'done', 'pilot'), 'a clean job: cancelled by the one path, it ends by itself, nothing is released; no start any more (held)', what='clean')
            c.ok(until(lambda: p.poll() is not None), '', 'the process the job declared does not live after the stop (a child does not die with its parent on Windows)', what='proc killed')
            # a forbidden job (a write under shield) finishes its write: waited, never cut in the middle
            jobs = mkjobs(tmp)
            job = mkjob(jobs, 'signalement', 'ajouter', ends_after=0.6, on_cancel=False)
            t0 = time.monotonic()
            got = sj.settle(jobs, t0 + 10)
            c.ok(got == {'cut': 0} and job.data['state'] == 'done' and time.monotonic() - t0 >= 0.55, [got, job.data['state'], time.monotonic() - t0], 'a forbidden job is waited until its write is finished, not cut', what='forbidden waited')
            # a forbidden job that never ends: at the bound it is released as an ignored cancel, the journal says it, its process is killed
            jobs = mkjobs(tmp)
            job = mkjob(jobs, 'signalement', 'ajouter')
            p = sleeper()
            procs.append(p)
            job.track(p)
            got = sj.settle(jobs, time.monotonic() + 0.4)
            c.eq((got, job.data['state'], job.data['cut_by'], job.data['cut_why'], job.released), ({'cut': 1}, 'cancelled', 'guard', 'cancel-ignored', True), 'at the bound: released as an ignored cancel (the existing guard mechanism)', what='bound release')
            c.ok(any('launcher stops' in x for x in job.data['log']), job.data['log'], 'the cut is written in the journal of the job', what='journal')
            c.ok(until(lambda: p.poll() is not None), '', 'and its process is killed', what='proc killed 2')
            # a late job (the route engine) is not waited for
            jobs = mkjobs(tmp)
            job = mkjob(jobs, 'route', 'compute')
            t0 = time.monotonic()
            got = sj.settle(jobs, t0 + 10)
            c.ok(got == {'cut': 1} and time.monotonic() - t0 < 2, [got, time.monotonic() - t0], 'a late job is not waited for: released at once, its result is thrown away anyway', what='late')
            # an exception of cancel_all prevents nothing
            jobs = mkjobs(tmp)
            job = mkjob(jobs, 'signalement', 'ajouter')
            with mock.patch.object(jv, 'cancel_all', side_effect=RuntimeError('x')):
                got = sj.settle(jobs, time.monotonic() + 0.3)
            c.eq((got, jobs.held), ({'cut': 1}, 'stopping'), 'an exception of cancel_all prevents neither the hold nor the release at the bound', what='cancel_all raises')
            c.eq(sj.settle(None, time.monotonic() + 0.1), {'cut': 0}, 'no job ever started: nothing to settle, no failure', what='no jobs')
        # a running lock (the synchronisation) is waited for, not released (it is not a job of Jobs), and the wait ends when it ends
        t0 = time.monotonic()
        state = {'running': True}
        with mock.patch.object(jv.lock_watch, 'states', lambda now=None: [('sync', {'running': 5})] if state['running'] else []):
            threading.Timer(0.4, lambda: state.update(running=False)).start()
            got = sj.settle(mkjobs(tmp), t0 + 10)
        c.ok(got == {'cut': 0} and time.monotonic() - t0 >= 0.35, [got, time.monotonic() - t0], 'a running lock is waited for until it ends', what='lock')
        # ---- Sécurisation C1: a mark whose date is farther than the longest wait allowed is not a mark (planted or corrupt): ignored, removed, SAID, no wait
        clock[0], slept[:], lines[:] = 5000.0, [], []
        for far in (10 ** 11, int(5000 + ss.MAX_WAIT_S + 60)):
            lines[:] = []
            ss.mark(root, far)
            c.eq((ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep1), len(slept), os.path.exists(mark_file), len(lines)), (0, 0, False, 1), f'a mark dated {far} is ignored, removed and said, nothing is waited', what=f'far {far}')
        # Sécurisation C3: a mark WITHOUT « sync » never promises more than the short wait; with « sync », up to the long one
        short = ss.DELAY_S + ss.BOUND_S + ss.GRACE_S + 5
        for lock, ahead, waits in (('', short + 30, False), ('', 100, False), ('sync', 100, True), ('sync', ss.MAX_WAIT_S + 80, False)):
            lines[:] = []
            slept[:] = []
            clock[0] = 5000.0
            ss.mark(root, 5000 + ahead, lock)
            got = ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep1)
            c.eq((got > 0, os.path.exists(mark_file), len(lines)), (waits, False, 1), f'C3: a mark {lock or "without lock"} dated {ahead} s ahead is ' + ('waited for' if waits else 'ignored, removed and said'), what=f'C3 {lock} {ahead}')
        lines[:] = []
        for odd in (-5, 0):
            ss.mark(root, odd)
            c.eq((ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep1), os.path.exists(mark_file), lines), (0, False, []), f'a mark dated {odd} is a stale mark: ignored and removed', what=f'odd {odd}')
        ss.mark(root, 5000 + 30)
        slept[:] = []

        def sleep2(n):
            slept.append(n)
            clock[0] += n
        c.eq((ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep2), os.path.exists(mark_file)), (30, False), 'a mark 30 s ahead is waited for, then removed', what='30 s')
        lines[:] = []
        ss.mark(root, 5000 + clock[0] - 5000 + 20, 'sync')
        ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep2)
        c.ok(len(lines) == 1 and 'synchronisation' in lines[0], lines, 'a mark that says « sync » says that it is a synchronisation that is awaited', what='sync said')
        for junk in (b'{"until": 9999999999, "lock": "other"}', b'{"until": 6000, "lock": 1}', b'{"until": 6000, "lock": "sync", "x": 1}'):
            open(mark_file, 'wb').write(junk)
            c.eq((ss.wait_previous(root, lines.append, clock=lambda: clock[0], sleep=sleep2), os.path.exists(mark_file)), (0, False), f'a mark of an unknown shape is ignored and removed: {junk[:40]!r}', what='junk2 ' + repr(junk[:16]))
        # ---- R1: a mark that cannot be written is SAID (never a refusal of the gesture)
        bare = os.path.join(tmp, 'bare')
        os.makedirs(bare)
        ss.bind(srv, os.path.join(bare, 'missing'), lambda: None)
        h = H()
        said2, exits2 = [], []
        with mock.patch.object(ss.state_roots, 'write_secret_json', side_effect=OSError('read-only')):
            ss.stop(h, b'{"confirm": true}', said2.append, hard_exit=exits2.append, delay=0, grace=0.05, bound=0.05, settle=lambda *a: None)
        c.ok(h.out == [(200, {'ok': True})] and len(said2) == 2 and 'non écrit' in said2[0], [h.out, said2], 'R1: no mark could be written: the gesture is not refused, the limit is said on the console', what='mark not written')
        until(ss.DONE.is_set)
        # ---- C2 (a): every server stops listening, the ::1 one and the ones of the local network and of the relay too, none prevents the others; (b) nothing starts any more from the very first moment
        class Fake:
            def __init__(self, hang=False):
                self.n, self.hang = 0, hang

            def shutdown(self):
                self.n += 1
                if self.hang:
                    threading.Event().wait(5)
        main_s, six, lan1, rel = Fake(), Fake(), Fake(hang=True), Fake()
        order = []
        holder = types.SimpleNamespace(held='', lock=threading.Lock())
        orig_hold = sj.hold

        def spy_hold(jobs_):
            order.append('hold')
            return orig_hold(jobs_)
        ss.bind(main_s, root, lambda: holder, lambda: [lan1, rel])
        ss.also(six)
        h = H()
        with mock.patch.object(sj, 'hold', spy_hold), mock.patch.object(sj, 'bounded', lambda fn, secs=None, default=None: (order.append('shutdown'), fn())[1] if getattr(fn, '__self__', None) in (main_s, six, rel) else (order.append('shutdown-hang'), None)[1]):
            ss.stop(h, b'{"confirm": true}', said2.append, hard_exit=exits2.append, delay=0.01, grace=0.2, bound=0.05, settle=lambda *a: None)
            until(ss.DONE.is_set)
        c.eq((main_s.n, six.n, rel.n, lan1.n), (1, 1, 1, 0), 'C2(a): the interface, ::1 and the relay were shut down; the one that hangs was handed to a bounded call and did not prevent the others', what='all servers')
        c.eq(order[0], 'hold', 'C2(b): nothing starts any more BEFORE the first server is touched', what='hold first')
        data_sync_stop = DS.STOPPING.is_set()
        c.ok(data_sync_stop and holder.held == 'stopping', [data_sync_stop, holder.held], 'the hold: no job starts (held) and no git command goes in a pass of synchronisation (STOPPING)', what='held')
        DS.STOPPING.clear()
        # ---- R2: held rewritten by « Mettre à jour » (Jobs.release) is put back at every step of the wait
        with mock.patch.object(jv.lock_watch, 'states', lambda now=None: []):
            jobs = mkjobs(tmp)
            job = mkjob(jobs, 'signalement', 'ajouter', ends_after=0.7, on_cancel=False)
            threading.Timer(0.3, lambda: setattr(jobs, 'held', '')).start()
            sj.settle(jobs, time.monotonic() + 10)
            c.eq(jobs.held, 'stopping', 'R2: an update that gives the starts back while the stop waits does not reopen them', what='held back')
            DS.STOPPING.clear()
            # ---- R3: a lock of the jobs held for ever blocks neither the final cut nor the exit
            jobs = mkjobs(tmp)
            job = mkjob(jobs, 'signalement', 'ajouter')
            p = sleeper()
            procs.append(p)
            job.track(p)
            stuck_lock = threading.Event()
            taken = threading.Event()

            def hog():
                with jobs.lock:
                    taken.set()
                    stuck_lock.wait(30)
            threading.Thread(target=hog, daemon=True).start()
            taken.wait(5)
            t0 = time.monotonic()
            with mock.patch.object(sj, 'CALL_S', 0.2):
                got = sj.settle(jobs, time.monotonic() + 0.3)
            c.ok(time.monotonic() - t0 < 5 and until(lambda: p.poll() is not None), time.monotonic() - t0, 'R3: with the jobs lock held for ever, settle returns and the declared process is still killed', what='lock held')
            stuck_lock.set()
            DS.STOPPING.clear()
        # ---- the synchronisation (the ergonomist 26 Dec): no git command goes after the stop; the one running finishes; the wait is its own, not 50 s
        c.eq(sj.SYNC_BOUND_S, DS.CLONE_TIMEOUT + DS.TIMEOUT, 'the ceiling of the wait of a synchronisation is a clone under way plus one command more, read from data_sync', what='sync bound')
        c.eq(round(sj.sync_bound()), DS.TIMEOUT, 'no git command under way: the bound is one command (120 s), never 1800 s', what='bound none')
        with DS.running(40):
            c.ok(abs(sj.sync_bound() - (40 + DS.TIMEOUT)) < 2, sj.sync_bound(), 'a git command under way for 40 s more: the bound is its rest plus one command', what='bound rest')
        with DS.running(DS.CLONE_TIMEOUT):
            c.ok(abs(sj.sync_bound() - (DS.CLONE_TIMEOUT + DS.TIMEOUT)) < 2, sj.sync_bound(), 'a clone under way: the bound is the clone plus one command', what='bound clone')
        c.eq(DS.left(), 0, 'the commands that ended leave nothing behind', what='left none')
        c.ok(DS.TIMEOUT <= DS.CLONE_TIMEOUT, '', 'and a git command of a pass is bounded by its own timeout', what='git timeout')
        with mock.patch.object(jv.lock_watch, 'states', lambda now=None: [('sync', {'running': 7})]):
            c.eq(sj.sync_running(), True, 'a running « sync » lock is a synchronisation under way', what='sync running')
        with mock.patch.object(jv.lock_watch, 'states', lambda now=None: [('aero-fetch', {'running': 7})]):
            c.eq(sj.sync_running(), False, 'another running lock is not', what='other lock')
            with DS.running(30):
                c.eq(sj.sync_running(), True, 'R9: a declared git command is a synchronisation under way even without the lock (the clone of the first start, git lfs pull)', what='declared alone')
        lsrc = open(os.path.join(str(c.root), 'tools', 'launch.py'), encoding='utf-8').read()
        c.ok('data_sync._run(cmd + [\'clone\', \'--\', url, DATA], timeout=data_sync.CLONE_TIMEOUT' in lsrc and 'with data_sync.running(data_sync.CLONE_TIMEOUT): run(data_sync.git_cmd(' in lsrc, '', 'R9: the clone of the first start and git lfs pull declare their delay', what='R9 declared')
        # the longer wait: the mark and the forced exit carry the bound of the synchronisation, the shorter forced exit is cancelled
        sleeper_exits = []
        gate2 = threading.Event()
        seen = {}

        def slow2(jobs_, deadline, lock_deadline=None, ceiling=None):
            seen['gap'] = None if lock_deadline is None else lock_deadline - deadline
            seen['mark'] = open(ss.mark_path(root), encoding='utf-8').read() if os.path.exists(ss.mark_path(root)) else ''
            gate2.wait(10)
        ss.bind(Srv(), root, lambda: None)
        h = H()
        with mock.patch.object(jv.lock_watch, 'states', lambda now=None: [('sync', {'running': 7})]):
            ss.stop(h, b'{"confirm": true}', said2.append, hard_exit=sleeper_exits.append, delay=0, grace=0.1, bound=0.1, settle=slow2)
            until(lambda: 'mark' in seen)
            threading.Event().wait(0.6)
            c.eq(sleeper_exits, [], 'a synchronisation under way: the short forced exit is cancelled, nothing left the process at the short bound', what='long timer')
        gate2.set()
        until(ss.DONE.is_set)
        c.ok(seen.get('gap') is not None and abs(seen['gap'] - (DS.TIMEOUT - 0.1)) < 5, seen, 'the settlement is given the lock deadline of the synchronisation', what='lock deadline')
        c.ok('"lock": "sync"' in seen.get('mark', '').replace('":"', '": "') and str(int(time.time()))[:5] in seen.get('mark', ''), seen.get('mark'), 'the mark says « sync » and carries the long date', what='mark sync')
        # ---- Sécurisation C1 (0b636b249b): EVERY git subprocess of data_sync goes through the one launching point that declares it, so the stop knows what it waits for
        import ast
        tree = ast.parse(open(os.path.join(str(c.root), 'tools', 'data_sync.py'), encoding='utf-8').read())
        where = set()
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            for call in [n for n in ast.walk(fn) if isinstance(n, ast.Call)]:
                f = call.func
                if isinstance(f, ast.Attribute) and f.attr in ('run', 'Popen', 'check_output', 'check_call') and isinstance(f.value, ast.Name) and f.value.id == 'subprocess':
                    where.add(fn.name)
        c.ok(where <= {'_run', '_essai'}, sorted(where), 'C1: the only functions of data_sync that launch a subprocess are the one launching point (_run) and the module\'s own self-test', what='one point')
        seen_left = []

        def fake_run(cmd, **kw):
            seen_left.append(DS.left())
            return types.SimpleNamespace(returncode=0, stdout='', stderr='')
        with mock.patch.object(DS.subprocess, 'run', fake_run):
            DS.git(tmp, 'status')
            DS._run(['git', 'ls-files'], capture_output=True, timeout=7)
        c.ok(len(seen_left) == 2 and DS.TIMEOUT - 2 < seen_left[0] <= DS.TIMEOUT and 5 < seen_left[1] <= 7 and DS.left() == 0, seen_left, 'C1: a git command is declared for its own delay while it runs, and nothing is left declared afterwards', what='declared')
        # ---- Sécurisation C2: the forced exit of a stop that waits for a synchronisation is not frozen at the estimate: while a declared git command lives it is re-armed (the mark rewritten), up to the ceiling
        hits, said3 = [], []
        key = threading.get_ident() + 1
        DS.ACTIVE[key] = time.time() + 0.6
        ss.bind(Srv(), root, lambda: None)
        with mock.patch.object(sj, 'sync_running', lambda: True):
            ss._forced_sync(hits.append, said3.append, 0.05, time.monotonic() + 30)
            c.ok(hits == [] and '"lock": "sync"' in open(ss.mark_path(root), encoding='utf-8').read().replace('":"', '": "'), [hits, said3], 'C2: a git command under way at the estimated date: no forced exit, the mark is rewritten for the new date', what='rearmed')
            until(lambda: hits)
        DS.ACTIVE.pop(key, None)
        c.eq((hits, os.path.exists(ss.mark_path(root))), ([0], False), 'C2: once no declared command lives, the forced exit comes and the mark goes', what='then exit')
        hits[:] = []
        DS.ACTIVE[key] = time.time() + 30
        with mock.patch.object(sj, 'sync_running', lambda: True):
            ss._forced_sync(hits.append, said3.append, 0.05, time.monotonic() - 1)
        DS.ACTIVE.pop(key, None)
        c.ok(hits == [0] and said3 and 'Plafond' in said3[-1], [hits, said3], 'C2: at the ceiling with a command still alive the exit comes anyway and says so', what='ceiling')
        with mock.patch.object(sj, 'sync_running', lambda: True), mock.patch.object(jv.lock_watch, 'states', lambda now=None: []):
            DS.ACTIVE[key] = time.time() + 0.6
            t0 = time.monotonic()
            sj.settle(None, time.monotonic(), time.monotonic() + 0.05, ceiling=time.monotonic() + 10)
            waited_cmd = time.monotonic() - t0
            DS.ACTIVE[key] = time.time() + 30
            t0 = time.monotonic()
            sj.settle(None, time.monotonic(), time.monotonic() + 0.05, ceiling=time.monotonic() + 0.4)
            waited_ceiling = time.monotonic() - t0
            DS.ACTIVE.pop(key, None)
        c.ok(0.4 < waited_cmd < 3 and 0.3 < waited_ceiling < 3, [waited_cmd, waited_ceiling], 'C2: settle waits past the estimate while a declared command lives, and stops at the ceiling', what='settle waits')
        # real git: the stop interrupts a pass BETWEEN two commands; the state left is the one of a failure, the next pass finishes
        import json as _json
        DS.STOPPING.clear()      # the stops above set it

        def g(cwd, *a):
            r = subprocess.run(['git', '-C', str(cwd), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
            return r.returncode, (r.stdout + r.stderr).strip()
        remote, a_dir, b_dir = (os.path.join(tmp, x) for x in ('remote.git', 'A', 'B'))
        g(tmp, 'init', '-q', '--bare', '-b', 'main', remote)
        g(tmp, 'clone', '-q', remote, a_dir)
        for d in (a_dir,):
            g(d, 'config', 'user.name', 'essai')
            g(d, 'config', 'user.email', 'essai@example.invalid')
        rel = os.path.join('cr', 'ABC', 'x~1.json')
        os.makedirs(os.path.dirname(os.path.join(a_dir, rel)))
        open(os.path.join(a_dir, rel), 'w', encoding='utf-8').write(_json.dumps({'updated_at': '2026-10-29T10:00:00Z', 'v': 0}))
        c.ok(DS.run(a_dir, 'AAA')['ok'], '', 'the first pass of A sends the file', what='git A')
        real_git = DS.git
        stops_at = {'push': False}

        def stopping_git(data, *args, **kw):
            if args and args[0] == 'push' and not stops_at['push']:
                stops_at['push'] = True
                DS.STOPPING.set()      # the stop is asked while the pass is between two commands: the push never starts
            return real_git(data, *args, **kw)
        open(os.path.join(a_dir, rel), 'w', encoding='utf-8').write(_json.dumps({'updated_at': '2026-10-29T11:00:00Z', 'v': 'A'}))
        with mock.patch.object(DS, 'git', stopping_git):
            r = DS.run(a_dir, 'AAA')
        c.ok(not r['ok'] and not r['pushed'] and stops_at['push'], _json.dumps(r, ensure_ascii=False)[:300], 'a pass stopped between two git commands does not push and says it failed', what='interrupted')
        c.eq(g(remote, 'log', '--oneline', 'main')[1].count('\n') + 1, 1, 'the remote has not received the commit of the interrupted pass', what='remote untouched')
        c.eq(getattr(DS._PASS, 'on', None), False, 'the pass flag is released with the pass', what='flag released')
        c.eq(DS.git(a_dir, 'rev-parse', '--is-inside-work-tree')[0], 0, 'outside a pass (any other thread), a git command still goes with the stop asked', what='outside pass')
        DS.STOPPING.clear()
        c.ok(DS.run(a_dir, 'AAA')['ok'], '', 'the next pass finishes the work: the state left was the one of a failure', what='next pass')
        c.eq(g(remote, 'log', '--oneline', 'main')[1].count('\n') + 1, 2, 'and the remote has the commit now', what='remote has')
        # a merge left pending by an interruption (the power cut of settle's own doc): no command goes to cancel it while stopping, the next pass cancels it
        head = g(a_dir, 'rev-parse', 'HEAD')[1]
        open(os.path.join(a_dir, '.git', 'MERGE_HEAD'), 'w').write(head + '\n')
        DS.STOPPING.set()
        r = DS.run(a_dir, 'AAA')
        c.ok(not r['ok'] and not os.path.exists(os.path.join(a_dir, '.git', 'MERGE_HEAD')), _json.dumps(r, ensure_ascii=False)[:200], 'stopping: the pass runs no command but one: the cancel of a pending merge (data/ is not left in a merge); the rest of the pass fails', what='abort only')
        DS.STOPPING.clear()
        r = DS.run(a_dir, 'AAA')
        c.ok(r['ok'] and not os.path.exists(os.path.join(a_dir, '.git', 'MERGE_HEAD')), _json.dumps(r, ensure_ascii=False)[:200], 'the next pass finds nothing pending and finishes', what='settle next')
    finally:
        DS.STOPPING.clear()
        for p in procs:
            if p.poll() is None:
                p.kill()
            p.wait()
        ss.disarm()      # a stop leaves its forced exit armed until the process dies (main() may not return): the case that stops disarms what it armed, or the long timer of its synchronisation fires in the next case
        ss.bind(None, '', lambda: None)
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq(L.ROUTES[('GET', '/__setup/stop')][0], L.ROUTES[('POST', '/__setup/stop')][0], 'one handler for both verbs (suite_stop.route tells them apart)', what='one handler')
    for m in ('GET', 'POST'):
        c.eq(L.ROUTES.get((m, '/__setup/stop'))[1:], ('poste', False), f'{m} /__setup/stop is declared poste-only, not open to the relay', what=f'route {m}')
    c.ok(('POST', '/__setup/stop') in {(m, p) for m, p in L.ROUTES if p in L.ROUTE_OBJ} and L.ROUTE_BODY.get('/__setup/stop', 10 ** 9) <= 64, [L.ROUTE_BODY.get('/__setup/stop')], 'the POST body must be an object and is capped at 64 bytes before it is read', what='caps')
    src = c.root.joinpath('tools', 'launch.py').read_text(encoding='utf-8')
    c.ok('suite_stop.bind(srv, ROOT, lambda: REGEN, lambda: [*LAN[\'servers\'], RELAY.server])' in src and 'suite_stop.also(srv6)' in src and 'suite_stop.wait_previous(ROOT, say, port=a.port, state=STATE_ID, probe=ours)' in src and 'return suite_stop.finish()' in src, '', 'main() binds the interface server, the jobs and the other servers (::1, local network, relay), waits for a previous stop, and leaves only once a stop is settled', what='main')
    ship = c.root.joinpath('tools', 'publish_dist.py').read_text(encoding='utf-8')
    c.ok('suite_stop.py' in ship and 'suite_stop_jobs.py' in ship, '', 'both modules ship in the package', what='ships')
    c.ok('tools/.stopping.json' in c.root.joinpath('.gitignore').read_text(encoding='utf-8'), '', 'the mark of a stop is never versioned', what='ignored')


@case('K3214', 'A REAL synchronisation pass (tools/data_sync.py) stopped by « Stop the suite » (data_sync.STOPPING) after the k-th of its git commands, for EVERY k, in three passes (a push, a merge, a conflict that the pass refuses and cancels): the remote never goes back or sideways, the file of the workstation stays whole and unmarked, data/ is never left in a merge, no pass that went on after the stop says ok, and the next pass finishes (or refuses the conflict as the first one did)',
      'K', tags=('noreg-only',), static=True,
      rule='S\u00e9curisation 26 Dec (R4): an exception of git() swallowed by data_sync before a destructive step would show only in this sweep; the only command that still goes after the stop is exactly `merge --abort`. Slow (about 100 s: it is a sweep over real git repositories): play it alone, not in a gate list')
def k3214(c):
    import importlib
    import json as _json
    import os
    import shutil
    import subprocess
    import sys as _sys
    import tempfile
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    DS = importlib.import_module('data_sync')
    tmp = tempfile.mkdtemp(prefix='sog-sweep-')
    real_git = DS.git

    def g(cwd, *a):
        r = subprocess.run(['git', '-C', str(cwd), *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
        return r.returncode, (r.stdout + r.stderr).strip()
    try:
        # ---- Sécurisation R4: stop a REAL pass after the k-th git command, for EVERY k of the pass (a push and a merge pass): the remote never goes back or sideways, nothing of the
        #      workstation is lost, no conflict mark is left, and the next pass finishes (an exception of git() swallowed by data_sync would show here as a destructive step after the stop)
        def build(kind, tag):
            base = os.path.join(tmp, 'sw-' + tag)
            rem, wa, wb = (os.path.join(base, x) for x in ('remote.git', 'A', 'B'))
            os.makedirs(base)
            g(base, 'init', '-q', '--bare', '-b', 'main', rem)
            g(base, 'clone', '-q', rem, wa)
            g(wa, 'config', 'user.name', 'essai')
            g(wa, 'config', 'user.email', 'essai@example.invalid')
            put = lambda d, name, obj: (os.makedirs(os.path.dirname(os.path.join(d, 'cr', 'ABC', name)), exist_ok=True), open(os.path.join(d, 'cr', 'ABC', name), 'w', encoding='utf-8').write(_json.dumps(obj)))
            put(wa, 'x~1.json', {'updated_at': '2026-10-29T10:00:00Z', 'v': 0})
            assert DS.run(wa, 'AAA')['ok']
            g(base, 'clone', '-q', rem, wb)
            g(wb, 'config', 'user.name', 'essai')
            g(wb, 'config', 'user.email', 'essai@example.invalid')
            if kind == 'merge':      # the remote moved on (A sends another file) while B has a local file of its own
                put(wa, 'z~1.json', {'updated_at': '2026-10-29T11:00:00Z', 'v': 'A'})
                assert DS.run(wa, 'AAA')['ok']
            if kind == 'refused':      # both sides changed the same file: a merge in conflict that the pass refuses and cancels (merge --abort)
                put(wa, 'x~1.json', {'updated_at': '2026-10-29T11:00:00Z', 'v': 'A'})
                assert DS.run(wa, 'AAA')['ok']
                put(wb, 'x~1.json', {'updated_at': '2026-10-29T12:00:00Z', 'v': 'B'})
                return rem, wb
            put(wb, 'y~1.json', {'updated_at': '2026-10-29T12:00:00Z', 'v': 'B'})
            return rem, wb

        def sweep(kind):
            counted = []

            def counting(data, *args, **kw):
                counted.append(args[0] if args else '')
                return real_git(data, *args, **kw)
            rem, wb = build(kind, kind + '-n')
            with mock.patch.object(DS, 'git', counting):
                full = DS.run(wb, 'BBB')
            c.ok(full['ok'] != (kind == 'refused'), _json.dumps(full, ensure_ascii=False)[:200], f'sweep {kind}: the pass without a stop ' + ('refuses the conflict' if kind == 'refused' else 'works'), what=f'sweep {kind} full')
            fname = 'x~1.json' if kind == 'refused' else 'y~1.json'
            total, bad = len(counted), []
            for k in range(1, total):
                rem, wb = build(kind, f'{kind}-{k}')
                old = g(rem, 'rev-parse', 'main')[1]
                seen = []

                def stopping_after(data, *args, **kw):
                    seen.append(1)
                    if len(seen) == k + 1:
                        DS.STOPPING.set()
                    return real_git(data, *args, **kw)
                with mock.patch.object(DS, 'git', stopping_after):
                    r = DS.run(wb, 'BBB')
                DS.STOPPING.clear()
                new = g(rem, 'rev-parse', 'main')[1]
                texts = [open(os.path.join(wb, 'cr', 'ABC', n), encoding='utf-8').read() for n in (fname,) if os.path.exists(os.path.join(wb, 'cr', 'ABC', n))]
                marks = any(('<<<<<<<' in t or '>>>>>>>' in t) for t in texts)
                problems = []
                if r['ok'] and len(seen) > k:
                    problems.append('the pass went on after the stop and said ok')
                if new != old and g(rem, 'merge-base', '--is-ancestor', old, new)[0] != 0:
                    problems.append('the remote did not stay a descendant')
                if not texts or '"v": "B"' not in texts[0] or marks:
                    problems.append('the file of the workstation is lost or marked')
                if os.path.exists(os.path.join(wb, '.git', 'MERGE_HEAD')):
                    problems.append('data/ is left in a merge')
                nxt = DS.run(wb, 'BBB')
                if kind == 'refused':
                    if nxt['ok'] or 'refusé' not in nxt['message'] or os.path.exists(os.path.join(wb, '.git', 'MERGE_HEAD')):
                        problems.append('the next pass does not refuse as the first one did: ' + _json.dumps(nxt, ensure_ascii=False)[:120])
                elif not nxt['ok'] or g(rem, 'show', 'main:cr/ABC/y~1.json')[0] != 0:
                    problems.append('the next pass does not finish: ' + _json.dumps(nxt, ensure_ascii=False)[:120])
                if problems:
                    bad.append((k, counted[k - 1] if k <= len(counted) else '?', problems))
            c.ok(total >= 4 and not bad, [total, bad[:4]], f'sweep {kind}: a pass stopped after every k-th of its {total} git commands leaves the remote intact, the work of the workstation whole, and the next pass finishes', what=f'sweep {kind}')
        sweep('push')
        sweep('merge')
        sweep('refused')
    finally:
        DS.STOPPING.clear()
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3215', 'The waiting server (tools/suite_stop_wait.py): a launcher started while a stop finishes opens a fixed page that says what finishes and how many seconds at most, in the language of the browser among four (a closed table, the header is never written in the page); no suite route, no file read from the path, loopback only, Host checked, GET and HEAD only, no script; it answers the probe of launch.ours so a third click opens that page instead of a third launcher; it is closed before the real server takes the port and it never outlives the wait',
      'K', tags=('launcher',), static=True,
      rule='the ergonomist and S\u00e9curisation 26 Dec (W1-W6, L1-L5): a launcher without console has only a page to say « the suite is finishing its stop »; two writers never run at once. Red before: no tools/suite_stop_wait.py, wait_previous silent')
def k3215(c):
    import ast
    import http.client
    import importlib
    import os
    import shutil
    import socket
    import sys as _sys
    import tempfile
    import threading
    import time
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    sw = importlib.import_module('suite_stop_wait')
    ss = importlib.import_module('suite_stop')
    L = importlib.import_module('launch')
    tmp = tempfile.mkdtemp(prefix='sog-wait-')

    def free_port():
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            return s.getsockname()[1]

    def ask(port, method='GET', path='/', host=None, headers=None, addr='127.0.0.1'):
        cn = http.client.HTTPConnection(addr, port, timeout=5)
        try:
            cn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            cn.putheader('Host', host if host is not None else f'127.0.0.1:{port}')
            for k, v in (headers or {}).items():
                cn.putheader(k, v)
            cn.endheaders()
            r = cn.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            cn.close()
    try:
        # ---- the closed language table (L1) and the fixed page (L2, L3)
        c.eq([sw.lang_of(h) for h in (None, '', 'en-US,fr;q=0.8', 'de', 'ES', 'xx,zz', 'fr;q=<script>alert(1)</script>', 'pt-BR,es;q=0.4', '\x00\xff', 'a' * 100000)], ['fr', 'fr', 'en', 'de', 'es', 'fr', 'fr', 'es', 'fr', 'fr'], 'the language is one of four from a closed table, fr otherwise', what='lang_of')
        c.ok(sw.page('fr', 'sync', 7) == sw.page('zz', 'sync', 7) and sw.page('fr', 'writes', 7) == sw.page('fr', 'zz', 7), '', 'an unknown language or kind falls back to the closed values', what='fallback')
        for lg in sw.LANGS:
            for kind in sw.KINDS:
                html = sw.page(lg, kind, 42).decode('utf-8')
                c.ok('42' in html and f'lang="{lg}"' in html and '<script' not in html.lower() and 'http-equiv="refresh"' in html and sw.TOKEN in html, html[:200], f'{lg}/{kind}: the page carries the seconds, its language, a refresh and no script', what=f'page {lg} {kind}')
        expected = {
            ('sync', 'fr'): 'La suite finit de s\u2019arr\u00eater\u202f: elle termine une synchronisation des donn\u00e9es. Elle se rouvrira ici d\u2019elle-m\u00eame, dans 42 s au plus.',
            ('sync', 'en'): 'The suite is finishing its shutdown: it is completing a data synchronisation. It will reopen here by itself, within 42 s at most.',
            ('sync', 'de'): 'Die Suite wird noch beendet: Sie schlie\u00dft eine Datensynchronisierung ab. Sie \u00f6ffnet sich hier von selbst wieder, in h\u00f6chstens 42 s.',
            ('sync', 'es'): 'La suite est\u00e1 terminando de detenerse: est\u00e1 completando una sincronizaci\u00f3n de datos. Se volver\u00e1 a abrir aqu\u00ed sola, en 42 s como m\u00e1ximo.',
            ('writes', 'fr'): 'La suite finit de s\u2019arr\u00eater\u202f: elle termine d\u2019\u00e9crire ses donn\u00e9es. Elle se rouvrira ici d\u2019elle-m\u00eame, dans 42 s au plus.',
            ('writes', 'en'): 'The suite is finishing its shutdown: it is finishing writing its data. It will reopen here by itself, within 42 s at most.',
            ('writes', 'de'): 'Die Suite wird noch beendet: Sie schreibt ihre Daten zu Ende. Sie \u00f6ffnet sich hier von selbst wieder, in h\u00f6chstens 42 s.',
            ('writes', 'es'): 'La suite est\u00e1 terminando de detenerse: est\u00e1 terminando de escribir sus datos. Se volver\u00e1 a abrir aqu\u00ed sola, en 42 s como m\u00e1ximo.'}
        for (kind_, lg_), text_ in expected.items():
            body_ = sw.page(lg_, kind_, 42).decode('utf-8')
            c.ok(f'<p>{text_}</p>' in body_ and f'<title>SOG</title>' in body_ and f'<h1 style="font-size:1.3em">SOG</h1>' in body_, body_[-300:], f'{lg_}/{kind_}: the sentence of the ergonomist, written out, and the title « SOG »', what=f'words {lg_} {kind_}')
        c.ok(sw.TEXT['sync']['fr'].count('\u202f') == 1 and sw.TEXT['writes']['fr'].count('\u202f') == 1 and all('\u202f' not in sw.TEXT[k][lg] for k in sw.KINDS for lg in ('en', 'de', 'es')), '', 'a narrow no-break space before the French colon, none elsewhere', what='nnbsp')
        # ---- the server (W1, W3, L1-L5)
        port = free_port()
        kind = ['sync']
        servers = sw.start(port, L.STATE_ID, lambda: 33, lambda: kind[0])
        try:
            c.ok(len(servers) >= 1 and all(s.server_address[0] in ('127.0.0.1', '::1') for s in servers), [s.server_address for s in servers], 'W3: loopback only (127.0.0.1, ::1), never the local network', what='loopback')
            st, hd, body = ask(port)
            c.ok(st == 200 and b'33' in body and sw.TOKEN.encode() in body, [st, body[:100]], 'a GET answers the fixed page with the seconds', what='get')
            c.ok(hd.get('Content-Type') == 'text/html; charset=utf-8' and hd.get('X-Content-Type-Options') == 'nosniff' and hd.get('Cache-Control') == 'no-store'
                 and hd.get('Content-Security-Policy', '').startswith("default-src 'none'") and hd.get('Refresh') == str(sw.REFRESH_S) and hd.get('X-SOG-State') == L.STATE_ID, hd, 'L3: type, nosniff, no-store, CSP default-src none, Refresh, the state identity', what='headers')
            c.ok('script' not in hd.get('Content-Security-Policy', ''), hd.get('Content-Security-Policy'), 'L3: the policy lets no script', what='csp')
            for path in ('/../data/x', '/data/sia/base/x.json', '/__setup/status', '/config/repository_tree', '/%2e%2e/%2e%2e/etc/passwd', '/?x=<script>'):
                c.eq(ask(port, path=path)[2], body, f'L5/W1: the path {path!r} gives the same fixed page', what=f'path {path}')
            kind[0] = 'writes'
            c.ok(ask(port)[2] != body and b'33' in ask(port)[2], '', 'the kind of what finishes changes the sentence', what='kind')
            kind[0] = 'sync'
            fr = ask(port)[2]
            c.eq(ask(port, headers={'Accept-Language': 'fr;q=<script>alert(1)</script>'})[2], fr, 'L1: a booby-trapped Accept-Language gives the page of a known language', what='trap')
            c.eq(ask(port, headers={'Accept-Language': 'x' * 5000})[2], fr, 'L1: a very long Accept-Language gives the page of a known language', what='long')
            en = ask(port, headers={'Accept-Language': 'en-GB,en;q=0.9'})[2]
            c.ok(en != fr and b'lang="en"' in en and b'en-GB' not in en and b'0.9' not in en, en[:200], 'L1: a language of the table is chosen and nothing of the header is written in the page', what='en')
            st, hd, empty = ask(port, 'HEAD')
            c.ok(st == 200 and empty == b'' and hd.get('Content-Length') == str(len(fr)), [st, empty], 'L5: HEAD answers the headers without a body', what='head')
            for method in ('POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'):
                st, hd, b = ask(port, method)
                c.ok(st == 405 and hd.get('Allow') == 'GET, HEAD' and b == b'', [method, st], f'L5: {method} is refused (405, Allow GET, HEAD), no body read', what=f'405 {method}')
            for host in ('evil.example', 'evil.example:%d' % port, '127.0.0.1', '127.0.0.1:1', '0.0.0.0:%d' % port, '', '192.168.1.5:%d' % port):
                c.eq(ask(port, host=host)[0], 403, f'L4: Host {host!r} is refused', what=f'host {host}')
            for host in (f'127.0.0.1:{port}', f'localhost:{port}', f'LOCALHOST:{port}', f'[::1]:{port}'):
                c.eq(ask(port, host=host)[0], 200, f'L4: Host {host!r} is accepted', what=f'host ok {host}')
            s = socket.create_connection(('127.0.0.1', port), timeout=5)
            s.sendall(b'GET / HTTP/9.9\r\nHost: 127.0.0.1:%d\r\n\r\n' % port)
            raw = s.recv(4096)
            s.close()
            c.ok(raw.startswith(b'HTTP/') and b'9.9' not in raw.split(b'\r\n\r\n', 1)[-1], raw[:120], 'a malformed request gets a code and no recopied line', what='bad request')
            c.ok(L.ours(port), '', 'W2: launch.ours answers true: a third click opens this page instead of starting a third launcher', what='ours')
            if len(servers) == 2:
                c.eq(ask(port, host=f'[::1]:{port}', addr='::1')[0], 200, 'the ::1 server answers too', what='ipv6')
        finally:
            sw.stop(servers)
        c.ok(L.free(port), '', 'the port is free as soon as the servers are stopped', what='port freed')
        c.eq(sw.Wait.allow_reuse_address, _sys.platform != 'win32', 'the address is reused except on Windows (there it would allow two listeners; elsewhere the old launcher\'s TIME_WAIT connections must not stop the bind during the wait)', what='reuse')
        # ---- the source (W1): standard library only, no file, no suite module
        tree = ast.parse(open(os.path.join(str(c.root), 'tools', 'suite_stop_wait.py'), encoding='utf-8').read())
        mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        c.ok(mods == {'http.server', 'socket', 'sys', 'threading'} and not (names & {'open', 'os', 'subprocess', 'urllib', 'json', 'data_sync', 'state_roots'}), [sorted(mods), sorted(names & {'open', 'os', 'subprocess'})], 'W1: standard library only, no file opened, no suite module, no process', what='imports')
        # ---- wait_previous: the page is up during the wait, a second launcher does not wait, the port is free at the end, the mark goes
        root = os.path.join(tmp, 'root')
        os.makedirs(root)
        ss.bind(None, root, lambda: None)
        port = free_port()
        lines, lines2, res = [], [], {}
        ss.mark(root, int(time.time()) + 4, 'sync')
        t = threading.Thread(target=lambda: res.update(first=ss.wait_previous(root, lines.append, port=port, state=L.STATE_ID, probe=lambda p: False)), daemon=True)
        t.start()
        deadline = time.time() + 5
        page_seen = b''
        while time.time() < deadline and not page_seen:
            try:
                page_seen = ask(port)[2]
            except OSError:
                time.sleep(0.05)
        c.ok(b'lang=' in page_seen and sw.TOKEN.encode() in page_seen, page_seen[:100], 'during the wait the page of the waiting server is served on the port of the suite', what='page up')
        t2 = time.monotonic()
        second = ss.wait_previous(root, lines2.append, port=port, state=L.STATE_ID, probe=L.ours)
        c.ok(second == 0 and time.monotonic() - t2 < 2 and lines2 == [] and os.path.exists(ss.mark_path(root)), [second, lines2], 'W2: a second launcher finds the waiting server answering: it does not wait, says nothing and leaves the mark', what='second')
        t.join(15)
        c.ok(not t.is_alive() and res.get('first', 0) >= 2 and not os.path.exists(ss.mark_path(root)) and L.free(port), res, 'W5: the wait ends at the date of the mark, the mark is removed and the port is free before the real server takes it', what='ends')
        c.ok(len(lines) == 1 and 'synchronisation' in lines[0], lines, 'the console says what finishes, once', what='console')
        # a port that is not free: the wait goes on at the console only, nothing is hijacked
        busy = socket.socket()
        busy.bind(('127.0.0.1', 0))
        busy.listen(1)
        bp = busy.getsockname()[1]
        clock = [1000.0]
        ss.mark(root, 1003, 'sync')
        lines3 = []
        got = ss.wait_previous(root, lines3.append, clock=lambda: clock[0], sleep=lambda n: clock.__setitem__(0, clock[0] + n), port=bp, state=L.STATE_ID, probe=lambda p: False)
        busy.close()
        c.ok(got == 3 and len(lines3) == 1, [got, lines3], 'a port that is not free: no page, the wait goes on at the console only', what='busy')
        # a stale or capped mark opens no server at all
        lines4 = []
        ss.mark(root, 10 ** 11)
        started = []
        with mock.patch.object(sw, 'start', lambda *a: started.append(a) or []):
            ss.wait_previous(root, lines4.append, port=free_port(), state=L.STATE_ID, probe=lambda p: False)
        c.eq((started, os.path.exists(ss.mark_path(root))), ([], False), 'a mark that promises too much opens no waiting server', what='capped')
        src = open(os.path.join(str(c.root), 'tools', 'launch.py'), encoding='utf-8').read()
        c.ok('suite_stop.wait_previous(ROOT, say, port=a.port, state=STATE_ID, probe=ours)' in src, '', 'main() gives the waiting server the port, the state identity and the probe of ours()', what='main')
        pd = open(os.path.join(str(c.root), 'tools', 'publish_dist.py'), encoding='utf-8').read()
        c.ok('suite_stop_wait.py' in pd, '', 'the module ships in the package', what='ships')
    finally:
        ss.bind(None, '', lambda: None)
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3216', '`GET /__setup/status` also says how the suite was installed and started (SOG-0984): `form` (null for the ZIP, else windows, deb, rpm or macos, read from the marker; a refused marker reads as null, the status never fails for it) and `script` (the name of the script that started the launcher: lancer.cmd, lancer.sh or lancer.command, from SOG_START, checked against the closed list, else null: never a path or a command line); the three scripts put their own name there and lancer.command, which hands over to lancer.sh, keeps its own',
      'K', tags=('launcher',), static=True,
      rule='V3 Frame request through the relay, 26 Dec 2026 (SOG-0984): the frame must not say « relaunch lancer.cmd » to someone whose suite came from a package; the route is public to the local network and the relay, so only closed words leave. Red before: no form, no script in the status')
def k3216(c):
    import importlib
    import os
    import shutil
    import subprocess
    import sys as _sys
    import tempfile
    _sys.path.insert(0, str(c.root / 'tools'))
    sr = importlib.import_module('state_roots')
    tmp = tempfile.mkdtemp(prefix='sog-form-')
    try:
        c.eq(sr.status_fields(tmp, {}), {'form': None, 'script': None}, 'no marker, no script: the ZIP form started by hand', what='zip')
        open(os.path.join(tmp, sr.MARKER), 'w', encoding='utf-8', newline='').write('deb\n')
        c.eq(sr.status_fields(tmp, {'SOG_START': 'lancer.sh'}, device=True), {'form': None, 'script': None}, 'a device of the local network or the relay reads nothing of the workstation', what='device')
        c.eq(sr.status_fields(tmp, {'SOG_START': 'lancer.sh'}, device=False), {'form': 'deb', 'script': 'lancer.sh'}, 'the workstation itself reads both', what='station')
        os.remove(os.path.join(tmp, sr.MARKER))
        for word in sr.FORMS:
            open(os.path.join(tmp, sr.MARKER), 'w', encoding='utf-8', newline='').write(word + '\n')
            c.eq(sr.status_fields(tmp, {'SOG_START': 'lancer.sh'}), {'form': word, 'script': 'lancer.sh'}, f'the marker word {word} is the form', what=f'form {word}')
        for bad in ('', 'other', 'windows extra', 'x' * 500, '../windows'):
            open(os.path.join(tmp, sr.MARKER), 'w', encoding='utf-8', newline='').write(bad)
            c.eq(sr.status_fields(tmp, {})['form'], None, f'a marker the launcher refuses ({bad[:12]!r}) reads as null, the status does not fail', what=f'bad {bad[:8]}')
        os.remove(os.path.join(tmp, sr.MARKER))
        for name in sr.START_NAMES:
            c.eq(sr.status_fields(tmp, {'SOG_START': name})['script'], name, f'{name} is a name of the closed list', what=name)
        for bad in ('', 'lancer', 'LANCER.CMD', '/usr/bin/sog-suite', 'C:\\x\\lancer.cmd', 'lancer.cmd extra', 'lancer.sh\n', None, 5, ['lancer.sh']):
            c.eq(sr.status_fields(tmp, {'SOG_START': bad})['script'], None, f'{bad!r} is not a name of the list: null', what=f'bad script {str(bad)[:10]}')
        c.eq(sr.START_NAMES, ('lancer.cmd', 'lancer.sh', 'lancer.command'), 'the closed list of three names, the ones the repository ships', what='names')
        for name in sr.START_NAMES:
            c.ok((c.root / name).is_file(), name, f'{name} exists at the root of the suite', what=f'file {name}')
        cmd = (c.root / 'lancer.cmd').read_bytes().decode('ascii')
        sh = (c.root / 'lancer.sh').read_text(encoding='utf-8')
        mac = (c.root / 'lancer.command').read_text(encoding='utf-8')
        c.ok('set SOG_START=lancer.cmd' in cmd and cmd.index('set SOG_START=lancer.cmd') < cmd.index('tools\\launch.py %*'), '', 'lancer.cmd names itself before it starts the launcher', what='cmd')
        c.ok('SOG_START="${SOG_START:-lancer.sh}"' in sh and 'export SOG_START' in sh and sh.index('export SOG_START') < sh.index('exec "$PY" tools/launch.py'), '', 'lancer.sh names itself unless its caller already did, then exports it before the launcher', what='sh')
        c.ok('SOG_START=lancer.command' in mac and 'export SOG_START' in mac and mac.index('export SOG_START') < mac.index('exec sh ./lancer.sh'), '', 'lancer.command names itself before it hands over to lancer.sh, which keeps it', what='command')
        sh_bin = shutil.which('sh')
        if sh_bin:
            for script in ('lancer.sh', 'lancer.command'):
                r = subprocess.run([sh_bin, '-n', str(c.root / script)], capture_output=True, text=True)
                c.ok(r.returncode == 0, r.stderr[:200], f'{script} still parses as a shell script', what=f'sh -n {script}')
        src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        i = src.index("@route('GET', '/__setup/status'")
        c.ok('**state_roots.status_fields(ROOT, device=self._lan() or self._relay())' in src[i:i + 2500], '', 'the status route adds the two closed fields', what='route')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3217', 'A suite without git (installed by a package or an archive) says its version in the status (`version`): the release block of config/repository_tree, version and date, without SHA or commit time; a missing or unreadable block still says null',
      'K', tags=('launcher',), static=True,
      rule='Ergonomist reading of the installed-form runs through the relay, 26 Dec 2026: « version de /__setup/status vaut null dans les deux formes installées, car il n\'y a pas de git; lis-la dans le bloc release de config/repository_tree ». Red before: launch.suite_version() was None on any folder without .git, so an installed suite could not say which version it was (K2588 said so)')
def k3217(c):
    import importlib
    import os
    import shutil
    import tempfile
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    O, L = importlib.import_module('outbound'), importlib.import_module('launch')
    tmp = tempfile.mkdtemp(prefix='sog-relstamp-')
    saved = (L.ROOT, dict(L._suite_version))
    try:
        def tree(name, text):
            d = os.path.join(tmp, name)
            os.makedirs(os.path.join(d, 'config'))
            with open(os.path.join(d, 'config', 'repository_tree'), 'w', encoding='utf-8', newline='') as f:
                f.write(text)
            return d
        rel = 'window.REPOSITORY_TREE = {\n  release:{date:"2026-01-01",version:"9.9.9-test",id:"XPS-9.9.9-test",repository:{web:"https://example.org/p"}},\n};\n'
        a = tree('a', rel)
        c.eq(O.release_stamp(a), {'version': '9.9.9-test', 'date': '2026-01-01', 'time': '', 'web': None}, 'the release block gives version and date, no time', what='stamp')
        c.eq(O.release_stamp(a, 'https://example.org/p')['web'], 'https://example.org/p', 'the web address given is carried', what='web')
        c.eq(O.release_stamp(tree('b', 'window.REPOSITORY_TREE = { release:{version:"1.2.3"} };'))['date'], '', 'no date in the block: the date is empty, the version still said', what='no date')
        c.eq(O.release_stamp(tree('c', 'window.REPOSITORY_TREE = { nothing:1 };')), None, 'no release block: None', what='no block')
        c.eq(O.release_stamp(os.path.join(tmp, 'absent')), None, 'no file: None', what='no file')
        L.ROOT = a
        L._suite_version.update(at=0.0, v=None)
        v = L.suite_version()
        c.eq((v or {}).get('version'), '9.9.9-test', 'the launcher status of a folder without .git says the release version, without a SHA', what='status')
        c.eq((v or {}).get('web'), 'https://example.org/p', 'and the public address of the code repository, as with git', what='status web')
        c.ok('+' not in (v or {}).get('version', '+'), '', 'no « + » SHA suffix without git', what='no sha')
    finally:
        L.ROOT = saved[0]
        L._suite_version.update(saved[1])
        shutil.rmtree(tmp, ignore_errors=True)


@case('K3218', 'The help of the launcher (`--help`) does not call the suite « DEFA »: the user said « defa virtual disparaît partout »',
      'K', tags=('launcher',), static=True,
      rule='The user, 26 Dec 2026 (through the relay): « defa virtual disparaît partout ». The description of the argument parser said « Lanceur de la suite DEFA ». Red before: the help text contained « DEFA »')
def k3218(c):
    r = subprocess.run([sys.executable, '-I', str(c.root / 'tools' / 'launch.py'), '--no-sim', '--help'], capture_output=True, timeout=60,
                       env={k: v for k, v in os.environ.items() if k != 'SOG_TEST_PROFILE'})
    out = r.stdout.decode('utf-8', 'replace')
    c.ok(r.returncode == 0 and 'usage' in out.lower(), out[:200] + r.stderr.decode('utf-8', 'replace')[:200], 'the help prints and exits 0', what='help runs')
    c.ok('DEFA' not in out.upper(), '', 'the help says no « DEFA »', what='no DEFA')
    c.ok('SOG' in out, '', 'it names the suite SOG', what='names SOG')


@case('K3219', 'Données: the FOUR WAYS of a source (automatic download, download now, read the Downloads folder, choose the file) are written in ONE place, modules/data/ways.js: a closed list of causes, a table written for the sources that are not profiles, a derivation for the profiles of the index; every source of the catalogue and of the index gets its four ways, a gap of the code is pinned (closing one is a deliberate edit)',
      'K', tags=('data',), static=True,
      rule='The user, 24 Dec 2026: « Dans données, comme pour tout le reste : * téléchargement auto * Téléchargement manuel * Lire le dossier téléchargements * Choisir le fichier. Toutes les sources doivent être uniformes sur ce modèle. » (the ergonomist, 26 Dec: ONE model of line, a way that does not exist is justified in writing in the table). Red before: no such table; every row of the screen named its own gestures')
def k3219(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    root = c.root
    rd = lambda f: (root / 'modules' / 'data' / f).read_text(encoding='utf-8')
    c.ok("'ways.js'" in rd('meta.js'), '', 'ways.js is one of the files of the module (meta.files: offline from the first visit)', what='meta')
    c.eq(re.findall(r"from\s+'([^']+)'", rd('ways.js')), ['./sources_index.js'], 'ways.js imports the index of the sources alone', what='imports')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the table was not run')
        return
    script = r"""
const fs = require('fs');
global.window = global; global.self = global;
for (const f of ['airac.js', 'catalogue.js']) (0, eval)(fs.readFileSync('frame/aerodb/' + f, 'utf8'));
const src = fs.readFileSync('modules/data/ways.js', 'utf8').replace(/import\s*\{[^}]*\}\s*from\s*'[^']+';/, 'const sourcesIndex = () => [];').replace(/^export /gm, '');
const A = new Function(src + '\nreturn { WAYS, WHY, JUSTIFIED, OWN, waysOf, waysFor, drawnWays, gaps };')();
const idx = JSON.parse(fs.readFileSync('frame/aerodb/sources/index.json', 'utf8')).sources;
const cat = global.AeroCatalogue.SOURCES;
const ok = v => v === 1 || A.WHY.includes(v);
const all = {};
for (const s of cat) if (s.status === 'used' && !all[s.id]) { const p = idx.find(x => x.id === s.id); all[s.id] = A.waysOf(s.id, { intake: p ? p.intake : [], fetch: s.fetch }); }
for (const p of idx) if (!all[p.id]) all[p.id] = A.waysOf(p.id, { intake: p.intake });
for (const id of Object.keys(A.OWN)) if (!all[id]) all[id] = A.waysOf(id);
const gaps = [];
for (const [id, w] of Object.entries(all)) for (const g of A.gaps(w)) gaps.push(id + ':' + g.way + ':' + g.why);
const badOwn = Object.entries(A.OWN).filter(([id, o]) => A.WAYS.some(k => !ok(o[k])) || Object.keys(o).length !== 4).map(([id]) => id);
console.log(JSON.stringify({
  ways: A.WAYS, why: A.WHY, justified: A.JUSTIFIED,
  count: Object.keys(all).length,
  complete: Object.entries(all).filter(([id, w]) => A.WAYS.some(k => !ok(w[k])) || Object.keys(w).join() !== A.WAYS.join()).map(([id]) => id),
  badOwn, gaps,
  sia: all.sia, basulm: all.basulm, scoop: all.scoop, weather: all.weather, lgs: all.lgs, anslt: all.anslt, navpt: all.navpt, eans: all.eans,
  drawn: [A.drawnWays(all.sia), A.drawnWays(all.weather), A.drawnWays(all.scoop), A.drawnWays(all.nat), A.drawnWays(null)],
  profiles: idx.every(p => all[p.id] !== undefined),
  catalogue: cat.filter(s => s.status === 'used').every(s => all[s.id] !== undefined),
  unknown: [A.waysOf('zz_new', { intake: ['deposit-package'] }), A.waysOf('zz_new2', {}), A.waysOf('zz_new3', { intake: ['fetch', 'deposit-pdf'] })]
}));
"""
    r = subprocess.run([node, '-e', script], cwd=str(root), capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.ok(r.returncode == 0, (r.stderr or r.stdout)[:300], 'the table runs under Node', what='node')
    if r.returncode != 0:
        return
    out = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq(out['ways'], ['auto', 'manual', 'folder', 'choose'], 'the four ways, in the order of the user', what='ways')
    c.eq(out['why'], ['page', 'access', 'open', 'no-file', 'licence', 'delivered', 'no-reader', 'not-built'], 'the closed list of causes', what='why')
    c.eq(out['justified'], ['page', 'access', 'open', 'no-file', 'licence', 'delivered'], 'the causes that are not a gap of the code', what='justified')
    c.eq(out['complete'], [], 'every source has its four ways, each « 1 » or a cause of the list', what='complete')
    c.eq(out['badOwn'], [], 'every written entry (OWN) has exactly the four ways', what='own')
    c.ok(out['profiles'] and out['catalogue'], '', 'every profile of the index and every used source of the catalogue is in the table', what='covered')
    c.eq(out['sia'], {'auto': 'page', 'manual': 'page', 'folder': 1, 'choose': 1}, 'SIA: the order is on the publisher page; Downloads and the chooser exist', what='sia')
    c.eq(out['basulm'], {'auto': 'delivered', 'manual': 'delivered', 'folder': 1, 'choose': 1}, 'BASULM: the list is delivered with the suite; Downloads and the chooser update it', what='basulm')
    c.eq(out['scoop'], {'auto': 'delivered', 'manual': 'licence', 'folder': 'not-built', 'choose': 'not-built'}, 'scooping zones: the compiled list is delivered; the official document never enters (a link); the file ways are to build', what='scoop')
    c.eq(out['weather'], {'auto': 1, 'manual': 1, 'folder': 'no-file', 'choose': 'no-file'}, 'the world synoptic: taken by the launcher, no file by hand', what='weather')
    c.eq(out['lgs'], {'auto': 1, 'manual': 1, 'folder': 'open', 'choose': 'open'}, 'a source taken by the launcher alone: no file by hand is ever needed', what='open')
    c.eq(out['anslt'], {'auto': 'access', 'manual': 1, 'folder': 'no-reader', 'choose': 'access'}, 'an EAD-only source: the user\'s own access, never automatic', what='ead')
    c.eq(out['navpt'], {'auto': 1, 'manual': 1, 'folder': 1, 'choose': 1}, 'a source with the four ways', what='navpt')
    c.eq(out['eans'], {'auto': 1, 'manual': 1, 'folder': 'not-built', 'choose': 1}, 'a package source: Downloads is to build', what='eans')
    c.eq(out['drawn'], [['folder', 'choose'], ['auto', 'manual'], [], [], []], 'only the ways that exist are drawn, in order; a way justified or missing is never drawn', what='drawn')
    c.eq(out['unknown'], [{'auto': 'page', 'manual': 'page', 'folder': 'not-built', 'choose': 1}, {'auto': 'page', 'manual': 'page', 'folder': 'no-reader', 'choose': 'no-reader'},
                          {'auto': 1, 'manual': 1, 'folder': 'not-built', 'choose': 1}], 'a profile added later has its four ways derived from its intake, without touching ways.js', what='derived')
    PINNED = ['sia_helistations:choose:no-reader', 'aimbe:folder:not-built', 'lvnl:folder:not-built', 'eans:folder:not-built', 'sloveniacontrol:folder:not-built', 'albcontrol:folder:not-built',
              'kazaeronavigatsia:folder:not-built', 'sia_eaip_html:folder:not-built', 'anslt:folder:no-reader', 'hungarocontrol:folder:no-reader', 'vac:choose:not-built', 'scoop:folder:not-built',
              'scoop:choose:not-built', 'pelicandromes:folder:not-built', 'pelicandromes:choose:not-built']
    c.eq(sorted(out['gaps']), sorted(PINNED), 'the gaps of the code are pinned: closing one is an edit of this list, with its case', what='gaps')

@case('K3220', 'Données: the ONE template of the line of ways (waysParts): the sentence of way 1 for the closed line, then ways 2 to 4 in order inside the open source; the link of the publisher page in the place of way 2 for page and licence, the EAD phrases for access; an off button keeps its place and its cause is written ONCE; nothing is drawn for open, no-file, no-reader, not-built',
      'K', tags=('data',), static=True,
      rule='The ergonomist, 26 Dec 2026: the ways are the MODEL of the line, read in the open source in the order 1 to 4, not a wall of buttons under each source; a way that does not exist draws nothing, except page and licence (the existing link « Ouvrir la page de l\'éditeur » in the place of way 2) and access (the existing EAD phrases); delivered files say « Livré avec la suite. » then the file ways. Red before: no template')
def k3220(c):
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the template was not run')
        return
    script = r"""
const fs = require('fs');
const src = fs.readFileSync('modules/data/ways.js', 'utf8').replace(/import\s*\{[^}]*\}\s*from\s*'[^']+';/, 'const sourcesIndex = () => [];').replace(/^export /gm, '');
const A = new Function(src + '\nreturn { waysOf, waysParts };')();
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const words = { autoOn: 'ON', autoOff: 'OFF', delivered: 'DEL', page: 'PAGE' };
const g = { manual: { label: 'Télécharger', attrs: 'data-verb="fetch"' }, folder: { label: 'Prendre', attrs: 'data-verb="pickup"' }, choose: { label: 'Choisir', attrs: 'data-act="zone-upload"' } };
const off = { manual: { ...g.manual }, folder: { ...g.folder, off: true, why: '<span>CAUSE</span>' }, choose: { ...g.choose, off: true, why: '<span>CAUSE</span>' } };
const P = (w, o) => A.waysParts('s', w, { esc, words, gestures: g, ...o });
const all = { auto: 1, manual: 1, folder: 1, choose: 1 };
console.log(JSON.stringify({
  all: P(all),
  page: P({ auto: 'page', manual: 'page', folder: 1, choose: 1 }, { pageUrl: 'https://example.org/p' }),
  pageNoUrl: P({ auto: 'page', manual: 'page', folder: 1, choose: 1 }, { pageUrl: 'http://example.org/p' }),
  licence: P({ auto: 'delivered', manual: 'licence', folder: 'not-built', choose: 'not-built' }, { pageUrl: 'https://example.org/o' }),
  access: P({ auto: 'access', manual: 'access', folder: 1, choose: 'access' }, { access: '<p>EAD</p>' }),
  delivered: P({ auto: 'delivered', manual: 'delivered', folder: 1, choose: 1 }, { note: '© BASULM' }),
  weather: P({ auto: 1, manual: 1, folder: 'no-file', choose: 'no-file' }),
  nothing: [P({ auto: 'no-file', manual: 'no-file', folder: 'no-file', choose: 'no-file' }), P(null), A.waysParts('s', all)],
  causeOnce: A.waysParts('s', all, { esc, words, gestures: off }),
  noGesture: A.waysParts('s', all, { esc, words, gestures: { choose: g.choose } }),
  escaped: A.waysParts('a"b', { choose: 1 }, { esc, gestures: { choose: { label: '<b>' } } })
}));
"""
    r = subprocess.run([node, '-e', script], cwd=str(c.root), capture_output=True, text=True, encoding='utf-8', timeout=60)
    c.ok(r.returncode == 0, (r.stderr or r.stdout)[:300], 'the template runs under Node', what='node')
    if r.returncode != 0:
        return
    o = json.loads(r.stdout.strip().splitlines()[-1])
    a = o['all']
    c.eq(a['head'], 'ON', 'way 1 is the sentence of the closed line', what='head')
    c.eq(a['body'], '<div class="d-ways d-zact" data-ways="s" data-ways-drawn="manual folder choose"><button type="button" data-way="manual" data-verb="fetch">Télécharger</button> '
                    '<button type="button" data-way="folder" data-verb="pickup">Prendre</button> <button type="button" data-way="choose" data-act="zone-upload">Choisir</button></div>', 'ways 2 to 4 in order, one paragraph', what='order')
    c.eq(a['drawn'], ['auto', 'manual', 'folder', 'choose'], 'the ways drawn', what='drawn')
    c.eq(o['page']['head'], 'OFF', 'a source to download by the user says so (page)', what='page head')
    c.eq(o['page']['body'].split('</a>')[0].split('<div')[1].split('>', 1)[1], '<a data-way="manual" href="https://example.org/p" target="_blank" rel="noopener noreferrer">PAGE', 'the link of the publisher page takes the place of way 2 (https, new tab)', what='page link')
    c.ok('<a ' not in o['pageNoUrl']['body'] and 'data-way="manual"' not in o['pageNoUrl']['body'], '', 'no https address: no link, nothing invented', what='no url')
    c.ok(o['licence']['head'] == 'DEL' and '<a data-way="manual" href="https://example.org/o"' in o['licence']['body'] and 'folder' not in o['licence']['drawn'], '', 'scooping zones: delivered, the official document is a link, the file ways not built are not drawn', what='licence')
    c.eq(o['access']['head'], 'OFF', 'an EAD source: to download by the user', what='access head')
    c.ok(o['access']['body'].startswith('<div class="d-ways d-zact" data-ways="s" data-ways-drawn="manual folder"><p>EAD</p>'), '', 'the EAD phrases of the family take the place of way 2', what='access')
    c.eq(o['delivered']['head'], 'DEL © BASULM', 'delivered files say so, then the note', what='delivered')
    c.eq(o['delivered']['drawn'], ['auto', 'folder', 'choose'], 'delivered: no way 1 button, no way 2, then the file ways', what='delivered ways')
    c.eq(o['weather']['body'].count('<button'), 1, 'the world synoptic: a single button (download), no file way', what='weather')
    c.eq(o['nothing'], [{'head': '', 'body': '', 'drawn': []}] * 3, 'a source with nothing to draw has no block', what='nothing')
    c.eq(o['causeOnce']['body'].count('CAUSE'), 1, 'two off buttons with the same cause: written ONCE', what='cause once')
    c.eq(o['causeOnce']['body'].count(' disabled'), 2, 'both keep their place, disabled', what='disabled')
    c.eq(o['noGesture']['drawn'], ['auto', 'choose'], 'a way whose family gives no gesture is not drawn', what='no gesture')
    c.eq(o['escaped']['body'], '<div class="d-ways d-zact" data-ways="a&quot;b" data-ways-drawn="choose"><button type="button" data-way="choose">&lt;b&gt;</button></div>', 'the source and the label are escaped', what='escaped')


@case('K3221', 'Données: the line of ways is DRAWN from ways.js in ways_line.js with no word of its own (« Télécharger », « Prendre le fichier téléchargé », « Choisir le fichier… », « Livré avec la suite. » are the words of the screen), the new words are in four languages, and the two words that frame/aerodb already carries (the publisher page, the missing file of Downloads) are READ from aerodb.words() (frame/aerodb/words.js), never copied',
      'K', tags=('data',), static=True,
      rule='The ergonomist, 26 Dec 2026: every existing word is READ at its source or comes out in a common file that both read, never a copy; the new words of way 1 are « Le lanceur le télécharge seul. » / « À télécharger vous-même. » (four languages); the maquette modules/data/maquette/quatre_voies.html is the screen of the open source at 390. Red before: no renderer, no words')
def k3221(c):
    rd = lambda *p: c.root.joinpath(*p).read_text(encoding='utf-8')
    line, texts, meta, mod = rd('modules', 'data', 'ways_line.js'), rd('modules', 'data', 'texts.js'), rd('modules', 'data', 'meta.js'), rd('modules', 'data', 'module.js')
    c.ok("'ways_line.js'" in meta, '', 'ways_line.js is one of the files of the module (meta.files)', what='meta')
    c.eq(sorted(re.findall(r"from\s+'([^']+)'", line)), ['../../frame/lib/fold.js', './planches_texts.js', './state.js', './texts.js', './ways.js'], 'ways_line.js imports the fold of the suite, the words, the state and the table', what='imports')
    c.ok('fold({' in line and "cls: 'd-wf'" in line and "sumCls: 'd-srch'" in line, '', 'the fold is the one of the suite (frame/lib/fold.js, class d-wf), its summary is the header of the source (d-srch), never a hand-written <details>', what='fold')
    c.ok('<details' not in re.sub(r'/\*.*?\*/|//[^\n]*', '', line, flags=re.S), '', 'no hand-written <details>', what='no details')
    for word in ('Télécharger', 'Prendre le fichier', 'Choisir le fichier', 'Livré avec la suite', 'télécharge seul', 'À télécharger'):
        c.ok(word not in re.sub(r'/\*.*?\*/|//[^\n]*', '', line, flags=re.S), '', f'ways_line.js holds no copy of « {word} »', what=f'no {word}')
    for key in ('TX.ways.autoOn', 'TX.ways.autoOff', 'TXP.deliveredWhy', 'aerodbWords.handPage', 'aerodbWords.noFile'):
        c.ok(key in line, '', f'the word {key} is read, not written', what=key)
    c.ok('TX.ways.page' not in line and 'TX.ways.noFile' not in line, '', 'the publisher page and the missing file are no longer read from TX.ways', what='no TX copy')
    c.ok(re.search(r"setAerodbWords\(await ctx\.aerodb\?\.words\?\.\(\)", mod) is not None and re.search(r"import \{\s*setAerodbWords\s*\} from './ways_line\.js'", mod) is not None, '', 'the Données module resolves aerodb.words() at the mount, before it draws the line of the ways', what='mount')
    c.ok((c.root / 'frame' / 'aerodb' / 'words.js').is_file(), '', 'frame/aerodb/words.js is the one place of the two words', what='words.js')
    m = re.search(r"\n  ways: \{(.*?)\n  \},\n", texts, re.S)
    c.ok(m is not None, '', 'TX.ways exists', what='TX.ways')
    body = m.group(1) if m else ''
    rows = {k: re.findall(r"'((?:[^'\\]|\\.)*)'", v) for k, v in re.findall(r"(\w+): \[(.*?)\]", body, re.S)}
    c.eq(sorted(rows), ['autoOff', 'autoOn'], 'the two words of way 1 only (the other two are AeroDB\'s)', what='keys')
    c.ok(all(len(v) == 4 for v in rows.values()), '', 'each word is in the four languages', what='four languages')
    c.eq(rows['autoOn'][0], 'Le lanceur le télécharge seul.', 'way 1, when it exists: the ergonomist\'s sentence', what='auto on')
    c.eq(rows['autoOff'][0], 'À télécharger vous-même.', 'way 1, when it does not: the ergonomist\'s sentence', what='auto off')
    c.ok(re.search(r"\n  download: \['Télécharger'", texts) is not None and re.search(r"\n  pickup: \['Prendre le fichier téléchargé'", texts) is not None and "choose: ['Choisir le fichier…'" in texts, '', 'the three buttons exist in the words of the screen', what='buttons')
    mq = c.root / 'modules' / 'data' / 'maquette' / 'quatre_voies.html'
    c.ok(mq.is_file() and 'details class="d-wf"' in mq.read_text(encoding='utf-8'), '', 'the maquette of the open source at 390 is there', what='maquette')

@case('K3222', 'Données: the block of a source is drawn through the fold of ways (ways_line.js): its title is the regime line, its body holds the ways in order (the EAD access, then the hand block), the ticks and the inventory follow, the fold is open unless the person closed it, and the closing is kept',
      'K', tags=('data',), static=True,
      rule='The ergonomist, 29 Dec 2026: the order of a source becomes name, regime line (title of the fold), body of the fold = ways 2, 3, 4 in order, then the inventory and what followed; open by default (what the fold holds was visible without it), the person\'s closing kept.')
def k3222(c):
    rd = lambda *p: (c.root.joinpath(*p)).read_text(encoding='utf-8')
    cw, mod = rd('modules', 'data', 'countries.js'), rd('modules', 'data', 'module.js')
    i = cw.index('function sourceHtml(')
    fn = cw[i:cw.index('\n}\n', i)]
    c.ok("waysHeader(id, {" in fn and "regimeAttrs: 'data-regime-line'" in fn, '', 'sourceHtml draws its header through waysHeader, the regime line keeps data-regime-line', what='header')
    c.ok(fn.index('eadHtml(id, zone, item)') < fn.index('handHtml(id, zone, z, item, cy, msg)') < fn.index('tickList('), '', 'the body of the fold holds the EAD access, then the hand block, both before the ticks', what='order')
    c.ok(fn.count('eadHtml(') == 1 and fn.count('handHtml(') == 1, '', 'each block is drawn once (no second copy outside the fold)', what='once')
    c.ok('open: !S.cw.waysShut.has(id)' in fn and 'waysShut: new Set()' in cw, '', 'the fold is open unless the person closed it', what='open')
    c.ok(re.search(r"ways: \(id, open\) => \{\s*if \(S\.cw\) S\.cw\.waysShut\[open \? 'delete' : 'add'\]\(id\);", mod) is not None, '', 'the closing is kept from one drawing to the next (module.js FOLD_EFFECT ways)', what='kept')
    c.ok('<div class="d-srch"><h4>${esc(name)}</h4>${reg ?' not in cw, '', 'the old header of the source block is gone', what='old header')
    c.ok('page: pageLineHtml(id)' in fn and 'rest:' not in fn and fn.index('waysHeader(') < fn.index('${personal}') < fn.index('tickList('), '', 'the sentence of the publisher page goes through waysHeader (first line of the body of the fold, the way 2), the personal licence line comes after the fold', what='page and licence')
    hand = cw[cw.index('function handHtml('):cw.index('/** La source calculée sur ce poste')]
    c.ok('waysFor(sid, catSource(sid)).folder === 1' in hand and 'data-way="folder" disabled' in hand and 'noFileWhy(' in hand and 'data-verb' not in hand[hand.index('off3 ='):hand.index('off3 =') + 260], '', 'the way 3 the table says possible, when no file is seen: the pickup OFF (never a live data-verb) with its cause written once by the template', what='way 3 off')
    c.ok(re.search(r'\.d-regbadge\{[^}]*padding:0;border:0;background:none', cw) is not None, '', 'one look for the regime line, bare, in every block', what='bare regime')

@case('K3223', 'Données: the closed refusal `rename-file` of base/pickup is said in four languages, the cause first then the gesture (written out here), and the three phrases that ask to rename a zip no longer say « sans espace » since the launcher accepts spaces (the rule of pickupNameOk)',
      'K', tags=('data',), static=True,
      rule='The ergonomist, 29 Dec 2026: the sentence read after « {zone} ({source}) : échec, » is the cause then the gesture; TX.pickupRename, TX.fixRename and TX.now.rename describe the SAME refusal of the launcher (letters, digits, space, . _ - ( ) +), so they must not forbid the space. Red before: no word for rename-file, three phrases that said « sans espace »')
def k3223(c):
    rd = lambda *p: c.root.joinpath(*p).read_text(encoding='utf-8')
    texts, model = rd('modules', 'data', 'texts.js'), rd('modules', 'data', 'model_results.js')
    m = re.search(r"'rename-file': \[(.*?)\n    \]", texts, re.S)
    got = re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1)) if m else []
    c.eq(got, ['le nom du fichier contient un accent ou un signe spécial ; renommez-le, puis recommencez',
               'the file name contains an accent or a special character; rename it, then try again',
               'der Dateiname enthält einen Akzent oder ein Sonderzeichen; benennen Sie die Datei um und versuchen Sie es erneut',
               'el nombre del archivo contiene un acento o un signo especial; cámbiele el nombre y vuelva a intentarlo'], 'rename-file: the cause, then the gesture, four languages', what='rename-file')
    c.ok(re.search(r"pickupNameOk = name => .*\[A-Za-z0-9_ \.\(\)\+-\]", model) is not None, '', 'the rule of the page lets a space through (the launcher rule)', what='rule')
    for key in ('fixRename', 'pickupRename'):
        mm = re.search(key + r": \[(.*?)\]", texts, re.S)
        rows = re.findall(r"'((?:[^'\\]|\\.)*)'", mm.group(1)) if mm else []
        c.ok(len(rows) == 4 and not any(re.search(r'espace|space|Leerzeichen|espacio', r) for r in rows), rows, f'{key} no longer forbids the space', what=key)
    mn = re.search(r"\n    rename: \[(.*?)\n    \]", texts, re.S)
    rows = re.findall(r"'((?:[^'\\]|\\.)*)'", mn.group(1)) if mn else []
    c.ok(len(rows) == 4 and not any(re.search(r'espace|space|Leerzeichen|espacio', r) for r in rows), rows, 'TX.now.rename no longer forbids the space', what='now.rename')

@case('K3224', 'Launcher: an INSTALLED suite started and stopped leaves no file beside its code (no `__pycache__`): the bytecode goes to the cache folder of the account, once, for both Python entry points of the start scripts and for the `-I` children that import the suite (-X pycache_prefix: `-I` ignores the variable); a clone keeps its `__pycache__`; no path on the output',
      'K', tags=('launcher',), static=True,
      rule='The Farm (through the ergonomist, 29 Dec 2026): started from an installation folder the suite let Python write `__pycache__` INSIDE it (files appear in the installation and survive its removal on Windows; on Linux the package folder is read-only, no cache is kept, every start compiles again). One rule in Python (state_roots.bytecode_home), no line in lancer.cmd / lancer.sh / lancer.command, and not `-B` (a start would compile everything again). Red before: `tools/__pycache__` appeared beside the code')
def k3224(c):
    tools = c.root / 'tools'
    tmp = Path(tempfile.mkdtemp(prefix='sog-pyc-'))
    only_py = lambda d, names: [n for n in names if n == '__pycache__' or (os.path.isfile(os.path.join(d, n)) and not n.endswith('.py'))]
    try:
        home = tmp / 'account'
        home.mkdir()
        env = {k: v for k, v in os.environ.items() if k not in ('SOG_TEST_PROFILE', 'PYTHONPYCACHEPREFIX', 'PYTHONDONTWRITEBYTECODE', 'XDG_CACHE_HOME', 'XDG_DATA_HOME', 'SOG_START')}
        env.update({'LOCALAPPDATA': str(home / 'local'), 'HOME': str(home), 'USERPROFILE': str(home)})
        (home / 'local').mkdir()

        def start(suite, *scripts):
            out = ''
            for argv in scripts or (['-I', 'tools/install_libs.py', '--propose'], ['-I', 'tools/launch.py', '--no-sim', '--help']):
                r = subprocess.run([sys.executable, *argv], cwd=str(suite), capture_output=True, timeout=120, env=env, stdin=subprocess.DEVNULL)
                out += r.stdout.decode('utf-8', 'replace') + r.stderr.decode('utf-8', 'replace')
            return out
        pycs = lambda base: sorted(p.relative_to(base).as_posix() for p in Path(base).rglob('*.pyc'))
        installed, clone = tmp / 'installed', tmp / 'clone'
        for d in (installed, clone):
            shutil.copytree(tools, d / 'tools', ignore=only_py)
        (installed / 'installed.txt').write_text('windows' if sys.platform == 'win32' else 'deb', encoding='ascii')
        said = start(installed, ['-I', 'tools/install_libs.py', '--propose'])
        c.eq(pycs(installed), [], 'install_libs of an installed suite: no .pyc beside the code', what='install_libs: nothing beside the code')
        c.ok(any('/tools/optional_libs.cpython' in n for n in pycs(home)), pycs(home)[:3], 'its modules are compiled into the folder of the account', what='install_libs: cache in the account')
        said += start(installed, ['-I', 'tools/launch.py', '--no-sim', '--help'])
        c.eq(pycs(installed), [], 'an installed suite started: no .pyc beside the code', what='installed: nothing beside the code')
        cached = pycs(home)
        c.ok(any('/tools/data_sync.cpython' in n for n in cached), cached[:3], 'the modules of the launcher are in the folder of the account', what='installed: cache in the account')
        c.ok(all('/sog-suite/' in '/' + n and '/bytecode/' in n for n in cached), cached[:3], 'and all of it under the cache folder of the suite (sog-suite/…/bytecode), nowhere else in the account', what='installed: the cache folder')
        c.ok(str(home) not in said and str(tmp) not in said, said[:200], 'the output never says where the bytecode goes', what='no path said')
        before = pycs(home)
        start(installed)
        c.eq((pycs(installed), pycs(home)), ([], before), 'a second start adds nothing beside the code and re-uses the cache', what='second start')
        flags = json.loads(subprocess.run([sys.executable, '-I', '-B', '-c', "import sys, json; sys.path.insert(0, 'tools'); import state_roots; state_roots.bytecode_home('.'); print(json.dumps(state_roots.child_flags()))"],
                                          cwd=str(installed), capture_output=True, timeout=60, env=env).stdout.decode())
        c.ok(len(flags) == 2 and flags[0] == '-X' and flags[1].startswith('pycache_prefix='), flags and flags[0], 'child_flags of an installed suite: -X pycache_prefix=<home> (a `-I` child does not read PYTHONPYCACHEPREFIX, but obeys -X)', what='child flags')
        said += start(installed, ['-I', *flags, 'tools/build_world_weather.py', '--help'])
        c.eq(pycs(installed), [], 'a `-I` child that imports the suite (the world weather build, with the flags of the launcher): still no .pyc beside the code', what='-I child: nothing beside the code')
        c.ok(any('/tools/grib2_lite.cpython' in n for n in pycs(home)), pycs(home)[-3:], 'its module of the suite is compiled into the folder of the account', what='-I child: cache in the account')
        for rel in ('tools/regen/weather.py', 'tools/regen/aircraft.py'):
            body = (c.root / rel).read_text(encoding='utf-8')
            c.ok(re.search(r"'-I',\s*\*state_roots[.]child_flags[(][)]", body) is not None, rel, f'{rel} launches its `-I` child with the flags of the bytecode rule', what=rel)
        start(clone)
        got = pycs(clone)
        c.ok(any(n.startswith('tools/__pycache__/data_sync') for n in got), got[:4], 'a clone (no marker) keeps its __pycache__ beside the code, as before', what='clone unchanged')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

@case('K3225', 'Launcher: a job that fails ends with ONE word of a closed list in `cause` (offline, unreachable, refused, unreadable, internal, input), never a text, an address or a number; several causes: internal > unreadable > refused > unreachable > offline > input',
      'K', tags=('launcher',), static=True,
      rule='The ergonomist, 29 Dec 2026 (through Frame): the end of a failed job gave no cause, so the frame said « failed. Report it » for a publisher site that is down, a 429 and a defect of ours. One word, set once at the end of the job (tools/job_cause.py, Jobs._run and _run_read), from the exception TYPE or from the `error` of the failed items; a doubt stays internal. Red before: no `cause` in the view of a job')
def k3225(c):
    import importlib
    import socket
    import time
    import urllib.error
    import zipfile
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    RJ, JC = importlib.import_module('regen_jobs'), importlib.import_module('job_cause')

    def run(fn, key=('t', 'x')):
        jobs = RJ.Jobs({key: (fn, lambda a: {})}, {}, min_gap={})
        jobs.start(*key, {})
        for _ in range(250):
            j = jobs.cur or jobs.side or next(iter(jobs.reads.values()), None)
            if j is not None and j.data['state'] != 'running':
                return j.view()
            time.sleep(0.02)
        return (jobs.cur or jobs.side or next(iter(jobs.reads.values()))).view()

    def boom(exc):
        def fn(job, a, ctx):
            raise exc
        return fn
    res = lambda r: (lambda job, a, ctx: r)
    fail = lambda *items, reason='partial': {'ok': False, 'reason': reason, 'failed': [dict({'zone': 'z', 'source': 's'}, **i) for i in items]}
    rows = [
        ('our network is missing (name not resolved)', boom(urllib.error.URLError(socket.gaierror(11001, 'getaddrinfo failed'))), 'offline'),
        ('the site refuses (429)', boom(urllib.error.HTTPError('https://example.org/x', 429, 'Too Many', None, None)), 'refused'),
        ('the site breaks (503)', boom(urllib.error.HTTPError('https://example.org/x', 503, 'Down', None, None)), 'unreachable'),
        ('the site does not answer (timeout)', boom(TimeoutError('timed out')), 'unreachable'),
        ('the file cannot be read (a zip)', boom(zipfile.BadZipFile('bad')), 'unreadable'),
        ('a defect of ours', boom(RuntimeError('boom')), 'internal'),
        ('a local file error is not the network', boom(FileNotFoundError('x')), 'internal'),
        ('a source does not answer', res(fail({'error': 'network'})), 'unreachable'),
        ('our network is missing for a source', res(fail({'error': 'network', 'offline': True})), 'offline'),
        ('a source answers 403', res(fail({'error': 'http', 'status': 403})), 'refused'),
        ('a source answers 502', res(fail({'error': 'http', 'status': 502})), 'unreachable'),
        ('a source file is unreadable', res(fail({'error': 'parse'})), 'unreadable'),
        ('a code of ours not in the list', res(fail({'error': 'failed'})), 'internal'),
        ('a mixed download: offline + 403 + unreadable', res(fail({'error': 'network', 'offline': True}, {'error': 'http', 'status': 403}, {'error': 'parse'})), 'unreadable'),
        ('a mixed download: 403 + no answer', res(fail({'error': 'http', 'status': 403}, {'error': 'network'})), 'refused'),
        ('a mixed download: no answer + offline', res(fail({'error': 'network'}, {'error': 'network', 'offline': True})), 'unreachable'),
        ('a mixed download with one defect of ours', res(fail({'error': 'parse'}, {'error': 'failed'})), 'internal'),
        ('the name the page cannot give back (pickup)', res(fail({'error': 'rename-file'}, reason='failed')), 'input'),
        ('a zip too big (pickup)', res(fail({'error': 'zip over 500 MB'}, reason='failed')), 'input'),
        ('nothing useful in the zip + a site that does not answer', res(fail({'error': 'nothing-to-take'}, {'error': 'network', 'offline': True})), 'offline'),
        ('a chosen file too large (reason only)', res({'ok': False, 'reason': 'too-large'}), 'input'),
        ('a failure with no cause known', res({'ok': False, 'reason': 'failed'}), 'internal'),
        ('done', res({'ok': True}), ''),
        ('a read of a state has no ok: a success', res({'cycle': '2612', 'zones': {}}), ''),
        ('a result with ok None is no failure', res({'ok': None, 'failed': []}), ''),
        ('a result that is not a dict is no failure', res('text'), ''),
        ('nothing to fetch is no failure', res({'ok': False, 'reason': 'nothing-to-fetch'}), ''),
    ]
    read = sorted(RJ.PARALLEL)[0]      # a pure read goes through _run_read, not _run
    rows += [('a pure read that fails with a plain OSError (not the network)', boom(OSError(11001, 'x')), 'internal'), ('a pure read: the site refuses (403)', boom(urllib.error.HTTPError('https://example.org/x', 403, 'No', None, None)), 'refused'),
             ('a pure read that fails in its result (unreadable)', res({'ok': False, 'reason': 'unreadable'}), 'unreadable')]
    seen = {what: run(fn, read if what.startswith('a pure read') else ('t', 'x')) for what, fn, _ in rows}
    got = {what: (v['cause'], v['state']) for what, v in seen.items()}
    for what, fn, want in rows:
        c.eq(got[what][0], want, f'{what}: the word of the job is « {want} »', what=what)
    c.ok(all(v in JC.CAUSES or v == '' for v, _ in got.values()), got, 'every cause is a word of the closed list (or empty): no text, no address, no number', what='closed list')
    c.eq(JC.CAUSES, ('internal', 'unreadable', 'refused', 'unreachable', 'offline', 'input'), 'the order of priority', what='order')
    c.eq((JC.known('https://example.org/x?t=1'), JC.known('refused'), JC.known(5), JC.known('')), ('', 'refused', '', ''), 'what a file of the journal says is never trusted: only a word of the list is kept', what='known')

@case('K3226', 'Données: the reasons « no network », « the site does not answer », « unreadable file » of a failed source are read from the frame (frame/lib/job_cause_words.js, JobCauseWords.reason): one copy, written out here in the four languages; no copy left in texts.js; without the frame file the line says « unknown cause »',
      'K', tags=('data',), static=True,
      rule='The ergonomist, 29 Dec 2026 (decision C): the fragment is the source, the sentence is composed; Données reads the fragments of cause and keeps its own variants (the named host, the number of a refusal, the sentence of the launcher); `unreachable` is « le site ne répond pas », no longer « le réseau ne répond pas » (which was taken for offline). Red before: the three rows were in texts.js and « le réseau ne répond pas » was said')
def k3226(c):
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the module was not read')
        return
    if not (c.root / 'frame' / 'lib' / 'job_cause_words.js').exists():
        c.ok(False, 'frame/lib/job_cause_words.js', 'the file of the frame is there (it comes with the commit of Frame, below this one in the train)')
        return
    root = (c.root).as_uri()
    script = """
globalThis.window = globalThis;
await import('%s/frame/lib/job_cause_words.js');
const { setState } = await import('%s/modules/data/state.js');
const { TX } = await import('%s/modules/data/texts.js');
const P = await import('%s/modules/data/panels.js');
const out = {};
for (const [i, l] of ['fr', 'en', 'de', 'es'].entries()) {
  setState({ ctx: { t: row => Array.isArray(row) ? row[i] : row, lang: () => l } });
  out[l] = [P.fetchWhy('network', null, {}), P.fetchWhy('network', null, { offline: true }), P.fetchWhy('parse', null, {}), P.fetchWhy('offline', null, {})];
}
const words = globalThis.JobCauseWords;
delete globalThis.JobCauseWords;
setState({ ctx: { t: row => Array.isArray(row) ? row[0] : row, lang: () => 'fr' } });
out.none = [P.fetchWhy('network', null, {}), P.fetchWhy('parse', null, {})];
out.rows = ['network', 'offline', 'parse', 'hostDown'].map(k => Array.isArray(TX.fetchError[k]));
out.same = words.reason.unreachable.length;
console.log(JSON.stringify(out));
""" % (root, root, root, root)
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(c.root), capture_output=True, text=True, encoding='utf-8', timeout=60)
    out = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'error': (r.stderr or '')[:400]}
    c.ok('error' not in out, out.get('error'), 'the model of Données and the words of the frame are read by Node')
    if 'error' in out:
        return
    c.eq(out['fr'], ['le site ne répond pas', 'pas de réseau', 'fichier illisible', 'pas de réseau'], 'fr: no answer (no longer « le réseau ne répond pas »), no network, unreadable file', what='fr')
    c.eq(out['en'], ['the site does not answer', 'no network', 'unreadable file', 'no network'], 'en', what='en')
    c.eq(out['de'], ['die Website antwortet nicht', 'kein Netzwerk', 'Datei nicht lesbar', 'kein Netzwerk'], 'de', what='de')
    c.eq(out['es'], ['el sitio no responde', 'sin red', 'archivo ilegible', 'sin red'], 'es', what='es')
    c.eq(out['none'], ['cause inconnue', 'cause inconnue'], 'without the file of the frame: « cause inconnue », never a copy of the words in Données', what='no frame file')
    c.eq(out['rows'], [False, False, False, True], 'texts.js keeps no row for network, offline, parse; the variant with the named host stays', what='no copy')


@case('K3230', 'The forced exit of the stop stays armed until the process dies, and a case that stops must disarm it (Sécurisation, 29 Dec 2026): once the settlement is done and DONE is set, a main() that does not return (a thread that is not a daemon) is still stopped by the forced exit; a stop that waits for a synchronisation leaves its long timers armed too (K3213 left one for 120 s: it fired in the next case and wrote tools/.stopping.json into the current tree) until suite_stop.disarm() cancels every one; mark() and unmark() with an empty root write and remove nothing; '
      'a stand-in server, the delays injected (a few tenths of a second, never 120 s): (1) a settled stop with no synchronisation: the forced exit comes after DONE; (2) a stop that waits for a synchronisation (a declared git command that lives, so that the forced exit re-arms itself): after DONE its timers are still alive and the forced exit was not called, then disarm() leaves none alive; (3) a settlement that never returns: the forced exit comes; (4) an empty root creates no file in the current folder and removes none',
      'K', tags=('launcher',), static=True,
      rule='Sécurisation et le Relais (29 Dec 2026) : « en production, les minuteurs restent armés jusqu\'à la sortie réelle du processus ; l\'annulation se fait par le cas de test seulement » ; le cas « synchronisation » de K3213 armait `longer` (120 s) sans jamais l\'annuler et mark(SERVER[root]) avec une racine vide écrivait tools/.stopping.json dans l\'arbre courant')
def k3230(c):
    import importlib
    import os
    import shutil
    import sys as _sys
    import tempfile
    import threading
    import time
    from unittest import mock
    _sys.path.insert(0, str(c.root / 'tools'))
    ss = importlib.import_module('suite_stop')
    sj = importlib.import_module('suite_stop_jobs')
    jv = importlib.import_module('jobs_view')

    class H:
        def __init__(self):
            self.relay, self.lan, self.out, self.close_connection, self.command = False, False, [], False, 'GET'

        def _relay(self):
            return False

        def _lan(self):
            return False

        def _json(self, obj, code=200):
            self.out.append((code, obj))

    class Srv:
        def shutdown(self):
            pass

    def until(cond, secs=5.0):
        end = time.monotonic() + secs
        while time.monotonic() < end:
            if cond():
                return True
            time.sleep(0.02)
        return bool(cond())

    made = []
    real_timer = threading.Timer

    class Rec(real_timer):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            made.append(self)

    tmp = tempfile.mkdtemp(prefix='k3230_')
    here = os.getcwd()
    seen = {}

    import contextlib

    @contextlib.contextmanager
    def stopping(root, sync, settle, exits, alive=0.3):
        """A stop with the delays injected; the stand-ins stay in place while the scene looks (the forced exit re-arms itself by what they say)."""
        made.clear()
        ss.bind(Srv(), root, lambda: None)
        ss.DONE.clear()
        with mock.patch.object(ss.threading, 'Timer', Rec), mock.patch.object(jv.lock_watch, 'states', lambda now=None: [('sync', {'running': 7})] if sync else []), \
                mock.patch.object(sj, 'sync_running', lambda: sync), mock.patch.object(sj, 'sync_bound', lambda: 0.05), mock.patch.object(sj, 'alive', lambda: alive):
            ss.stop(H(), b'{"confirm": true}', lambda text: None, hard_exit=exits.append, delay=0, grace=0.05, bound=0.2, settle=settle)
            yield
            ss.disarm()

    try:
        root = os.path.join(tmp, 'suite')
        os.makedirs(os.path.join(root, 'tools'))
        exits = []
        with stopping(root, False, lambda *a, **k: None, exits):      # (1) settled at once, no synchronisation: main() would now have to leave
            seen['settled, main stays'] = (until(ss.DONE.is_set, 5), until(lambda: exits == [0], 3))
        exits, gate = [], threading.Event()
        with stopping(root, True, lambda *a, **k: gate.wait(0.5), exits):      # (2) a synchronisation: the long timer re-arms itself while the command lives
            until(ss.DONE.is_set, 5)
            time.sleep(0.4)
            seen['sync, after DONE'] = (len([t for t in made if t.is_alive()]) > 0, list(exits))
            ss.disarm()
            seen['sync, disarmed'] = (until(lambda: not any(t.is_alive() for t in made), 3), list(exits))
        exits, gate = [], threading.Event()
        with stopping(root, False, lambda *a, **k: gate.wait(3), exits):      # (3) the settlement does not return: the forced exit comes
            seen['never settled'] = until(lambda: bool(exits), 3)
            gate.set()
        cwd = os.path.join(tmp, 'cwd')
        os.makedirs(os.path.join(cwd, 'tools'))
        os.chdir(cwd)
        planted = os.path.join(cwd, 'tools', ss.MARK)
        wrote = ss.mark('', time.time() + 60, 'sync')
        created = os.path.exists(planted)
        open(planted, 'w').write('{}')
        ss.unmark('')
        seen['empty root'] = (wrote, created, os.path.exists(planted))
    finally:
        os.chdir(here)
        ss.disarm()
        ss.DONE.set()
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq(seen, {'settled, main stays': (True, True), 'sync, after DONE': (True, []), 'sync, disarmed': (True, []), 'never settled': True, 'empty root': (False, False, True)},
         'the forced exit stays armed after DONE (main() may not return), a case disarms what it armed, a settlement that never returns is forced out, an empty root writes and removes nothing', what='forced exit kept')


@case('K3232', 'The HTTP servers of the suite open WITHOUT a name lookup: `http.server.HTTPServer.server_bind` asks `socket.getfqdn(host)`, a reverse lookup that stayed about 70 s on the macOS runner of the farm before « Suite servie sur »; the launcher server (Server, Server6) and the waiting server (Wait) share the mixin suite_stop_wait.NoLookup and bind like TCPServer and set server_name to the bound address; getfqdn and gethostbyaddr raise if called, the servers open all the same; nothing reads server_name', 'K', static=True,
      rule='the farm (29 Dec 2026, macOS: the launcher stays ~70 s in gethostbyaddr (mdns) before « Suite servie sur », the test concludes « le lanceur ne répond pas en 60 s »), relayed by Sécurisation and the relay: the lookup is useless, nobody reads the name',
      tags=('launcher',))
def k3232(c):
    import http.server
    import importlib
    import socket
    from unittest import mock
    sys.path.insert(0, str(c.root / 'tools'))
    L = importlib.import_module('launch')
    W = importlib.import_module('suite_stop_wait')

    def refuse(*a, **k):
        raise AssertionError('a name lookup was made')
    seen = {}
    with mock.patch.object(socket, 'getfqdn', refuse), mock.patch.object(socket, 'gethostbyaddr', refuse), mock.patch.object(socket, 'getnameinfo', refuse):
        try:      # RED: the standard class does look the name up (this is what the runner of macOS waited for)
            plain = http.server.ThreadingHTTPServer(('127.0.0.1', 0), http.server.BaseHTTPRequestHandler)
            plain.server_close()
            seen['plain'] = 'no lookup'
        except AssertionError:
            seen['plain'] = 'lookup'
        for label, cls, addr in (('Server', L.Server, ('127.0.0.1', 0)), ('Wait', W.Wait, ('127.0.0.1', 0)), ('Server6', L.Server6, ('::1', 0))):
            try:
                srv = cls(addr, http.server.BaseHTTPRequestHandler)
            except AssertionError:
                seen[label] = 'lookup'
                continue
            except OSError:      # no IPv6 loopback on this computer: nothing to prove there
                seen[label] = 'no ipv6' if label == 'Server6' else 'refused'
                continue
            try:
                seen[label] = (srv.server_name == addr[0], srv.server_port == srv.server_address[1] and srv.server_port > 0)
            finally:
                srv.server_close()
    lines = [(p.name, n) for p in sorted((c.root / 'tools').rglob('*.py')) if True
             for n, ln in enumerate(p.read_text(encoding='utf-8', errors='replace').split('\n'), 1) if re.search(r'\.server_name\b(?!\s*=)', ln) and not ln.lstrip().startswith('#')]
    seen['readers'] = [f'{p}:{n}' for p, n in lines]
    want = {'plain': 'lookup', 'Server': (True, True), 'Wait': (True, True), 'Server6': (True, True) if seen['Server6'] != 'no ipv6' else 'no ipv6', 'readers': []}
    c.eq(seen, want, 'the standard server looks the name up (RED), ours do not (the bound address as server_name and the port set), and nothing in tools/ reads server_name', what='no name lookup')


@case('I150', 'No function or class of tools/ is defined twice at the same level of a file: the second definition silently replaces the first for every caller (a rebase that merges without a conflict can leave both), so the file is refused', 'I', static=True,
      rule="the relay, 29 Dec 2026 (a rebase of the helistation chain onto a base that already held `fixed_document` and `helistations_list` merged without a conflict and left five definitions for three functions: the last read would have won, in silence)")
def i150(c):
    import ast
    dup = []

    def scan(path, body, scope):
        names = {}
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not n.decorator_list:     # a decorated name (property setter, overload, case) may repeat
                if n.name in names:
                    dup.append(f'{path}{scope}: {n.name} (lines {names[n.name]} and {n.lineno})')
                names[n.name] = n.lineno
            if isinstance(n, ast.ClassDef):
                scan(path, n.body, scope + '.' + n.name)

    def seen_twice(path, text):
        dup.clear()
        scan(path, ast.parse(text).body, '')
        return list(dup)

    # the rule itself: the same function twice, the same method twice, a decorated repeat (allowed)
    c.eq(seen_twice('x.py', 'def f():\n    pass\n\n\ndef f():\n    pass\n'), ['x.py: f (lines 1 and 5)'], 'the check sees a function defined twice', what='probe function')
    c.eq(seen_twice('x.py', 'class A:\n    def m(self):\n        pass\n\n    def m(self):\n        pass\n'), ['x.py.A: m (lines 2 and 5)'], 'the check sees a method defined twice', what='probe method')
    c.eq(seen_twice('x.py', 'class A:\n    @property\n    def m(self):\n        pass\n\n    @m.setter\n    def m(self, v):\n        pass\n'), [], 'a decorated repeat (a property setter) is allowed', what='probe decorated')
    found = 0
    dup.clear()
    for f in sorted((c.root / 'tools').rglob('*.py')):
        try:
            tree = ast.parse(f.read_text(encoding='utf-8'))
        except (SyntaxError, ValueError, OSError):
            continue
        found += 1
        scan(f.relative_to(c.root).as_posix(), tree.body, '')
    c.ok(found > 100, found, 'the Python files of tools/ are found')
    c.eq(dup, [], 'a function or a class defined twice at the same level of a file of tools/ (the first is replaced by the second for every caller)', what='duplicate definitions')


@case('K3231', 'Publication guard, what is ALREADY committed (C1 of Sécurisation, 29 Dec 2026): a local commit that holds a file of a guarded zone is not sent (code guard-unpushed + the zones, nothing undone, the tick read again at every pass); a stop inside the merge preparation puts the two kept files back; the record loses `licensed` BEFORE the build installs its files', 'K', static=True,
      rule='Sécurisation (29 Dec 2026), A1d condition C1: the guard judged the working tree only, never a commit made before (an old build not sent, a sending that failed and then the tick withdrawn); the checkout of the shelved files inside the try that cancels the merge; the record of the build is invalidated before `install`',
      tags=('launcher',))
def k3231(c):
    import json
    import types
    from unittest import mock
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    import publish_guard as PG
    import personal_use as PU
    tmp = Path(tempfile.mkdtemp(prefix='sog-unpushed-'))
    n = [0]
    idx, major, zf = 'sia/base/index.json', 'sia/base/cities_major.json', 'sia/base/no/c/airports.json'

    def put(root, rel, obj):
        p = Path(root, *rel.split('/'))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, separators=(',', ':')), encoding='utf-8')

    def make(local_commit):
        n[0] += 1
        base = tmp / str(n[0])
        remote, a, b = (str(base / x) for x in ('remote.git', 'A', 'B'))
        base.mkdir()
        sh = lambda *args, cwd=str(base): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)
        sh('init', '--bare', '-b', 'main', remote)
        sh('clone', '-q', remote, a)
        put(a, 'disponibilites/AAA/w.json', {'x': 1})
        put(a, idx, {'zones': {'de': {'cycle': 'c', 'v': 1}}})
        put(a, major, ['base'])
        c.ok(DS.run(a, 'AAA', gesture=True)['ok'], '', 'first pass of A')
        sh('clone', '-q', remote, b)
        for x in (a, b):
            sh('config', 'user.name', 'essai', cwd=x)
            sh('config', 'user.email', 'essai@example.invalid', cwd=x)
        put(b, 'local/build/no.json', {'zone': 'no', 'cycle': 'c', 'personal': ['avinor'], 'licensed': ['avinor']})
        put(b, zf, [1])
        if local_commit:      # a commit made BEFORE the guard knew (an old build) or while the tick covered it: not sent yet
            sh('add', '-f', zf, cwd=b)
            sh('commit', '-q', '-m', 'old build', cwd=b)
        return remote, a, b
    remote_has = lambda remote, rel: subprocess.run(['git', '-C', remote, 'cat-file', '-e', f'main:{rel}'], capture_output=True).returncode == 0
    seen = {}
    try:
        # 1. the zone is committed on this computer, not sent, the tick is absent: nothing goes, nothing is undone, the code and the zone are said
        remote, a, b = make(True)
        r = DS.run(b, 'BBB', gesture=True)
        seen['stuck'] = (r.get('ok'), r.get('pushed'), r.get('code'), r.get('zones'), remote_has(remote, zf), Path(b, *zf.split('/')).is_file(),
                         subprocess.run(['git', '-C', b, 'cat-file', '-e', f'HEAD:{zf}'], capture_output=True).returncode == 0)
        # 2. the tick covers the source: the same commit goes (the tick is read again at this pass)
        PU.write(b, True, False, sources=['avinor'])
        r = DS.run(b, 'BBB', gesture=True)
        seen['covered'] = (r.get('ok'), r.get('pushed'), r.get('code'), remote_has(remote, zf))
        # 3. the tick is withdrawn after a sending that failed: the next commit of the same zone stays
        remote2, a2, b2 = make(False)
        PU.write(b2, True, False, sources=['avinor'])
        subprocess.run(['git', '-C', b2, 'add', '-f', zf], check=True, capture_output=True)
        subprocess.run(['git', '-C', b2, 'commit', '-q', '-m', 'built while covered'], check=True, capture_output=True)
        PU.write(b2, False, False)
        r = DS.run(b2, 'BBB', gesture=True)
        seen['withdrawn'] = (r.get('ok'), r.get('code'), r.get('zones'), remote_has(remote2, zf))
        # 4. a stop in the preparation of the merge (the checkout of the kept files): both files are put back, the merge is cancelled
        remote3, a3, b3 = make(False)
        put(a3, idx, {'zones': {'de': {'cycle': 'c', 'v': 2}}})
        put(a3, major, ['theirs'])
        c.ok(DS.run(a3, 'AAA', gesture=True)['ok'], '', 'A sends both files')
        put(b3, idx, {'zones': {'de': {'cycle': 'c', 'v': 1}, 'no': {'cycle': 'c', 'v': 1}}})
        put(b3, major, ['mine'])
        mine = (Path(b3, *idx.split('/')).read_bytes(), Path(b3, *major.split('/')).read_bytes())
        real = DS.git

        def failing(data, *args, **kw):
            if args[:2] == ('checkout', 'HEAD'):
                raise RuntimeError('a stop inside the preparation')
            return real(data, *args, **kw)
        with mock.patch.object(DS, 'git', failing):
            r = DS.run(b3, 'BBB', gesture=True)
        held = Path(b3, 'local', 'held')
        seen['stopped'] = (r.get('ok'), (Path(b3, *idx.split('/')).read_bytes(), Path(b3, *major.split('/')).read_bytes()) == mine,
                           Path(b3, '.git', 'MERGE_HEAD').exists(), sorted(x.name for x in held.rglob('*') if x.is_file()) if held.exists() else [])
        # 5. the record of a zone loses `licensed` before the build installs: the guard presumes the zone licensed (fails closed) in the meantime
        import regen_jobs as R
        R.load_verbs()
        state = types.SimpleNamespace(**R.REGISTRY[('base', 'status')][0].__globals__)
        d5 = str(tmp / 'd5')
        os.makedirs(d5)
        ok0 = state.unlicense(d5, 'xx')      # no record: nothing to withdraw
        state.write_record(d5, 'xx', cycle='c', personal=['avinor'], licensed=[], inputs={'a': 1})
        before = PG.record_of(d5, 'xx')
        ok1 = state.unlicense(d5, 'xx')
        rec = json.loads(Path(d5, 'local', 'build', 'xx.json').read_text(encoding='utf-8'))
        src = (c.root / 'tools' / 'regen' / 'base.py').read_text(encoding='utf-8')
        a_, b_ = src.index('state.unlicense(data, zone)'), src.index('paths, written = install(data, zone')
        seen['record'] = (ok0, before, ok1, 'licensed' not in rec, rec.get('cycle'), rec.get('inputs'), PG.record_of(d5, 'xx'), a_ < b_)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq(seen, {'stuck': (False, False, 'guard-unpushed', ['no'], False, True, True),
                'covered': (True, True, None, True),
                'withdrawn': (False, 'guard-unpushed', ['no'], False),
                'stopped': (False, True, False, []),
                'record': (True, ([], 'c'), True, True, 'c', {'a': 1}, (None, None), True)},
         'a commit already made with a guarded zone is not sent (code guard-unpushed, the zone, nothing undone; the tick read again), the same commit goes when the tick covers it, a stop in the preparation of the merge puts the files back, and the record loses `licensed` before install', what='already committed')


def _unsent_world(tmp, n, zone='no', seed=False):
    """A bare remote, a first clone A (the first pass), and a second clone B with a build record naming `licensed`: (remote, A, B, helpers). The paths are those of a zone `zone` (a country with a licence source in the catalogue: `no`, `fr` has none)."""
    import json
    import types
    base = Path(tmp, str(n))
    remote, a, b = (str(base / x) for x in ('remote.git', 'A', 'B'))
    base.mkdir()
    sh = lambda *args, cwd=str(base): subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)

    def put(root, rel, obj):
        p = Path(root, *rel.split('/'))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, separators=(',', ':')), encoding='utf-8')
    sh('init', '--bare', '-b', 'main', remote)
    sh('clone', '-q', remote, a)
    import data_sync as DS
    put(a, 'disponibilites/AAA/w.json', {'x': 1})
    put(a, 'sia/base/index.json', {'zones': {'de': {'cycle': 'c', 'v': 1}}})
    assert DS.run(a, 'AAA', gesture=True)['ok']
    zf = f'sia/base/{zone}/c/airports.json'
    if seed:      # the zone file is ALREADY on the remote (sent by A, whose tick covers the sources)
        import personal_use
        personal_use.write(a, True, False)
        put(a, zf, [0])
        assert DS.run(a, 'AAA', gesture=True)['pushed']
    sh('clone', '-q', remote, b)
    for x in (a, b):
        sh('config', 'user.name', 'essai', cwd=x)
        sh('config', 'user.email', 'essai@example.invalid', cwd=x)
    record = lambda licensed: put(b, f'local/build/{zone}.json', {'zone': zone, 'cycle': 'c', 'personal': ['x'], 'licensed': licensed})
    commit = lambda msg, *paths: (sh('add', '-f', *paths, cwd=b), sh('commit', '-q', '-m', msg, cwd=b))
    has = lambda repo, rel, rev='main': subprocess.run(['git', '-C', repo, 'cat-file', '-e', f'{rev}:{rel}'], capture_output=True).returncode == 0
    return remote, a, b, types.SimpleNamespace(put=put, zf=zf, record=record, commit=commit, has=has, sh=sh)


@case('K3234', 'Publication guard, EVERY pending commit is judged, not only the net state (the ergonomist, 29 Dec 2026): `git push` sends the whole unsent history, so a commit that carries bytes the tree no longer has (rewritten or removed since) is blocked when the country has a licence source in the catalogue and the tick does not cover it (guard-unpushed), the first sending without an upstream included; a country with no licence source, or a commit whose bytes are the tree\'s, is not', 'K', static=True,
      rule='the ergonomist (29 Dec 2026), A1d: an old commit with licensed bytes would leave after a rebuild without that source; blocked when in doubt, on the catalogue (never on today\'s record)',
      tags=('launcher',))
def k3234(c):
    import types
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    import personal_use as PU
    import sync_unsent as SU
    tmp = tempfile.mkdtemp(prefix='sog-history-')
    seen = {}
    try:
        # 1. C1 carries licensed bytes, then the zone is rebuilt without the source (record: free) and C2 rewrites the file: the net state is free, the history is not
        remote, a, b, w = _unsent_world(tmp, 1)
        w.record(['avinor'])
        w.put(b, w.zf, [1])
        w.commit('old build', w.zf)
        w.record([])
        w.put(b, w.zf, [2])
        w.commit('rebuilt free', w.zf)
        seen['superseded'] = SU.superseded(b, 'origin/main')
        r = DS.run(b, 'BBB', gesture=True)
        seen['history'] = (r.get('ok'), r.get('pushed'), r.get('code'), r.get('zones'), w.has(remote, w.zf))
        # 2. the tick covers the source: the whole history goes (the tick read again at this pass)
        PU.write(b, True, False, sources=['avinor'])
        r = DS.run(b, 'BBB', gesture=True)
        seen['covered'] = (r.get('ok'), r.get('pushed'), w.has(remote, w.zf))
        # 3. a country with no licence source in the catalogue: the same two commits go (nothing it read can be licensed)
        remote2, a2, b2, w2 = _unsent_world(tmp, 2, 'fr')
        w2.record([])
        w2.put(b2, w2.zf, [1])
        w2.commit('first build', w2.zf)
        w2.put(b2, w2.zf, [2])
        w2.commit('second build', w2.zf)
        r = DS.run(b2, 'BBB', gesture=True)
        seen['free-country'] = (r.get('ok'), r.get('pushed'), r.get('code'), w2.has(remote2, w2.zf))
        # 4. ONE commit whose bytes are the tree's, the record free: judged on the net state as before (it goes)
        remote3, a3, b3, w3 = _unsent_world(tmp, 3)
        w3.record([])
        w3.put(b3, w3.zf, [1])
        w3.commit('built free', w3.zf)
        seen['same-bytes'] = (SU.superseded(b3, 'origin/main'), DS.run(b3, 'BBB', gesture=True).get('pushed'), w3.has(remote3, w3.zf))
        # 5. the first sending, with no branch on the remote yet: the whole history is judged
        base = Path(tmp, '5')
        base.mkdir()
        remote4, b4 = str(base / 'remote.git'), str(base / 'B')
        subprocess.run(['git', 'init', '--bare', '-b', 'main', remote4], check=True, capture_output=True)
        subprocess.run(['git', 'clone', '-q', remote4, b4], check=True, capture_output=True, cwd=str(base))
        for k, v in (('user.name', 'essai'), ('user.email', 'essai@example.invalid')):
            subprocess.run(['git', 'config', k, v], cwd=b4, check=True, capture_output=True)
        w4 = types.SimpleNamespace(**{**vars(w), 'sh': lambda *args, cwd=b4: subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True)})
        for rel, val in ((w.zf, [1]), (w.zf, [2])):
            w.put(b4, rel, val)
            w4.sh('add', '-f', rel)
            w4.sh('commit', '-q', '-m', 'build')
        w.put(b4, 'local/build/no.json', {'zone': 'no', 'cycle': 'c', 'personal': ['x'], 'licensed': []})
        r = DS.run(b4, 'BBB', gesture=True)
        seen['first-send'] = (r.get('ok'), r.get('pushed'), r.get('code'), r.get('zones'), w.has(remote4, w.zf))
        # 6. a DELETION of a file of a guarded zone, not sent: it sends no byte, it goes
        remote5, a5, b5, w5 = _unsent_world(tmp, 6, seed=True)
        w5.record(['avinor'])
        os.remove(Path(b5, *w5.zf.split('/')))
        w5.sh('add', '-A', w5.zf, cwd=b5)
        w5.sh('commit', '-q', '-m', 'the zone file is removed', cwd=b5)
        seen['deletion'] = (w5.has(remote5, w5.zf), (lambda r: (r.get('ok'), r.get('pushed'), r.get('code')))(DS.run(b5, 'BBB', gesture=True)), w5.has(remote5, w5.zf))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq(seen, {'superseded': ['sia/base/no/c/airports.json'],
                'history': (False, False, 'guard-unpushed', ['no'], False),
                'covered': (True, True, True),
                'free-country': (True, True, None, True),
                'same-bytes': ([], True, True),
                'first-send': (False, False, 'guard-unpushed', ['no'], False),
                'deletion': (True, (True, True, None), False)},
         'an old commit with bytes the tree no longer has is blocked (the zone has a licence source in the catalogue, no tick), the tick lets the whole history go, a country without licence source goes, one commit with the tree\'s bytes goes as before, and the first sending without an upstream is judged on its whole history', what='history')


@case('K3235', 'Publication guard, the GESTURE OF EXIT (the ergonomist, 29 Dec 2026): `tools/sync_unsent.py` removes from the commits not yet sent what touches sia/base/, the files staying on this computer byte for byte; only the unsent commits are touched, what was not the base goes at the next sending, the guard then holds the files by its normal way and the sending succeeds; refused without changing anything during a merge, a rebase or another synchronisation, on a stale list, or when nothing is to be removed; a failure in the middle leaves the repository as before', 'K', static=True,
      rule='the ergonomist (29 Dec 2026), A1d: a way out of guard-unpushed that never happens by itself, on the list the user saw, with nothing lost',
      tags=('launcher',))
def k3235(c):
    import hashlib
    import threading
    from unittest import mock
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    import personal_use as PU
    import sync_unsent as SU
    tmp = tempfile.mkdtemp(prefix='sog-unsent-')
    seen = {}
    rev = lambda repo, what='HEAD': subprocess.run(['git', '-C', repo, 'rev-parse', what], capture_output=True, text=True).stdout.strip()
    status = lambda repo: subprocess.run(['git', '-C', repo, 'status', '--porcelain', '-uall'], capture_output=True, text=True).stdout
    digest = lambda repo, rel: hashlib.sha256(Path(repo, *rel.split('/')).read_bytes()).hexdigest()
    try:
        remote, a, b, w = _unsent_world(tmp, 1)
        w.record(['avinor'])
        w.put(b, w.zf, [1])
        w.put(b, 'disponibilites/BBB/w.json', {'mine': 1})
        w.commit('build and a sheet', w.zf, 'disponibilites/BBB/w.json')
        w.put(b, w.zf, [2])
        w.commit('rebuilt', w.zf)
        sent = rev(b, 'origin/main')
        r = DS.run(b, 'BBB', gesture=True)
        seen['blocked'] = (r.get('ok'), r.get('code'), r.get('zones'), w.has(remote, w.zf))
        p = SU.plan(b)
        seen['plan'] = (p['ok'], p['commits'], p['files'], p['zones'], p['kept'] >= 1, p['target'] == sent, bool(p['fingerprint']))
        before, head0, st0 = digest(b, w.zf), rev(b), status(b)
        # refusals that change nothing: a stale list, a merge, a rebase, another synchronisation
        refused = {}
        refused['stale'] = (lambda x: (x['ok'], x['code']))(SU.apply(b, 'not-the-list', 'BBB'))
        for name, mark in (('merging', ('.git', 'MERGE_HEAD')), ('rebasing', ('.git', 'rebase-merge'))):
            m = Path(b, *mark)
            (m.mkdir() if name == 'rebasing' else m.write_text(head0 + '\n'))
            x = SU.apply(b, p['fingerprint'], 'BBB')
            refused[name] = (x['ok'], x['code'], rev(b) == head0)
            (m.rmdir() if name == 'rebasing' else m.unlink())
        held = threading.Lock()
        held.acquire()
        x = SU.route(b, held)
        refused['busy'] = (x['ok'], x['code'], SU.route(b, held, b'{}')['code'], rev(b) == head0)
        held.release()
        refused['same'] = (rev(b) == head0, status(b) == st0, digest(b, w.zf) == before)
        seen['refused'] = refused
        # a failure in the middle (the move of the branch done, the index not reset; and before it): everything as before
        failed = {}
        real = DS.git
        for where in ('reset', 'write-tree'):
            def failing(data, *args, _where=where, **kw):
                if args[:1] == (_where,):
                    raise RuntimeError('a stop in the middle')
                return real(data, *args, **kw)
            with mock.patch.object(DS, 'git', failing):
                x = SU.apply(b, p['fingerprint'], 'BBB')
            failed[where] = (x['ok'], x['code'], rev(b) == head0, status(b) == st0, digest(b, w.zf) == before,
                             subprocess.run(['git', '-C', b, 'for-each-ref', 'refs/sog/'], capture_output=True, text=True).stdout == '', not Path(b, '.git', 'sog-unsent.index').exists())
        seen['failed'] = failed
        # the gesture
        x = SU.apply(b, p['fingerprint'], 'BBB')
        new = rev(b)
        seen['apply'] = (x['ok'], x['retired'], rev(b, 'HEAD~1') == sent, rev(b, 'HEAD^{tree}') != rev(b, f'{sent}^{{tree}}'), w.has(b, w.zf, 'HEAD'), w.has(b, 'disponibilites/BBB/w.json', 'HEAD'),
                         rev(b, x['ref']) == head0, digest(b, w.zf) == before, Path(b, *w.zf.split('/')).is_file())
        seen['plan-after'] = SU.plan(b)['code']
        # the guard holds the files by its normal way, the sending succeeds, what was not the base goes
        r = DS.run(b, 'BBB', gesture=True)
        seen['after'] = (r.get('ok'), r.get('pushed'), w.has(remote, w.zf), w.has(remote, 'disponibilites/BBB/w.json'), digest(b, w.zf) == before, w.has(b, w.zf, 'HEAD'))
        # the tick covers the source: the same files are committed by the normal way and go
        PU.write(b, True, False, sources=['avinor'])
        r = DS.run(b, 'BBB', gesture=True)
        seen['covered'] = (r.get('ok'), w.has(remote, w.zf))
        # nothing to remove: nothing changes
        seen['nothing'] = SU.plan(b)['code']
        # the two routes: this computer only (a paired device, the relay and the LAN are refused), no relay flag, the lock taken without waiting
        src = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
        routes = []
        for verb in ('GET', 'POST'):
            i = src.index(f"@route('{verb}', '/__setup/sync-unsent'")
            head, body = src[i:src.index('\n', i)], src[src.index('\n', i):src.index('@route(', i + 10)]
            routes.append(("public='poste'" in head, 'relay=True' in head, 'if not self._allowed() or self._lan():' in body and "'refusé'" in body, 'sync_unsent.route(DATA, SYNC_LOCK' in body))
        seen['routes'] = routes
        seen['lock'] = 'lock.acquire(blocking=False)' in (c.root / 'tools' / 'sync_unsent.py').read_text(encoding='utf-8')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq(seen, {'blocked': (False, 'guard-unpushed', ['no'], False),
                'plan': (True, 2, ['sia/base/no/c/airports.json'], ['no'], True, True, True),
                'refused': {'stale': (False, 'stale'), 'merging': (False, 'merging', True), 'rebasing': (False, 'rebasing', True), 'busy': (False, 'busy', 'busy', True), 'same': (True, True, True)},
                'failed': {'reset': (False, 'failed', True, True, True, True, True), 'write-tree': (False, 'failed', True, True, True, True, True)},
                'apply': (True, 1, True, True, False, True, True, True, True),
                'plan-after': 'nothing',
                'after': (True, True, False, True, True, False),
                'covered': (True, True),
                'nothing': 'nothing',
                'routes': [(True, False, True, True)] * 2, 'lock': True},
         'the exit gesture retires the base from the unsent commits only (the files stay, byte for byte; a sheet that was not the base stays committed and goes), refuses without changing anything (stale list, merge, rebase, another synchronisation), a failure leaves the repository as before, and the guard then holds the files by its normal way', what='exit gesture')


@case('K3236', 'Publication guard, the old state kept by the exit gesture is NEVER sent (the screen says « L\'ancien état est gardé sur ce poste, il n\'est jamais envoyé »): after the gesture and a successful sending, the remote repository has neither the reference refs/sog/avant-retrait-…, nor the old HEAD, nor any object that carries a byte of the retained files', 'K', static=True,
      rule='the ergonomist (29 Dec 2026), A1d: proof, on a thrown repository, of what the screen promises',
      tags=('launcher',))
def k3236(c):
    sys.path.insert(0, str(c.root / 'tools'))
    import data_sync as DS
    import sync_unsent as SU
    tmp = tempfile.mkdtemp(prefix='sog-never-sent-')
    seen = {}
    try:
        remote, a, b, w = _unsent_world(tmp, 1)
        mark1, mark2 = 'LICENSED-BYTES-OLD-' + 'x' * 40, 'LICENSED-BYTES-NEW-' + 'y' * 40
        w.record(['avinor'])
        w.put(b, w.zf, [mark1])
        w.put(b, 'disponibilites/BBB/w.json', {'mine': 1})
        w.commit('build and a sheet', w.zf, 'disponibilites/BBB/w.json')
        w.put(b, w.zf, [mark2])
        w.commit('rebuilt', w.zf)
        old_head = subprocess.run(['git', '-C', b, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        blobs = [subprocess.run(['git', '-C', b, 'rev-parse', f'{rev}:{w.zf}'], capture_output=True, text=True).stdout.strip() for rev in ('HEAD', 'HEAD~1')]
        p = SU.plan(b)
        x = SU.apply(b, p['fingerprint'], 'BBB')
        r = DS.run(b, 'BBB', gesture=True)      # the sending: the guard holds the files, the rest goes
        refs = subprocess.run(['git', '-C', b, 'for-each-ref', '--format=%(refname)'], capture_output=True, text=True).stdout.split()
        has = lambda obj: subprocess.run(['git', '-C', remote, 'cat-file', '-e', obj], capture_output=True).returncode == 0
        dump = subprocess.run(['git', '-C', remote, 'cat-file', '--batch-all-objects', '--batch'], capture_output=True).stdout
        seen = {'gesture': (x.get('ok'), r.get('ok'), r.get('pushed')),
                'kept here': (any(f.startswith('refs/sog/avant-retrait-') for f in refs), subprocess.run(['git', '-C', b, 'cat-file', '-e', old_head], capture_output=True).returncode == 0),
                'refs there': [f for f in subprocess.run(['git', '-C', remote, 'for-each-ref', '--format=%(refname)'], capture_output=True, text=True).stdout.split()],
                'old head there': has(old_head), 'blobs there': [has(x) for x in blobs],
                'bytes there': [m.encode() in dump for m in (mark1, mark2)],
                'the sheet went': has('main:disponibilites/BBB/w.json')}
        # the scan has teeth: the same files, the tick covering the source and no gesture, go out with their bytes
        import personal_use as PU
        remote2, a2, b2, w2 = _unsent_world(tmp, 2)
        w2.record(['avinor'])
        w2.put(b2, w2.zf, [mark2])
        w2.commit('rebuilt', w2.zf)
        PU.write(b2, True, False, sources=['avinor'])
        DS.run(b2, 'BBB', gesture=True)
        seen['control'] = mark2.encode() in subprocess.run(['git', '-C', remote2, 'cat-file', '--batch-all-objects', '--batch'], capture_output=True).stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    c.eq(seen, {'gesture': (True, True, True), 'kept here': (True, True), 'refs there': ['refs/heads/main'], 'old head there': False, 'blobs there': [False, False], 'bytes there': [False, False], 'the sheet went': True, 'control': True},
         'the old state stays on this computer (the reference, the old HEAD) and the remote has no reference of ours but the branch, not the old HEAD, not the two blobs, not one byte of the retained files; what was not the base went', what='never sent')


@case('K3237', 'The calculation of the launcher\'s own folder lives in ONE small file, tools/state_home.py (standard library only, nothing local imported), which tools/state_roots.py imports and re-exports: the names are the SAME objects (an installed or ZIP suite behaves as before, K3201), `state_home` is shipped (publish_dist TOOLS), and state_roots keeps the writers, the gate and every other root',
      'K', static=True,
      rule='the ergonomist and Sécurisation (29 Dec 2026): the readers of PDF need that folder and everything they load is in the print of the readers (K1583); the plumbing of the launcher (state_roots.py) changes often and must not read every chart again, the small calculation must be alone in the print',
      tags=('launcher', 'security'))
def k3237(c):
    import ast
    import importlib
    sys.path.insert(0, str(c.root / 'tools'))
    sr = importlib.import_module('state_roots')
    sh = importlib.import_module('state_home')
    names = ('MARKER', 'FORMS', 'NAME', 'MAX_MARK', 'StateRefused', 'form', 'keep', 'launcher')
    src = (c.root / 'tools' / 'state_home.py').read_text(encoding='utf-8')
    imports = sorted({a.name.split('.')[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
                     | {n.module.split('.')[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom) and n.module})
    funcs = sorted(f.name for f in ast.parse(src).body if isinstance(f, ast.FunctionDef))
    dist = (c.root / 'tools' / 'publish_dist.py').read_text(encoding='utf-8')
    c.eq(([getattr(sr, n) is getattr(sh, n) for n in names], imports, funcs, ' state_home.py ' in dist, 'NOTHING ELSE ENTERS THIS FILE, EVER' in src),
         ([True] * len(names), ['os', 'sys'], ['_absolute', '_home', 'form', 'keep', 'launcher'], True, True),
         'state_roots re-exports the very objects of state_home; state_home imports os and sys only and holds exactly the marker, the keep folder and the launcher folder; it is shipped', what='split')

@case('K3238', 'The folder where pip writes the optional libraries is the launcher\'s own folder of the account (tools/state_home.py `launcher`, the same as the refusal `libs_declined` and the bytecode): beside the suite in the ZIP form (nothing changes), in the folder of the state of the account when the suite is INSTALLED (the installation folder stays byte for byte: it is root\'s on Linux and macOS, pip fails there); `--target` follows; a state that cannot be placed gives no folder, never a temporary one; the readers of PDF import `state_home` (in the print) and NOT `state_roots` (out of it)',
      'K', static=True,
      rule='the ergonomist (29 Dec 2026), from the farm: tools/optional_libs.py computed SUITE_LIBS from the place of the file, tools/install_libs.py already went through the launcher folder for libs_declined; one place for « the folder of the launcher on this computer », and the plumbing of the launcher (state_roots.py) outside the print of the readers (Sécurisation: the small file alone)',
      tags=('launcher', 'security'))
def k3238(c):
    import ast
    import importlib
    import os
    import tempfile
    sys.path.insert(0, str(c.root / 'tools'))
    sr = importlib.import_module('state_roots')
    OL = importlib.import_module('optional_libs')
    IL = importlib.import_module('install_libs')
    L = importlib.import_module('aero_chart_local')
    j = os.path.join
    tmp = tempfile.mkdtemp(prefix='k3238_')
    seen = {}
    try:
        root = j(tmp, 'suite')
        os.makedirs(root)
        env = {'win32': {'LOCALAPPDATA': j(tmp, 'L')}, 'darwin': {'HOME': j(tmp, 'H')}, 'linux': {'HOME': j(tmp, 'H')}}
        seen['zip'] = (OL.libs_root(root), OL.SUITE_LIBS == j(str(c.root), '.launcher', 'pylibs'))
        open(j(root, 'installed.txt'), 'wb').write(b'deb\r\n')
        for system, e in env.items():
            got = OL.libs_root(root, e, system)
            under = os.path.normcase(got).startswith(os.path.normcase(root) + os.sep)
            seen[system] = (got == j(sr.launcher(root, e, system), 'pylibs'), under, os.path.dirname(got) == sr.launcher(root, e, system))
        seen['refused'] = (OL.libs_root(root, {}, 'win32'), )
        keep = OL.SUITE_LIBS      # the --target of pip for an installed suite is that folder, nothing under the installation folder
        try:
            OL.SUITE_LIBS = OL.libs_root(root, env['linux'], 'linux')
            cmd = IL.pip_command(['x>=1'], venv=False, target=OL.suite_libs_dir((3, 13, 2)))
            tgt = cmd[cmd.index('--target') + 1]
            seen['target'] = (tgt == j(sr.launcher(root, env['linux'], 'linux'), 'pylibs', 'py313'), os.path.normcase(tgt).startswith(os.path.normcase(root) + os.sep))
            OL.SUITE_LIBS = ''
            seen['no folder'] = OL.suite_libs_dir((3, 13, 2))
        finally:
            OL.SUITE_LIBS = keep
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    def mods(name):
        tree = ast.parse((c.root / 'tools' / name).read_text(encoding='utf-8'))
        return {a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    seen['imports'] = ('state_home' in mods('optional_libs.py'), 'state_roots' in mods('optional_libs.py'), 'state_roots' in mods('install_libs.py'))
    held = ['/'.join(p) for p in L.TOOL_FILES]
    seen['print'] = ('state_home.py' in held, 'state_roots.py' in held)
    # the print does not move when the plumbing of the launcher changes (state_roots.py), and moves when the small calculation (state_home.py) does: a copy of the files of the print in a throwaway folder
    real_tools = L.TOOLS
    with tempfile.TemporaryDirectory() as copy:
        for parts in list(L.TOOL_FILES) + [('state_roots.py',)]:
            dst = os.path.join(copy, *parts)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(real_tools, *parts), dst)
        L.TOOLS = copy
        try:
            before = L.tool_print()
            with open(os.path.join(copy, 'state_roots.py'), 'ab') as f:
                f.write(b'\n# one byte of the plumbing of the launcher\n')
            after_roots = L.tool_print()
            with open(os.path.join(copy, 'state_home.py'), 'ab') as f:
                f.write(b'\n# one byte of the calculation\n')
            after_home = L.tool_print()
        finally:
            L.TOOLS = real_tools
    seen['moves'] = (before == after_roots, before == after_home)
    c.eq(seen, {'zip': (j(str(tmp), 'suite', '.launcher', 'pylibs'), True), 'win32': (True, False, True), 'darwin': (True, False, True), 'linux': (True, False, True), 'refused': ('',),
                'target': (True, False), 'no folder': '', 'imports': (True, False, True), 'print': (True, False), 'moves': (True, False)},
         'the folder of the libraries is the launcher folder of state_home: <suite>/.launcher/pylibs in the ZIP form, the account\'s folder when installed (never under the installation folder), pip\'s --target follows it, a state that cannot be placed gives no folder; the readers import state_home (in the print), not state_roots (out of it)', what='pylibs folder')


@case('K3283', 'Launcher › a question that is asked again and again is never read more than twice at the same time (Jobs._start_read, tools/read_join.py): the reading of a CHART (the fast lane) does not outdate a question that does not depend on charts (base/cycle, base/last, base/hosts, base/ead-plan, aircraft), a real write does, and then ONE following reading is shared by every later request; the answer given after a write is never the one of before; no 409 for a repeated question',
      'K', static=True, tags=('launcher',),
      rule='the user (31 Dec 2026): « le bug « relever le cycle » 7x est toujours présent sur « essai » »; the relay: since f391ce46c6 each chart read adds 2 to `Jobs.writes`, so after an update of the readers (the charts read in a chain) nothing is joined any more: eight base/cycle requests gave 6 new readings and 2 refusals 409; for one question at most ONE reading running and ONE following, a chart read outdates only the questions that depend on it')
def k3283(c):
    import sys
    import threading
    import time
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import regen_jobs as RJ
    world = {'v': 1}
    gate, gate2 = threading.Event(), threading.Event()
    started = []

    def ask(job, a, ctx):
        v = world['v']      # what the reading SEES when it starts
        started.append(v)
        (gate if len(started) == 1 else gate2).wait(15)      # the first reading holds on `gate`, the later ones on `gate2`
        return {'ok': True, 'v': v}
    chart = lambda job, a, ctx: {'ok': True}
    reg = {('base', 'cycle'): (ask, lambda a: {}), ('base', 'status'): (ask, lambda a: {}), ('base', 'charts-build'): (chart, lambda a: dict(a))}

    def drain():      # the readings of the scenario before are over (their threads would write into `started`)
        gate.set()
        gate2.set()
        end = time.time() + 15
        while time.time() < end and any(x.data['state'] == 'running' for j in made for x in j.reads.values()):
            time.sleep(0.02)

    made = []

    def mk():
        drain()
        gate.clear()
        gate2.clear()
        started.clear()
        world['v'] = 1
        made.append(RJ.Jobs(reg, {}, read_orphan_s=100, read_grace_s=100, quiet_s=100, stale_s=100))
        return made[-1]

    def chart_read(jobs, n):      # a REAL chart read of the fast lane (regen_fast), to its end
        r = jobs.start('base', 'charts-build', {'kept': True, 'again': f'c{n}'})
        end = time.time() + 10
        while time.time() < end and any(x.data['state'] == 'running' for x in jobs.reads.values() if x.lane):
            time.sleep(0.01)
        return r

    def eight(jobs, verb, between):
        out = []
        for i in range(8):
            r = jobs.start('base', verb, {})
            out.append('joined' if r.get('joined') else 'new' if r.get('ok') else f"refused {r.get('status')}")
            ids.add(r.get('job'))
            between(i)
        return out
    try:
        for verb in ('cycle',):
            jobs, ids = mk(), set()
            out = eight(jobs, verb, lambda i: chart_read(jobs, i))
            c.eq([out, len(ids)], [['new'] + ['joined'] * 7, 1], 'base/cycle: eight requests with a chart read between each: ONE reading (a chart read does not outdate what does not depend on it)', what='cycle charts')
            gate.set()
        # a question that DEPENDS on charts (base/status): outdated by a chart read (a second reading starts), but never more than two readings, never a refusal
        jobs, ids = mk(), set()
        out = eight(jobs, 'status', lambda i: chart_read(jobs, i))
        c.ok(len(ids) == 2 and not any(o.startswith('refused') for o in out), (out, len(ids)), 'base/status: eight requests with a chart read between each: TWO readings (a chart read outdates it; one running, one following shared by the others), no refusal')
        gate.set()
        # a REAL write between the requests: the same bound
        jobs, ids = mk(), set()
        out = eight(jobs, 'cycle', lambda i: jobs.touch())
        c.ok(len(ids) <= 2 and not any(o.startswith('refused') for o in out), (out, len(ids)), 'base/cycle: eight requests with a write between each: at most TWO readings, no refusal')
        gate.set()
        # the answer given after a write is never the one of before
        jobs = mk()
        r1 = jobs.start('base', 'cycle', {})
        end = time.time() + 5
        while not started and time.time() < end:
            time.sleep(0.01)
        world['v'] = 2
        jobs.touch()
        r2 = jobs.start('base', 'cycle', {})
        r3 = jobs.start('base', 'cycle', {})
        c.ok(r2.get('job') != r1.get('job') and r3.get('job') == r2.get('job') and r3.get('joined') is True, (r1, r2, r3), 'after a write: a NEW reading (the first one is outdated), and the following request shares it (joined)')
        world['v'] = 3
        jobs.touch()      # a SECOND write while the following reading still waits: it reads after both
        r3b = jobs.start('base', 'cycle', {})
        gate.set()
        end = time.time() + 10
        while time.time() < end and (r1['job'] not in jobs.reads or jobs.reads[r1['job']].data['state'] == 'running' or len(started) < 2):
            time.sleep(0.01)
        r4 = jobs.start('base', 'cycle', {})      # the following reading is RUNNING now (it took its counter when it started): no write since, so this request joins it
        c.ok(r3b.get('job') == r2['job'] and r3b.get('joined') is True and r4.get('job') == r2['job'] and r4.get('joined') is True, (r2, r3b, r4), 'the following reading takes its counter at ITS start: a request after it started, with no write since, joins it', what='retaken')
        gate2.set()
        end = time.time() + 10
        while time.time() < end and not all(jobs.reads[j].data['state'] != 'running' for j in (r1['job'], r2['job'])):
            time.sleep(0.01)
        res = [jobs.reads[j].data.get('result', {}).get('v') for j in (r1['job'], r2['job'])]
        c.eq([res, started], [[1, 3], [1, 3]], 'the first reading answers what it saw (1), the following one starts AFTER the writes and answers 3: never the answer of before', what='after write')
        # a chart read is the fast lane writing nothing a question without charts reads: base/cycle after one is still joined
        jobs = mk()
        r1 = jobs.start('base', 'cycle', {})
        chart_read(jobs, 'x')
        r2 = jobs.start('base', 'cycle', {})
        c.ok(r2.get('joined') is True and r2.get('job') == r1.get('job'), (r1, r2), 'one chart read between two base/cycle requests: joined')
        gate.set()
    finally:
        gate.set()
    src = (c.root / 'tools' / 'regen_fast.py').read_text(encoding='utf-8')
    c.ok('jobs.chart_writes += 1' in src.replace('self.jobs', 'jobs') and 'jobs.writes += 1' not in src.replace('self.jobs', 'jobs'), '', 'the fast lane counts its writes apart (chart_writes), never in Jobs.writes')


@case('K3281', 'Données › the sentence « Voies et points périmés » (modules/data/zone_stale.js, the only writer; Carburant and the sheet of a country call it) ends by what the base KNOWS: one sentence per end, in four languages, « aucune source plus récente » only for none-found (proved), nothing more than the cycle when the end is unknown; `endKey` turns the `newer` code of AeroDB into a key; `rereadText` says the airways read again',
      'K', static=True, tags=('data',),
      rule='the ergonomist (31 Dec 2026), after the user: « pourquoi il n’y a pas de refresh automatique ? » — « pas de bouton, si relecture auto possible. en revanche un « relecture en cours ». si impossible, un lien direct, oui. »: « aucune source plus récente » was written without proof and false for France and the Netherlands; the end changes (reading, waiting, failed, by-hand, ead, not-personal, none-found, asked, no launcher), the head and the names do not; the words of by-hand and ead are the words of the rows `source-old` and `source-old-ead-end`',
      designs=('standard',), screens=False)
def k3281(c):
    import json
    import re
    import shutil
    import subprocess
    node = shutil.which('node')
    c.ok(node is not None, 'node is needed', 'node found')
    script = r"""
const Z = await import('./modules/data/zone_stale.js');
const S = await import('./modules/data/model_scope.js');
const tt = l => (row, v) => row[l].replace(/\{(\w+)\}/g, (m, k) => v[k]);
const L = [0, 1, 2, 3];
const item = (end, extra = {}) => ({ name: ['France', 'France', 'Frankreich', 'Francia'], date: '26/11/2026', end, ...extra });
const one = (end, l, extra) => Z.staleText([{ ...item(end, extra), name: item(end).name[l] }], tt(l));
const out = {
  ends: Object.fromEntries(['reading', 'waiting', 'failed', 'by-hand', 'ead', 'not-personal', 'none-found', 'no-launcher', null, 'unknown-key'].map(e => [String(e), L.map(l => one(e, l))])),
  asked: L.map(l => one('asked', l, { day: ['30/12/2026', '30/12/2026', '30.12.2026', '30/12/2026'][l] })),
  askedNoDay: [one('asked', 0), one('asked', 0, { day: '' }), one('asked', 0, { day: 5 })],
  group: Z.staleText([{ name: 'France', date: '26/11/2026', end: 'none-found' }, { name: 'Pays-Bas', date: '26/11/2026', end: 'by-hand' }, { name: 'Italie', date: '01/10/2026' }, { name: 'Belgique', date: '26/11/2026', end: 'by-hand' },
    { name: 'Maroc', date: '01/10/2026', end: 'reading' }, { name: 'Chili', date: '01/10/2026', end: 'asked', day: '30/12/2026' }, { name: 'Pérou', date: '01/10/2026', end: 'asked', day: '29/12/2026' }], tt(0)),
  empty: [Z.staleText([], tt(0)), Z.staleText(null, tt(0)), Z.staleText([{ name: '', date: 'x', end: 'reading' }], tt(0))],
  keys: {
    route: ['reading', 'unknown', 'none-found', 'ead', 'by-hand', 'not-personal', 'asked', 'waiting', 'failed', 'no-launcher', 'x', null, undefined, '__proto__', 'constructor'].map(n => Z.endKey(n, { place: 'route', launcher: true })),
    sheet: ['unknown', 'none-found', 'by-hand'].map(n => Z.endKey(n, { place: 'sheet', launcher: true })),
    nolauncher: [Z.endKey('none-found', { launcher: false }), Z.endKey(null, { launcher: false }), Z.endKey('reading', { launcher: false })],
    running: [Z.endKey(null, { running: true, launcher: true }), Z.endKey('by-hand', { running: true, launcher: true })],
    failed: [Z.endKey('unknown', { failed: true, place: 'route', launcher: true }), Z.endKey('none-found', { failed: true, launcher: true })],
    default: Z.endKey('none-found'),
  },
  reread: [L.map(l => Z.rereadText(['France', 'Pays-Bas'], tt(l))), Z.rereadText([], tt(0)), Z.rereadText(null, tt(0)), Z.rereadText(['', 5], tt(0))],
  rows: [Z.ORDER.length, Object.keys(Z.ENDS).length, Z.ORDER.every(k => Z.ENDS[k].length === 4 && Z.ENDS[k].every(s => typeof s === 'string' && s.endsWith('.'))), Z.TX.stale.length, Z.TX.reread.length],
  asks: Object.fromEntries(['by-hand', 'ead', 'not-personal', 'failed', 'reading', 'waiting', 'asked', 'none-found', 'no-launcher', '', 'x'].map(k => [k, Z.asksGesture(k)])),
  newer: {
    ok: ['unknown', 'none-found', 'ead', 'by-hand', 'not-personal'].map(n => S.newerOf({ ok: true, zones: { fr: { layers: { airways: { newer: n } } } } }, 'fr')),
    asked: [S.newerOf({ zones: { fr: { layers: { airways: { newer: 'asked', askedOn: '2026-12-30' } } } } }, 'fr'), S.newerOf({ zones: { fr: { layers: { airways: { newer: 'asked' } } } } }, 'fr'),
      S.newerOf({ zones: { fr: { layers: { airways: { newer: 'asked', askedOn: '30/12/2026' } } } } }, 'fr')],
    none: [S.newerOf(null, 'fr'), S.newerOf({ ok: false, zones: { fr: { layers: { airways: { newer: 'by-hand' } } } } }, 'fr'), S.newerOf({ zones: {} }, 'fr'), S.newerOf({ zones: { fr: { layers: { airways: { newer: 'reading' } } } } }, 'fr'),
      S.newerOf({ zones: { fr: { layers: { airways: { newer: '__proto__' } } } } }, 'fr'), S.newerOf({ zones: { fr: { layers: { airways: { newer: 'kept' } } } } }, 'fr'), S.newerOf({ zones: { fr: { layers: [] } } }, 'fr'), S.newerOf({ zones: { fr: 'x' } }, 'fr'), S.newerOf({ zones: { es: { layers: { airways: { newer: 'by-hand' } } } } }, 'fr'),
      S.newerOf({ zones: { fr: { layers: { airways: { newer: 'by-hand' } } } } }, '__proto__')],
  },
};
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script], cwd=str(c.root), capture_output=True, text=True, encoding='utf-8', timeout=60)
    got = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else {'error': (r.stderr or '')[:400]}
    c.ok('error' not in got, str(got.get('error', '')), 'zone_stale.js and model_scope.js run under Node')
    if 'error' in got:
        return
    head = ['Voies et points périmés : France (cycle du 26/11/2026)', 'Airways and points out of date: France (cycle of 26/11/2026)', 'Luftstraßen und Punkte veraltet: Frankreich (Zyklus vom 26/11/2026)', 'Aerovías y puntos desactualizados: Francia (ciclo del 26/11/2026)']
    ends = {
        'reading': [' ; relecture en cours.', '; being read again.', '; wird neu gelesen.', '; relectura en curso.'],
        'waiting': [' ; relecture en attente.', '; re-read waiting.', '; erneutes Lesen wartet.', '; relectura en espera.'],
        'failed': [' ; la relecture a échoué.', '; the re-read failed.', '; erneutes Lesen fehlgeschlagen.', '; la relectura ha fallado.'],
        'by-hand': [' ; un fichier plus récent est à déposer.', '; a newer file is to be dropped.', '; neuere Datei ablegen.', '; falta un archivo más reciente.'],
        'ead': [' ; à relire avec l’EAD.', '; read again with the EAD.', '; erneut mit dem EAD lesen.', '; releer con el EAD.'],
        'not-personal': [' ; en attente de la coche d’usage personnel.', '; waiting for the personal-use tick.', '; Warten auf das Häkchen für den persönlichen Gebrauch.', '; a la espera de la casilla de uso personal.'],
        'none-found': [' ; aucune source plus récente.', '; no more recent source.', '; keine neuere Quelle.', '; ninguna fuente más reciente.'],
        'no-launcher': [' ; à relire sur un poste avec le lanceur.', '; to be read again on a computer with the launcher.', '; auf einem Rechner mit Starter neu zu lesen.', '; a releer en un equipo con el lanzador.'],
    }
    for k, words in ends.items():
        c.eq(got['ends'][k], [head[i] + words[i] for i in range(4)], f'the end « {k} » in four languages, the head and the name unchanged', what=f'end {k}')
    c.eq([got['ends']['null'], got['ends']['unknown-key']], [[h + '.' for h in head]] * 2, 'no end, or a key the file does not know: the cycle alone and a full stop, never « aucune source plus récente » (nothing proved)', what='no end')
    c.eq(got['asked'], [head[0] + ' ; rien de plus récent à la source le 30/12/2026.', head[1] + '; nothing more recent at the source on 30/12/2026.', head[2] + '; am 30.12.2026 nichts Neueres an der Quelle.', head[3] + '; nada más reciente en la fuente el 30/12/2026.'], 'asked: « rien de plus récent à la source le {d} », the day written by the caller', what='asked')
    c.eq(got['askedNoDay'], [head[0] + '.'] * 3, 'asked without a day (missing, empty, not a text): no end, never « le  »', what='asked no day')
    c.eq(got['group'], 'Voies et points périmés : Italie (cycle du 01/10/2026). Voies et points périmés : Maroc (cycle du 01/10/2026) ; relecture en cours. '
         'Voies et points périmés : Pays-Bas (cycle du 26/11/2026), Belgique (cycle du 26/11/2026) ; un fichier plus récent est à déposer. Voies et points périmés : France (cycle du 26/11/2026) ; aucune source plus récente. '
         'Voies et points périmés : Pérou (cycle du 01/10/2026) ; rien de plus récent à la source le 29/12/2026. Voies et points périmés : Chili (cycle du 01/10/2026) ; rien de plus récent à la source le 30/12/2026.',
         'several States: ONE sentence per end (the names of one end joined by a comma, in the order given), the ends in the fixed order (no end, reading, … by-hand, … none-found, asked by day)', what='group')
    c.eq(got['empty'], ['', '', ''], 'no item, or an item without a name or a date: no sentence', what='empty')
    c.eq(got['keys'], {
        'route': ['reading', 'waiting', 'none-found', 'ead', 'by-hand', 'not-personal', 'asked', None, None, None, None, None, None, None, None],
        'sheet': [None, 'none-found', 'by-hand'],
        'nolauncher': ['no-launcher'] * 3,
        'running': ['reading', 'reading'],
        'failed': ['failed', 'failed'],
        'default': 'none-found'}, 'endKey: the code of AeroDB → the key (unknown = waiting on a route, nothing on a sheet; reading when a job works the zone; failed; no launcher first); a code the file does not know, and the keys of the file itself, give nothing', what='endKey')
    c.eq(got['reread'], [['Voies et points relus : France, Pays-Bas. La route affichée a été calculée sur l’ancien cycle.', 'Airways and points read again: France, Pays-Bas. The route shown was computed on the old cycle.',
                          'Luftstraßen und Punkte neu gelesen: France, Pays-Bas. Die angezeigte Route wurde mit dem alten Zyklus berechnet.', 'Aerovías y puntos releídos: France, Pays-Bas. La ruta mostrada se calculó con el ciclo anterior.'], '', '', ''],
         'rereadText: the airways read again and the route computed on the old cycle (four languages); nothing without a name', what='reread')
    c.eq(got['rows'], [9, 9, True, 4, 4], 'nine ends, each in four languages and ending by a full stop; four languages for the head and for the reread sentence', what='rows')
    c.eq(got['newer']['ok'], [{'code': k, 'day': None} for k in ('unknown', 'none-found', 'ead', 'by-hand', 'not-personal')], 'newerOf: the closed codes of base/scope', what='newer ok')
    c.eq(got['newer']['asked'], [{'code': 'asked', 'day': '2026-12-30'}, None, None], 'asked needs its day (AAAA-MM-JJ): without it, nothing', what='newer asked')
    # 31 Dec 2026 (the ergonomist, after the capture of the sheet of Spain): a stale line whose end asks the pilot for a GESTURE (by-hand, ead, not-personal, failed) is never written under « Rien à faire » (two sentences that contradict); with reading, waiting, asked, none-found or no end the pilot has nothing to do: « Rien à faire » stays
    c.eq(got['asks'], {'by-hand': True, 'ead': True, 'not-personal': True, 'failed': True, 'reading': False, 'waiting': False, 'asked': False, 'none-found': False, 'no-launcher': False, '': False, 'x': False}, 'asksGesture: the four ends that wait for a gesture, and only them', what='asks')
    cs = (c.root / 'modules' / 'data' / 'countries.js').read_text(encoding='utf-8')
    c.ok(re.search(r"n\?\.k === 'fresh' && asksGesture\(olderEnd\(id\)\)\s*\)\s*return ''", cs) is not None, '', 'nowHtml draws no « Rien à faire » (fresh) when the stale line of the sheet asks for a gesture')
    c.ok(cs.count('function olderEnd(') == 1 and 'olderEnd(id)' in cs.split('function olderHtml(')[1].split('\n}')[0], '', 'the end of the stale line is computed ONCE (olderEnd), by the sentence and by the rule')
    c.eq(got['newer']['none'], [None] * 10, 'newerOf: no answer, a refused answer, another zone, `reading` (the page\'s), `kept` (AeroDB, \"keep my base up to date\" unticked: the fact alone, no end), a key of Object, a list, a text: nothing', what='newer none')
    # the words of by-hand and ead are the words of the rows of the zone reasons (one formula, never a second)
    texts = open(str(c.root) + '/modules/data/texts.js', encoding='utf-8').read()
    m = re.search(r"'source-old-ead-end': \[('[^']*'(?:, '[^']*'){3})\]", texts)
    rows = re.findall(r"'([^']*)'", m.group(1)) if m else []
    c.eq([ends['ead'][i].lstrip(' ;').strip().rstrip('.') for i in range(4)], rows, 'the end « ead » is the row source-old-ead-end of the zone reasons, word for word', what='ead row')
    old = re.search(r"'source-old': \[\s*('[^']*'(?:,\s*'[^']*'){3})\s*\]", texts)
    tails = [re.sub(r'^.*?: ', '', s) for s in re.findall(r"'([^']*)'", old.group(1))] if old else []
    c.eq([ends['by-hand'][i].lstrip(' ;').strip().rstrip('.') for i in range(4)], tails, 'the end « by-hand » is the end of the row source-old of the zone reasons, word for word', what='by-hand row')
    # one writer: the sheet and the route say nothing of the ends themselves
    for f in ('countries.js', '../fuel/stale_line.js'):
        src = open(str(c.root) + '/modules/data/' + f, encoding='utf-8').read()
        c.ok('relecture en cours' not in src and 'aucune source plus récente' not in src, f, f'{f} holds no copy of an end')


@case('K3282', 'Données › the signs of the hatches that EXIST on the map (« à jour · relecture possible », « en partie à refaire ») are in the VISIBLE row of the legend, once, never again behind the « ? »; the legend is drawn UNDER the map, so it grows downwards (31 Dec 2026, the ergonomist: « un signe de hachure n\'entre dans la rangée visible que s\'il EXISTE sur la carte »)',
      'K', static=True, tags=('data',),
      rule='the ergonomist (31 Dec 2026): « NO JUMP » protects what the pilot is about to touch (the map and its zones do not move); a zero is silent; `redo` is known at the opening, `mix` comes with the table and the row grows under the map',
      designs=('standard',), screens=False)
def k3282(c):
    import re
    src = (c.root / 'modules' / 'data' / 'countries.js').read_text(encoding='utf-8')
    row = re.search(r'<p class="d-lgd" data-cw-legend>.*?</p>', src, re.S)
    more = re.search(r'data-cw-legend-more>.*?</div>', src, re.S)
    c.ok(row is not None and more is not None, '', 'the visible row and the « ? » are in countries.js')
    row_s, more_s = (row.group(0) if row else ''), (more.group(0) if more else '')
    c.ok('hatchLegendHtml(list, lg)' in row_s, '', 'the visible row holds the signs of the hatches that exist (hatchLegendHtml)')
    c.ok('data-more-mix' not in more_s and 'data-more-redo' not in more_s and 'lg.mix' not in more_s, '', 'and the « ? » no longer holds them (one state, one place)')
    fn = re.search(r'function hatchLegendHtml\(list, lg\) \{.*?\n\}', src, re.S)
    body = fn.group(0) if fn else ''
    c.ok(fn is not None and 'list.some(p => redoOf(p.id) && !scopeMixed(p.id))' in body and 'data-lg-redo' in body and 'lg.mix' in body and 'stateRedo' in body and 'stateUpd' in body, body, 'a sign is drawn only when a zone of the map has it (a zero is silent), with the existing phrases (stateRedo, stateUpd, the line of `mix`)')
    c.ok(src.index('<div class="d-mapframe">') < src.index('<p class="d-lgd" data-cw-legend>'), '', 'the legend is drawn UNDER the map: it grows downwards, the map and its zones do not move')
    # the three buttons « + », « − », « ? » are touch targets: aligned at the TOP of the row (they were centred on the height of the legend, which grows when a hatch joins it: they went down by about fifteen pixels, the ergonomist, 31 Dec 2026); the words keep the height of ONE button and are centred in it
    c.ok(re.search(r'\.d-lgd\{display:flex;align-items:flex-start;', src) is not None, '', 'the row of the legend aligns its items at the TOP (the touch targets do not move when the row grows)')
    c.ok(re.search(r'\.d-lgl\{[^}]*min-height:var\(--sog-touch\)[^}]*align-content:center', src) is not None and re.search(r'pointer:fine\)\{[^@]*\.d-lgl\{min-height:32px\}', src) is not None, '', 'the words keep the height of one button (44 px, 32 px with a fine pointer) and are centred in it: one row looks as before')


@case('K3284', 'stats/output set: the X-Plane folder is DEDUCED from the Output folder the pilot gave (the ergonomist, 31 Dec 2026; AeroDB agreed in writing for the `set` path only): at the gesture, never at a read; closed key `xplaneFrom: \'output\'`; two disagreements change nothing',
      'K', static=True, tags=('data',),
      rule='the ergonomist (31 Dec 2026), states 1 to 6: a clean Output whose parent passes the folder verifier and when NO X-Plane folder is registered registers the parent (xplane_net.set_path); a parent that is not X-Plane, an Output that is not named Output, a folder already registered, or a parent that cannot be accepted: nothing; the mark that says « deduced » is lost as soon as the pilot gives or chooses a folder himself',
      designs=('standard',), screens=False)
def k3284(c):
    import importlib.util
    import json
    import os
    import tempfile
    import time
    tools = str(c.root / 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import xplane_net as XN
    spec = importlib.util.spec_from_file_location('stats_k3284', c.root / 'tools/regen/stats.py')
    S = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(S)
    spec2 = importlib.util.spec_from_file_location('xplane_deduce_k3284', c.root / 'tools/xplane_deduce.py')
    D = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(D)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        td = os.path.realpath(td)
        data = os.path.join(td, 'data')
        os.makedirs(data)

        def sim(name, nav=True, out='Output'):      # an INVENTED X-Plane folder: the verifier needs one of the three navigation files
            root = os.path.join(td, 'Sim', name)
            os.makedirs(os.path.join(root, out))
            if nav:
                os.makedirs(os.path.join(root, 'Custom Data'))
                open(os.path.join(root, 'Custom Data', 'earth_nav.dat'), 'w').write('x')
            return root
        job = None      # `output` does not read the job
        ctx = {'data': data, 'secrets': td}
        run = lambda folder: S.output(job, {'action': 'set', 'folder': folder}, ctx)
        reg = lambda: XN.config_read(data)
        # 1. a clean Output whose parent passes the verifier, no folder registered: the parent is registered, the key says where it comes from
        root = sim('X-Plane 12')
        r = run(os.path.join(root, 'Output'))
        c.eq((r['ok'], r.get('xplaneFrom'), reg() == root, D.source(data)), (True, 'output', True, 'output'), 'a clean Output + a parent that passes the verifier + nothing registered: the parent is registered, `xplaneFrom: output`, and the mark says « deduced »', what='deduced')
        c.ok(td not in json.dumps(r), str(r), 'the key is a closed word: never a path')
        # 2. the mark is lost as soon as the pilot gives (or chooses) the folder himself, even the SAME one
        time.sleep(0.02)
        code, _ = XN.set_path(data, root)
        c.eq((code, D.source(data)), (200, ''), 'the pilot gives the folder (the same one): the line « deduced » is gone', what='lost')
        # 3. nothing is registered when ... the parent is not an X-Plane folder (no navigation file), the folder is not named Output, ...
        XN.config_write(data, '')
        bare = sim('Not X-Plane', nav=False)
        r = run(os.path.join(bare, 'Output'))
        c.eq((r['ok'], 'xplaneFrom' in r, reg(), D.source(data)), (True, False, '', ''), 'a parent that is not X-Plane: Output is set, NOTHING else changes', what='not xplane')
        other = sim('X-Plane 11', out='Journals')
        r = run(os.path.join(other, 'Journals'))
        c.eq(('xplaneFrom' in r, reg()), (False, ''), 'a folder that is not named Output: nothing is deduced', what='name')
        # 3b. the parent holds the folder of the data (a parent of the suite or of the data is never registered): nothing
        around = sim('Around the data')
        inner = os.path.join(around, 'mydata')
        os.makedirs(inner)
        r2 = S.output(job, {'action': 'set', 'folder': os.path.join(around, 'Output')}, {'data': inner, 'secrets': td})
        c.eq(('xplaneFrom' in r2, XN.config_read(inner)), (False, ''), 'a parent that holds the folder of the data: nothing is registered', what='around the data')
        # 4. a folder already registered: nothing changes (the two disagree)
        first = sim('X-Plane 12 bis')
        XN.set_path(data, first)
        second = sim('X-Plane 12 ter')
        r = run(os.path.join(second, 'Output'))
        c.eq(('xplaneFrom' in r, reg() == first, D.source(data)), (False, True, ''), 'a folder already registered: the two disagree, nothing is changed', what='disagree')
        # 5. a registered folder that no longer exists is still a registered folder (never replaced behind the pilot\'s back)
        shutil_rm = __import__('shutil').rmtree
        shutil_rm(first)
        r = run(os.path.join(second, 'Output'))
        c.eq(('xplaneFrom' in r, reg() == first), (False, True), 'a registered folder that was deleted from the disk stays registered (the pilot clears it himself)', what='deleted stays')
        # 6. the status and the reads never deduce
        XN.config_write(data, '')
        before = (reg(), D.source(data))
        S.output(job, {'action': 'status'}, ctx)
        S.output(job, {'action': 'use-root'}, ctx)
        c.eq((before, (reg(), D.source(data))), (('', ''), ('', '')), 'status and use-root never deduce: only the gesture `set` does', what='no deduction at a read')
    # source checks: the verb adds the key to the answer of `set` only, the module names no network and no shell
    src = (c.root / 'tools' / 'regen' / 'stats.py').read_text(encoding='utf-8')
    c.ok(src.count('xplane_deduce.deduce') == 1 and 'xplaneFrom' in src, '', 'stats.py calls the deduction once, in the `set` path')
    # the GET of the launcher says it (a closed word), the page keeps it closed and writes the line in four languages under the field, NEXT TO « Output : trouvé. »
    launch = (c.root / 'tools' / 'launch.py').read_text(encoding='utf-8')
    c.ok("{'xplaneFrom': 'output'} if xplane_deduce.source(DATA) else {}" in launch, '', 'GET /__setup/xplane says `xplaneFrom: output` ONLY while the folder comes from the deduction (read from the mark, nothing is written; absent otherwise)')
    setstate = (c.root / 'modules' / 'data' / 'model_setstate.js').read_text(encoding='utf-8')
    c.ok(re.search(r"xplaneFrom: r\.xplaneFrom === 'output' \? 'output' :\s*null", setstate) is not None, '', 'the page keeps the key CLOSED (the word `output`, else nothing)')
    page = (c.root / 'modules' / 'data' / 'xplane.js').read_text(encoding='utf-8')
    c.ok("d.xplaneFrom === 'output' ? `<p class=\"f-muted\" data-xplane-line=\"from\">${esc(tt(TX.xp.fromOutput))}</p>` : ''" in page, '', 'the line is drawn only while the folder comes from the deduction')
    texts = (c.root / 'modules' / 'data' / 'texts.js').read_text(encoding='utf-8')
    want = ['Dossier d’X-Plane déduit du dossier Output que vous avez donné.', 'X-Plane folder deduced from the Output folder you gave.', 'X-Plane-Ordner aus dem angegebenen Output-Ordner abgeleitet.', 'Carpeta de X-Plane deducida de la carpeta Output que usted indicó.']
    c.ok(all(w in texts for w in want), '', 'the line is written in the four languages (the words of the ergonomist, 31 Dec 2026)')
    mod = (c.root / 'tools' / 'xplane_deduce.py').read_text(encoding='utf-8')
    c.ok("open(tmp, 'xb')" in mod and 'os.unlink(tmp)' in mod and "open(tmp, 'w'" not in mod, '', 'the mark is written like data_sync._write_local: the neighbouring temporary is removed first, opened in exclusive creation, then replaced (a link put in its place is never followed)')
    c.ok(not any(w in mod for w in ('import socket', 'urllib', 'subprocess', 'http.client')), '', 'xplane_deduce.py: no network, no process')
