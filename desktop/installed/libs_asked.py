"""The trial of the optional libraries on an INSTALLED suite, the part that is the same on every system: what the
script of the suite (installer_bibliotheques.sh / .command / .cmd, tools/install_libs.py) answers when it is asked
what it would do (« --dry-run --lang en »: it prints its Python and the pip command, and runs nothing).

    python libs_asked.py python <what the script printed>
        the Python the script names, one line; nothing and 1 when it names none
    <that Python> -P libs_asked.py facts           (or « -P - facts » with this file on its standard input)
        run BY the Python of the suite, AS the pilot: is it marked « managed by another tool » (the file
        EXTERNALLY-MANAGED next to its standard library, PEP 668: what the script itself reads), does it have
        pip (asked the way the script asks: « -P -m pip »), and the folder of its libraries for the account
    python libs_asked.py target <what the script printed>
        the folder after « --target » in the first command, one line; an empty line when the command says « --user »
    python libs_asked.py judge <what the script printed> <the facts> <installation folder> <folder of the state>
        0 when the libraries would go OUT of the installation folder: with a managed Python, in the state of the
        account (<state>/launcher/pylibs/py<number>); otherwise in the folder of that Python for the account.
        Also judged: prebuilt wheels only (« --only-binary :all: ») and the one index (« --index-url » of PyPI).

Nothing is installed, no network is used, nothing is written. Every text that comes from the suite or from the
machine is printed cut, printable signs only, behind fixed words: none of it can start a line of the log of a job.
Standard library only."""
import os
import re
import subprocess
import sys
import sysconfig

NAMED = re.compile(r'^Python: (.{1,400}) \(version ([0-9]{1,3}(?:\.[0-9]{1,3}){1,2})\)$')
DRY = 'Dry run: this is the command, nothing is run:'
INDEX = 'https://pypi.org/simple'
TOKEN = re.compile(r'"([^"]*)"|(\S+)')
FACTS = {'marker': ('yes', 'no'), 'pip': ('present', 'ABSENT')}


def clean(value, most=300):
    return ''.join(ch for ch in str(value) if ch.isprintable())[:most]


def lines_of(path):
    with open(path, 'rb') as f:
        return f.read(262144).decode('utf-8-sig', 'replace').splitlines()      # a file of Windows may begin with the mark of UTF-8


def named(lines):
    """(path, version) of the Python the script says it runs under: its first line of that shape."""
    for line in lines:
        m = NAMED.match(line.strip())
        if m:
            return m.group(1), m.group(2)
    return None


def commands(lines):
    """Each command the script printed: the line after its sentence, cut in words the way the script joined them
    (a word with a space, « < » or « > » is between double quotes; nothing else is quoted)."""
    out = []
    for i, line in enumerate(lines[:-1]):
        if line.strip() == DRY:
            out.append([a or b for a, b in TOKEN.findall(lines[i + 1].strip())])
    return out


def after(words, flag):
    return words[words.index(flag) + 1] if flag in words[:-1] else None


def inside(path, folder):
    """True when path is folder or under it, by the names only (nothing is opened, no link is followed)."""
    a, b = (os.path.normcase(os.path.abspath(p)) for p in (path, folder))
    try:
        return os.path.commonpath([a, b]) == b
    except ValueError:      # two drives of Windows
        return False


def facts():
    marked = os.path.exists(os.path.join(sysconfig.get_path('stdlib'), 'EXTERNALLY-MANAGED'))
    try:
        pip = subprocess.run([sys.executable, '-P', '-m', 'pip', '--version'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120).returncode == 0
    except (OSError, subprocess.SubprocessError):
        pip = False
    import site
    print('marker: ' + ('yes' if marked else 'no'))
    print('pip: ' + ('present' if pip else 'ABSENT'))
    print('user-site: ' + clean(site.getusersitepackages(), 400))
    return 0


def read_facts(path):
    """{ marker, pip, user-site } from what « facts » printed; None when a line is missing or says something else."""
    got = {}
    for line in lines_of(path):
        key, sep, value = line.strip().partition(': ')
        if sep and key in ('marker', 'pip', 'user-site') and key not in got:
            got[key] = value
    if any(got.get(k) not in allowed for k, allowed in FACTS.items()) or not got.get('user-site'):
        return None
    return got


def judge(printed, facts_path, suite, state):
    lines = lines_of(printed)
    who = named(lines)
    got = read_facts(facts_path)
    cmds = commands(lines)
    bad = []
    if who is None:
        bad.append('the script of the libraries did not name the Python it takes')
    if got is None:
        bad.append('the Python of the suite did not say its three facts (marker, pip, folder of the account)')
    if not cmds:
        bad.append('the script of the libraries, asked what it would do, printed no command')
    if bad:
        for b in bad:
            print('::error::' + b)
        return 1
    py, version = who
    managed = got['marker'] == 'yes'
    print(f"the Python the suite takes: {clean(py)} (version {version}); marked « managed by another tool » (a file EXTERNALLY-MANAGED next to its standard library, PEP 668): {got['marker']}; pip for that Python: {got['pip']}")
    where = ''
    for n, cmd in enumerate(cmds, 1):
        print(f'  command {n}: ' + clean(' '.join(cmd), 600))
        if os.path.normcase(cmd[0]) != os.path.normcase(py) or cmd[1:5][-3:] != ['-m', 'pip', 'install']:
            bad.append(f'command {n} is not « -m pip install » of the Python the script names')
        if after(cmd, '--only-binary') != ':all:':
            bad.append(f'command {n} does not ask prebuilt wheels only (« --only-binary :all: »)')
        if after(cmd, '--index-url') != INDEX:
            bad.append(f'command {n} does not name the one index, {INDEX}')
        target = after(cmd, '--target')
        if managed:
            under = os.path.join(state, 'launcher', 'pylibs')
            ok = (target is not None and '--user' not in cmd and inside(target, under) and not inside(target, suite)
                  and re.fullmatch(r'py[0-9]{2,4}', os.path.basename(os.path.normpath(target))) is not None
                  and os.path.normcase(os.path.dirname(os.path.abspath(target))) == os.path.normcase(os.path.abspath(under)))
            if not ok:
                bad.append(f'command {n}: with a Python managed by another tool, the libraries would not go in the state of the account (launcher/pylibs/py<number>)')
            where = where or f'the state of the account, {clean(target)} (« --target »)'
        else:
            if target is not None or '--user' not in cmd:
                bad.append(f'command {n}: with a Python that is not managed by another tool, the command is not « --user »')
            if inside(got['user-site'], suite):
                bad.append(f'command {n}: the folder of that Python for the account is in the installed suite')
            where = where or f"the folder of that Python for the account, {clean(got['user-site'])} (« --user »: the « --target » case is NOT played on this system)"
    for b in bad:
        print('::error::' + b)
    if bad:
        return 1
    print(f"verdict: asked what it would do, the script of the libraries takes {clean(py)} {version} (managed by another tool: {got['marker']}; pip: {got['pip']}), asks prebuilt wheels of the one index, and would put the libraries in {where}: nothing in the installed suite")
    return 0


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')      # a console that cannot write a sign writes « ? », and the verdict is still said
    if len(argv) == 2 and argv[0] == 'python':
        who = named(lines_of(argv[1]))
        if who is None:
            return 1
        print(who[0])
        return 0
    if argv == ['facts']:
        return facts()
    if len(argv) == 2 and argv[0] == 'target':
        cmds = commands(lines_of(argv[1]))
        print((after(cmds[0], '--target') or '') if cmds else '')
        return 0 if cmds else 1
    if len(argv) == 5 and argv[0] == 'judge':
        return judge(*argv[1:])
    print('usage: libs_asked.py python <printed> | facts | target <printed> | judge <printed> <facts> <installation folder> <state folder>')
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
