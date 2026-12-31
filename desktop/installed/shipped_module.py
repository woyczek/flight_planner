"""Build farm: the compiled module of the route engine an installer lays (docs/technique/BUILD_FARM.md, section 11;
the contract amended on 31 December 2026). Standard library only; read by build_linux.py and build_windows.py.

An installed suite has its module in `tools/route_core/shipped` of its own folder, laid by the installer: the module,
`manifest.json` and `THIRD_PARTY_LICENSES.txt`, the three of the run and of the commit the installer is built from.
What this file refuses, before a byte is laid:

- a folder that does not hold exactly these three plain files (a link, a fourth file, a file missing), or a file
  larger than its ceiling (the loader's own for the module and the manifest);
- a manifest that is not the ten keys of the loader, each once, with `source` « package », `provenance` « ferme », the
  target word of the system, fingerprints and a commit of their shapes, and the SHA-256 of the module COMPUTED HERE;
- an archive whose `version.json` does not give that same SHA-256 for that system under `route_core`, or whose commit
  is not the one of the manifest.

These SHA-256 detect a damaged file or a mix of runs; they authenticate nothing. The module is not signed. The loader
keeps every check of its own at each start: installed does not mean trusted. macOS has no line here: its installer
carries no module (decision of 25 December 2026, confirmed on 31 December)."""
import hashlib
import json
import os
import re
import stat

FOLDER = 'tools/route_core/shipped'        # under the folder of the suite: the one place the loader reads
MANIFEST = 'manifest.json'
NOTICE = 'THIRD_PARTY_LICENSES.txt'
# the name of the system in version.json[route_core]: (the file of the module, the target word of its manifest)
SYSTEMS = {'windows-x86_64': ('route_core_native.dll', 'x86_64-pc-windows-msvc'),
           'linux-x86_64': ('libroute_core_native.so', 'x86_64-unknown-linux-gnu')}
# the ten keys of the loader (PACKAGE_KEYS of tools/route_engine/rust_core.py), no more, no less
KEYS = ('source', 'provenance', 'sha256', 'sources_sha256', 'rustc', 'cargo', 'date', 'sources_fnv1a64', 'commit', 'target')
MODULE_MAX = 32 * 1024 ** 2        # the loader reads no module above it
MANIFEST_MAX = 4096                # nor a manifest above it
NOTICE_MAX = 1024 ** 2             # as the control of a version reads it
SHA = re.compile(r'[0-9a-f]{64}')
FNV = re.compile(r'[0-9a-f]{16}')
COMMIT = re.compile(r'[0-9a-f]{40}')
VERSION = re.compile(r'.+-g([0-9a-f]{7,40})')


class Refused(Exception):
    """The three files are not the ones of this run for this system: nothing is laid."""


def names(system):
    """The three file names of a system, the module first; Refused for a system that has no shipped module."""
    if system not in SYSTEMS:
        raise Refused(f'no compiled module is laid for {system!r} (one of {", ".join(SYSTEMS)})')
    return SYSTEMS[system][0], MANIFEST, NOTICE


def _plain(folder, name, ceiling):
    path = os.path.join(folder, name)
    try:
        found = os.lstat(path)
    except OSError:
        raise Refused(f'{name}: not there') from None
    if not stat.S_ISREG(found.st_mode) or not 0 < found.st_size <= ceiling:
        raise Refused(f'{name}: not a plain file of 1 to {ceiling} bytes')
    with open(path, 'rb') as f:
        data = f.read(ceiling + 1)
    if len(data) != found.st_size:
        raise Refused(f'{name}: changed while it was read')
    return data


def read(folder, system, version_json):
    """The three files of `folder` for `system`, judged against `version_json` (the bytes of the archive's own
    version.json): [(name, bytes)] with the module first, and the SHA-256 of the module computed here. Refused
    otherwise, with the reason; nothing is written by this function."""
    module_name, _, _ = names(system)
    if not os.path.isdir(folder) or os.path.islink(folder):
        raise Refused('the folder of the module is not a folder')
    held = sorted(os.listdir(folder))
    if held != sorted(names(system)):
        raise Refused(f'the folder of the module holds {held}, not exactly the three files of {system}')
    module = _plain(folder, module_name, MODULE_MAX)
    raw = _plain(folder, MANIFEST, MANIFEST_MAX)
    notice = _plain(folder, NOTICE, NOTICE_MAX)
    digest = hashlib.sha256(module).hexdigest()
    # read as strictly as the loader reads it (read_record of rust_core.py): a key written twice is a refusal, not the
    # last one winning; the ten values are short strings, so nothing is nested
    def once(pairs):
        if len({key for key, _ in pairs}) != len(pairs):
            raise ValueError('a key twice')
        return dict(pairs)
    try:
        manifest = json.loads(raw.decode('utf-8'), object_pairs_hook=once)
    except (ValueError, RecursionError):
        raise Refused('manifest.json is not JSON in UTF-8, or writes a key twice') from None
    if not isinstance(manifest, dict) or sorted(manifest) != sorted(KEYS):
        raise Refused('manifest.json has not exactly the ten keys of the loader')
    if any(not isinstance(v, str) or not 1 <= len(v) <= 200 for v in manifest.values()):
        raise Refused('manifest.json: a value is not a string of 1 to 200 characters')
    if manifest['source'] != 'package' or manifest['provenance'] != 'ferme' or manifest['target'] != SYSTEMS[system][1]:
        raise Refused(f'manifest.json is not the one of a module of the farm for {system}')
    if not (SHA.fullmatch(manifest['sources_sha256']) and FNV.fullmatch(manifest['sources_fnv1a64']) and COMMIT.fullmatch(manifest['commit'])):
        raise Refused('manifest.json: a fingerprint of the sources or the commit has not its shape')
    if not SHA.fullmatch(manifest['sha256']) or manifest['sha256'] != digest:
        raise Refused('manifest.json does not give the SHA-256 of the module beside it')
    try:
        version = json.loads(version_json.decode('ascii'))
    except ValueError:
        raise Refused('version.json of the archive is not JSON') from None
    said = VERSION.fullmatch(str(version.get('version', ''))) if isinstance(version, dict) else None
    table = version.get('route_core') if isinstance(version, dict) else None
    if not said or not isinstance(table, dict):
        raise Refused('version.json of the archive has no commit or no route_core: the archive was not made with --route-core in this run')
    if table.get(system) != digest:
        raise Refused(f'version.json[route_core][{system}] is not the SHA-256 of the module of this run')
    if not manifest['commit'].startswith(said.group(1)):
        raise Refused('the module was not built from the commit of the archive')
    return [(module_name, module), (MANIFEST, raw), (NOTICE, notice)], digest


def record(files):
    """What the check of a built package compares for each laid file: its size and its SHA-256."""
    return {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for name, data in files}


def laid(root, system):
    """On the machine of a trial, as the account that starts the suite: the three files as the installer laid them under
    `root` pass the same judgement against the installed version.json, and the module LOADS in this Python and says
    the sources of its manifest. Run with « python -I »: nothing but this file and the module is imported."""
    import importlib.machinery
    import importlib.util
    folder = os.path.join(root, *FOLDER.split('/'))
    with open(os.path.join(root, 'version.json'), 'rb') as f:
        said = f.read(65536)
    files, digest = read(folder, system, said)
    manifest = json.loads(files[1][1].decode('utf-8'))
    path = os.path.abspath(os.path.join(folder, files[0][0]))
    loader = importlib.machinery.ExtensionFileLoader('route_core_native', path)
    native = importlib.util.module_from_spec(importlib.util.spec_from_file_location('route_core_native', path, loader=loader))
    loader.exec_module(native)
    if getattr(native, 'SOURCES', None) != manifest['sources_fnv1a64']:
        raise Refused('the laid module does not say the sources of its manifest')
    return digest, str(getattr(native, 'VERSION', '?'))[:40]


if __name__ == '__main__':
    import sys
    if len(sys.argv) != 4 or sys.argv[1] != 'laid':
        sys.exit('usage: python -I shipped_module.py laid <folder of the installed suite> <system>')
    # a refusal is said on the standard output, in one bounded line, and ends with 1: the trial that reads it shows it
    # after fixed words
    try:
        found, version = laid(sys.argv[2], sys.argv[3])
    except Refused as refused:
        print(f'shipped_module: refused: {str(refused)[:300]}')
        sys.exit(1)
    except Exception as error:      # the module did not load in this Python
        print(f'shipped_module: the laid module did not load: {type(error).__name__}: {str(error)[:200]}')
        sys.exit(1)
    print(f'shipped_module: the three laid files are the ones version.json names (sha256 {found}); the module loads in Python '
          f'{sys.version.split()[0]} and says the sources of its manifest (version {version})')
