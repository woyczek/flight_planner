"""Build farm, compiled module of the route engine: what goes out beside the module, and the checks before it goes.

Used by .github/workflows/route_core.yml (docs/technique/BUILD_FARM.md, section 11). Standard library only. It reads
tools/route_core/ and changes nothing there.

    python .github/farm/route_core_artifact.py sources                # the sources are git's own bytes; their fingerprints
    python .github/farm/route_core_artifact.py clean <module>          # nothing of the build machine in the bytes
    python .github/farm/route_core_artifact.py load <module>           # the module loads and names the sources it was built from
    python .github/farm/route_core_artifact.py licenses <out.txt>      # the notice of the crates' licences
    python .github/farm/route_core_artifact.py provenance <module> <out.json> --target <triple>
    python .github/farm/route_core_artifact.py manifest <provenance.json> <manifest.json>   # what the loader reads

The provenance file says where a module comes from: compiler, target, lock file, commit, sources, date. It names no
host and no account. Its SHA-256 values detect a corrupted file or a mix of versions; they authenticate nothing: the
module is not signed.

manifest.json is the short form the launcher's loader reads of a shipped module (tools/route_engine/rust_core.py, the
form agreed with its owner on 25 December 2026): ten keys and no other, each a string of 1 to 200 characters, 4 KiB
at most. It is cut from the provenance file and says nothing more.
"""
import datetime
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import re
import socket
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
CRATE = 'tools/route_core/py'
LOCK = CRATE + '/Cargo.lock'
# in the order of tools/route_core/py/build.rs, which the module's own fingerprint (FNV-1a) follows
SOURCES = ('tools/route_core/src/core.rs', 'tools/route_core/src/fra.rs', 'tools/route_core/py/src/lib.rs')
# what cargo reads to build the module, beside the sources
BUILD_FILES = (CRATE + '/Cargo.toml', LOCK, CRATE + '/build.rs')
MODULE = 'route_core_native'
# the paths of the build machine are compiled as these (--remap-path-prefix in the workflow)
REMAPPED = ('/src', '/cargo', '/home')
LICENCE_FILES = re.compile(r'^(licen[cs]e|copying|notice|unlicense)([-._].*)?$', re.I)
# the manifest of a shipped module, in the order it is written: what each key must look like
MANIFEST = (('source', r'package'), ('provenance', r'ferme'), ('sha256', r'[0-9a-f]{64}'), ('sources_sha256', r'[0-9a-f]{64}'),
            ('sources_fnv1a64', r'[0-9a-f]{16}'), ('commit', r'[0-9a-f]{40}'), ('target', r'x86_64-pc-windows-msvc|x86_64-unknown-linux-gnu|universal2-apple-darwin'),
            ('rustc', r'rustc [0-9][^\n]*'), ('cargo', r'cargo [0-9][^\n]*'), ('date', r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z'))
MANIFEST_MAX = 4096
# the one word the loader compares on a station, for what the build was made for; the provenance keeps the real triples
MANIFEST_TARGET = {'x86_64-pc-windows-msvc': 'x86_64-pc-windows-msvc', 'x86_64-unknown-linux-gnu': 'x86_64-unknown-linux-gnu',
                   'aarch64-apple-darwin x86_64-apple-darwin': 'universal2-apple-darwin'}


def fail(message):
    sys.exit(f'route_core_artifact: {message}')


def path(rel):
    return os.path.join(ROOT, *rel.split('/'))


def read(rel):
    with open(path(rel), 'rb') as f:
        return f.read()


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True).stdout


def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd or ROOT, check=True, capture_output=True).stdout.decode('utf-8', 'replace').strip()


def text(rel):
    """A source as the fingerprints read it: its bytes with every CRLF as LF, so that a checkout that converts line
    endings and the commit say the same thing (the farm itself builds from the bytes of the commit, which have none)."""
    return read(rel).replace(b'\r\n', b'\n')


def fnv(rels):
    """FNV-1a 64 bits over the files in order: the fingerprint tools/route_core/py/build.rs compiles into the module."""
    h = 0xcbf29ce484222325
    for rel in rels:
        for b in text(rel):
            h = ((h ^ b) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return f'{h:016x}'


def sources():
    """Fails unless every file cargo builds from is, byte for byte, the blob of the commit (no line-ending conversion,
    no local change): a module is the module of a commit, not of a checkout. Returns the fingerprints."""
    changed = []
    for rel in SOURCES + BUILD_FILES:
        if read(rel) != git('cat-file', 'blob', f'HEAD:{rel}'):
            changed.append(rel)
    if changed:
        fail('not the bytes of the commit (line endings converted, or a local change): ' + ', '.join(changed))
    whole = hashlib.sha256()
    files = {}
    for rel in SOURCES:
        body = text(rel)
        whole.update(body)
        files[rel] = hashlib.sha256(body).hexdigest()
    return {'files': files, 'sha256': whole.hexdigest(), 'fnv1a64': fnv(SOURCES)}


def needles():
    """What must not be in the module: the folders and the name of the build machine. {label: text}."""
    env = os.environ
    home = os.path.expanduser('~')
    found = {
        'the repository': ROOT,
        'the workspace': env.get('GITHUB_WORKSPACE', ''),
        'the home folder': home,
        'the cargo folder': env.get('CARGO_HOME', '') or os.path.join(home, '.cargo'),
        'the rustup folder': env.get('RUSTUP_HOME', '') or os.path.join(home, '.rustup'),
        'the temporary folder': env.get('RUNNER_TEMP', ''),
        'the build folder': env.get('BUILD_DIR', ''),
        'the host name': socket.gethostname(),
        'the runner name': env.get('RUNNER_NAME', ''),
    }
    return {label: text for label, text in found.items() if len(text) >= 6}


def clean(module):
    """Fails when the module holds a path or the name of the machine that built it, in UTF-8 or UTF-16, with either
    slash, whatever the case."""
    with open(module, 'rb') as f:
        body = f.read().lower()
    bad, shown = [], set()
    for label, text in needles().items():
        for form in {text, text.replace('\\', '/'), text.replace('/', '\\')}:
            for encoded in (form.lower().encode('utf-8'), form.lower().encode('utf-16-le')):
                at = body.find(encoded)
                if at < 0:
                    continue
                bad.append(label)
                if at // 256 not in shown:      # where it is, for whoever must find what wrote it (the log already names these folders)
                    shown.add(at // 256)
                    around = body[max(0, at - 48):at + len(encoded) + 160]
                    print(f'route_core_artifact: at byte {at}: ' + ''.join(chr(b) if 32 <= b < 127 else '.' for b in around), file=sys.stderr)
    if bad:
        fail(f'{os.path.basename(module)} holds something of the build machine: ' + ', '.join(sorted(set(bad))))
    print(f'route_core_artifact: {os.path.basename(module)}: {len(body)} bytes, nothing of the build machine '
          f'({len(needles())} names and folders searched, two encodings, both slashes)')


def load(module):
    """The module loads in this Python and was built from these sources (its own fingerprint, FNV-1a)."""
    loader = importlib.machinery.ExtensionFileLoader(MODULE, os.path.abspath(module))
    spec = importlib.util.spec_from_file_location(MODULE, os.path.abspath(module), loader=loader)
    native = importlib.util.module_from_spec(spec)
    loader.exec_module(native)
    expected = fnv(SOURCES)
    if getattr(native, 'SOURCES', None) != expected:
        fail(f'the module says sources {getattr(native, "SOURCES", None)}, the commit gives {expected}')
    print(f'route_core_artifact: loaded by Python {sys.version.split()[0]}: version {getattr(native, "VERSION", "?")}, '
          f'sources {expected}')


def metadata():
    """The registry packages of the lock file, by name: cargo's own reading, without network."""
    # BUILD_DIR: the copy of the repository the workflow builds from (cargo cannot list a package in a sparse checkout)
    crate = os.path.join(os.environ.get('BUILD_DIR') or ROOT, *CRATE.split('/'))
    out = run('cargo', 'metadata', '--locked', '--offline', '--format-version', '1', cwd=crate)
    return sorted((p for p in json.loads(out)['packages'] if p.get('source')), key=lambda p: (p['name'], p['version']))


def licenses(out):
    """The notice: for each crate of the lock file, its licence expression and the licence files it ships."""
    parts = ['Third-party notices of the compiled module of the route engine (route_core_native).\n'
             'The module links or is generated with the Rust crates below, at the versions of its lock file '
             f'({LOCK}).\nEach is listed with the licence its authors declare and the licence files its package ships.\n'
             'It also links the Rust standard library (MIT OR Apache-2.0, https://github.com/rust-lang/rust).\n']
    for package in metadata():
        if not str(package['source']).startswith('registry+https://github.com/rust-lang/crates.io-index'):
            fail(f'{package["name"]}: not from crates.io ({package["source"]})')
        folder = os.path.dirname(package['manifest_path'])
        names = sorted(n for n in os.listdir(folder) if LICENCE_FILES.match(n) and os.path.isfile(os.path.join(folder, n)))
        declared = package.get('license') or (f'see {package["license_file"]}' if package.get('license_file') else '')
        if not declared or not names:
            fail(f'{package["name"]} {package["version"]}: no declared licence or no licence file in its package')
        parts.append('=' * 100 + f'\n{package["name"]} {package["version"]}\nLicence: {declared}\n'
                     f'Source: {package.get("repository") or "https://crates.io/crates/" + package["name"]}\n')
        for name in names:
            with open(os.path.join(folder, name), encoding='utf-8', errors='replace') as f:
                parts.append('-' * 100 + f'\n{name}\n\n' + f.read().replace('\r\n', '\n').rstrip('\n') + '\n')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(parts))
    print(f'route_core_artifact: {os.path.basename(out)}: {len(metadata())} crates, each with its licence files')


def provenance(module, out, target):
    with open(module, 'rb') as f:
        body = f.read()
    import tomllib  # Python 3.11 and later: `load` must also run on the oldest Python the module accepts
    with open(path(CRATE + '/Cargo.toml'), 'rb') as f:
        cargo = tomllib.load(f)
    env = os.environ
    record = {
        'schema': 1,
        'module': {'file': os.path.basename(module), 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest(),
                   'crate': f'{cargo["package"]["name"]} {cargo["package"]["version"]}',
                   'python': ', '.join(cargo['dependencies']['pyo3'].get('features', []))},
        'target': target,
        'rustc': run('rustc', '--version', '--verbose').splitlines(),
        'cargo': run('cargo', '--version'),
        'cargo_lock_sha256': hashlib.sha256(read(LOCK)).hexdigest(),
        'commit': git('rev-parse', 'HEAD').decode('ascii').strip(),
        'commit_date': git('show', '-s', '--format=%cI', 'HEAD').decode('ascii').strip(),
        'sources': sources(),
        'built': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'build': {'command': 'cargo build --release --locked --offline', 'strip': env.get('CARGO_PROFILE_RELEASE_STRIP', ''),
                  'link_args': env.get('LINK_ARGS', ''),
                  'remapped_paths': list(REMAPPED), 'crates': [f'{p["name"]} {p["version"]}' for p in metadata()]},
        'run': {'workflow': env.get('GITHUB_WORKFLOW', ''), 'id': env.get('GITHUB_RUN_ID', ''),
                'attempt': env.get('GITHUB_RUN_ATTEMPT', ''), 'event': env.get('GITHUB_EVENT_NAME', '')},
        'integrity': 'The SHA-256 values detect a corrupted file or a mix of versions. They authenticate nothing: '
                     'the module is not signed.',
    }
    text = json.dumps(record, indent=1, ensure_ascii=False) + '\n'
    for label, needle in needles().items():
        if needle.lower() in text.lower():
            fail(f'the provenance would name {label}')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print(f'route_core_artifact: {os.path.basename(out)}: {record["module"]["file"]} {record["module"]["sha256"]} '
          f'for {target}, commit {record["commit"][:10]}, sources {record["sources"]["sha256"][:16]}')


def manifest(source, out):
    """Writes the manifest of a shipped module from its provenance file: the ten keys of MANIFEST, each checked, in
    one line of at most MANIFEST_MAX bytes."""
    with open(source, encoding='utf-8') as f:
        full = json.load(f)
    if full['target'] not in MANIFEST_TARGET:
        fail(f'manifest: no shipped module is defined for a build of {full["target"]!r}')
    record = {'source': 'package', 'provenance': 'ferme', 'sha256': full['module']['sha256'], 'sources_sha256': full['sources']['sha256'],
              'sources_fnv1a64': full['sources']['fnv1a64'], 'commit': full['commit'], 'target': MANIFEST_TARGET[full['target']], 'rustc': full['rustc'][0],
              'cargo': full['cargo'], 'date': full['built']}
    for key, shape in MANIFEST:
        value = record[key]
        if not isinstance(value, str) or not 0 < len(value) <= 200 or not re.fullmatch(shape, value):
            fail(f'manifest: {key} is not what the loader expects')
    if list(record) != [key for key, _shape in MANIFEST]:
        fail('manifest: not the ten keys, in their order')
    text = json.dumps(record, ensure_ascii=True, separators=(',', ':')) + '\n'
    if len(text.encode('ascii')) > MANIFEST_MAX:
        fail(f'manifest: over {MANIFEST_MAX} bytes')
    with open(out, 'w', encoding='ascii', newline='\n') as f:
        f.write(text)
    print(f'route_core_artifact: {os.path.basename(out)}: {len(text)} bytes, {len(record)} keys, module {record["sha256"][:16]}, '
          f'target {record["target"]}, commit {record["commit"][:10]}')


def main(argv):
    if argv[:1] == ['sources'] and len(argv) == 1:
        found = sources()
        print(f'route_core_artifact: sources are the bytes of the commit: sha256 {found["sha256"]}, fnv1a64 {found["fnv1a64"]}')
    elif argv[:1] == ['clean'] and len(argv) == 2:
        clean(argv[1])
    elif argv[:1] == ['load'] and len(argv) == 2:
        load(argv[1])
    elif argv[:1] == ['licenses'] and len(argv) == 2:
        licenses(argv[1])
    elif argv[:1] == ['provenance'] and len(argv) == 5 and argv[3] == '--target':
        provenance(argv[1], argv[2], argv[4])
    elif argv[:1] == ['manifest'] and len(argv) == 3:
        manifest(argv[1], argv[2])
    else:
        fail('usage: sources | clean <module> | load <module> | licenses <out.txt> | provenance <module> <out.json> --target <triple> | '
             'manifest <provenance.json> <manifest.json>')


if __name__ == '__main__':
    main(sys.argv[1:])
