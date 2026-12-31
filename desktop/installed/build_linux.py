#!/usr/bin/env python3
"""Linux packages of the installed suite (docs/technique/BUILD_FARM.md, section 12): a .deb and a .rpm that put the
delivery archive under /opt/sog-suite, with one command and the menu entries of layout.json.

    python desktop/installed/build_linux.py stage <archive.zip> <work> <module>   # the tree both packages carry
    python desktop/installed/build_linux.py stage-next <archive.zip> <work> <module>   # the same under the number that
                                                                         # follows, for the trial of the upgrade ONLY
    python desktop/installed/build_linux.py deb <work> <out>             # needs dpkg-deb
    python desktop/installed/build_linux.py rpm <work> <out>             # needs rpmbuild
    python desktop/installed/build_linux.py check <work> <package>       # reads a built package again

What a package holds: the delivery archive as tools/publish_dist.py builds it, entry for entry (its closed white list
decides, nothing is added to it here), and the few files written here: the command, one menu entry per line of
layout.json, the icon, the licence text, and a marker that tells the launcher it runs from a package. And the compiled
module of the route engine (shipped_module.py; the contract amended on 31 December 2026): the three files of the folder
<module>, built in the same run from the same commit, under tools/route_core/shipped of the suite; refused unless the
archive's version.json names that module (publish_dist --route-core, in that run). The packages are therefore the ones of
a processor: amd64 for the .deb, x86_64 for the .rpm; another Linux takes the archive.

What a package does not hold: any data, any secret, any Python (it depends on the system's, at the floor read in the
archive's own tools/python_floor.py), and ANY SCRIPT run by the package manager: nothing runs as root at installation
or removal, files are put and taken away, no more. It is not signed.

Standard library only. The same second lock as the shells is applied to every carried path (stage_web.forbidden).
"""
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import zipfile
from calendar import timegm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import stage_web    # noqa: E402  (the second lock, and the walk that refuses a link)
import shipped_module    # noqa: E402  (the compiled module an installer lays: its three files, judged before they are laid)

ARCHIVE_TOP = re.compile(r'xplane-web-suite-[0-9A-Za-z.\-]{1,40}')
VERSION = re.compile(r'([0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}(?:-(?:alpha|beta|rc)\.[0-9]{1,3})?)-g([0-9a-f]{10})')
DATE = re.compile(r'([0-9]{4})-([0-9]{2})-([0-9]{2})')
REL = re.compile(r'[0-9A-Za-z._@+\-]{1,120}(/[0-9A-Za-z._@+\-]{1,120}){0,12}')
PACKAGE = re.compile(r'[a-z][a-z0-9\-]{1,30}')
ENTRY_ID = re.compile(r'[a-z]{2,20}')
ARG = re.compile(r'[0-9A-Za-z._/?=&#\-]{1,80}')            # what a menu entry may pass to the launcher
TEXT = re.compile(r'[^\x00-\x1f\x7f\\%]{1,160}')           # a name or a comment of a menu entry: one line, no escape
LANGS = ('en', 'fr', 'de', 'es')
PREFIX = 'SOG '                                            # the name of a menu entry: this word, then the name the frame gives
APP_LANGS = ('fr', 'en', 'de', 'es')                       # the order of the names in the table APPS of frame/app.js
APP_HEAD = re.compile(r'^  APPS\.[A-Za-z_]+ = \{$', re.M)
APP_NAME = r"'([^'\\\n]{1,40})'"
APP = re.compile(r"^  APPS\.([a-z]{2,20}) = \{\n    id: '([a-z]{2,20})',\n    name: \[" + ', '.join([APP_NAME] * 4) + r'\],$', re.M)
LAYOUT_KEYS = ('package', 'summary', 'homepage', 'license', 'root', 'command', 'marker', 'icon', 'terminal', 'depends',
               'recommends', 'recommends_deb', 'recommends_rpm', 'entries')
MARKERS = {'deb': 'deb\n', 'rpm': 'rpm\n'}                 # the closed list of what the marker says
FLOOR = re.compile(r'^MIN_PYTHON = \(3, ([0-9]{1,2})\)$', re.M)
CEILING = re.compile(r'^MAX_PYTHON = \(3, ([0-9]{1,2})\)$', re.M)
PUBLISHER = 'ASR – Aeronautics Software Resources'              # the ONE place it is written: the Windows builder reads it here
MAINTAINER = f'{PUBLISHER} <nobody@example.invalid>'     # no address of the publisher is known here: none is made up
SYSTEM = 'linux-x86_64'                                    # the one system of these packages: the compiled module they lay
DEB_ARCH, RPM_ARCH = 'amd64', 'x86_64'                     # a package that holds compiled code is the package of a processor
BUILD_HOST = 'sog-farm'                                    # written in the .rpm in place of the name of the machine
MAX_ENTRY = 64 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024


def fail(message):
    print(f'build_linux: {message}', file=sys.stderr)
    sys.exit(1)


def layout():
    with open(os.path.join(HERE, 'layout.json'), encoding='utf-8') as f:
        lay = json.load(f)
    if tuple(lay) != LAYOUT_KEYS:
        fail('layout.json: not the expected keys, in their order')
    if not PACKAGE.fullmatch(lay['package']):
        fail('layout.json: package')
    for key in ('root', 'command'):
        if not re.fullmatch(r'(/[a-z][a-z0-9\-]{1,30}){2,3}', lay[key]):
            fail(f'layout.json: {key}')
    for key in ('marker', 'icon'):
        if not REL.fullmatch(lay[key]) or stage_web.forbidden(lay[key]):
            fail(f'layout.json: {key}')
    for key in ('summary', 'homepage', 'license'):
        if not isinstance(lay[key], str) or not TEXT.fullmatch(lay[key]):
            fail(f'layout.json: {key}')
    if lay['terminal'] not in (True, False):
        fail('layout.json: terminal')
    for key in ('depends', 'recommends', 'recommends_deb', 'recommends_rpm'):
        if not isinstance(lay[key], list) or not all(isinstance(n, str) and PACKAGE.fullmatch(n) for n in lay[key]):
            fail(f'layout.json: {key}')
    for kind in MARKERS:
        names = lay['depends'] + recommended(lay, kind)
        if len(set(names)) != len(names):
            fail(f'layout.json: the .{kind} names a package twice')
    seen = set()
    if not isinstance(lay['entries'], list) or not 1 <= len(lay['entries']) <= 6:
        fail('layout.json: entries')
    for entry in lay['entries']:
        if tuple(entry) != ('id', 'args', 'name', 'comment') or not ENTRY_ID.fullmatch(entry['id']) or entry['id'] in seen:
            fail('layout.json: an entry has not the keys id, args, name, comment, or its id is not a new short word')
        seen.add(entry['id'])
        if not isinstance(entry['args'], list) or len(entry['args']) > 4 or not all(isinstance(a, str) and ARG.fullmatch(a) for a in entry['args']):
            fail(f'layout.json: arguments of the entry {entry["id"]}')
        for key in ('name', 'comment'):
            if tuple(entry[key]) != LANGS or not all(isinstance(v, str) and TEXT.fullmatch(v) for v in entry[key].values()):
                fail(f'layout.json: {key} of the entry {entry["id"]} is not one line in each of {", ".join(LANGS)}')
    return lay


def recommended(lay, kind):
    """What the package of this format recommends: the names both families share, then the ones of its own family
    (the same module of Python is python3-tk where apt installs and python3-tkinter where dnf does)."""
    return lay['recommends'] + lay[f'recommends_{kind}']


def desktop_entry(lay, entry):
    """The menu entry (Desktop Entry Specification 1.0): every argument quoted, the name and the comment in four
    languages, English being the one a system without the three others shows."""
    lines = ['[Desktop Entry]', 'Type=Application', 'Version=1.0']
    for key, field in (('name', 'Name'), ('comment', 'Comment')):
        lines.append(f'{field}={entry[key]["en"]}')
        lines += [f'{field}[{lang}]={entry[key][lang]}' for lang in LANGS if lang != 'en']
    command = ' '.join([os.path.basename(lay['command'])] + [f'"{a}"' for a in entry['args']])
    lines += [f'Exec={command}', f'Icon={lay["package"]}', f'Terminal={"true" if lay["terminal"] else "false"}', 'Categories=Utility;',
              'StartupNotify=false']
    return '\n'.join(lines) + '\n'


def app_names(text):
    """The name the frame gives each of its applications, by language (table APPS of frame/app.js, as the archive holds
    it). An application whose head, id and four names are not read as written today stops the build: nothing is guessed."""
    text = text.replace('\r\n', '\n')
    names = {}
    for found in APP.finditer(text):
        if found.group(1) != found.group(2) or found.group(1) in names:
            fail(f'frame/app.js: the application {found.group(1)} has another id, or is there twice')
        names[found.group(1)] = dict(zip(APP_LANGS, found.groups()[2:]))
    if not names or len(names) != len(APP_HEAD.findall(text)):
        fail('frame/app.js: the table APPS is not read (an application without its id and its four names where they are expected)')
    return names


def check_names(lay, names):
    """One menu entry per application of the frame, under the name the screen gives it: the names of layout.json are
    never a translation of their own."""
    if sorted(entry['id'] for entry in lay['entries']) != sorted(names):
        fail(f'layout.json: the entries are not the applications of the frame, one each ({", ".join(sorted(names))})')
    for entry in lay['entries']:
        for lang in LANGS:
            if entry['name'][lang] != PREFIX + names[entry['id']][lang]:
                fail(f'layout.json: the entry {entry["id"]} is named {entry["name"][lang]!r} in {lang}, the frame says '
                     f'{names[entry["id"]][lang]!r}: expected {PREFIX + names[entry["id"]][lang]!r}')
        if entry['args'] and entry['args'] != ['--page', f'frame/?app={entry["id"]}']:
            fail(f'layout.json: the entry {entry["id"]} does not open its own application')


def state(work):
    with open(os.path.join(work, 'stage.json'), encoding='utf-8') as f:
        return json.load(f)


def put(tree, rel, data, mode, listed):
    target = os.path.join(tree, *rel.split('/'))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, 'wb') as f:
        f.write(data)
    os.chmod(target, mode)
    listed[rel] = mode


def following(version):
    """The version that follows this one, for the trial of an upgrade only: x.y.z-alpha.n gives x.y.z-alpha.(n+1), and
    so for beta and rc; x.y.z itself, or a pre-release numbered 999, gives x.(y+1).0. No version of the suite is
    given that number here: the Windows builder reads it here too."""
    found = re.fullmatch(r'([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})(?:-(alpha|beta|rc)\.([0-9]{1,3}))?', version)
    if not found:
        fail(f'version {version!r} is not x.y.z or x.y.z-alpha.n, -beta.n, -rc.n')
    if found.group(4) and int(found.group(5)) < 999:
        return f'{found.group(1)}.{found.group(2)}.{found.group(3)}-{found.group(4)}.{int(found.group(5)) + 1}'
    if int(found.group(2)) >= 999:
        fail(f'no version follows {version!r}')
    return f'{found.group(1)}.{int(found.group(2)) + 1}.0'


def stage(archive, work, module, next_one=False):
    """Unpacks the delivery archive under <work>/tree/<root> and adds the files of the package; refuses an entry that
    is not a plain file under the one top folder of the archive, a path the second lock refuses, a Git LFS pointer.
    `module`: the folder of the compiled module of the route engine built in this run (its three files), laid under
    tools/route_core/shipped of the suite; refused unless the archive's version.json names that very module.
    `next_one` (stage-next): the SAME suite under the number that follows its own, for the trial of the upgrade and
    for nothing else: its packages are named « trial-only- » and say so, and no version of the suite is that one."""
    lay = layout()
    if os.path.lexists(work) and (not os.path.isdir(work) or os.listdir(work)):
        fail(f'{work} exists and is not an empty folder')
    tree = os.path.join(work, 'tree')
    root = lay['root'].strip('/')
    listed, total = {}, 0
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        tops = {i.filename.split('/', 1)[0] for i in infos}
        if len(tops) != 1 or not ARCHIVE_TOP.fullmatch(next(iter(tops))):
            fail('the archive has not one top folder named as a delivery archive')
        top = next(iter(tops)) + '/'
        for info in infos:
            rel = info.filename[len(top):]
            kind = (info.external_attr >> 16) & 0o170000
            dots = any(part in ('.', '..') for part in rel.split('/'))      # « a/./b » would be a second name of « a/b »
            if info.is_dir() or not REL.fullmatch(rel) or dots or kind not in (0, stat.S_IFREG) or f'{root}/{rel}' in listed:
                fail(f'entry refused (not a plain file with a plain name, or twice): {info.filename!r}')
            why = stage_web.forbidden(rel)
            if why:
                fail(f'entry refused by the second lock ({why}): {rel}')
            total += info.file_size
            if info.file_size > MAX_ENTRY or total > MAX_TOTAL:
                fail(f'entry or archive larger than its ceiling: {rel}')
            data = z.read(info)
            if len(data) != info.file_size or data.startswith(stage_web.LFS_HEAD):
                fail(f'entry refused (a Git LFS pointer in place of the file, or not the size it declares): {rel}')
            put(tree, f'{root}/{rel}', data, 0o755 if (info.external_attr >> 16) & 0o111 else 0o644, listed)
    carried = len(listed)
    here = lambda rel: os.path.join(tree, *root.split('/'), *rel.split('/'))
    with open(here('version.json'), encoding='ascii') as f:
        version = json.load(f)
    found, day = VERSION.fullmatch(str(version.get('version', ''))), DATE.fullmatch(str(version.get('date', '')))
    if not found or not day:
        fail('version.json of the archive: no version « x.y.z[-alpha.n]-g<commit> » or no date')
    own = found.group(1)
    if next_one:
        # the one file of the archive that says its version says the following one: the two packages of the trial
        # differ by that file, so that the files of an upgraded suite are read as the ones of the second package
        own = following(found.group(1))
        with open(here('version.json'), 'rb') as f:
            data = f.read()
        said = f'"{found.group(1)}-g{found.group(2)}"'.encode('ascii')
        if data.count(said) != 1:
            fail('version.json of the archive does not say its version once')
        with open(here('version.json'), 'wb') as f:
            f.write(data.replace(said, f'"{own}-g{found.group(2)}"'.encode('ascii')))
        total += len(own) - len(found.group(1))
    with open(here('tools/python_floor.py'), encoding='utf-8') as f:
        text = f.read()
    floor, ceiling = FLOOR.search(text), CEILING.search(text)
    if not floor or not ceiling or not 8 <= int(floor.group(1)) <= int(ceiling.group(1)) <= 40:
        fail('tools/python_floor.py of the archive: MIN_PYTHON or MAX_PYTHON not read')
    for needed in ('lancer.sh', 'tools/launch.py', 'tools/find_python.sh', 'frame/app.js', lay['icon'], 'LICENSE.md'):
        if f'{root}/{needed}' not in listed:
            fail(f'the archive has no {needed}')
    with open(here('frame/app.js'), encoding='utf-8') as f:
        check_names(lay, app_names(f.read()))
    if lay['marker'] in (rel[len(root) + 1:] for rel in listed):
        fail(f'the archive already holds {lay["marker"]}: the marker of an installed suite is never in the archive')
    # the compiled module of this run, judged against the archive of this run before a byte is laid
    if any(rel.startswith(f'{root}/{shipped_module.FOLDER}/') for rel in listed):
        fail(f'the archive already holds {shipped_module.FOLDER}: a shipped module is never in the archive')
    with open(here('version.json'), 'rb') as f:
        said = f.read()
    try:
        laid, digest = shipped_module.read(module, SYSTEM, said)
    except shipped_module.Refused as refused:
        fail(f'the compiled module is refused: {refused}')
    for name, data in laid:
        put(tree, f'{root}/{shipped_module.FOLDER}/{name}', data, 0o644, listed)
    with open(os.path.join(HERE, 'sog-suite.sh'), 'rb') as f:
        command = f.read().replace(b'\r\n', b'\n')
    if f'exec /bin/sh {lay["root"]}/lancer.sh "$@"\n'.encode() not in command:
        fail('sog-suite.sh does not start the launcher of the root of layout.json')
    put(tree, lay['command'].strip('/'), command, 0o755, listed)
    for entry in lay['entries']:
        put(tree, f'usr/share/applications/{lay["package"]}-{entry["id"]}.desktop', desktop_entry(lay, entry).encode('utf-8'), 0o644, listed)
    with open(here(lay['icon']), 'rb') as f:
        put(tree, f'usr/share/icons/hicolor/scalable/apps/{lay["package"]}.svg', f.read(), 0o644, listed)
    with open(here('LICENSE.md'), 'rb') as f:
        put(tree, f'usr/share/doc/{lay["package"]}/copyright', f.read(), 0o644, listed)
    stage_web.walk(tree)        # refuses a symbolic link
    epoch = timegm((int(day.group(1)), int(day.group(2)), int(day.group(3)), 0, 0, 0))
    for base, dirs, files in os.walk(tree):
        for name in dirs:
            os.chmod(os.path.join(base, name), 0o755)
        for name in dirs + files:
            os.utime(os.path.join(base, name), (epoch, epoch))
    record = {'version': own, 'package_version': own.replace('-', '~'), 'commit': found.group(2), 'date': version['date'],
              'epoch': epoch, 'floor': int(floor.group(1)), 'ceiling': int(ceiling.group(1)), 'carried': carried, 'bytes': total,
              'files': {rel: listed[rel] for rel in sorted(listed)},
              'module': {'system': SYSTEM, 'sha256': digest,
                         'files': {f'{root}/{shipped_module.FOLDER}/{name}': what for name, what in shipped_module.record(laid).items()}}}
    if next_one:
        record['trial_of'] = found.group(1)
        print(f'build_linux: FOR THE TRIAL OF THE UPGRADE ONLY: the suite {record["trial_of"]} staged under the number that follows it')
    with open(os.path.join(work, 'stage.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(record, f, indent=1)
    print(f'build_linux: the compiled module of this run is laid ({SYSTEM}, sha256 {digest}): the one version.json names')
    print(f'build_linux: staged {carried} files of the archive ({total} bytes) and {len(listed) - carried} of the package, version '
          f'{record["package_version"]}, commit {record["commit"]}, Python 3.{record["floor"]} to 3.{record["ceiling"]}')


# what the description of a package built by stage-next says first, and no other package says
TRIAL_ONLY = 'TRIAL ONLY, not a version of the suite'


def trial_only(st):
    """« trial-only- » before the name of a package file built by stage-next, nothing before the name of any other."""
    return 'trial-only-' if st.get('trial_of') else ''


def file_name(lay, st, kind):
    """The name of a package FILE: the version of the suite as the suite writes it (« 6.0.0-alpha.8 »), not the version
    the package declares inside (« 6.0.0~alpha.8 », which orders a pre-release before its version for apt and dnf). A
    « ~ » in the name of a file is not kept everywhere a file is published or downloaded: the name is written once,
    here, with characters every place keeps, and nobody renames the file afterwards. A package manager reads the
    version in the package, never in the name of its file. The version has the shape VERSION checked at staging:
    digits, dots, « -alpha. », « -beta. » or « -rc. », so no « % » reaches the macro of rpmbuild."""
    if not re.fullmatch(r'[0-9A-Za-z.\-]{1,40}', st['version']):
        fail('the version of the suite cannot name a file')
    if kind == 'deb':
        return f'{trial_only(st)}{lay["package"]}_{st["version"]}_{DEB_ARCH}.deb'
    return f'{trial_only(st)}{lay["package"]}-{st["version"]}-1.{RPM_ARCH}.rpm'


def describe(lay, st):
    """The long description, the same in both packages: what it is, what it needs, what it is not."""
    trial = [f'{TRIAL_ONLY}: the files of version {st["trial_of"]} under the number that follows,',
             'built for the trial of the upgrade. Do not install it.', ''] if st.get('trial_of') else []
    return trial + [f'The suite as its delivery archive holds it (version {st["version"]}, commit {st["commit"]}), installed under',
            f'{lay["root"]}, with one menu entry per application: they open the same installed suite in the web browser.',
            '',
            f'Needs Python 3.{st["floor"]} or later. Install it with the package manager of the system (apt install ./<file>, dnf install',
            './<file>): on a system whose Python is older and that offers no newer one, it refuses the package before putting',
            'any file. dpkg -i alone unpacks the files and leaves the package not configured.',
            '',
            'Built by the build farm of the project from the commit named above. NOT SIGNED: nothing proves where this file',
            'comes from but the place you took it from. It holds no data and runs no script at installation or removal;',
            'what the suite keeps (data, settings, keys) stays in the home folder of each user and is not removed with it.']


def pythons(st):
    return [f'3.{minor}' for minor in range(st['floor'], st['ceiling'] + 1)]


def write_marker(tree, lay, kind):
    target = os.path.join(tree, *lay['root'].strip('/').split('/'), lay['marker'])
    with open(target, 'w', encoding='ascii', newline='\n') as f:
        f.write(MARKERS[kind])
    os.chmod(target, 0o644)
    return target


def run(args, env=None):
    done = subprocess.run(args, env=env)
    if done.returncode:
        fail(f'{args[0]} ended with {done.returncode}')


def build_env(st):
    return dict(os.environ, SOURCE_DATE_EPOCH=str(st['epoch']), LC_ALL='C', TZ='UTC')


def deb(work, out):
    lay, st, tree = layout(), state(work), os.path.join(work, 'tree')
    if not shutil.which('dpkg-deb'):
        fail('dpkg-deb is not on this machine')
    marker = write_marker(tree, lay, 'deb')
    control = os.path.join(tree, 'DEBIAN')
    os.mkdir(control, 0o755)
    try:
        sums, size = [], 0
        for rel in stage_web.walk(tree):
            with open(os.path.join(tree, *rel.split('/')), 'rb') as f:
                data = f.read()
            size += len(data)
            sums.append(f'{hashlib.md5(data).hexdigest()}  {rel}\n')     # the format of the tool (dpkg --verify): detects a damaged file, no more
        python = ' | '.join([f'python3 (>= 3.{st["floor"]})'] + [f'python{v}' for v in pythons(st)])
        fields = [f'Package: {lay["package"]}', f'Version: {st["package_version"]}', f'Architecture: {DEB_ARCH}', f'Maintainer: {MAINTAINER}',
                  f'Installed-Size: {(size + 1023) // 1024}', 'Depends: ' + ', '.join([python] + lay['depends'])]
        if recommended(lay, 'deb'):
            fields.append('Recommends: ' + ', '.join(recommended(lay, 'deb')))
        fields += ['Section: misc', 'Priority: optional', f'Homepage: {lay["homepage"]}', f'Description: {lay["summary"]}']
        fields += [f' {line}' if line else ' .' for line in describe(lay, st)]
        for name, text in (('control', '\n'.join(fields) + '\n'), ('md5sums', ''.join(sums))):
            with open(os.path.join(control, name), 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            os.chmod(os.path.join(control, name), 0o644)
        os.makedirs(out, exist_ok=True)
        target = os.path.join(out, file_name(lay, st, 'deb'))
        run(['dpkg-deb', '--root-owner-group', '-Zxz', '--build', tree, target], build_env(st))
    finally:
        shutil.rmtree(control)
        os.remove(marker)
    print(f'build_linux: {os.path.basename(target)}: {os.path.getsize(target)} bytes')


def spec(lay, st, tree):
    rich = ' or '.join([f'python3 >= 3.{st["floor"]}'] + [f'python{v}' for v in pythons(st)] + [f'python{v.replace(".", "")}' for v in pythons(st)])
    lines = [f'Name: {lay["package"]}', f'Version: {st["package_version"]}', 'Release: 1', f'Summary: {lay["summary"]}', f'License: {lay["license"]}',
             f'URL: {lay["homepage"]}', f'Vendor: {PUBLISHER}', f'BuildArch: {RPM_ARCH}', 'AutoReqProv: no', f'Requires: ({rich})']
    lines += [f'Requires: {name}' for name in lay['depends']] + [f'Recommends: {name}' for name in recommended(lay, 'rpm')]
    # nothing of the build machine rewrites the carried files: no byte-compilation, no stripping, no debug package
    # (the compiled module too: its bytes stay the ones of the run, and the check of the built package compares them)
    lines += ['%global __os_install_post %{nil}', '%global debug_package %{nil}', '', '%description'] + describe(lay, st)
    lines += ['', '%install', 'mkdir -p %{buildroot}', 'cp -a %{_sog_tree}/. %{buildroot}/', '', '%files', '%defattr(-,root,root,-)', lay['root'],
              lay['command']]
    lines += sorted('/' + rel for rel in st['files'] if rel.startswith('usr/share/applications/') or rel.startswith('usr/share/icons/'))
    lines.append(f'/usr/share/doc/{lay["package"]}')
    return '\n'.join(lines) + '\n'


def rpm(work, out):
    lay, st, tree = layout(), state(work), os.path.join(work, 'tree')
    if not shutil.which('rpmbuild'):
        fail('rpmbuild is not on this machine')
    marker = write_marker(tree, lay, 'rpm')
    top = os.path.join(work, 'rpm')
    try:
        os.makedirs(os.path.join(top, 'SPECS'))
        path = os.path.join(top, 'SPECS', f'{lay["package"]}.spec')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(spec(lay, st, tree))
        os.makedirs(out, exist_ok=True)
        defines = {'_topdir': os.path.abspath(top), '_sog_tree': os.path.abspath(tree), '_rpmdir': os.path.abspath(out),
                   '_rpmfilename': file_name(lay, st, 'rpm'), '_buildhost': BUILD_HOST, '_binary_payload': 'w9.gzdio',
                   '_binary_filedigest_algorithm': '8', 'use_source_date_epoch_as_buildtime': '1', 'clamp_mtime_to_source_date_epoch': '1',
                   '_build_id_links': 'none'}
        args = ['rpmbuild', '-bb', '--target', RPM_ARCH]
        for name, value in defines.items():
            args += ['--define', f'{name} {value}']
        run(args + [path], build_env(st))
    finally:
        shutil.rmtree(top, ignore_errors=True)
        os.remove(marker)
    target = os.path.join(out, file_name(lay, st, 'rpm'))
    if not os.path.isfile(target):
        fail(f'rpmbuild wrote no {os.path.basename(target)}')
    print(f'build_linux: {os.path.basename(target)}: {os.path.getsize(target)} bytes')


def output(args):
    done = subprocess.run(args, stdout=subprocess.PIPE, env=dict(os.environ, LC_ALL='C'))
    if done.returncode:
        fail(f'{args[0]} ended with {done.returncode}')
    return done.stdout


def expected(lay, st, kind):
    """{path: mode} of the files and folders a package of this kind must list, and nothing else."""
    files = dict(st['files'])
    files[f'{lay["root"].strip("/")}/{lay["marker"]}'] = 0o644
    owned = (lay['root'].strip('/'), f'usr/share/doc/{lay["package"]}')
    folders = set()
    for rel in files:
        parts = rel.split('/')[:-1]
        for n in range(1, len(parts) + 1):
            folder = '/'.join(parts[:n])
            if kind == 'deb' or any(folder == o or folder.startswith(o + '/') for o in owned):    # a .rpm owns its own folders only
                folders.add(folder)
    return files, folders


def compare(lay, st, kind, files, folders, what):
    want_files, want_folders = expected(lay, st, kind)
    for name, got, want in (('files', files, want_files), ('folders', folders, {f: 0o755 for f in want_folders})):
        if got != want:
            odd = sorted(set(got) ^ set(want))[:5] or sorted(k for k in got if got[k] != want[k])[:5]
            fail(f'{what}: its {name} are not the staged ones ({len(got)} for {len(want)}), e.g. {odd}')
    root = lay['root'].strip('/') + '/'
    for rel in files:
        if rel.startswith(root) and stage_web.forbidden(rel[len(root):]):
            fail(f'{what}: {rel} is refused by the second lock')


def module_laid(st, found, files, package):
    """The three files of the compiled module, as the built package holds them: the size and the SHA-256 staged from
    this run, mode 0644 (owned by root: read with every file of the package), and the module the one version.json names."""
    want = st['module']['files']
    if len(want) != 3 or found != want or any(files.get(rel) != 0o644 for rel in want):
        fail(f'{package}: the files of the compiled module are not the three staged ones (size, SHA-256, mode 0644)')
    module = [rel for rel in want if rel.endswith('/' + shipped_module.SYSTEMS[st['module']['system']][0])]
    if len(module) != 1 or want[module[0]]['sha256'] != st['module']['sha256']:
        fail(f'{package}: the module is not the one the archive names')


def check_deb(lay, st, package):
    fields = {}
    for line in output(['dpkg-deb', '--field', package]).decode('utf-8').splitlines():
        if line[:1] not in (' ', '') and ':' in line:
            key, value = line.split(':', 1)
            fields[key] = value.strip()
    python = ' | '.join([f'python3 (>= 3.{st["floor"]})'] + [f'python{v}' for v in pythons(st)])
    want = {'Package': lay['package'], 'Version': st['package_version'], 'Architecture': DEB_ARCH, 'Maintainer': MAINTAINER,
            'Depends': ', '.join([python] + lay['depends'])}
    if recommended(lay, 'deb'):
        want['Recommends'] = ', '.join(recommended(lay, 'deb'))  # what the tool of the system brings with it unless told not to
    for key, value in want.items():
        if fields.get(key) != value:
            fail(f'{package}: field {key} is {fields.get(key)!r}')
    if set(fields) - set(want) - {'Installed-Size', 'Recommends', 'Section', 'Priority', 'Homepage', 'Description'}:
        fail(f'{package}: a field that was not written here: {sorted(set(fields) - set(want))}')
    with tarfile.open(fileobj=io.BytesIO(output(['dpkg-deb', '--ctrl-tarfile', package]))) as tar:
        names = sorted(m.name.lstrip('./') for m in tar.getmembers() if m.name.strip('./'))
    if names != ['control', 'md5sums']:
        fail(f'{package}: its control part holds {names}: a script of the package manager, or a file that is not ours')
    files, folders = {}, {}
    with tarfile.open(fileobj=io.BytesIO(output(['dpkg-deb', '--fsys-tarfile', package]))) as tar:
        for m in tar.getmembers():
            rel = m.name.lstrip('./')
            if not rel:
                continue
            if not (m.isreg() or m.isdir()) or m.uid or m.gid or m.uname != 'root' or m.gname != 'root':
                fail(f'{package}: {rel} is not a plain file or folder owned by root')
            (folders if m.isdir() else files)[rel] = m.mode & 0o7777
        marker = tar.extractfile(f'./{lay["root"].strip("/")}/{lay["marker"]}').read().decode('ascii')
        found = {}
        for rel in st['module']['files']:
            try:
                data = tar.extractfile(f'./{rel}').read()
            except (KeyError, AttributeError):
                fail(f'{package}: {rel} is not a file of the package')
            found[rel] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    if marker != MARKERS['deb']:
        fail(f'{package}: the marker does not say deb')
    module_laid(st, found, files, package)
    compare(lay, st, 'deb', files, folders, package)
    return fields['Depends'], len(files)


def check_rpm(lay, st, package):
    query = lambda *args: output(['rpm', '-qp', '--nosignature', *args, package]).decode('utf-8')
    head = query('--qf', '%{NAME}\\n%{VERSION}\\n%{RELEASE}\\n%{ARCH}\\n%{BUILDHOST}\\n%{PACKAGER}\\n%{VENDOR}\\n').splitlines()
    # no packager (nobody packs by hand), and the publisher as the vendor
    if head != [lay['package'], st['package_version'], '1', RPM_ARCH, BUILD_HOST, '(none)', PUBLISHER]:
        fail(f'{package}: its header says {head}')
    for what in ('--scripts', '--triggers', '--filetriggers'):
        if query(what).strip():
            fail(f'{package}: it carries a script of the package manager ({what})')
    rich = ' or '.join([f'python3 >= 3.{st["floor"]}'] + [f'python{v}' for v in pythons(st)] + [f'python{v.replace(".", "")}' for v in pythons(st)])
    requires = sorted(line.strip() for line in query('--requires').splitlines() if line.strip() and not line.startswith('rpmlib('))
    if requires != sorted([f'({rich})'] + lay['depends']):
        fail(f'{package}: it requires {requires}')
    recommends = sorted(line.strip() for line in query('--recommends').splitlines() if line.strip())
    if recommends != sorted(recommended(lay, 'rpm')):
        fail(f'{package}: it recommends {recommends}')
    files, folders = {}, {}
    for line in query('--qf', '[%{FILENAMES}\\t%{FILEMODES:octal}\\t%{FILEUSERNAME}\\t%{FILEGROUPNAME}\\t%{FILELINKTOS}\\n]').splitlines():
        name, mode, user, group, link = line.split('\t')
        kind = int(mode, 8) & 0o170000
        if kind not in (stat.S_IFREG, stat.S_IFDIR) or user != 'root' or group != 'root' or link:
            fail(f'{package}: {name} is not a plain file or folder owned by root')
        (folders if kind == stat.S_IFDIR else files)[name.lstrip('/')] = int(mode, 8) & 0o7777
    compare(lay, st, 'rpm', files, folders, package)
    if query('--qf', '%{FILEDIGESTALGO}').strip() != '8':
        fail(f'{package}: the digests of its files are not SHA-256')
    found = {}
    for line in query('--qf', '[%{FILENAMES}\\t%{FILESIZES}\\t%{FILEDIGESTS}\\n]').splitlines():
        name, size, digest = line.split('\t')
        if name.lstrip('/') in st['module']['files']:
            found[name.lstrip('/')] = {'bytes': int(size), 'sha256': digest}
    module_laid(st, found, files, package)
    return f'({rich})', len(files)


def check(work, package):
    lay, st = layout(), state(work)
    if package.endswith('.deb'):
        needs, count = check_deb(lay, st, package)
        told = output(['dpkg-deb', '--field', package, 'Description'])
    elif package.endswith('.rpm'):
        needs, count = check_rpm(lay, st, package)
        told = output(['rpm', '-qp', '--nosignature', '--qf', '%{DESCRIPTION}', package])
    else:
        fail('check: a .deb or a .rpm')
    # a package of the trial of the upgrade says so in its name and in its description, and no other package does
    trial = bool(st.get('trial_of'))
    if os.path.basename(package).startswith('trial-only-') != trial or (TRIAL_ONLY.encode('ascii') in told) != trial:
        fail(f'{package}: its name or its description does not say what it is (a package of the trial of the upgrade: {trial})')
    print(f'build_linux: {os.path.basename(package)}: {count} files, the staged ones and the marker; owned by root, no script of the package '
          f'manager; Python by « {needs} »; the compiled module of {st["module"]["system"]} laid, sha256 {st["module"]["sha256"]}')


def main(argv):
    if argv[:1] in (['stage'], ['stage-next']) and len(argv) == 4:
        stage(argv[1], argv[2], argv[3], next_one=argv[0] == 'stage-next')
    elif argv[:1] == ['deb'] and len(argv) == 3:
        deb(argv[1], argv[2])
    elif argv[:1] == ['rpm'] and len(argv) == 3:
        rpm(argv[1], argv[2])
    elif argv[:1] == ['check'] and len(argv) == 3:
        check(argv[1], argv[2])
    else:
        fail('usage: stage <archive.zip> <work> <module-folder> | stage-next <archive.zip> <work> <module-folder> | deb <work> <out> | '
             'rpm <work> <out> | check <work> <package>')


if __name__ == '__main__':
    main(sys.argv[1:])
