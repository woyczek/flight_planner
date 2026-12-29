"""What the native shells carry: the V3 Pilot application, by an explicit INCLUDE list, and the checks that go with it.

Used by the build farm (.github/workflows/android.yml, ios.yml, desktop.yml; docs/technique/BUILD_FARM.md) and by a
local build. Standard library only.

    python desktop/stage_web.py lfs-adopt <from> <store>   # the carried Git LFS objects found in <from>, each checked
    python desktop/stage_web.py lfs-missing <store>        # the carried Git LFS files whose object <store> lacks
    python desktop/stage_web.py sparse | git sparse-checkout add --stdin   # the runner checks out what a shell carries
    python desktop/stage_web.py check-pointers             # fails if a carried Git LFS file is not the file of its pointer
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
`<out>.manifest.txt` (sha256, size, path, tab-separated) is written beside it and published with each artifact. The
package checks compare against it: `check-dir` and `check-zip` hash every file of the carried site (a file changed
between `stage` and the packaging is refused, as is a file added or a file missing); `check-list` reads a list of
names and can only compare names. None of them covers the dependency chain: a trapped crate changes the executable,
not the folder.

The V3 application is not only frame/ and modules/: both load scripts of the V2 tree (shared/, apps/, AircraftDB/) and
link to the V2 pages, which is why the scope is the whole web side.

`sparse` prints, as sparse-checkout patterns, the tracked files a shell carries: a runner checks out those and the
scripts that build the site, and nothing else of the repository (Git LFS files included: only the carried ones).

Git LFS: `lfs-adopt <from> <store>` copies into a Git LFS store (`.git/lfs/objects`, or a folder to hand over) the
objects of the carried files that <from> holds (a cache written by another workflow, an artifact: never trusted),
each only if it is the object its pointer names (sha256 and size, read from git); nothing else of <from> is taken.
It prints objects=, taken=, missing= and missing_bytes= (the sizes the pointers of the missing objects give, read
before any request); a missing object fails it unless `--partial`. `sparse lfs` prints the carried Git LFS files
alone, and `lfs-missing <store>` those among them whose object the store lacks. A carried file left as a pointer (object missing, exhausted quota) is refused by
`check-pointers`, by `stage` and by every package check: a shell is never built with pointers in place of its
images. `check-pointers` also hashes every carried Git LFS file against the `oid sha256:` of its pointer, read from
git: Git LFS does not hash an object it finds in its local store, so an object swapped there would otherwise pass.

The checks fail (exit code 1) on a FORBIDDEN path. They are a second lock, not the rule: the rule is the two lists.

`check-conf` reads the configuration of the two shells before anything is built: the staged folder and nothing beside
it, no native access for the page (capability, permission, plugin, command), no remote page, and no file that would
redirect the build chain.
"""
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
START = 'frame/index.html'  # the Pilot application (frame/SPEC.md, section 3.7)

# The scope of a shell: the web side of the suite. A path ending with « / » is a folder taken recursively; the others
# are single files. index.html (the redirect to START) and version.json are written by tools/build_pages.py.
# Inside this scope, a file is carried only if the delivery white list (tools/publish_dist.py) names it.
# The rule is about PUBLISHERS' data, not about the public domain. No data of a publisher is in this scope (no AIP
# base, chart, procedure, RAD, cycle, airspace or X-Plane file: they live in the private data repository, and data/ is
# refused below whatever this list becomes). The scope does hold the public-domain reference material shipped with the
# suite's code and its delivery archive: frame/aerodb/airports_extract.json (OurAirports), the country outlines
# shared/carto/aero_zones_geo.js (Natural Earth) and the cities shared/carto/villes_geonames.csv (GeoNames).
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
LFS_POINTER = re.compile(rb'version https://git-lfs\.github\.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize ([0-9]{1,10})\n')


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


def lfs_blobs():
    """(git blob id of the pointer, path) of every carried Git LFS file, sorted; read from the index, no file content."""
    paths = carried(tracked_files(), delivery())
    attrs = subprocess.run(['git', 'check-attr', '-z', '--stdin', 'filter'], cwd=ROOT, check=True, capture_output=True,
                           input='\0'.join(paths).encode('utf-8')).stdout.decode('utf-8').split('\0')
    lfs = {attrs[i] for i in range(0, len(attrs) - 2, 3) if attrs[i + 2] == 'lfs'}
    if not lfs:
        fail('no carried file is a Git LFS file (is .gitattributes checked out?)')
    index = subprocess.run(['git', 'ls-files', '-s', '-z'], cwd=ROOT, check=True, capture_output=True).stdout.decode('utf-8')
    return sorted((entry.split()[1], path) for entry, _tab, path in (e.partition('\t') for e in index.split('\0') if e)
                  if path in lfs)


def lfs_pointers(blobs):
    """{path: (oid, size)} of the carried Git LFS files: what their pointers say, read from git's own store."""
    out = subprocess.run(['git', 'cat-file', '--batch'], cwd=ROOT, check=True, capture_output=True,
                         input=''.join(f'{blob}\n' for blob, _path in blobs).encode('ascii')).stdout
    pointers, at = {}, 0
    for blob, path in blobs:
        end = out.index(b'\n', at)
        header = out[at:end].split()
        if len(header) != 3 or header[0].decode('ascii') != blob or header[1] != b'blob':
            fail(f'the pointer of {path} cannot be read from git ({out[at:end].decode("ascii", "replace")})')
        body = out[end + 1:end + 1 + int(header[2])]
        at = end + 1 + int(header[2]) + 1
        found = LFS_POINTER.fullmatch(body)
        if not found:
            fail(f'{path} is a Git LFS file by .gitattributes, and its git blob is not a pointer')
        pointers[path] = (found.group(1).decode('ascii'), int(found.group(2)))
    return pointers


def sha256_of(stream):
    digest, size = hashlib.sha256(), 0
    for chunk in iter(lambda: stream.read(1 << 20), b''):
        digest.update(chunk)
        size += len(chunk)
    return digest.hexdigest(), size


def lfs_adopt(source, store, partial):
    """Copies into `store` (a Git LFS objects folder: <2 hex>/<2 hex>/<oid>) the objects of the carried files found in
    `source` (a Git LFS folder or its objects folder), each only if it is the object its pointer names (sha256 and
    size, read from git): `source` is never trusted, and nothing else of it is read. Prints objects=<distinct objects
    of the carried files>, taken=<copied now>, missing=<absent from source and store> and missing_bytes=<the sizes
    their pointers give>; the account goes to the standard error. Fails on an object of `source` that is not the one of its pointer (its size is read before anything
    is copied), and on a missing object unless `partial`."""
    wanted = {}
    for path, (oid, size) in sorted(lfs_pointers(lfs_blobs()).items()):
        wanted.setdefault(oid, (size, path))
    taken, missing, missing_bytes, wrong = 0, [], 0, []
    for oid, (size, path) in wanted.items():
        rel = os.path.join(oid[:2], oid[2:4], oid)
        target = os.path.join(store, rel)
        if os.path.isfile(target):
            with open(target, 'rb') as f:
                if sha256_of(f) == (oid, size):
                    continue
            os.remove(target)      # in our own store, and not the object of its name
        found = next((p for p in (os.path.join(source, 'objects', rel), os.path.join(source, rel)) if os.path.isfile(p)), None)
        if found is None:
            missing.append(path)
            missing_bytes += size
            continue
        if os.path.getsize(found) != size:      # refused before a byte is copied: a giant file planted in a cache fills no disk
            wrong.append(path)
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        digest, length = hashlib.sha256(), 0
        with open(found, 'rb') as f, open(target + '.part', 'wb') as out:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                digest.update(chunk)
                length += len(chunk)
                out.write(chunk)
        if (digest.hexdigest(), length) != (oid, size):
            os.remove(target + '.part')
            wrong.append(path)
            continue
        os.replace(target + '.part', target)
        taken += 1
    sys.stdout.buffer.write(f'objects={len(wanted)}\ntaken={taken}\nmissing={len(missing)}\n'
                            f'missing_bytes={missing_bytes}\n'.encode('ascii'))
    print(f'stage_web: {len(wanted)} Git LFS objects of the carried files: {taken} taken from {os.path.basename(os.path.normpath(source))}, '
          f'{len(wanted) - taken - len(missing) - len(wrong)} already in the store, {len(missing)} missing '
          f'({missing_bytes} bytes by their pointers), each checked against its pointer (sha256, size)', file=sys.stderr)
    if wrong:
        fail(f'{len(wrong)} object(s) of {os.path.basename(os.path.normpath(source))} are not the object their pointer names (sha256), '
             f'e.g. the one of {wrong[0]}: that source is not to be trusted')
    if missing and not partial:
        fail(f'{len(missing)} Git LFS object(s) of the carried files are missing, e.g. the one of {missing[0]}')


def check_pointers():
    """Fails when a carried file of this checkout is absent or still a Git LFS pointer, or when a carried Git LFS file
    is not the file its pointer names (sha256 and size)."""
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
        fail(f'{len(left)} carried file(s) are Git LFS pointers, not the files themselves (object missing, or the Git LFS quota '
             f'is exhausted), e.g. {left[0]}: nothing is built with a pointer in place of an image')
    pointers, other = lfs_pointers(lfs_blobs()), []
    for rel, (oid, size) in pointers.items():
        with open(os.path.join(ROOT, *rel.split('/')), 'rb') as f:
            if sha256_of(f) != (oid, size):
                other.append(rel)
    if other:
        fail(f'{len(other)} carried Git LFS file(s) are not the file their pointer names (sha256), e.g. {other[0]}: '
             'the store of Git LFS objects is not to be trusted, nothing is built from it')
    print(f'stage_web: {len(paths)} carried files in this checkout, no Git LFS pointer; '
          f'{len(pointers)} Git LFS files, each the file of its pointer (sha256)')


def sparse(lfs_only=False):
    """Sparse-checkout patterns (one « /path » per line, LF) of the carried files, or of the Git LFS files among them."""
    paths = [path for _blob, path in lfs_blobs()] if lfs_only else carried(tracked_files(), delivery())
    sys.stdout.buffer.write(''.join(f'/{p}\n' for p in sorted(paths)).encode('utf-8'))


def lfs_missing(store):
    """Sparse-checkout patterns (one « /path » per line, LF) of the carried Git LFS files whose object `store` (a Git LFS
    objects folder) does not hold: the only files a download may ask for. What `store` holds was checked when it came in
    (`lfs-adopt`), and everything is checked again before a build receives it."""
    paths = [path for path, (oid, _size) in sorted(lfs_pointers(lfs_blobs()).items())
             if not os.path.isfile(os.path.join(store, oid[:2], oid[2:4], oid))]
    sys.stdout.buffer.write(''.join(f'/{p}\n' for p in paths).encode('utf-8'))


def forbidden(rel, is_dir=False):
    """The reason a carried path (relative to the root of the carried site) is refused, or '' when it is allowed."""
    parts = [p for p in rel.replace('\\', '/').split('/') if p not in ('', '.')]
    if not parts:
        return ''
    if '..' in parts:
        return 'a path that climbs (..)'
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
    check_paths(walk(out), 'the staged folder', manifest={rel: hashlib.sha256(body).hexdigest() for rel, body in files.items()},
                digest=lambda rel: file_digest(os.path.join(out, *rel.split('/'))))


def manifest_read(path):
    """{path: sha256} of a manifest written by `stage`."""
    with open(path, encoding='utf-8') as f:
        return {fields[2]: fields[0] for fields in (line.rstrip('\n').split('\t', 2) for line in f if line.strip())}


def file_digest(path):
    with open(path, 'rb') as f:
        return sha256_of(f)[0]


def check_paths(paths, what, web_root='', manifest=None, allow=(), digest=None):
    """Fails when a path is forbidden. With web_root (the folder of the package that holds the carried site), the root rule
    applies under it. With a manifest, every file under it must be a staged file (or one of `allow`, the files the
    packaging tool adds itself) and every staged file must be there; with `digest` (a function giving the sha256 of a
    path of `paths`), each must also be the staged file, byte for byte. Without `digest` only names are compared."""
    web_root = web_root.strip('/')
    bad, extra, changed, seen, under = [], [], [], set(), 0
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
            if manifest is None:
                continue
            if inner in manifest:
                seen.add(inner)
                if digest is not None and digest(raw) != manifest[inner]:
                    changed.append(rel)
            elif inner not in allow and not any(a.endswith('/') and inner.startswith(a) for a in allow):
                extra.append(rel)
    if web_root and not under:
        fail(f'{what}: nothing found under {web_root}/ (wrong --web-root?)')
    if bad:
        fail(f'{what}: {len(bad)} forbidden path(s), e.g. ' + '; '.join(bad[:5]))
    if extra:
        fail(f'{what}: {len(extra)} file(s) that the staged folder does not have, e.g. ' + '; '.join(extra[:5]))
    if changed:
        fail(f'{what}: {len(changed)} file(s) are not the staged file (sha256), e.g. ' + '; '.join(changed[:5]))
    missing = sorted(set(manifest) - seen) if manifest is not None else []
    if missing:
        fail(f'{what}: {len(missing)} staged file(s) are missing, e.g. ' + '; '.join(missing[:5]))
    compared = '' if manifest is None else ', each the staged file (sha256)' if digest is not None else \
        ', the same names as the staged folder (names only, no hash)'
    print(f'stage_web: {what}: {len(paths)} paths checked' + (f', {under} under {web_root}/' if web_root else '') +
          ', none forbidden' + compared)


def check_conf():
    """The shells' configuration carries the staged folder and nothing beside it, and gives the page no native access:
    no capability, no permission, no plugin, no command, no remote page."""
    conf = 'desktop/src-tauri/tauri.conf.json'
    with open(os.path.join(HERE, 'src-tauri', 'tauri.conf.json'), encoding='utf-8') as f:
        tauri = json.load(f)
    if tauri.get('build', {}).get('frontendDist') != '../web':
        fail(f'{conf}: build.frontendDist must be ../web')
    for key in ('resources', 'externalBin'):
        if tauri.get('bundle', {}).get(key):
            fail(f'{conf}: bundle.{key} would add files beside the staged folder')
    for key in ('beforeBuildCommand', 'beforeBundleCommand', 'devUrl'):
        if tauri.get('build', {}).get(key):
            fail(f'{conf}: build.{key} is not used by the farm')
    # no capability named in the configuration and no capability or permission file (Tauri takes every file of
    # src-tauri/capabilities/ when the list is empty); of app.security only « csp » is written (null: the page keeps
    # its own CSP meta tag), so no isolation pattern, asset protocol, remote IPC access or CSP switch is set
    other = sorted(set(tauri.get('app', {}).get('security', {})) - {'csp'})
    if other:
        fail(f'{conf}: app.security.{other[0]} is not expected (only csp is written)')
    if tauri.get('app', {}).get('withGlobalTauri'):
        fail(f'{conf}: app.withGlobalTauri must stay false')
    if tauri.get('plugins'):
        fail(f'{conf}: plugins: the shell has no plugin')
    for window in tauri.get('app', {}).get('windows', []):
        if '://' in str(window.get('url', '')):
            fail(f'{conf}: a window opens a remote page instead of the staged folder')
    for folder in ('capabilities', 'permissions'):
        if os.path.isdir(os.path.join(HERE, 'src-tauri', folder)):
            fail(f'desktop/src-tauri/{folder}/: such a file gives the page native access; none is expected')
    # the crate: tauri alone, without feature, and a main() that registers nothing
    with open(os.path.join(HERE, 'src-tauri', 'Cargo.toml'), 'rb') as f:
        cargo = tomllib.load(f)
    for table, name in (('dependencies', 'tauri'), ('build-dependencies', 'tauri-build')):
        deps = cargo.get(table, {})
        if set(deps) != {name} or not isinstance(deps[name], dict) or deps[name].get('features') or \
                set(deps[name]) - {'version', 'features'}:
            fail(f'desktop/src-tauri/Cargo.toml: [{table}] must be {name} alone, from the registry, without feature')
    other = sorted(set(cargo) - {'package', 'dependencies', 'build-dependencies', 'profile'})
    if other:
        fail(f'desktop/src-tauri/Cargo.toml: [{other[0]}] is not expected')
    sources = [os.path.join(HERE, 'src-tauri', 'build.rs')]
    for base, _dirs, names in os.walk(os.path.join(HERE, 'src-tauri', 'src')):
        sources += [os.path.join(base, name) for name in names]
    for source in sources:
        with open(source, encoding='utf-8') as f:
            text = f.read()
        for word in ('.plugin(', 'invoke_handler', 'generate_handler', 'register_uri_scheme_protocol', 'Command::'):
            if word in text:
                fail(f'desktop/src-tauri/{os.path.relpath(source, os.path.join(HERE, "src-tauri")).replace(os.sep, "/")}: '
                     f'« {word} » gives the page a native function, or runs a program; none is expected')
    # nothing that redirects the build chain: another registry or source for the crates or the npm packages, compiler
    # flags, a linker, another toolchain (a guard, not a proof: who may change these folders may change this list)
    for folder in ('desktop', 'desktop/src-tauri', 'mobile'):
        for name in ('.cargo', '.npmrc', 'rust-toolchain', 'rust-toolchain.toml'):
            if os.path.exists(os.path.join(ROOT, *folder.split('/'), name)):
                fail(f'{folder}/{name}: it would redirect the build chain (registry, source, flags, toolchain); not expected')
    conf = 'mobile/capacitor.config.json'
    with open(os.path.join(ROOT, 'mobile', 'capacitor.config.json'), encoding='utf-8') as f:
        cap = json.load(f)
    if cap.get('webDir') != 'www':
        fail(f'{conf}: webDir must be www')
    # the page is served from the staged folder, over https on Android, and goes nowhere else inside the shell
    server = cap.get('server', {})
    for key in ('url', 'allowNavigation', 'cleartext'):
        if server.get(key):
            fail(f'{conf}: server.{key} would load or allow a remote site inside the shell')
    if server.get('androidScheme', 'https') != 'https':
        fail(f'{conf}: server.androidScheme must stay https')
    for holder in (cap, cap.get('android', {}), cap.get('ios', {})):
        for plugin in ('CapacitorHttp', 'CapacitorCookies'):
            if plugin in holder.get('plugins', {}):
                fail(f'{conf}: plugins.{plugin} routes the page\'s requests or cookies through native code; not expected')
    print('stage_web: configuration of the shells: staged folder only, no native access for the page')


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
    manifest = manifest_read(opts['manifest']) if opts['manifest'] else None
    allow = tuple(a for a in opts['allow'].split(',') if a)
    return rest, opts['web-root'], manifest, allow, opts['strip'].replace('\\', '/').strip('/')


def main(argv):
    if not argv:
        fail('usage: lfs-adopt [--partial] <from> <store> | lfs-missing <store> | sparse [lfs] | check-pointers | stage <out> | '
             'check-dir <dir> | check-zip <file> | check-list | check-conf')
    cmd, (rest, web_root, manifest, allow, strip) = argv[0], options(argv[1:])
    if cmd == 'sparse' and rest in ([], ['lfs']):
        sparse(lfs_only=bool(rest))
    elif cmd == 'lfs-adopt' and len(rest) in (2, 3) and rest[:-2] in ([], ['--partial']):
        lfs_adopt(rest[-2], rest[-1], partial=len(rest) == 3)
    elif cmd == 'lfs-missing' and len(rest) == 1:
        lfs_missing(rest[0])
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
        check_paths(names, os.path.basename(os.path.normpath(rest[0])), web_root, manifest, allow,
                    digest=lambda rel: file_digest(os.path.join(rest[0], *rel.split('/'))))
    elif cmd == 'check-zip' and len(rest) == 1:
        with zipfile.ZipFile(rest[0]) as z:
            members = {}
            for info in z.infolist():
                if info.is_dir():
                    continue
                if info.filename in members or info.filename.startswith(('/', '\\')) or ':' in info.filename.split('/')[0]:
                    fail(f'{os.path.basename(rest[0])}: a member named twice, or with an absolute name: {info.filename}')
                members[info.filename] = info
            left = []
            for name, info in members.items():
                if info.file_size < 1024:
                    with z.open(info) as f:
                        if is_pointer(f.read(len(LFS_HEAD))):
                            left.append(name)
            no_pointer(left, rest[0])

            def member_digest(name):
                with z.open(members[name]) as f:
                    return sha256_of(f)[0]
            check_paths(list(members), os.path.basename(rest[0]), web_root, manifest, allow, digest=member_digest)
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
