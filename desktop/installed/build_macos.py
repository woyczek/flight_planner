#!/usr/bin/env python3
"""macOS installer of the installed suite (docs/technique/BUILD_FARM.md, section 14): one .pkg that puts the delivery
archive in a folder of Applications, with one small application per line of layout.json.

    python desktop/installed/build_macos.py stage <archive.zip> <work>   # the tree the installer carries (any system)
    python desktop/installed/build_macos.py pkg <work> <out>             # macOS: pkgbuild and productbuild of the system
    python desktop/installed/build_macos.py check <work> <package.pkg>   # macOS: reads the built .pkg again, unpacks it, compares
    python desktop/installed/build_macos.py compare <files.json> <place>   # any system: the folder of the suite under <place> against the list

What the .pkg holds: under « /Applications/SOG Suite », the folder « suite » (the delivery archive as
tools/publish_dist.py builds it, entry for entry, and the marker that tells the launcher it runs installed, « macos »)
and three applications written here. Each application is a folder with a description and two scripts of two lines:
it opens a window of Terminal that starts the launcher of the folder « suite » with the page of that entry.

What it does not hold, and does not do: any data, any secret, ANY PYTHON (three pages guide the pilot: what is
installed, how to get Python, how to remove); ANY SCRIPT (no preinstall, no postinstall, and no script of the
installer's own pages either: « check » refuses a package that has one); NO COMPILED MODULE of the route engine (the
Linux packages and the Windows installer lay one; on macOS the route engine stays in Python); it is not signed and not
notarised, and nothing here removes or works around the quarantine of macOS.

Standard library only. The second lock of the shells is applied to every carried path (stage_web.forbidden).
"""
import hashlib
import html
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import build_linux as linux        # noqa: E402  (layout.json and its checks)
import build_windows as windows    # noqa: E402  (the archive unpacked and read, the texts, the numbers of a version)
import stage_web                   # noqa: E402

MARKER_WORD = b'macos\n'                                   # tools/state_roots.py: one word of its closed list
FOLDER = 'SOG Suite'                                       # under /Applications
PLACE = '/Applications'
SUITE = 'suite'                                            # the archive, inside the folder
IDENTIFIER = 'org.sogvirtual.sog-suite'                 # the name macOS knows the package by; each application adds its id
COMPONENT = 'sog-suite.pkg'
LANGS = ('en', 'fr', 'de', 'es')                           # the first one is what a system without the three others shows
PAGES = ('welcome', 'python', 'conclusion')
ARG = re.compile(r'[0-9A-Za-z._/?=\-]{1,80}')              # what an entry may pass: nothing a shell reads as its own
SCRIPT_WORDS = (b'<script', b'installation-check', b'volume-check', b'<scripts', b'preinstall', b'postinstall')


def fail(message):
    print(f'build_macos: {message}', file=sys.stderr)
    sys.exit(1)


def app_folder(entry):
    return f'{entry["name"]["en"]}.app'


def start_command(entry):
    """What the window of Terminal runs: the launcher of the installed suite, with the page of the entry."""
    command = ' '.join([f'"{PLACE}/{FOLDER}/{SUITE}/lancer.command"'] + [f'"{a}"' for a in entry['args']])
    return f'#!/bin/sh\n# {entry["name"]["en"]}: the launcher of the installed suite, in this window; closing it stops the suite.\nexec /bin/sh {command}\n'


def opener(entry):
    """The program of the application: it opens the window of Terminal, and ends."""
    return ('#!/bin/sh\n# Opens a window of Terminal on the script beside it (Contents/Resources/start.command).\n'
            'exec /usr/bin/open -a Terminal "$(/usr/bin/dirname "$0")/../Resources/start.command"\n')


def app_files(entry, st):
    """{ path inside the application: (bytes, executable) }"""
    info = {'CFBundleDevelopmentRegion': 'en', 'CFBundleExecutable': f'sog-{entry["id"]}', 'CFBundleIdentifier': f'{IDENTIFIER}.{entry["id"]}',
            'CFBundleInfoDictionaryVersion': '6.0', 'CFBundleName': entry['name']['en'], 'CFBundleDisplayName': entry['name']['en'],
            'CFBundlePackageType': 'APPL', 'CFBundleShortVersionString': st['version'].split('-')[0], 'CFBundleVersion': st['product_version'],
            'LSHasLocalizedDisplayName': True, 'LSMinimumSystemVersion': '11.0', 'NSHumanReadableCopyright': entry['comment']['en']}
    files = {'Contents/Info.plist': (plistlib.dumps(info, fmt=plistlib.FMT_XML, sort_keys=True), False),
             f'Contents/MacOS/sog-{entry["id"]}': (opener(entry).encode('ascii'), True),
             'Contents/Resources/start.command': (start_command(entry).encode('ascii'), True)}
    for lang in LANGS:
        name = windows.french(entry['name'][lang], '\u202f') if lang == 'fr' else entry['name'][lang]
        text = f'"CFBundleDisplayName" = "{name}";\n"CFBundleName" = "{name}";\n'
        files[f'Contents/Resources/{lang}.lproj/InfoPlist.strings'] = (text.encode('utf-16'), False)
    return files


def stage(archive, work):
    lay = linux.layout()
    windows.texts('macos')
    if os.path.lexists(work) and (not os.path.isdir(work) or os.listdir(work)):
        fail(f'{work} exists and is not an empty folder')
    tree = os.path.join(work, 'tree')
    suite = os.path.join(tree, FOLDER, SUITE)
    listed = windows.unpack(archive, suite, fail)
    facts, names = windows.read_archive_facts(suite, listed, ('lancer.command', 'lancer.sh', 'tools/find_python.sh'), fail)
    linux.check_names(lay, names)
    if lay['marker'] in listed:
        fail(f'the archive already holds {lay["marker"]}: the marker of an installed suite is never in the archive')
    # NO compiled module in this installer (decision of 25 December 2026, confirmed on 31 December: on macOS the route
    # engine stays in Python): nothing is laid here, and an archive that carries one is refused
    if any(rel.startswith('tools/route_core/shipped/') for rel in listed):
        fail('the archive holds tools/route_core/shipped: the macOS installer carries no compiled module')
    if not listed['lancer.command'][2]:
        fail('lancer.command of the archive is not executable')
    carried = len(listed)
    st = dict(facts, product_version=windows.product_version(facts['version']))
    files = {f'{FOLDER}/{SUITE}/{rel}': value for rel, value in listed.items()}

    def put(rel, data, executable):
        target = os.path.join(tree, *rel.split('/'))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as f:
            f.write(data)
        files[rel] = [len(data), hashlib.sha256(data).hexdigest(), executable]

    put(f'{FOLDER}/{SUITE}/{lay["marker"]}', MARKER_WORD, False)
    for entry in lay['entries']:
        if not all(ARG.fullmatch(a) for a in entry['args']) or not re.fullmatch(r'[A-Za-z ]{3,40}', entry['name']['en']):
            fail(f'layout.json: the entry {entry["id"]} has an argument or an English name a script of two lines must not carry')
        for rel, (data, executable) in app_files(entry, st).items():
            put(f'{FOLDER}/{app_folder(entry)}/{rel}', data, executable)
    stage_web.walk(tree)        # refuses a symbolic link
    for base, dirs, names_ in os.walk(tree):
        for name in dirs:
            os.chmod(os.path.join(base, name), 0o755)
        for name in names_:
            path = os.path.join(base, name)
            rel = os.path.relpath(path, tree).replace(os.sep, '/')
            os.chmod(path, 0o755 if files[rel][2] else 0o644)
        for name in dirs + names_:
            os.utime(os.path.join(base, name), (facts['epoch'], facts['epoch']))
    record = dict(st, carried=carried, bytes=sum(v[0] for v in files.values()), files={rel: files[rel] for rel in sorted(files)})
    with open(os.path.join(work, 'stage.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(record, f, indent=1)
    print(f'build_macos: staged {carried} files of the archive and {len(files) - carried} written here (the marker, {len(lay["entries"])} applications), '
          f'version {record["version"]} (for macOS: {record["product_version"]}), commit {record["commit"]}, Python 3.{record["floor"]} to '
          f'3.{record["ceiling"]}')


def state(work):
    with open(os.path.join(work, 'stage.json'), encoding='utf-8') as f:
        return json.load(f)


def page(lay, st, key, lang):
    """One page of the installer, as a small HTML file: the text of installer_texts.json, its paragraphs, nothing else."""
    text = windows.texts('macos')[key][lang].format(version=st['version'], commit=st['commit'], floor=st['floor'], ceiling=st['ceiling'], folder=FOLDER,
                                                    identifier=IDENTIFIER, **{e['id']: e['name'][lang] for e in lay['entries']})
    text = windows.french(text, '\u202f') if lang == 'fr' else text
    body = ''.join(f'<p>{html.escape(part).replace(chr(10), "<br>")}</p>\n' for part in text.split('\n\n'))
    return (f'<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"></head>\n'
            f'<body style="font-family: -apple-system, sans-serif; font-size: 13px;">\n{body}</body></html>\n').encode('utf-8')


def distribution(lay, st):
    """What the installer shows and installs: three pages, one package, no choice to make, and no script."""
    title = html.escape(windows.texts('macos')['title']['en'].format(version=st['version']))
    return f'''<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="2">
    <title>{title}</title>
    <welcome file="welcome.html" mime-type="text/html"/>
    <readme file="python.html" mime-type="text/html"/>
    <conclusion file="conclusion.html" mime-type="text/html"/>
    <options customize="never" require-scripts="false" hostArchitectures="arm64,x86_64"/>
    <domains enable_anywhere="false" enable_currentUserHome="false" enable_localSystem="true"/>
    <choices-outline>
        <line choice="suite"/>
    </choices-outline>
    <choice id="suite" visible="false">
        <pkg-ref id="{IDENTIFIER}"/>
    </choice>
    <pkg-ref id="{IDENTIFIER}" version="{st["product_version"]}" onConclusion="none">{COMPONENT}</pkg-ref>
</installer-gui-script>
'''.encode('utf-8')


def run(args, cwd=None):
    done = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if done.returncode:
        sys.stdout.write(done.stdout.decode('utf-8', 'replace')[-4000:])
        fail(f'{os.path.basename(args[0])} ended with {done.returncode}')
    return done.stdout.decode('utf-8', 'replace')


# where macOS keeps each one (« pkgutil » is not beside the others: run 52490322024)
SYSTEM_TOOLS = {'pkgbuild': '/usr/bin/pkgbuild', 'productbuild': '/usr/bin/productbuild', 'lsbom': '/usr/bin/lsbom', 'pkgutil': '/usr/sbin/pkgutil'}


def system_tool(name):
    """A program of macOS itself, by its full path: never one found in the PATH."""
    path = SYSTEM_TOOLS[name]
    if sys.platform != 'darwin' or not os.path.isfile(path):
        fail(f'{path} is not on this machine: the .pkg is built and read on macOS only')
    return path


def package_name(lay, st):
    return f'{lay["package"]}-{st["version"]}-macos.pkg'


def pkg(work, out):
    lay, st, tree = linux.layout(), state(work), os.path.join(work, 'tree')
    build = os.path.join(work, 'pkg')
    if os.path.lexists(build):
        shutil.rmtree(build)
    os.makedirs(os.path.join(build, 'resources'))
    for lang in LANGS:
        os.mkdir(os.path.join(build, 'resources', f'{lang}.lproj'))
        for key in PAGES:
            with open(os.path.join(build, 'resources', f'{lang}.lproj', f'{key}.html'), 'wb') as f:
                f.write(page(lay, st, key, lang))
    # the three applications stay where the package puts them: macOS must not look for a copy elsewhere and update that one
    bundles = [{'RootRelativeBundlePath': f'{FOLDER}/{app_folder(entry)}', 'BundleIsRelocatable': False, 'BundleIsVersionChecked': False,
                'BundleHasStrictIdentifier': False, 'BundleOverwriteAction': 'upgrade'} for entry in lay['entries']]
    with open(os.path.join(build, 'components.plist'), 'wb') as f:
        plistlib.dump(bundles, f)
    with open(os.path.join(build, 'distribution.xml'), 'wb') as f:
        f.write(distribution(lay, st))
    # no « --scripts »: the package has none. « recommended »: everything belongs to root
    run([system_tool('pkgbuild'), '--root', tree, '--install-location', PLACE, '--identifier', IDENTIFIER, '--version', st['product_version'],
         '--ownership', 'recommended', '--component-plist', os.path.join(build, 'components.plist'), os.path.join(build, COMPONENT)])
    os.makedirs(out, exist_ok=True)
    target = os.path.join(out, package_name(lay, st))
    run([system_tool('productbuild'), '--distribution', os.path.join(build, 'distribution.xml'), '--resources', os.path.join(build, 'resources'),
         '--package-path', build, target])
    print(f'build_macos: {os.path.basename(target)}: {os.path.getsize(target)} bytes')


def compare(listed, place, what):
    """The files of the folder of the suite under <place> against the list { path: [size, sha256, executable] }: the
    same paths, the same bytes, the same right to run, and nothing others than the owner can write."""
    root = os.path.join(place, FOLDER)
    found = {f'{FOLDER}/{rel}': os.path.join(root, *rel.split('/')) for rel in stage_web.walk(root)} if os.path.isdir(root) else {}
    if sorted(found) != sorted(listed):
        fail(f'{what}: {len(found)} files for {len(listed)} listed, e.g. {sorted(set(found) ^ set(listed))[:5]}')
    for rel, path in found.items():
        with open(path, 'rb') as f:
            data = f.read()
        if [len(data), hashlib.sha256(data).hexdigest()] != listed[rel][:2]:
            fail(f'{what}: {rel} is not the listed file')
        mode = os.stat(path).st_mode
        if os.name == 'posix' and (bool(mode & 0o111) != listed[rel][2] or mode & 0o022):
            fail(f'{what}: {rel} has not the rights of the list, or can be written by others than its owner')
    return len(found)


def script_named(said, info):
    """What in the two descriptions of a package (Distribution, PackageInfo) names a script, or None. A script of a
    package is an element of PackageInfo (scripts, preinstall, postinstall) or a program of the Distribution; the
    attribute « postinstall-action » is none of them: pkgbuild writes there what macOS does once the files are put
    (nothing, a logout, a restart), and only « none » is accepted. Every other use of the words is refused."""
    try:
        root = ElementTree.fromstring(info)
    except ElementTree.ParseError:
        return 'its PackageInfo cannot be read'
    if any(e.tag.rsplit('}', 1)[-1].lower() in ('scripts', 'preinstall', 'postinstall') for e in root.iter()):
        return 'its PackageInfo has an element for a script'
    if any(e.get('postinstall-action', 'none') != 'none' for e in root.iter()):
        return 'its PackageInfo asks for an action after the installation'
    plain = re.sub(rb'postinstall-action\s*=\s*"none"', b'', info.lower())
    for what, text in (('Distribution', said.lower()), ('PackageInfo', plain)):
        for word in SCRIPT_WORDS:
            at = text.find(word)
            if at >= 0:
                near = re.sub(r'[^\x20-\x7e]', '?', text[max(0, at - 40):at + len(word) + 40].decode('latin-1'))
                return f'its {what} names {word.decode()} (« {near} »)'
    return None


def check(work, package):
    """Reads the built .pkg with the tools of macOS: no script anywhere, the pages and the package of this file, the
    files it unpacks are the staged ones, byte for byte, all owned by root."""
    lay, st = linux.layout(), state(work)
    source, package = package, os.path.basename(package)
    look = os.path.join(work, 'check')
    if os.path.lexists(look):
        shutil.rmtree(look)
    run([system_tool('pkgutil'), '--expand-full', os.path.abspath(source), look])
    top = sorted(os.listdir(look))
    if top != sorted(['Distribution', 'Resources', COMPONENT]):
        fail(f'{package}: it holds {top}')
    with open(os.path.join(look, 'Distribution'), 'rb') as f:
        said = f.read()
    part = sorted(os.listdir(os.path.join(look, COMPONENT)))
    if 'Scripts' in part or not set(part) <= {'Bom', 'PackageInfo', 'Payload'}:
        fail(f'{package}: its part holds {part}: a script, or a file that is not expected')
    with open(os.path.join(look, COMPONENT, 'PackageInfo'), 'rb') as f:
        info = f.read()
    found = script_named(said, info)
    if found:
        fail(f'{package}: {found}: a script runs at installation')
    if f'identifier="{IDENTIFIER}"'.encode() not in info or f'install-location="{PLACE}"'.encode() not in info or b'auth="root"' not in info:
        fail(f'{package}: its part does not say the identifier, the place and the owner of this file')
    for lang in LANGS:
        for key in PAGES:
            with open(os.path.join(look, 'Resources', f'{lang}.lproj', f'{key}.html'), 'rb') as f:
                if f.read() != page(lay, st, key, lang):
                    fail(f'{package}: the page {key} in {lang} is not the one of this file')
    count = compare(st['files'], os.path.join(look, COMPONENT, 'Payload'), package)
    for rel in st['files']:
        inside = rel[len(f'{FOLDER}/{SUITE}/'):] if rel.startswith(f'{FOLDER}/{SUITE}/') else ''
        if inside and stage_web.forbidden(inside):
            fail(f'{package}: {rel} is refused by the second lock')
    # the owners, as the list of the package says them (the unpacked copy belongs to whoever unpacked it): one line
    # per path, its name, its user and its group. Root, and the group of root or the one of the administrators
    owners = set()
    for line in run([system_tool('lsbom'), '-p', 'fug', os.path.join(look, COMPONENT, 'Bom')]).splitlines():
        if line.strip():
            owners.add(tuple(line.split('\t')[-2:]))
    if not owners or not owners <= {('0', '0'), ('0', '80')}:
        fail(f'{package}: its files are not all owned by root: {sorted(owners)[:5]}')
    # what macOS itself says of the signature: none is expected, and none is made here
    signed = subprocess.run([system_tool('pkgutil'), '--check-signature', os.path.abspath(source)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    status = next((line.strip() for line in signed.stdout.decode('utf-8', 'replace').splitlines() if 'Status:' in line), 'no status read')[:80]
    shutil.rmtree(look)
    print(f'build_macos: {package}: {count} files, the staged ones, byte for byte, owned by root; no script of the package or of its pages; '
          f'{len(PAGES)} pages in {len(LANGS)} languages; {len(lay["entries"])} applications; pkgutil says of its signature: {status}')


def main(argv):
    if argv[:1] == ['stage'] and len(argv) == 3:
        stage(argv[1], argv[2])
    elif argv[:1] == ['pkg'] and len(argv) == 3:
        pkg(argv[1], argv[2])
    elif argv[:1] == ['check'] and len(argv) == 3:
        check(argv[1], argv[2])
    elif argv[:1] == ['compare'] and len(argv) == 3:
        with open(argv[1], encoding='utf-8') as f:
            listed = json.load(f)['files']
        print(f'build_macos: {compare(listed, argv[2], f"{argv[2]}/{FOLDER}")} files, the listed ones, byte for byte')
    else:
        fail('usage: stage <archive.zip> <work> | pkg <work> <out> | check <work> <package.pkg> | compare <files.json> <place>')


if __name__ == '__main__':
    main(sys.argv[1:])
