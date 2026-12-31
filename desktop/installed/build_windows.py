#!/usr/bin/env python3
"""Windows installer of the installed suite (docs/technique/BUILD_FARM.md, section 13): one .msi that puts the delivery
archive in a folder of the pilot's own account, with one Start menu entry per line of layout.json.

    python desktop/installed/build_windows.py stage <archive.zip> <work> <module>   # the tree the installer carries (any system)
    python desktop/installed/build_windows.py stage-next <archive.zip> <work> <module>   # the same tree under the number that follows: trial of the upgrade ONLY
    python desktop/installed/build_windows.py msi <work> <out>             # Windows: makecab and the Windows Installer of the system
    python desktop/installed/build_windows.py check <work> <package.msi>   # Windows: reads the built .msi again, unpacks it, compares

What the .msi is: TABLES and one cabinet of files, written with what Windows itself carries (makecab.exe, and the
Windows Installer object driven by msi_pack.ps1). No tool is installed or downloaded to build it.

What it holds: the delivery archive as tools/publish_dist.py builds it, entry for entry, ONE file written here, the
marker that tells the launcher it runs installed (« windows »), and the compiled module of the route engine
(shipped_module.py; the contract amended on 31 December 2026): the three files of the folder <module>, built in the same
run from the same commit, under tools\\route_core\\shipped; refused unless the archive's version.json names that module.
The module is the one of an Intel or AMD processor: on a Windows of another processor the installer still installs, and
the launcher does its route calculations in Python. What it does: copies those files under
%LOCALAPPDATA%\\Programs\\SOG Suite, writes the Start menu entries, and registers itself with Windows so that Windows can
remove exactly what it put.

What it does not hold, and does not do: any data, any secret, any Python; ANY CODE OF OURS run at installation or
removal (no custom action: the table does not exist, and « check » refuses a package that has one), no registry value
of ours, no service, no environment variable, no file association; it never asks for administrator rights (it
installs for one account) and it is not signed.

Standard library only. The second lock of the shells is applied to every carried path (stage_web.forbidden).
"""
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import uuid
import zipfile
from calendar import timegm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_linux as linux    # noqa: E402  (layout.json and its checks, the names the frame gives its applications)
import stage_web               # noqa: E402  (the second lock, and the walk that refuses a link; found through build_linux)
import shipped_module          # noqa: E402  (the compiled module the installer lays: its three files, judged before they are laid)

SYSTEM = 'windows-x86_64'                                  # the one system of the compiled module this installer lays
MARKER_WORD = b'windows\n'                                 # tools/state_roots.py: one word of its closed list
PRODUCT = 'SOG Suite'
FOLDER = 'SOG Suite'                                       # under %LOCALAPPDATA%\Programs
MANUFACTURER = linux.PUBLISHER                             # one name for every package: what a pilot reads as the publisher
CABINET = 'suite.cab'
NAMESPACE = uuid.UUID('5a1c7c0e-3f0b-4c57-9f3a-6d2a8e1b0c44')     # every identifier of the package is derived from this one and a name
UPGRADE_CODE = '{' + str(uuid.uuid5(NAMESPACE, 'upgrade')).upper() + '}'      # the same for every version: how Windows knows an older one
LANGS = (('en', 1033), ('fr', 1036), ('de', 1031), ('es', 3082))  # the first one is what a system without the three others shows
CODEPAGE = 1252                                            # holds the four languages; the narrow no-break space is not in it
WINDOWS_NAME = re.compile(r'(?i)(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?')
SHORTCUT_ARG = re.compile(r'[0-9A-Za-z._/?=\-]{1,80}')     # what an entry may pass: nothing the command interpreter reads as its own
MAX_PATH_KEPT = 150                                        # the longest carried path: room is left for the folder of the account
PRERELEASE = {'alpha': 0, 'beta': 1000, 'rc': 2000}
FINAL = 9000
TABLES = ('ActionText', 'AdminExecuteSequence', 'AdminUISequence', 'AdvtExecuteSequence', 'AppSearch', 'Component', 'Control', 'ControlCondition',
          'ControlEvent', 'Dialog', 'Directory', 'EventMapping', 'Feature', 'FeatureComponents', 'File', 'InstallExecuteSequence',
          'InstallUISequence', 'LaunchCondition', 'Media', 'Property', 'RegLocator', 'RemoveFile', 'Shortcut', 'Signature', 'TextStyle',
          'Upgrade')
# what the package built by stage-next says of itself in its summary, where Windows shows it (the properties of the file)
TRIAL_ONLY = ' TRIAL ONLY, not a version of the suite: the same files under the number that follows, for the trial of the upgrade.'
SUMMARY_WORDS = 10                                         # 2: the files are in a cabinet; 8: no administrator right is needed


def fail(message):
    print(f'build_windows: {message}', file=sys.stderr)
    sys.exit(1)


def texts(system):
    with open(os.path.join(HERE, 'installer_texts.json'), encoding='utf-8') as f:
        table = json.load(f)[system]
    for key, value in table.items():
        if tuple(value) != tuple(lang for lang, _ in LANGS) or not all(isinstance(v, str) and v for v in value.values()):
            fail(f'installer_texts.json: {system}.{key} is not one text in each of en, fr, de, es')
    return table


def french(text, space):
    """French typography: the no-break space the texts are written without (before : ; ? ! » and after «)."""
    return re.sub(r' ([:;?!»])', space + r'\1', text).replace('« ', '«' + space)


def unpack(archive, tree, who=fail):
    """Unpacks the delivery archive into <tree>: { path: [size, sha256, executable] }. Refused: an entry that is not a
    plain file with a plain name under the one top folder, a path the second lock refuses, a Git LFS pointer, a name
    Windows cannot hold or two names that differ by case only."""
    listed, total, seen = {}, 0, set()
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        tops = {i.filename.split('/', 1)[0] for i in infos}
        if len(tops) != 1 or not linux.ARCHIVE_TOP.fullmatch(next(iter(tops))):
            who('the archive has not one top folder named as a delivery archive')
        top = next(iter(tops)) + '/'
        for info in infos:
            rel = info.filename[len(top):]
            kind = (info.external_attr >> 16) & 0o170000
            parts = rel.split('/')
            if info.is_dir() or not linux.REL.fullmatch(rel) or any(p in ('.', '..') for p in parts) or kind not in (0, stat.S_IFREG) or rel in listed:
                who(f'entry refused (not a plain file with a plain name, or twice): {info.filename!r}')
            if any(WINDOWS_NAME.fullmatch(p) or p.endswith('.') for p in parts) or rel.lower() in seen:
                who(f'entry refused (a name Windows cannot hold, or the name of another entry in another case): {rel}')
            seen.add(rel.lower())
            why = stage_web.forbidden(rel)
            if why:
                who(f'entry refused by the second lock ({why}): {rel}')
            total += info.file_size
            if info.file_size > linux.MAX_ENTRY or total > linux.MAX_TOTAL:
                who(f'entry or archive larger than its ceiling: {rel}')
            data = z.read(info)
            if len(data) != info.file_size or data.startswith(stage_web.LFS_HEAD):
                who(f'entry refused (a Git LFS pointer in place of the file, or not the size it declares): {rel}')
            target = os.path.join(tree, *parts)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, 'wb') as f:
                f.write(data)
            listed[rel] = [len(data), hashlib.sha256(data).hexdigest(), bool((info.external_attr >> 16) & 0o111)]
    return listed


def read_archive_facts(tree, listed, needed, who=fail):
    """What the archive says of itself: version, commit, date, the floor and the ceiling of Python, the names of the
    applications. Nothing of it is copied in this file."""
    here = lambda rel: os.path.join(tree, *rel.split('/'))
    for rel in ('version.json', 'tools/python_floor.py', 'tools/launch.py', 'frame/app.js', 'LICENSE.md') + tuple(needed):
        if rel not in listed:
            who(f'the archive has no {rel}')
    with open(here('version.json'), encoding='ascii') as f:
        version = json.load(f)
    found, day = linux.VERSION.fullmatch(str(version.get('version', ''))), linux.DATE.fullmatch(str(version.get('date', '')))
    if not found or not day:
        who('version.json of the archive: no version « x.y.z[-alpha.n]-g<commit> » or no date')
    with open(here('tools/python_floor.py'), encoding='utf-8') as f:
        text = f.read()
    floor, ceiling = linux.FLOOR.search(text), linux.CEILING.search(text)
    if not floor or not ceiling or not 8 <= int(floor.group(1)) <= int(ceiling.group(1)) <= 40:
        who('tools/python_floor.py of the archive: MIN_PYTHON or MAX_PYTHON not read')
    with open(here('frame/app.js'), encoding='utf-8') as f:
        names = linux.app_names(f.read())
    return {'version': found.group(1), 'commit': found.group(2), 'date': version['date'],
            'epoch': timegm((int(day.group(1)), int(day.group(2)), int(day.group(3)), 0, 0, 0)),
            'floor': int(floor.group(1)), 'ceiling': int(ceiling.group(1))}, names


def product_version(version):
    """The three numbers Windows compares to know an older version from a newer one. Windows reads no « alpha »: the
    third number carries it. x.y.z-alpha.n: z*10000 + n; beta: + 1000 + n; rc: + 2000 + n; x.y.z itself: + 9000."""
    found = re.fullmatch(r'([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})(?:-(alpha|beta|rc)\.([0-9]{1,3}))?', version)
    if not found:
        fail(f'version {version!r} is not x.y.z or x.y.z-alpha.n, -beta.n, -rc.n')
    major, minor, patch = int(found.group(1)), int(found.group(2)), int(found.group(3))
    rank = PRERELEASE[found.group(4)] + int(found.group(5)) if found.group(4) else FINAL
    if major > 255 or minor > 255 or patch > 5 or not 0 < rank <= FINAL:
        fail(f'version {version!r} has no place in the three numbers of Windows (x and y up to 255, z up to 5, n from 1 to 999)')
    return f'{major}.{minor}.{patch * 10000 + rank}'


def next_version(version):
    """The version that follows this one, for the trial of the upgrade only (build_linux.following), checked here to
    be a bigger number for Windows; no version of the suite is given that number here."""
    following = linux.following(version)        # one rule for every package: written in build_linux.py
    if tuple(int(n) for n in product_version(following).split('.')) <= tuple(int(n) for n in product_version(version).split('.')):
        fail(f'no version follows {version!r} in the three numbers of Windows')
    return following


def stage(archive, work, module, following=False):
    """`module`: the folder of the compiled module of the route engine built in this run (its three files), laid under
    tools/route_core/shipped of the suite; refused unless the archive's version.json names that very module.
    `following`: the SAME suite staged under the number that follows its own (stage-next), for the trial of the
    upgrade and for nothing else: the package of it is named « trial-only- », and no version of the suite is that one."""
    lay = linux.layout()
    texts('windows')
    if os.path.lexists(work) and (not os.path.isdir(work) or os.listdir(work)):
        fail(f'{work} exists and is not an empty folder')
    tree = os.path.join(work, 'tree')
    listed = unpack(archive, tree)
    facts, names = read_archive_facts(tree, listed, ('lancer.cmd',))
    if following:
        # the one file of the archive that says its version says the following one: the two packages of the trial
        # differ by that file, so that the files of an upgraded suite are read as the ones of the second package
        said, own = f'"{facts["version"]}-g{facts["commit"]}"'.encode('ascii'), os.path.join(tree, 'version.json')
        facts = dict(facts, version=next_version(facts['version']), trial_of=facts['version'])
        with open(own, 'rb') as f:
            data = f.read()
        if data.count(said) != 1:
            fail('version.json of the archive does not say its version once')
        data = data.replace(said, f'"{facts["version"]}-g{facts["commit"]}"'.encode('ascii'))
        with open(own, 'wb') as f:
            f.write(data)
        listed['version.json'] = [len(data), hashlib.sha256(data).hexdigest(), listed['version.json'][2]]
    linux.check_names(lay, names)
    for entry in lay['entries']:
        if not all(SHORTCUT_ARG.fullmatch(a) for a in entry['args']):
            fail(f'layout.json: an argument of the entry {entry["id"]} holds a character a Start menu entry must not pass')
    if len({entry['id'][:5] for entry in lay['entries']}) != len(lay['entries']):
        fail('layout.json: two entries begin with the same five letters (the old short name of their Start menu entry would be the same)')
    if lay['marker'] in listed:
        fail(f'the archive already holds {lay["marker"]}: the marker of an installed suite is never in the archive')
    carried = len(listed)
    with open(os.path.join(tree, lay['marker']), 'wb') as f:
        f.write(MARKER_WORD)
    listed[lay['marker']] = [len(MARKER_WORD), hashlib.sha256(MARKER_WORD).hexdigest(), False]
    # the compiled module of this run, judged against the archive of this run before a byte is laid
    if any(rel.startswith(shipped_module.FOLDER + '/') for rel in listed):
        fail(f'the archive already holds {shipped_module.FOLDER}: a shipped module is never in the archive')
    with open(os.path.join(tree, 'version.json'), 'rb') as f:
        said_version = f.read()
    try:
        laid, digest = shipped_module.read(module, SYSTEM, said_version)
    except shipped_module.Refused as refused:
        fail(f'the compiled module is refused: {refused}')
    os.makedirs(os.path.join(tree, *shipped_module.FOLDER.split('/')), exist_ok=True)
    for name, data in laid:
        with open(os.path.join(tree, *shipped_module.FOLDER.split('/'), name), 'wb') as f:
            f.write(data)
        listed[f'{shipped_module.FOLDER}/{name}'] = [len(data), hashlib.sha256(data).hexdigest(), False]
    longest = max(listed, key=len)
    if len(longest) > MAX_PATH_KEPT:
        fail(f'a carried path is {len(longest)} characters long, over {MAX_PATH_KEPT}: {longest}')
    stage_web.walk(tree)        # refuses a symbolic link
    for base, dirs, files in os.walk(tree):
        for name in dirs + files:
            os.utime(os.path.join(base, name), (facts['epoch'], facts['epoch']))
    # "publisher": the trial reads there the name Windows must show, it does not write it a second time; "languages":
    # the number Windows knows each language of the package by, the first one being the package without a transform
    record = dict(facts, product_version=product_version(facts['version']), publisher=MANUFACTURER, languages=dict(LANGS), carried=carried,
                  bytes=sum(v[0] for v in listed.values()), longest=len(longest), files={rel: listed[rel] for rel in sorted(listed)},
                  module={'system': SYSTEM, 'sha256': digest, 'files': sorted(f'{shipped_module.FOLDER}/{name}' for name, _ in laid)})
    with open(os.path.join(work, 'stage.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(record, f, indent=1)
    if following:
        print(f'build_windows: FOR THE TRIAL OF THE UPGRADE ONLY: the suite {record["trial_of"]} staged under the number that follows it')
    print(f'build_windows: the compiled module of this run is laid ({SYSTEM}, sha256 {digest}): the one version.json names')
    print(f'build_windows: staged {carried} files of the archive ({record["bytes"]} bytes), the marker and the module, version {record["version"]} '
          f'(for Windows: {record["product_version"]}), commit {record["commit"]}, Python 3.{record["floor"]} to 3.{record["ceiling"]}, '
          f'longest path {record["longest"]} characters')


def state(work):
    with open(os.path.join(work, 'stage.json'), encoding='utf-8') as f:
        return json.load(f)


def guid(*name):
    return '{' + str(uuid.uuid5(NAMESPACE, ':'.join(name))).upper() + '}'


def plan(st):
    """The folders, components and files of the package, each with its identifier, in one fixed order."""
    files = sorted(st['files'])
    folders = set()
    for rel in files:
        parts = rel.split('/')[:-1]
        folders.update('/'.join(parts[:n]) for n in range(1, len(parts) + 1))
    folders = [''] + sorted(folders)
    dir_id = {folder: 'INSTALLDIR' if not folder else f'd{n:04d}' for n, folder in enumerate(folders)}
    comp_id = {folder: f'c{n:04d}' for n, folder in enumerate(folders)}
    file_id = {rel: f'f{n:05d}' for n, rel in enumerate(files, 1)}
    return files, folders, dir_id, comp_id, file_id


def short(prefix, number, name):
    """A name of the old 8.3 form, which every row of a .msi carries beside the real one: made here, unique."""
    ext = re.sub(r'[^0-9A-Za-z]', '', name.rsplit('.', 1)[1])[:3].upper() if '.' in name.strip('.') and prefix == 'F' else ''
    return f'{prefix}{number:06d}' + (f'.{ext}' if ext else '')


def python_condition(st):
    names = [f'PY3{minor}{root}' for minor in range(st['floor'], st['ceiling'] + 1) for root in 'UM']
    return names, ' OR '.join(names)


def dialogs(say, st):
    """The few windows of the installer, as rows: what it will do, the progress, the end. No picture, no code."""
    title, big = '[ProductName]', '{\\Big}[ProductName] [SUITEVERSION]'
    visible, text_style, modal, modeless = 1, 3, 3, 1
    _, found = python_condition(st)
    dialog, control, event, condition, mapping = [], [], [], [], []

    def frame(name, attributes, first, default, cancel):
        dialog.append((name, 50, 50, 370, 270, attributes, title, first, default, cancel))
        control.append((name, 'Title', 'Text', 15, 8, 340, 18, 196611, None, big, None, None))
        control.append((name, 'TopLine', 'Line', 0, 32, 370, 0, visible, None, None, None, None))
        control.append((name, 'BottomLine', 'Line', 0, 234, 370, 0, visible, None, None, None, None))

    def text(name, key, y, height, what):
        control.append((name, key, 'Text', 20, y, 330, height, text_style, None, what, None, None))

    def buttons(name, *spec):
        """(control, text key, event, argument) from right to left; the tabulation goes round them."""
        x = 304
        for n, (key, label, what, argument) in enumerate(spec):
            control.append((name, key, 'PushButton', x, 243, 56, 17, text_style, None, say(label), spec[(n + 1) % len(spec)][0], None))
            event.append((name, key, what, argument, '1', 9))
            x -= 68

    frame('WelcomeDlg', modal, 'Install', 'Install', 'Cancel')
    text('WelcomeDlg', 'What', 40, 36, say('welcome_what'))
    text('WelcomeDlg', 'Where', 80, 46, say('welcome_where'))
    text('WelcomeDlg', 'PyFound', 130, 58, say('welcome_py_found'))
    text('WelcomeDlg', 'PyMissing', 130, 58, say('welcome_py_missing'))
    text('WelcomeDlg', 'Unsigned', 192, 30, say('welcome_unsigned'))
    condition += [('WelcomeDlg', 'PyFound', 'Hide', f'NOT ({found})'), ('WelcomeDlg', 'PyMissing', 'Hide', found)]
    buttons('WelcomeDlg', ('Cancel', 'btn_cancel', 'EndDialog', 'Exit'), ('Install', 'btn_install', 'EndDialog', 'Return'))

    frame('MaintenanceDlg', modal, 'Cancel', 'Cancel', 'Cancel')
    text('MaintenanceDlg', 'Ask', 60, 60, say('maint_text'))
    buttons('MaintenanceDlg', ('Cancel', 'btn_cancel', 'EndDialog', 'Exit'), ('Remove', 'btn_remove', 'EndDialog', 'Return'))
    event.append(('MaintenanceDlg', 'Remove', '[REMOVE]', 'ALL', '1', 1))        # before the end of the window: 1 comes before 9

    frame('ProgressDlg', modeless, 'Cancel', 'Cancel', 'Cancel')
    text('ProgressDlg', 'Doing', 60, 20, say('progress_text'))
    text('ProgressDlg', 'ActionText', 100, 12, None)
    control.append(('ProgressDlg', 'ProgressBar', 'ProgressBar', 20, 118, 330, 10, 65537, None, None, None, None))
    mapping += [('ProgressDlg', 'ActionText', 'ActionText', 'Text'), ('ProgressDlg', 'ProgressBar', 'SetProgress', 'Progress')]
    buttons('ProgressDlg', ('Cancel', 'btn_cancel', 'EndDialog', 'Exit'))

    frame('ExitDlg', modal, 'Finish', 'Finish', 'Finish')
    text('ExitDlg', 'Installed', 60, 80, say('exit_installed'))
    text('ExitDlg', 'Removed', 60, 80, say('exit_removed'))
    condition += [('ExitDlg', 'Installed', 'Hide', 'REMOVE="ALL"'), ('ExitDlg', 'Removed', 'Hide', 'NOT (REMOVE="ALL")')]
    buttons('ExitDlg', ('Finish', 'btn_finish', 'EndDialog', 'Return'))

    for name, key in (('FatalError', 'fatal_text'), ('UserExit', 'userexit_text')):
        frame(name, modal, 'Finish', 'Finish', 'Finish')
        text(name, 'Said', 60, 60, say(key))
        buttons(name, ('Finish', 'btn_finish', 'EndDialog', 'Exit'))

    frame('FilesInUse', 19, 'Retry', 'Retry', 'Retry')
    text('FilesInUse', 'Said', 40, 30, say('inuse_text'))
    control.append(('FilesInUse', 'List', 'ListBox', 20, 74, 330, 150, 7, 'FileInUseProcess', None, None, None))
    buttons('FilesInUse', ('Retry', 'btn_retry', 'EndDialog', 'Retry'), ('Ignore', 'btn_ignore', 'EndDialog', 'Ignore'),
            ('Exit', 'btn_exit', 'EndDialog', 'Exit'))

    # the window of an error: Windows itself places and shows the buttons it needs
    dialog.append(('ErrorDlg', 50, 10, 270, 105, 65539, title, 'ErrorText', None, None))
    control.append(('ErrorDlg', 'ErrorText', 'Text', 48, 15, 205, 60, text_style, None, None, None, None))
    for key, label, argument in (('Y', 'btn_yes', 'ErrorYes'), ('N', 'btn_no', 'ErrorNo'), ('A', 'btn_abort', 'ErrorAbort'),
                                 ('C', 'btn_cancel', 'ErrorCancel'), ('I', 'btn_ignore', 'ErrorIgnore'), ('O', 'btn_ok', 'ErrorOk'),
                                 ('R', 'btn_retry', 'ErrorRetry')):
        control.append(('ErrorDlg', key, 'PushButton', 100, 80, 56, 17, text_style, None, say(label), None, None))
        event.append(('ErrorDlg', key, 'EndDialog', argument, '1', 9))
    return dialog, control, event, condition, mapping


def tables(lay, st, lang, langid):
    """Every table of the package for one language: { name: (columns, types, keys, rows) }. The four languages differ
    by their texts only; the differences become the language transforms the package carries."""
    table = texts('windows')
    entry = {e['id']: e for e in lay['entries']}

    def say(key):
        value = table[key][lang].format(version=st['version'], commit=st['commit'], floor=st['floor'], ceiling=st['ceiling'], folder=FOLDER,
                                        **{name: e['name'][lang] for name, e in entry.items()})
        value = french(value, '\u00a0') if lang == 'fr' else value
        value.encode(f'cp{CODEPAGE}')           # a character the package cannot hold stops the build here
        return value

    files, folders, dir_id, comp_id, file_id = plan(st)
    here = lambda rel: rel.rsplit('/', 1)[0] if '/' in rel else ''
    owners = sorted({here(rel) for rel in files})
    # the folders that hold a Python file: Python may leave its compiled copies beside them (« __pycache__ »), which are not files
    # of the package. The removal takes them away, so that it leaves nothing; the installation never writes one
    scripts = sorted({here(rel) for rel in files if rel.endswith('.py')})
    registered, found = python_condition(st)
    t = {}
    t['Directory'] = (('Directory', 'Directory_Parent', 'DefaultDir'), 's72\tS72\tl255', 1,
                      [('TARGETDIR', None, 'SourceDir'), ('LocalAppDataFolder', 'TARGETDIR', 'Local'), ('PROGRAMSDIR', 'LocalAppDataFolder', 'Programs'),
                       ('ProgramMenuFolder', 'TARGETDIR', 'Menu'), ('INSTALLDIR', 'PROGRAMSDIR', f'SOGSUITE|{FOLDER}')]
                      + [(dir_id[f], dir_id[here(f)], f'{short("D", n, "")}|{f.rsplit("/", 1)[-1]}') for n, f in enumerate(folders) if f]
                      + [(f'p{n:04d}', dir_id[f], 'PYCACHE|__pycache__') for n, f in enumerate(scripts)])
    t['Component'] = (('Component', 'ComponentId', 'Directory_', 'Attributes', 'Condition', 'KeyPath'), 's72\tS38\ts72\ti2\tS255\tS72', 1,
                      [(comp_id[f], guid('component', f), dir_id[f], 0, None, file_id[min(r for r in files if here(r) == f)]) for f in owners])
    t['Feature'] = (('Feature', 'Feature_Parent', 'Title', 'Description', 'Display', 'Level', 'Directory_', 'Attributes'),
                    's38\tS38\tL64\tL255\tI2\ti2\tS72\ti2', 1, [('Suite', None, PRODUCT, None, None, 1, 'INSTALLDIR', 0)])
    t['FeatureComponents'] = (('Feature_', 'Component_'), 's38\ts72', 2, [('Suite', comp_id[f]) for f in owners])
    t['File'] = (('File', 'Component_', 'FileName', 'FileSize', 'Version', 'Language', 'Attributes', 'Sequence'), 's72\ts72\tl255\ti4\tS72\tS20\tI2\ti4', 1,
                 [(file_id[rel], comp_id[here(rel)], f'{short("F", n, rel.rsplit("/", 1)[-1])}|{rel.rsplit("/", 1)[-1]}', st['files'][rel][0], None, None,
                   0, n) for n, rel in enumerate(files, 1)])
    t['Media'] = (('DiskId', 'LastSequence', 'DiskPrompt', 'Cabinet', 'VolumeLabel', 'Source'), 'i2\ti4\tL64\tS255\tS32\tS72', 1,
                  [(1, len(files), None, f'#{CABINET}', None, None)])
    # deepest folder first: a folder left empty by the removal is taken away, and the one above it after it
    t['RemoveFile'] = (('FileKey', 'Component_', 'FileName', 'DirProperty', 'InstallMode'), 's72\ts72\tL255\ts72\ti2', 1,
                       [(f'p{n:04d}{step}', comp_id[''], name, f'p{n:04d}', 2) for n, f in enumerate(scripts) for step, name in (('a', '*.pyc'), ('b', None))]
                       + [(f'r{n:04d}', comp_id[''], None, dir_id[f], 2)
                        for n, f in enumerate(sorted(folders, key=lambda f: (-len(f.split('/')) if f else 0, f)))])
    target = f'[#{file_id["lancer.cmd"]}]'
    t['Shortcut'] = (('Shortcut', 'Directory_', 'Name', 'Component_', 'Target', 'Arguments', 'Description', 'Hotkey', 'Icon_', 'IconIndex', 'ShowCmd',
                      'WkDir'), 's72\ts72\tl128\ts72\ts72\tS255\tL255\tI2\tS72\tI2\tI2\tS72', 1,
                     [(f's_{e["id"]}', 'ProgramMenuFolder', f'SOG{e["id"][:5].upper()}|{e["name"][lang]}', comp_id[''], target,
                       ' '.join(f'"{a}"' for a in e['args']) or None, french(e['comment'][lang], '\u00a0') if lang == 'fr' else e['comment'][lang],
                       None, None, None, 1, 'INSTALLDIR') for e in lay['entries']])
    t['Property'] = (('Property', 'Value'), 's72\tl0', 1,
                     [('ProductCode', guid('product', st['version'], st['commit'])), ('ProductName', PRODUCT),
                      ('ProductVersion', st['product_version']), ('ProductLanguage', str(langid)), ('Manufacturer', MANUFACTURER),
                      ('UpgradeCode', UPGRADE_CODE), ('SUITEVERSION', st['version']), ('ARPNOMODIFY', '1'), ('ARPNOREPAIR', '1'),
                      ('ARPURLINFOABOUT', lay['homepage']), ('ARPCOMMENTS', say('arp_comments')), ('SecureCustomProperties', 'NEWERFOUND;OLDERFOUND'),
                      ('DefaultUIFont', 'Dlg'), ('ErrorDialog', 'ErrorDlg')])
    t['Upgrade'] = (('UpgradeCode', 'VersionMin', 'VersionMax', 'Language', 'Attributes', 'Remove', 'ActionProperty'),
                    's38\tS20\tS20\tS255\ti4\tS255\ts72', 5,
                    # an older version, or another build of this one, is removed first; a newer one stops the installation
                    [(UPGRADE_CODE, '0.0.0', st['product_version'], None, 1 | 256 | 512, None, 'OLDERFOUND'),
                     (UPGRADE_CODE, st['product_version'], None, None, 2, None, 'NEWERFOUND')])
    t['LaunchCondition'] = (('Condition', 'Description'), 's255\tl255', 1,
                            [('Installed OR NOT ALLUSERS', say('cond_allusers')), ('Installed OR NOT NEWERFOUND', say('cond_newer'))])
    # is a Python the suite accepts registered on this computer? Read in the registry, for the sentence of the first window only
    t['AppSearch'] = (('Property', 'Signature_'), 's72\ts72', 2, [(name, name) for name in registered])
    t['RegLocator'] = (('Signature_', 'Root', 'Key', 'Name', 'Type'), 's72\ti2\ts255\tS255\tI2', 1,
                       [(name, 1 if name.endswith('U') else 2, f'Software\\Python\\PythonCore\\3.{name[3:-1]}\\InstallPath', None, 2 | 16)
                        for name in registered])
    # no row: the search reads values of the registry, never a file. Windows asks this table at every search all the same, and
    # stops the installation when the package has none (error 2228 at AppSearch, run 52490322156)
    t['Signature'] = (('Signature', 'FileName', 'MinVersion', 'MaxVersion', 'MinSize', 'MaxSize', 'MinDate', 'MaxDate', 'Languages'),
                      's72\ts255\tS20\tS20\tI4\tI4\tI4\tI4\tS255', 1, [])
    run = ('Action', 'Condition', 'Sequence'), 's72\tS255\tI2', 1
    t['InstallExecuteSequence'] = run + ([('FindRelatedProducts', None, 25), ('AppSearch', None, 50), ('LaunchConditions', None, 100),
                                          ('ValidateProductID', None, 700), ('CostInitialize', None, 800), ('FileCost', None, 900),
                                          ('CostFinalize', None, 1000), ('MigrateFeatureStates', None, 1200), ('InstallValidate', None, 1400),
                                          ('RemoveExistingProducts', None, 1450), ('InstallInitialize', None, 1500), ('ProcessComponents', None, 1600),
                                          ('UnpublishFeatures', None, 1800), ('RemoveShortcuts', None, 3200), ('RemoveFiles', None, 3500),
                                          ('InstallFiles', None, 4000), ('CreateShortcuts', None, 4500), ('RegisterUser', None, 6000),
                                          ('RegisterProduct', None, 6100), ('PublishFeatures', None, 6300), ('PublishProduct', None, 6400),
                                          ('InstallFinalize', None, 6600)],)
    t['InstallUISequence'] = run + ([('FatalError', None, -3), ('UserExit', None, -2), ('ExitDlg', None, -1), ('FindRelatedProducts', None, 25),
                                     ('AppSearch', None, 50), ('LaunchConditions', None, 100), ('ValidateProductID', None, 700),
                                     ('CostInitialize', None, 800), ('FileCost', None, 900), ('CostFinalize', None, 1000),
                                     ('MigrateFeatureStates', None, 1200), ('WelcomeDlg', 'NOT Installed', 1230),
                                     ('MaintenanceDlg', 'Installed AND NOT REMOVE', 1240), ('ProgressDlg', None, 1280), ('ExecuteAction', None, 1300)],)
    t['AdminExecuteSequence'] = run + ([('CostInitialize', None, 800), ('FileCost', None, 900), ('CostFinalize', None, 1000),
                                        ('InstallValidate', None, 1400), ('InstallInitialize', None, 1500), ('InstallAdminPackage', None, 3900),
                                        ('InstallFiles', None, 4000), ('InstallFinalize', None, 6600)],)
    t['AdminUISequence'] = run + ([('CostInitialize', None, 800), ('FileCost', None, 900), ('CostFinalize', None, 1000), ('ExecuteAction', None, 1300)],)
    t['AdvtExecuteSequence'] = run + ([('CostInitialize', None, 800), ('CostFinalize', None, 1000), ('InstallValidate', None, 1400),
                                       ('InstallInitialize', None, 1500), ('PublishFeatures', None, 6300), ('PublishProduct', None, 6400),
                                       ('InstallFinalize', None, 6600)],)
    dialog, control, event, condition, mapping = dialogs(say, st)
    t['Dialog'] = (('Dialog', 'HCentering', 'VCentering', 'Width', 'Height', 'Attributes', 'Title', 'Control_First', 'Control_Default', 'Control_Cancel'),
                   's72\ti2\ti2\ti2\ti2\tI4\tL128\ts50\tS50\tS50', 1, dialog)
    t['Control'] = (('Dialog_', 'Control', 'Type', 'X', 'Y', 'Width', 'Height', 'Attributes', 'Property', 'Text', 'Control_Next', 'Help'),
                    's72\ts50\ts20\ti2\ti2\ti2\ti2\tI4\tS50\tL0\tS50\tL50', 2, control)
    t['ControlEvent'] = (('Dialog_', 'Control_', 'Event', 'Argument', 'Condition', 'Ordering'), 's72\ts50\ts50\ts255\tS255\tI2', 5, event)
    t['ControlCondition'] = (('Dialog_', 'Control_', 'Action', 'Condition'), 's72\ts50\ts50\ts255', 4, condition)
    t['EventMapping'] = (('Dialog_', 'Control_', 'Event', 'Attribute'), 's72\ts50\ts50\ts50', 3, mapping)
    t['TextStyle'] = (('TextStyle', 'FaceName', 'Size', 'Color', 'StyleBits'), 's72\ts32\ti2\tI4\tI2', 1,
                      [('Dlg', 'Tahoma', 8, None, 0), ('Big', 'Tahoma', 12, None, 1)])
    t['ActionText'] = (('Action', 'Description', 'Template'), 's72\tL0\tL0', 1,
                       [('InstallFiles', say('act_install_files'), None), ('RemoveFiles', say('act_remove_files'), None),
                        ('CreateShortcuts', say('act_create_shortcuts'), None), ('RemoveShortcuts', say('act_remove_shortcuts'), None),
                        ('RemoveExistingProducts', say('act_remove_previous'), None)])
    if tuple(sorted(t)) != TABLES:
        fail('the tables written are not the closed list of this file')
    digest = hashlib.sha256(json.dumps([st['version'], st['commit'], st['files']], sort_keys=True).encode('utf-8')).hexdigest()
    when = '{}/{}/{} 00:00:00'.format(*st['date'].split('-'))
    summary = [(1, CODEPAGE), (2, 'Installation Database'), (3, PRODUCT), (4, MANUFACTURER), (5, 'Installer'),
               (6, f'{PRODUCT} {st["version"]}, commit {st["commit"]}. Not signed.' + (TRIAL_ONLY if st.get('trial_of') else '')),
               (7, 'Intel;' + ','.join(str(i) for _, i in LANGS)),
               (9, guid('package', digest)), (12, when), (13, when), (14, 500), (15, SUMMARY_WORDS), (18, 'desktop/installed/build_windows.py'), (19, 2)]
    return t, summary


def cell(value):
    if value is None:
        return ''
    value = str(value)
    if any(c in value for c in '\t\r\n'):
        fail('a text of the package holds a tabulation or an end of line')
    return value


def write_tables(folder, t, summary):
    """The tables as the text files the Windows Installer object imports (one per table)."""
    os.makedirs(folder)
    for name, (columns, types, keys, rows) in t.items():
        lines = ['\t'.join(columns), types, '\t'.join([str(CODEPAGE), name] + list(columns[:keys]))]
        if len({row[:keys] for row in rows}) != len(rows) or any(len(row) != len(columns) for row in rows):
            fail(f'table {name}: a row twice, or a row that has not the columns of its table')
        lines += ['\t'.join(cell(v) for v in row) for row in rows]
        with open(os.path.join(folder, f'{name}.idt'), 'w', encoding=f'cp{CODEPAGE}', newline='\r\n') as f:
            f.write('\n'.join(lines) + '\n')
    with open(os.path.join(folder, '_SummaryInformation.idt'), 'w', encoding=f'cp{CODEPAGE}', newline='\r\n') as f:
        f.write('PropertyId\tValue\ni2\tl255\n_SummaryInformation\tPropertyId\n' + ''.join(f'{k}\t{cell(v)}\n' for k, v in summary))
    with open(os.path.join(folder, '_ForceCodepage.idt'), 'w', encoding='ascii', newline='\r\n') as f:
        f.write(f'\n\n{CODEPAGE}\t_ForceCodepage\n')


def system_tool(name):
    """A program of Windows itself, by its full path in the system folder: never one found beside this script or in the PATH."""
    root = os.environ.get('SystemRoot', '')
    path = os.path.join(root, 'System32', *name.split('/'))
    if os.name != 'nt' or not os.path.isabs(root) or not os.path.isfile(path):
        fail(f'{name} of Windows is not on this machine: the .msi is built and read on Windows only')
    return path


def run(args, cwd=None):
    done = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if done.returncode:
        sys.stdout.write(done.stdout.decode('utf-8', 'replace')[-4000:])
        fail(f'{os.path.basename(args[0])} ended with {done.returncode}')
    return done.stdout.decode('utf-8', 'replace')


def powershell(mode, work, package):
    # « -ExecutionPolicy Bypass »: a Windows that runs no script file at all (its default on a workstation) would refuse this
    # file of the repository. The word holds for this one process, started here, and changes no setting of the machine
    return run([system_tool('WindowsPowerShell/v1.0/powershell.exe'), '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File',
                os.path.join(HERE, 'msi_pack.ps1'),
                '-Mode', mode, '-Work', os.path.abspath(work), '-Package', os.path.abspath(package)])


def package_name(lay, st):
    # « trial-only- »: the same suite under the number that follows its own (stage-next), which is no version of the suite
    return f'{"trial-only-" if st.get("trial_of") else ""}{lay["package"]}-{st["version"]}-windows.msi'


def msi(work, out):
    lay, st, tree = linux.layout(), state(work), os.path.join(work, 'tree')
    build = os.path.join(work, 'msi')
    if os.path.lexists(build):
        shutil.rmtree(build)
    for lang, langid in LANGS:
        t, summary = tables(lay, st, lang, langid)
        write_tables(os.path.join(build, 'idt', lang), t, summary)
    with open(os.path.join(build, 'languages.txt'), 'w', encoding='ascii', newline='\r\n') as f:
        f.write(''.join(f'{lang}\t{langid}\n' for lang, langid in LANGS))
    files, _folders, _dir_id, _comp_id, file_id = plan(st)
    cab = os.path.join(build, 'cab')
    os.makedirs(cab)
    # the cabinet: the files in the order of the table File, each under its identifier
    lines = ['.OPTION EXPLICIT', f'.Set CabinetNameTemplate={CABINET}', f'.Set DiskDirectoryTemplate="{cab}"', '.Set CompressionType=LZX',
             '.Set CompressionMemory=21', '.Set Cabinet=on', '.Set Compress=on', '.Set MaxDiskSize=0', '.Set MaxCabinetSize=0',
             '.Set CabinetFileCountThreshold=0', '.Set FolderFileCountThreshold=0', '.Set FolderSizeThreshold=0', '.Set UniqueFiles=on',
             f'.Set RptFileName="{os.path.join(cab, "makecab.rpt")}"', f'.Set InfFileName="{os.path.join(cab, "makecab.inf")}"']
    lines += [f'"{os.path.join(tree, *rel.split("/"))}" {file_id[rel]}' for rel in files]
    ddf = os.path.join(cab, 'suite.ddf')
    with open(ddf, 'w', encoding='mbcs', newline='\r\n') as f:
        f.write('\n'.join(lines) + '\n')
    run([system_tool('makecab.exe'), '/V1', '/F', ddf], cwd=cab)
    if not os.path.isfile(os.path.join(cab, CABINET)):
        fail('makecab wrote no cabinet')
    os.makedirs(out, exist_ok=True)
    target = os.path.join(out, package_name(lay, st))
    sys.stdout.write(powershell('pack', build, target))
    print(f'build_windows: {os.path.basename(target)}: {os.path.getsize(target)} bytes')


def read_idt(path):
    with open(path, encoding=f'cp{CODEPAGE}', newline='') as f:
        lines = f.read().split('\r\n')
    columns = lines[0].split('\t')
    return [dict(zip(columns, line.split('\t'))) for line in lines[3:] if line]


def check(work, package):
    """Reads the built .msi with the Windows Installer of the system: its tables are the closed list of this file and
    hold what was staged, no table can run a program, and the files it unpacks are the staged ones, byte for byte."""
    lay, st = linux.layout(), state(work)
    source, package = package, os.path.basename(package)      # said by its name only
    look = os.path.join(work, 'check')
    if os.path.lexists(look):
        shutil.rmtree(look)
    os.makedirs(look)
    powershell('dump', look, source)
    info = {'table': [], 'stream': [], 'storage': [], 'summary': {}}
    with open(os.path.join(look, 'dump', 'info.txt'), encoding='utf-8-sig') as f:
        for line in f.read().splitlines():
            kind, _, rest = line.partition('\t')
            if kind == 'summary':
                info['summary'][int(rest.split('\t')[0])] = rest.split('\t', 1)[1]
            else:
                info[kind].append(rest)
    if tuple(sorted(info['table'])) != TABLES:
        fail(f'{package}: its tables are not the closed list: {sorted(set(info["table"]) ^ set(TABLES))}')
    for word in ('CustomAction', 'Binary', 'Registry', 'ServiceInstall', 'ServiceControl', 'Environment', 'Class', 'Extension', 'Verb', 'IniFile'):
        if word in info['table']:
            fail(f'{package}: it has a table {word}')
    if sorted(info['storage']) != sorted(str(i) for _, i in LANGS[1:]):
        fail(f'{package}: its storages are {info["storage"]}, not the three language transforms')
    if [s for s in info['stream'] if not s.startswith('\x05')] != [CABINET]:
        fail(f'{package}: its streams are {info["stream"]!r}, not the one cabinet')
    summary = info['summary']
    if summary.get(15) != str(SUMMARY_WORDS) or summary.get(7) != 'Intel;' + ','.join(str(i) for _, i in LANGS):
        fail(f'{package}: its summary says {summary.get(15)!r} and {summary.get(7)!r}')
    if (TRIAL_ONLY.strip() in summary.get(6, '')) != bool(st.get('trial_of')):
        fail(f'{package}: its summary does not say, or says wrongly, that it is a package of the trial of the upgrade only')
    rows = {name: read_idt(os.path.join(look, 'dump', f'{name}.idt')) for name in TABLES}
    wanted, _summary = tables(lay, st, *LANGS[0])
    for name in TABLES:
        columns = wanted[name][0]
        got = sorted(tuple(row.get(c, '') for c in columns) for row in rows[name])
        if got != sorted(tuple(cell(v) for v in row) for row in wanted[name][3]):
            fail(f'{package}: the table {name} is not the one this file writes')
    for sequence in ('InstallExecuteSequence', 'InstallUISequence', 'AdminExecuteSequence', 'AdminUISequence', 'AdvtExecuteSequence'):
        own = {row['Action'] for row in rows[sequence]} & {row['Dialog'] for row in rows['Dialog']}
        if own - {'FatalError', 'UserExit', 'ExitDlg', 'WelcomeDlg', 'MaintenanceDlg', 'ProgressDlg'}:
            fail(f'{package}: {sequence} names a window that is not one of the sequence')
    for lang, langid in LANGS[1:]:
        translated = {row['Shortcut']: row['Name'].split('|')[1] for row in read_idt(os.path.join(look, 'dump', str(langid), 'Shortcut.idt'))}
        if translated != {f's_{e["id"]}': e['name'][lang] for e in lay['entries']}:
            fail(f'{package}: the language transform {langid} does not name the entries as layout.json does in {lang}')
    # the files, unpacked by Windows itself in a folder of this work (an « administrative » copy: nothing is installed or registered)
    admin = os.path.join(look, 'admin')
    run([system_tool('msiexec.exe'), '/a', os.path.abspath(source), '/qn', '/norestart', f'TARGETDIR={os.path.abspath(admin)}'])
    root = os.path.join(admin, 'Local', 'Programs', FOLDER)
    found = {rel: os.path.join(root, *rel.split('/')) for rel in stage_web.walk(root)} if os.path.isdir(root) else {}
    if sorted(found) != sorted(st['files']):
        fail(f'{package}: it unpacks {len(found)} files for {len(st["files"])} staged, e.g. {sorted(set(found) ^ set(st["files"]))[:5]}')
    for rel, path in found.items():
        with open(path, 'rb') as f:
            data = f.read()
        if [len(data), hashlib.sha256(data).hexdigest()] != st['files'][rel][:2]:
            fail(f'{package}: {rel} is not the staged file')
        if stage_web.forbidden(rel):
            fail(f'{package}: {rel} is refused by the second lock')
    with open(os.path.join(root, lay['marker']), 'rb') as f:
        if f.read() != MARKER_WORD:
            fail(f'{package}: the marker does not say windows')
    shutil.rmtree(look)
    print(f'build_windows: {package}: {len(found)} files, the staged ones and the marker, byte for byte; {len(TABLES)} tables, the ones '
          f'written here, none that runs a program; installs for one account, no administrator right; {len(lay["entries"])} Start menu entries, '
          f'named in {len(LANGS)} languages')


def main(argv):
    if argv[:1] in (['stage'], ['stage-next']) and len(argv) == 4:
        stage(argv[1], argv[2], argv[3], following=argv[0] == 'stage-next')
    elif argv[:1] == ['msi'] and len(argv) == 3:
        msi(argv[1], argv[2])
    elif argv[:1] == ['check'] and len(argv) == 3:
        check(argv[1], argv[2])
    else:
        fail('usage: stage <archive.zip> <work> <module-folder> | stage-next <archive.zip> <work> <module-folder> | msi <work> <out> | '
             'check <work> <package.msi>')


if __name__ == '__main__':
    main(sys.argv[1:])
