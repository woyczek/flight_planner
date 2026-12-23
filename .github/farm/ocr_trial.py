"""Trial of the OCR reader under a newer Python (docs/technique/BUILD_FARM.md): can the suite's own reader,
tools/proc_ocr.py, read a drawn page with the maintained `rapidocr` package and `onnxruntime`, with no network?

  python .github/farm/ocr_trial.py embed DIR       the embeddable Python of python.org (Windows), unpacked in DIR, ready for libraries
  python .github/farm/ocr_trial.py install OUT [--ocr new|old] [--target DIR]
                                                   the libraries from PyPI, wheels only first; what was installed
  python .github/farm/ocr_trial.py block           closes the network of every later Python of this interpreter
  python .github/farm/ocr_trial.py page FILE.pdf   a drawn page (an image, no text layer) with known lines
  python .github/farm/ocr_trial.py judge ROWS OUT  the lines the reader printed against the known lines

A measurement, nothing more: it changes no file of the suite and installs only on the runner. Standard library,
plus Pillow (installed by the first command) to draw the page.
"""
import hashlib
import json
import os
import subprocess
import sys
import sysconfig
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
BOUNDS = ROOT / 'tools' / 'requirements-optional.txt'
CANDIDATES = ('rapidocr==3.10.1', 'onnxruntime==1.32.0')      # « new »: in place of the « ocr » group of the bounds file (« old »: that group as it is)
# the last 3.12 that python.org publishes as binaries (8 April 2025); the MD5 is the one its release page shows: a check of the transfer, not an authentication
EMBED = {'url': 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip', 'md5': 'fe8ef205f2e9c3ba44d0cf9954e1abd3', 'pth': 'python312._pth'}
REGISTRY = 'files.pythonhosted.org'
NETLOG = 'OCR_TRIAL_NETLOG'      # the file where a refused connection is written; the network is closed only when it is set
LINES = ('LFXX RNP RWY 27L', 'IAF BALOD 4000 FT', 'D185.0 PGS 247 12.5 NM', 'MSA 2500 FT 118.705', 'N48 59.7 E002 33.1')
ENOUGH = 4      # known lines the reader must give back, letter for letter (spaces apart)

BLOCKER = '''"""Written by .github/farm/ocr_trial.py: with %(env)s set, no socket of this interpreter leaves the machine."""
import os
import socket

_LOG = os.environ.get(%(env)r)
_LOCAL = (None, '', 'localhost', '127.0.0.1', '::1')


def _refuse(what):
    with open(_LOG, 'a', encoding='utf-8') as f:
        f.write(what + '\\n')
    raise OSError('network closed by the trial: ' + what)


if _LOG:
    _getaddrinfo, _connect, _connect_ex = socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex

    def _host(address):
        return address[0] if isinstance(address, tuple) and address else None

    def getaddrinfo(host, *args, **kw):
        name = host.decode('ascii', 'replace') if isinstance(host, bytes) else host
        if name not in _LOCAL:
            _refuse(f'getaddrinfo {name}')
        return _getaddrinfo(host, *args, **kw)

    def connect(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and _host(address) not in _LOCAL:
            _refuse(f'connect {_host(address)}')
        return _connect(self, address)

    def connect_ex(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and _host(address) not in _LOCAL:
            _refuse(f'connect {_host(address)}')
        return _connect_ex(self, address)

    socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex = getaddrinfo, connect, connect_ex
''' % {'env': NETLOG}


def bounds(wanted):
    """The lines of one group of the suite's bounds file, as pip requirements (the file is the only place of the bounds)."""
    group, reqs = None, []
    for line in BOUNDS.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line.startswith('# group:'):
            group = line.split(':', 1)[1].strip()
        elif line and not line.startswith('#') and group == wanted:
            reqs.append(line)
    if not reqs:
        raise SystemExit(f'{BOUNDS.name}: no library in the « {wanted} » group')
    return reqs


def embed(folder):
    """The embeddable Python of python.org, unpacked; its ._pth file (which alone decides sys.path there) gains Lib/site-packages and « import site »,
    so that libraries put in that folder are found and its .pth files are read. Nothing else of it is changed."""
    import urllib.request
    import zipfile
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder.parent / EMBED['url'].rsplit('/', 1)[-1]
    with urllib.request.urlopen(EMBED['url'], timeout=120) as r:
        data = r.read()
    if hashlib.md5(data).hexdigest() != EMBED['md5']:
        raise SystemExit(f"{archive.name}: not the file of the release page (MD5 {hashlib.md5(data).hexdigest()})")
    archive.write_bytes(data)
    with zipfile.ZipFile(archive) as z:
        z.extractall(folder)
    (folder / 'Lib' / 'site-packages').mkdir(parents=True)
    pth = folder / EMBED['pth']
    before = pth.read_text(encoding='utf-8')
    pth.write_text(''.join(l + '\n' for l in before.splitlines() if l.strip() and not l.lstrip().startswith('#')) + 'Lib\\site-packages\nimport site\n', encoding='utf-8')
    print(f"{archive.name}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}, {len(list(folder.rglob('*')))} entries unpacked")
    print(f"{EMBED['pth']}:\n" + pth.read_text(encoding='utf-8'))


def installed_bytes(name, target=None):
    from importlib.metadata import distribution, distributions
    dist = next((d for d in distributions(path=[target]) if d.metadata['Name'] == name), None) if target else distribution(name)
    if dist is None:
        return 0
    total = 0
    for f in dist.files or []:
        try:
            total += f.locate().stat().st_size
        except OSError:
            pass
    return total


def install(out, ocr='new', target=None):
    """`target`: the folder of ANOTHER Python of the same version and system (the embeddable one has no pip): the libraries are put there, not here."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    report = out / 'pip-report.json'
    reqs = (list(CANDIDATES) if ocr == 'new' else bounds('ocr')) + bounds('pdf')
    pip = [sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--report', str(report)] + (['--target', str(target)] if target else [])
    first = subprocess.run(pip + ['--only-binary', ':all:'] + reqs, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(first.stdout[-3000:])
    strict = first.returncode == 0
    refusal = ''
    if not strict:      # the suite's installer asks for wheels only: a refusal here is a finding, and the trial goes on to see the rest
        refusal = (first.stderr or first.stdout).strip()[-1500:]
        print('wheels only: REFUSED\n' + refusal)
        second = subprocess.run(pip + reqs)
        if second.returncode:
            raise SystemExit('the libraries do not install under this Python, even with source packages')
    rows, hosts = [], set()
    for item in json.loads(report.read_text(encoding='utf-8'))['install']:
        name, version = item['metadata']['name'], item['metadata']['version']
        url = item['download_info']['url']
        hosts.add(urlparse(url).hostname)
        rows.append({'name': name, 'version': version, 'file': url.rsplit('/', 1)[-1], 'wheel': url.endswith('.whl'),
                     'sha256': item['download_info'].get('archive_info', {}).get('hashes', {}).get('sha256', ''), 'requested': bool(item.get('requested')), 'bytes': installed_bytes(name, target)})
    rows.sort(key=lambda r: r['name'].lower())
    result = {'python': sys.version.split()[0], 'platform': sysconfig.get_platform(), 'ocr': ocr, 'embedded': bool(target), 'requested': reqs, 'wheels_only': strict, 'refusal': refusal, 'hosts': sorted(hosts),
              'installed_bytes': sum(r['bytes'] for r in rows), 'libraries': rows}
    (out / 'install.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    for r in rows:
        print(f"{r['name']:28} {r['version']:14} {r['bytes'] / 1e6:7.1f} MB  {'wheel ' if r['wheel'] else 'SOURCE'} {r['file']}")
    print(f"{len(rows)} libraries, {result['installed_bytes'] / 1e6:.1f} MB installed, wheels only: {'yes' if strict else 'NO'}, hosts: {', '.join(result['hosts'])}")
    if hosts != {REGISTRY}:
        raise SystemExit(f'a library came from another host than {REGISTRY}: {sorted(hosts)}')


def block():
    """The blocker and its .pth in site-packages: every Python started from this interpreter loads it (the reader's child process too), and it
    acts only when the log variable is set. Then proves it: a child with the variable must fail to resolve a name, and say so in the log."""
    site = Path(sysconfig.get_paths()['purelib'])
    (site / 'ocr_trial_netblock.py').write_text(BLOCKER, encoding='utf-8')
    (site / 'ocr_trial_netblock.pth').write_text('import ocr_trial_netblock\n', encoding='utf-8')
    log = Path(os.environ.get('RUNNER_TEMP', '.')) / 'netblock-selftest.txt'
    log.unlink(missing_ok=True)
    probe = "import socket\ntry:\n    socket.create_connection(('pypi.org', 443), 5)\nexcept OSError as e:\n    print('refused:', e)\nelse:\n    raise SystemExit('the network is OPEN')\n"
    child = subprocess.run([sys.executable, '-I', '-c', probe], env={**os.environ, NETLOG: str(log)}, capture_output=True, text=True)
    print(child.stdout.strip(), child.stderr.strip())
    if child.returncode or not log.is_file() or 'getaddrinfo pypi.org' not in log.read_text(encoding='utf-8'):
        raise SystemExit('the network blocker does not hold: the trial would prove nothing')
    print(f'network blocker in place ({site.name}), proven on a child process')


def page(path):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new('RGB', (1654, 2339), 'white')      # A4 at 200 dpi
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=36)
    draw.rectangle((120, 160, 1534, 220 + 110 * len(LINES)), outline='black', width=3)
    for i, line in enumerate(LINES):
        draw.text((160, 200 + 110 * i), line, fill='black', font=font)
    img.save(path, 'PDF', resolution=200.0)
    print(f'{path}: one drawn page, {len(LINES)} known lines, no text layer')


def judge(rows_file, out):
    def squeeze(s):
        return ''.join(s.upper().split())
    printed = Path(rows_file).read_text(encoding='utf-8', errors='replace') if Path(rows_file).is_file() else ''      # no file: the reader did not run, and the count says so
    rows = [r.split('|', 1)[1].strip() if '|' in r else r.strip() for r in printed.splitlines() if r.strip()]
    read = [squeeze(r) for r in rows]
    found = [line for line in LINES if any(squeeze(line) in r for r in read)]
    log = Path(os.environ[NETLOG])
    attempts = sorted(set(log.read_text(encoding='utf-8').splitlines())) if log.is_file() else []
    install_json = Path(out) / 'install.json'
    inst = json.loads(install_json.read_text(encoding='utf-8')) if install_json.is_file() else {}
    result = {'python': sys.version.split()[0], 'platform': sysconfig.get_platform(), 'known_lines': len(LINES), 'found': len(found), 'missed': [l for l in LINES if l not in found], 'rows': rows,
              'network_attempts': attempts, 'wheels_only': inst.get('wheels_only'), 'installed_bytes': inst.get('installed_bytes')}
    (Path(out) / 'trial.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    ocr = ', '.join(f"`{r['name']} {r['version']}`" for r in inst.get('libraries', []) if r['name'].lower() in ('rapidocr', 'rapidocr-onnxruntime', 'rapidocr_onnxruntime', 'onnxruntime'))
    text = [f"### OCR reader trial: Python {result['python']}{' (embeddable, of python.org)' if inst.get('embedded') else ''}, {result['platform']}", '',
            f"- tools/proc_ocr.py with {ocr}: **{len(found)} of {len(LINES)}** known lines read back",
            f"- network attempts while reading (network closed): **{len(attempts)}**" + (' — ' + ', '.join(attempts) if attempts else ''),
            f"- installed with wheels only (as the suite's installer asks): **{'yes' if inst.get('wheels_only') else 'NO'}**",
            f"- {len(inst.get('libraries', []))} libraries, {inst.get('installed_bytes', 0) / 1e6:.1f} MB installed, from {', '.join(inst.get('hosts', []))}", '', '```'] + rows + ['```', '']
    print('\n'.join(text))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write('\n'.join(text) + '\n')
    if len(found) < ENOUGH:
        raise SystemExit(f'the reader gave back {len(found)} known lines of {len(LINES)} (at least {ENOUGH} asked)')
    if attempts:
        raise SystemExit('the reader tried to reach the network: ' + ', '.join(attempts))


def main(argv):
    commands = {'embed': (embed, 1), 'install': (install, 1), 'block': (block, 0), 'page': (page, 1), 'judge': (judge, 2)}
    options = {}
    for flag in ('--ocr', '--target'):      # of « install » only
        if flag in argv[1:-1]:
            i = argv.index(flag)
            options[flag[2:]] = argv[i + 1]
            argv = argv[:i] + argv[i + 2:]
    if not argv or argv[0] not in commands or len(argv) - 1 != commands[argv[0]][1] or (options and argv[0] != 'install') or options.get('ocr', 'new') not in ('new', 'old'):
        raise SystemExit(__doc__)
    commands[argv[0]][0](*argv[1:], **options)


if __name__ == '__main__':
    main(sys.argv[1:])
