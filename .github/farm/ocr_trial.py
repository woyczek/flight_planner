"""Trial of the OCR reader under a newer Python (docs/technique/BUILD_FARM.md): can the suite's own reader,
tools/proc_ocr.py, read a drawn page with the maintained `rapidocr` package and `onnxruntime`, with no network?

  python .github/farm/ocr_trial.py install OUT     the libraries from PyPI, wheels only first; what was installed
  python .github/farm/ocr_trial.py block           closes the network of every later Python of this interpreter
  python .github/farm/ocr_trial.py page FILE.pdf   a drawn page (an image, no text layer) with known lines
  python .github/farm/ocr_trial.py judge ROWS OUT  the lines the reader printed against the known lines

A measurement, nothing more: it changes no file of the suite and installs only on the runner. Standard library,
plus Pillow (installed by the first command) to draw the page.
"""
import json
import os
import subprocess
import sys
import sysconfig
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
BOUNDS = ROOT / 'tools' / 'requirements-optional.txt'
CANDIDATES = ('rapidocr==3.10.1', 'onnxruntime==1.32.0')      # in place of the « ocr » group of the bounds file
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


def pdf_group():
    """The lines of the « pdf » group of the suite's bounds file, as pip requirements (the file is the only place of the bounds)."""
    group, reqs = None, []
    for line in BOUNDS.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line.startswith('# group:'):
            group = line.split(':', 1)[1].strip()
        elif line and not line.startswith('#') and group == 'pdf':
            reqs.append(line)
    if not reqs:
        raise SystemExit(f'{BOUNDS.name}: no library in the « pdf » group')
    return reqs


def installed_bytes(name):
    from importlib.metadata import distribution
    total = 0
    for f in distribution(name).files or []:
        try:
            total += f.locate().stat().st_size
        except OSError:
            pass
    return total


def install(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    report = out / 'pip-report.json'
    reqs = list(CANDIDATES) + pdf_group()
    pip = [sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--report', str(report)]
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
                     'sha256': item['download_info'].get('archive_info', {}).get('hashes', {}).get('sha256', ''), 'requested': bool(item.get('requested')), 'bytes': installed_bytes(name)})
    rows.sort(key=lambda r: r['name'].lower())
    result = {'python': sys.version.split()[0], 'platform': sysconfig.get_platform(), 'requested': reqs, 'wheels_only': strict, 'refusal': refusal, 'hosts': sorted(hosts),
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
    text = [f"### OCR reader trial: Python {result['python']}, {result['platform']}", '',
            f"- tools/proc_ocr.py with `{CANDIDATES[0]}` and `{CANDIDATES[1]}`: **{len(found)} of {len(LINES)}** known lines read back",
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
    commands = {'install': (install, 1), 'block': (block, 0), 'page': (page, 1), 'judge': (judge, 2)}
    if not argv or argv[0] not in commands or len(argv) - 1 != commands[argv[0]][1]:
        raise SystemExit(__doc__)
    commands[argv[0]][0](*argv[1:])


if __name__ == '__main__':
    main(sys.argv[1:])
