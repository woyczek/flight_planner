#!/usr/bin/env python3
"""Build farm: the delivery archive a build of an installer STARTS FROM, judged before it is opened by a builder
(docs/technique/BUILD_FARM.md, section 16). Since 31 December 2026 a build of an installer makes no archive: it takes
the one of its run (the artifact « delivery-archive »), made once for every installer of that run.

    python3 -I delivered.py <folder>      # the folder the artifact was downloaded into

What the workflow asked is read from the environment, as words to COMPARE, never as a path, a name of a file or an
argument of a tool:
    VERSION      the version asked, « x.y.z » or « x.y.z-alpha.n » (beta, rc);
    GITHUB_SHA   the commit of the run.

It refuses:
- a folder that does not hold exactly ONE plain file named « xplane-web-suite-<version>.zip » and, beside it, its
  « .sha256 » (other files of the folder are told and never read);
- an archive larger than its ceiling, or whose SHA-256, COMPUTED HERE, is not the one its « .sha256 » gives;
- an archive that is not one folder of that same name holding a « version.json » that says « <version>-g<commit> »;
- a version that is not the one asked, or a commit that is not the commit of the run.
The last line it prints is one line of facts; nothing is written anywhere. Python standard library only."""
import hashlib
import io
import json
import os
import re
import stat
import sys
import zipfile

NAME = re.compile(r'xplane-web-suite-([0-9A-Za-z.\-]{1,40})\.zip')
ASKED = re.compile(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}(-(alpha|beta|rc)\.[0-9]{1,3})?')
SAID = re.compile(r'([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}(?:-(?:alpha|beta|rc)\.[0-9]{1,3})?)-g([0-9a-f]{10})')
COMMIT = re.compile(r'[0-9a-f]{40}')
SHA = re.compile(r'[0-9a-f]{64}')
ARCHIVE_MAX = 512 * 1024 ** 2      # the archive weighs about 53 MiB
SUM_MAX = 4096
VERSION_MAX = 65536


class Refused(Exception):
    """The archive of the run is not one a build may start from."""


def _plain(path, ceiling):
    """The bytes of a plain file of 1 to `ceiling` bytes, read once; anything else is refused."""
    try:
        st = os.lstat(path)
    except OSError:
        raise Refused(f'{os.path.basename(path)}: not there') from None
    if not stat.S_ISREG(st.st_mode) or not 0 < st.st_size <= ceiling:
        raise Refused(f'{os.path.basename(path)}: not a plain file of 1 to {ceiling} bytes')
    with open(path, 'rb') as f:
        data = f.read(ceiling + 1)
    if len(data) != st.st_size:
        raise Refused(f'{os.path.basename(path)}: changed while it was read')
    return data


def read(folder, version, commit):
    """The facts of the one archive of `folder`: (file name, bytes, SHA-256, version, commit of ten digits, the names of
    the systems version.json gives a compiled module for). `version` and `commit` are what the workflow asked."""
    if not ASKED.fullmatch(version or ''):
        raise Refused('the version asked is not « x.y.z » or « x.y.z-alpha.n » (beta, rc)')
    if not COMMIT.fullmatch(commit or ''):
        raise Refused('the commit of the run is not forty hexadecimal digits')
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        raise Refused('the folder of the archive cannot be read') from None
    found = [n for n in names if NAME.fullmatch(n)]
    if len(found) != 1:
        raise Refused(f'{len(found)} file(s) named xplane-web-suite-<version>.zip, one wanted')
    name = found[0]
    data = _plain(os.path.join(folder, name), ARCHIVE_MAX)
    digest = hashlib.sha256(data).hexdigest()
    said = _plain(os.path.join(folder, name + '.sha256'), SUM_MAX).decode('ascii', 'replace').split()
    if len(said) != 2 or not SHA.fullmatch(said[0]) or said[1].lstrip('*') != name:
        raise Refused(f'{name}.sha256: not one line « <sha256>  {name} »')
    if said[0] != digest:
        raise Refused(f'{name}: its SHA-256, computed here, is not the one of its .sha256')
    top = name[:-len('.zip')]
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:      # the bytes that were hashed, not the file read again
            if any(not i.filename.startswith(top + '/') for i in z.infolist()):
                raise Refused(f'{name}: an entry out of the folder {top}/')
            info = z.getinfo(top + '/version.json')
            if not 0 < info.file_size <= VERSION_MAX:
                raise Refused('version.json of the archive: empty or too large')
            with z.open(info) as f:
                raw = f.read(VERSION_MAX + 1)
    except (zipfile.BadZipFile, KeyError, OSError, RuntimeError, NotImplementedError):
        raise Refused(f'{name}: not a zip archive that holds {top}/version.json') from None
    try:
        facts = json.loads(raw.decode('ascii'))
    except (ValueError, RecursionError):
        raise Refused('version.json of the archive: not JSON in ASCII') from None
    told = SAID.fullmatch(facts.get('version', '') if isinstance(facts, dict) and isinstance(facts.get('version'), str) else '')
    if not told:
        raise Refused('version.json of the archive: no version « x.y.z[-alpha.n]-g<commit> »')
    if top != 'xplane-web-suite-' + told.group(1):
        raise Refused('the name of the archive is not the version its version.json says')
    if told.group(1) != version:
        raise Refused('the archive is not the version asked')
    if told.group(2) != commit[:10]:
        raise Refused('the archive was not made from the commit of this run')
    table = facts.get('route_core')
    systems = sorted(k for k in table if isinstance(k, str) and re.fullmatch(r'[a-z0-9_\-]{1,40}', k)) if isinstance(table, dict) else []
    return name, len(data), digest, told.group(1), told.group(2), systems, [n for n in names if n not in (name, name + '.sha256')]


def main(argv):
    if len(argv) != 2:
        print('usage: delivered.py <folder of the artifact « delivery-archive »>')
        return 2
    try:
        name, size, digest, version, commit, systems, others = read(argv[1], os.environ.get('VERSION', ''), os.environ.get('GITHUB_SHA', ''))
    except Refused as why:
        print(f'delivered: refused: {why}')
        return 1
    if others:
        print(f'delivered: {len(others)} other file(s) of the artifact are not read by this build')
    print(f'delivered: {name}: {size} bytes, sha256 {digest}, version {version}, commit {commit} (the one of this run), '
          f'compiled module named for: {", ".join(systems) or "no system"}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
