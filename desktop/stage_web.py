"""What the native shells carry: the V3 Pilot application, by an explicit INCLUDE list, and the checks that go with it.

Used by the build farm (.github/workflows/android.yml, ios.yml, desktop.yml; docs/technique/BUILD_FARM.md) and by a
local build. Standard library only.

    python desktop/stage_web.py lfs-key                    # key=... and files=...: the cache key of the carried Git LFS objects
    python desktop/stage_web.py sparse | git sparse-checkout add --stdin   # the runner checks out what a shell carries
    python desktop/stage_web.py check-pointers             # fails if a carried file is still a Git LFS pointer
    python desktop/stage_web.py stage desktop/web          # or mobile/www
    python desktop/stage_web.py check-dir desktop/web
    python desktop/stage_web.py check-zip app-debug.apk --web-root assets/public --manifest mobile/www.manifest.txt
    find App.app -type f | python desktop/stage_web.py check-list --strip App.app --web-root public --manifest ...
    python desktop/stage_web.py check-conf

A shell carries what the delivery archive carries of the WEB side of the suite, and nothing of the launcher. `stage`
builds the static site exactly as GitHub Pages serves it (tools/build_pages.py --start frame/index.html: real ?v= stamps,
the CSP meta tag, version.json) into a temporary folder, then keeps ONLY the files that are both
  - in the scope of a shell, INCLUDE below (the folders a browser reads: no tool, no launcher, no script to run), and
  - on the closed white list of the delivery archive, tools/publish_dist.py (`listed`, not `forbidden`: the rule of
    14 December 2026 - no test bench, no maquette, no capture, no map, no key),
as that archive carries them (`trimmed`: the project screens, roadmap and acceptance list, are absent and the page is
told so; `docs_bundle`: the help bundle of the carried documents only). The delivery control then reads the result
(`check_package`: a file off the list, a Git LFS pointer, a probable secret, the path of a workstation, a file a page
names and the shell lacks). Nothing else of the repository can reach a package: a new folder is left out until it is
on both lists. The output folder must be `web` under desktop/ or `www` under mobile/ (it is emptied first). A manifest
`<out>.manifest.txt` (sha256, size, path, tab-separated) is written beside it: it is what the package checks compare
against, and it is published with each artifact.

The V3 application is not only frame/ and modules/: both load scripts of the V2 tree (shared/, apps/, AircraftDB/) and
link to the V2 pages, which is why the scope is the whole web side.

`sparse` prints, as sparse-checkout patterns, the tracked files a shell carries: a runner checks out those and the
scripts that build the site, and nothing else of the repository (Git LFS files included: only the carried ones).

Git LFS: `lfs-key` gives the key under which a runner caches the LFS objects of the carried files, and only those (a
hash of their pointers: it changes when a carried image changes, not otherwise). A carried file left as a pointer (cold
cache, exhausted quota) is refused by `check-pointers`, by `stage` and by every package check: a shell is never built
with pointers in place of its images.

The checks fail (exit code 1) on a FORBIDDEN path. They are a second lock, not the rule: the rule is the two lists.
"""
import fnmatch
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
START = 'frame/index.html'  # the Pilot application (frame/SPEC.md, section 3.7)

# The scope of a shell: the web side of the suite. A path ending with « / » is a folder taken recursively; the others
# are single files. index.html (the redirect to START) and version.json are written by tools/build_pages.py.
# Inside this scope, a file is carried only if the delivery white list (tools/publish_dist.py) names it.
INCLUDE = (
    'index.html',
    'version.json',
    'manifest.webmanifest',
    'sw.js',
    'frame/',
    'modules/',
    'shared/',
    'apps/',
    'assets/',
    'config/',
    'AircraftDB/',
    'FuelDashboard/',
    'docs/',
    'LICENSE.md',
    'LICENSES/',
)
# A shell runs no script of the workstation: these types are left out even where the delivery list names them.
NOT_RUN = ('.py', '.sh', '.cmd', '.command', '.ps1')
# Written by tools/build_pages.py for a site without launcher, and loaded by its pages: carried beside the white list.
BUILT = ('config/repository_tree.js', 'config/build.js')
# Refusals of the delivery control that are about the launcher's tools, which a shell does not carry.
NOT_OURS = ('verbe du lanceur absent', 'nommé dans la liste, absent du ref')

# Second lock. Never in a package, whatever INCLUDE becomes:
#   - at the root of the carried site: data/ (the data repository; modules/data/ is code and is allowed);
#   - as a FOLDER name at any depth: the working and private folders below (frame/lib/ead_reasons.js is a file: allowed);
#   - as a file or folder name at any depth: `pass` (the EAD identifier of a workstation) and git's own folder.
FORBIDDEN_ROOT = ('data',)
FORBIDDEN_DIRS = ('organisation', 'secrets', 'lab', 'proc_work', 'rad', 'data_avant_*', 'ead_*', '.launcher', '.claude',
                  '.github', '_archives', 'tests', 'test', 'demo', 'maquette', 'captures')
FORBIDDEN_NAMES = ('pass', '.git', '.defa_instance')
LFS_HEAD = b'version https://git-lfs.github.com/spec/v1'


def fail(message):
    sys.exit(f'stage_web: {message}')


def in_scope(rel):
    """True when a site-relative path (« / » separators) is in the scope of a shell (INCLUDE) and is not a script to run."""
    return not rel.lower().endswith(NOT_RUN) and \
        any(rel == entry or (entry.endswith('/') and rel.startswith(entry)) for entry in INCLUDE)


def delivery():
    """tools/publish_dist.py, the closed white list of what leaves the repository."""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import publish_dist
    return publish_dist


def tracked_files():
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, check=True, capture_output=True).stdout.decode('utf-8')
    return {p for p in out.split('\0') if p}


def carried(tracked, pd):
    """The tracked files a shell carries, sorted: in the scope, on the delivery list, not forbidden by it."""
    named = pd.named_tools()
    return sorted(p for p in tracked if in_scope(p) and pd.listed(p, named) and not pd.forbidden(p))


def is_pointer(head):
    """True for the first bytes of a Git LFS pointer left in place of the file."""
    return head.startswith(LFS_HEAD)


def lfs_key():
    """Prints key=<cache key> and files=<count> for the Git LFS objects of the carried files. The key is a hash of the
    pointers (git blob ids, read from the index: no file content is needed), the same on every system."""
    paths = carried(tracked_files(), delivery())
    attrs = subprocess.run(['git', 'check-attr', '-z', '--stdin', 'filter'], cwd=ROOT, check=True, capture_output=True,
                           input='\0'.join(paths).encode('utf-8')).stdout.decode('utf-8').split('\0')
    lfs = {attrs[i] for i in range(0, len(attrs) - 2, 3) if attrs[i + 2] == 'lfs'}
    if not lfs:
        fail('lfs-key: no carried file is a Git LFS file (is .gitattributes checked out?)')
    index = subprocess.run(['git', 'ls-files', '-s', '-z'], cwd=ROOT, check=True, capture_output=True).stdout.decode('utf-8')
    blobs = sorted(f'{entry.split()[1]}\t{path}' for entry, _tab, path in (e.partition('\t') for e in index.split('\0') if e)
                   if path in lfs)
    digest = hashlib.sha256('\n'.join(blobs).encode('utf-8')).hexdigest()
    sys.stdout.buffer.write(f'key=sog-shell-lfs-v1-{digest}\nfiles={len(blobs)}\n'.encode('ascii'))


def check_pointers():
    """Fails when a carried file of this checkout is still a Git LFS pointer, or is absent."""
    left, absent, paths = [], [], carried(tracked_files(), delivery())
    for rel in paths:
        try:
            with open(os.path.join(ROOT, *rel.split('/')), 'rb') as f:
                if is_pointer(f.read(len(LFS_HEAD))):
                    left.append(rel)
        except OSError:
            absent.append(rel)
    if absent:
        fail(f'{len(absent)} carried file(s) absent from this checkout, e.g. {absent[0]}')
    if left:
        fail(f'{len(left)} carried file(s) are Git LFS pointers, not the files themselves (cold cache, or the Git LFS quota '
             f'is exhausted), e.g. {left[0]}: nothing is built with a pointer in place of an image')
    print(f'stage_web: {len(paths)} carried files in this checkout, no Git LFS pointer')


def sparse():
    """Sparse-checkout patterns (one « /path » per line, LF) of the carried files."""
    sys.stdout.buffer.write(''.join(f'/{p}\n' for p in carried(tracked_files(), delivery())).encode('utf-8'))


def forbidden(rel, is_dir=False):
    """The reason a carried path (relative to the root of the carried site) is refused, or '' when it is allowed."""
    parts = [p for p in rel.replace('\\', '/').split('/') if p not in ('', '.')]
    if not parts:
        return ''
    if parts[0] in FORBIDDEN_ROOT and (len(parts) > 1 or is_dir):
        return f'{parts[0]}/ at the root'
    dirs = parts if is_dir else parts[:-1]
    for d in dirs:
        if any(fnmatch.fnmatchcase(d, pattern) for pattern in FORBIDDEN_DIRS):
            return f'folder {d}/'
    for p in parts:
        if p in FORBIDDEN_NAMES:
            return f'name {p}'
    return ''


def walk(top):
    """Relative paths (« / ») of every file under top, sorted; a symbolic link is refused."""
    out = []
    for base, dirs, files in os.walk(top):
        for name in dirs + files:
            if os.path.islink(os.path.join(base, name)):
                fail(f'symbolic link in {top}: {os.path.relpath(os.path.join(base, name), top)}')
        for name in files:
            out.append(os.path.relpath(os.path.join(base, name), top).replace(os.sep, '/'))
    return sorted(out)


def safe_out(out):
    """The output folder, checked: `web` under desktop/ or `www` under mobile/ of this repository, nothing else."""
    out = os.path.abspath(out)
    allowed = (os.path.join(ROOT, 'desktop', 'web'), os.path.join(ROOT, 'mobile', 'www'))
    if os.path.normcase(out) not in [os.path.normcase(a) for a in allowed]:
        fail('the output folder must be desktop/web or mobile/www')
    return out


def stage(out):
    out = safe_out(out)
    pd = delivery()
    tracked = tracked_files()
    wanted = set(carried(tracked, pd)) | {'version.json'}
    files = {}
    with tempfile.TemporaryDirectory() as tmp:
        site = os.path.join(tmp, 'site')
        # PYTHONUTF8: the builder prints an arrow at its end, which a Windows pipe (cp1252) cannot encode
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_pages.py'), site, '--start', START],
                       cwd=ROOT, check=True, env={**os.environ, 'PYTHONUTF8': '1'})
        for rel in walk(site):
            if rel in wanted or rel in BUILT:
                with open(os.path.join(site, *rel.split('/')), 'rb') as f:
                    files[rel] = pd.trimmed(rel, f.read())
    if pd.BUNDLE in files:  # the help bundle of the carried documents only, as in the delivery archive
        files[pd.BUNDLE] = pd.docs_bundle({p: d for p, d in files.items() if p.startswith('docs/')})
    refused = [r for r in pd.check_package({p: d for p, d in files.items() if p not in BUILT}, tracked)
               if not r.startswith(NOT_OURS)]
    refused += [f'{rel} ({why})' for rel in files for why in [forbidden(rel)] if why]
    # a sparse checkout that forgot a carried file would drop it without a word
    refused += [f'carried, but absent from this checkout or from the built site: {rel}'
                for rel in sorted(wanted | set(BUILT)) if rel not in files]
    for entry in INCLUDE:
        if not any(rel == entry or (entry.endswith('/') and rel.startswith(entry)) for rel in files):
            refused.append(f'an entry of INCLUDE gives nothing: {entry}')
    if START not in files:
        refused.append(f'the start page is absent: {START}')
    if refused:
        fail(f'{len(refused)} refusal(s), nothing written:\n  ' + '\n  '.join(refused[:40]))
    if os.path.isdir(out):
        shutil.rmtree(out)
    for rel, body in files.items():
        dst = os.path.join(out, *rel.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'wb') as f:
            f.write(body)
    with open(out + '.manifest.txt', 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(f'{hashlib.sha256(files[rel]).hexdigest()}\t{len(files[rel])}\t{rel}\n' for rel in sorted(files)))
    total = sum(len(body) for body in files.values())
    print(f'stage_web: {len(files)} files, {total / 1e6:.1f} MB -> {os.path.relpath(out, ROOT)}')
    check_paths(walk(out), 'the staged folder', manifest=set(files))


def manifest_paths(path):
    with open(path, encoding='utf-8') as f:
        return {line.rstrip('\n').split('\t', 2)[2] for line in f if line.strip()}


def check_paths(paths, what, web_root='', manifest=None, allow=()):
    """Fails when a path is forbidden. With web_root (the folder of the package that holds the carried site), the root rule
    applies under it, and with a manifest every file under it must be a staged file (or one of `allow`, the files the
    packaging tool adds itself)."""
    web_root = web_root.strip('/')
    bad, extra, under = [], [], 0
    for raw in paths:
        rel = raw.replace('\\', '/').strip('/')
        while rel.startswith('./'):
            rel = rel[2:]
        if not rel:
            continue
        # inner: the path inside the carried site (the whole path when the package IS the site), None outside it
        inner = rel if not web_root else rel[len(web_root) + 1:] if rel.startswith(web_root + '/') else None
        why = forbidden(rel) or (forbidden(inner) if inner not in (None, rel) else '')
        if why:
            bad.append(f'{rel} ({why})')
        if inner is not None:
            under += 1
            if manifest is not None and inner not in manifest and inner not in allow and \
                    not any(a.endswith('/') and inner.startswith(a) for a in allow):
                extra.append(rel)
    if web_root and not under:
        fail(f'{what}: nothing found under {web_root}/ (wrong --web-root?)')
    if bad:
        fail(f'{what}: {len(bad)} forbidden path(s), e.g. ' + '; '.join(bad[:5]))
    if extra:
        fail(f'{what}: {len(extra)} file(s) that the staged folder does not have, e.g. ' + '; '.join(extra[:5]))
    print(f'stage_web: {what}: {len(paths)} paths checked' + (f', {under} under {web_root}/' if web_root else '') + ', none forbidden')


def check_conf():
    """The shells' configuration carries the staged folder and nothing beside it."""
    with open(os.path.join(HERE, 'src-tauri', 'tauri.conf.json'), encoding='utf-8') as f:
        tauri = json.load(f)
    if tauri.get('build', {}).get('frontendDist') != '../web':
        fail('desktop/src-tauri/tauri.conf.json: build.frontendDist must be ../web')
    for key in ('resources', 'externalBin'):
        if tauri.get('bundle', {}).get(key):
            fail(f'desktop/src-tauri/tauri.conf.json: bundle.{key} would add files beside the staged folder')
    for key in ('beforeBuildCommand', 'beforeBundleCommand', 'devUrl'):
        if tauri.get('build', {}).get(key):
            fail(f'desktop/src-tauri/tauri.conf.json: build.{key} is not used by the farm')
    # no native access for the page: no capability named in the configuration, and no capability file (Tauri takes
    # every file of src-tauri/capabilities/ when the list is empty)
    if tauri.get('app', {}).get('security', {}).get('capabilities'):
        fail('desktop/src-tauri/tauri.conf.json: app.security.capabilities gives the page native access; none is expected')
    if tauri.get('app', {}).get('withGlobalTauri'):
        fail('desktop/src-tauri/tauri.conf.json: app.withGlobalTauri must stay false')
    if os.path.isdir(os.path.join(HERE, 'src-tauri', 'capabilities')):
        fail('desktop/src-tauri/capabilities/: a capability file gives the page native access; none is expected')
    with open(os.path.join(ROOT, 'mobile', 'capacitor.config.json'), encoding='utf-8') as f:
        cap = json.load(f)
    if cap.get('webDir') != 'www':
        fail('mobile/capacitor.config.json: webDir must be www')
    if cap.get('server', {}).get('url'):
        fail('mobile/capacitor.config.json: server.url would load a remote site instead of the staged folder')
    print('stage_web: configuration of the shells: staged folder only')


def no_pointer(left, what):
    if left:
        fail(f'{os.path.basename(os.path.normpath(what))}: {len(left)} Git LFS pointer(s) in place of the files, e.g. {left[0]}')


def options(args):
    """--web-root, --manifest, --allow a,b and --strip prefix, taken out of args."""
    opts = {'web-root': '', 'manifest': None, 'allow': '', 'strip': ''}
    rest = []
    i = 0
    while i < len(args):
        key = args[i][2:] if args[i].startswith('--') else None
        if key in opts:
            if i + 1 >= len(args):
                fail(f'--{key}: value expected')
            opts[key] = args[i + 1]
            i += 2
        else:
            rest.append(args[i])
            i += 1
    manifest = manifest_paths(opts['manifest']) if opts['manifest'] else None
    allow = tuple(a for a in opts['allow'].split(',') if a)
    return rest, opts['web-root'], manifest, allow, opts['strip'].replace('\\', '/').strip('/')


def main(argv):
    if not argv:
        fail('usage: lfs-key | sparse | check-pointers | stage <out> | check-dir <dir> | check-zip <file> | check-list | check-conf')
    cmd, (rest, web_root, manifest, allow, strip) = argv[0], options(argv[1:])
    if cmd == 'sparse' and not rest:
        sparse()
    elif cmd == 'lfs-key' and not rest:
        lfs_key()
    elif cmd == 'check-pointers' and not rest:
        check_pointers()
    elif cmd == 'stage' and len(rest) == 1:
        stage(rest[0])
    elif cmd == 'check-dir' and len(rest) == 1:
        if not os.path.isdir(rest[0]):
            fail(f'not a folder: {rest[0]}')
        names = walk(rest[0])
        left = []
        for rel in names:
            with open(os.path.join(rest[0], *rel.split('/')), 'rb') as f:
                if is_pointer(f.read(len(LFS_HEAD))):
                    left.append(rel)
        no_pointer(left, rest[0])
        check_paths(names, os.path.basename(os.path.normpath(rest[0])), web_root, manifest, allow)
    elif cmd == 'check-zip' and len(rest) == 1:
        with zipfile.ZipFile(rest[0]) as z:
            names = [n for n in z.namelist() if not n.endswith('/')]
            left = []
            for info in z.infolist():
                if not info.is_dir() and info.file_size < 1024:
                    with z.open(info) as f:
                        if is_pointer(f.read(len(LFS_HEAD))):
                            left.append(info.filename)
        no_pointer(left, rest[0])
        check_paths(names, os.path.basename(rest[0]), web_root, manifest, allow)
    elif cmd == 'check-list' and not rest:
        names = []
        for line in sys.stdin.read().splitlines():
            rel = line.strip().replace('\\', '/')
            while rel.startswith('./'):
                rel = rel[2:]
            if strip and rel.startswith(strip + '/'):
                rel = rel[len(strip) + 1:]
            if rel and not rel.endswith('/'):
                names.append(rel)
        if not names:
            fail('check-list: no path on the standard input')
        check_paths(names, 'the listed package', web_root, manifest, allow)
    elif cmd == 'check-conf' and not rest:
        check_conf()
    else:
        fail(f'unknown command or wrong arguments: {" ".join(argv)}')


if __name__ == '__main__':
    main(sys.argv[1:])
