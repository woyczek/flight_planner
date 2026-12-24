"""Trial of the build farm: optical reading by one Rust program, beside the two Python engines. Nothing here is delivered.

  python ocr_rust_trial.py page OUT          OUT/page.pdf (an INVENTED procedure table, drawn here, no text layer) and OUT/expected.json
  python ocr_rust_trial.py render OUT        OUT/page.rgb (raw pixels rendered by pypdfium2) and OUT/page.json (its size)
  python ocr_rust_trial.py models WHEEL OUT  the three models of the rapidocr wheel, by their exact names and nothing else of it; OUT/models.json
  python ocr_rust_trial.py config            what the installed rapidocr says of its own settings (for the log: parameters are read, not remembered)
  python ocr_rust_trial.py lock CARGO_LOCK   refuses a lock file that names a crate able to reach a network
  python ocr_rust_trial.py imports EXE OUT   what the compiled program imports from the system; refuses anything of the network; OUT/imports.json
  python ocr_rust_trial.py read ENGINE OUT   ENGINE: old | new (the Python engine of this interpreter) or rust (--exe PATH [--no-network]); OUT/rows-ENGINE.json
                                             --no-network (Linux): the program alone is started in a network namespace of its own, with no interface,
                                             and as the user of the job, not as root
                                             --threads N | all, --bands N: one more reading of the same page by the Rust program,
                                             on several threads (all: as many as the machine has), the detector in N bands;
                                             written beside the first as OUT/rows-rust-tNbN.json
  python ocr_rust_trial.py judge OUT         the three readings against the known cells, WITH their spaces; OUT/summary.md

The page is invented: an aerodrome, fixes and values that do not exist. The same rendered pixels go to the three engines.
What counts is what the readers of procedure tables need: each cell given back letter for letter WITH its spaces.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

DPI = 200
SIZE = (1654, 2339)      # A4 at 200 dpi
TITLE = ('LFXX RNP RWY 27L', 'INVENTED PAGE FOR A TRIAL')
HEADER = ('SEQ', 'PATH', 'WAYPOINT', 'COURSE', 'DIST', 'ALTITUDE', 'SPEED')
ROWS = (
    ('010', 'IF', 'BALOD', '', '', 'AT 6000 FT', 'MAX 250 KT'),
    ('020', 'TF', 'NIRMO', '247 T', '12.5 NM', 'ABOVE 4000 FT', 'MAX 220 KT'),
    ('030', 'TF', 'XL 401', '251 T', '8.0 NM', 'AT 3000 FT', 'MAX 210 KT'),
    ('040', 'CF', 'FI 27L', '270 T', '5.2 NM', 'ABOVE 2500 FT', 'MAX 180 KT'),
    ('050', 'TF', 'RW 27L', '270 T', '6.3 NM', 'AT 441 FT', ''),
)
COLUMNS = (110, 130, 250, 190, 190, 300, 250)      # widths of the seven columns, in pixels
NOTES = ('IAF BALOD 4000 FT', 'D185.0 PGS 247 12.5 NM', 'MSA 2500 FT 118.705', 'N48 59.7 E002 33.1')      # the free lines of the trial of 23 December
MODELS = {'det': 'rapidocr/models/PP-OCRv6_det_small.onnx', 'cls': 'rapidocr/models/ch_ppocr_mobile_v2.0_cls_mobile.onnx',
          'rec': 'rapidocr/models/PP-OCRv6_rec_small.onnx'}      # the exact members of the wheel: those rapidocr 3.10.1 used on 23 December
MAX_MODEL = 64 * 1024 * 1024
MAX_WHEEL = 128 * 1024 * 1024
MAX_LINES, MAX_TEXT = 2000, 400      # the bounds the Rust program gives itself: its output is checked against them before it is used
# crates that can reach a network: none may be in the lock file of the program (the list of the security review, and their usual companions)
NETWORK_CRATES = ('reqwest', 'ureq', 'hyper', 'hyper-util', 'h2', 'h3', 'curl', 'curl-sys', 'native-tls', 'rustls', 'openssl', 'openssl-sys', 'tokio', 'socket2', 'mio', 'isahc', 'attohttpc',
                  'minreq', 'surf', 'tungstenite', 'quinn', 'trust-dns-resolver', 'hickory-resolver', 'async-std', 'smol', 'async-io', 'schannel', 'security-framework', 'webpki-roots')
NETWORK_DLLS = ('ws2_32.dll', 'winhttp.dll', 'wininet.dll', 'mswsock.dll')
NETWORK_SYMBOLS = ('socket', 'connect', 'getaddrinfo', 'gethostbyname', 'sendto', 'recvfrom', 'bind', 'listen', 'accept', 'accept4')


def expected():
    cells = list(TITLE) + list(HEADER) + [c for row in ROWS for c in row if c] + list(NOTES)
    return [{'text': c, 'spaces': ' ' in c} for c in cells]


def page(out):
    from PIL import Image, ImageDraw, ImageFont
    out.mkdir(parents=True, exist_ok=True)
    img = Image.new('RGB', SIZE, 'white')
    draw = ImageDraw.Draw(img)
    big, font = ImageFont.load_default(size=40), ImageFont.load_default(size=30)
    draw.text((120, 130), TITLE[0], fill='black', font=big)
    draw.text((820, 138), TITLE[1], fill='black', font=font)
    left, top, row_h = 110, 240, 78
    width = sum(COLUMNS)
    for r in range(len(ROWS) + 2):
        y = top + r * row_h
        draw.line((left, y, left + width, y), fill='black', width=3 if r in (0, 1, len(ROWS) + 1) else 1)
    x = left
    for c in range(len(COLUMNS) + 1):
        draw.line((x, top, x, top + (len(ROWS) + 1) * row_h), fill='black', width=3 if c in (0, len(COLUMNS)) else 1)
        x += COLUMNS[c] if c < len(COLUMNS) else 0
    for r, row in enumerate((HEADER,) + ROWS):
        x = left
        for c, cell in enumerate(row):
            draw.text((x + 16, top + r * row_h + 20), cell, fill='black', font=font)
            x += COLUMNS[c]
    for i, line in enumerate(NOTES):
        draw.text((160, top + (len(ROWS) + 1) * row_h + 90 + 100 * i), line, fill='black', font=font)
    img.save(out / 'page.pdf', 'PDF', resolution=float(DPI))
    (out / 'expected.json').write_text(json.dumps(expected(), indent=1) + '\n', encoding='utf-8')
    print(f"{out / 'page.pdf'}: one drawn page, {len(expected())} known cells and lines ({sum(e['spaces'] for e in expected())} with spaces), no text layer")


def render(out):
    import pypdfium2
    pdf = pypdfium2.PdfDocument(str(out / 'page.pdf'))
    image = pdf[0].render(scale=DPI / 72).to_pil().convert('RGB')
    (out / 'page.rgb').write_bytes(image.tobytes())
    (out / 'page.json').write_text(json.dumps({'width': image.width, 'height': image.height, 'dpi': DPI}) + '\n', encoding='utf-8')
    print(f'page.rgb: {image.width} x {image.height}, {image.width * image.height * 3} bytes, rendered by pypdfium2 {pypdfium2.PYPDFIUM_INFO}')


def models(wheel, out):
    """The three models, taken out of the wheel by their exact names; no other member of the wheel is read. The wheel is opened through the zip guard of the suite."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
    import zip_guard
    out.mkdir(parents=True, exist_ok=True)
    if wheel.stat().st_size > MAX_WHEEL:
        raise SystemExit(f'{wheel.name}: larger than a wheel of this library is expected to be')
    wheel_sha = hashlib.sha256(wheel.read_bytes()).hexdigest()
    print(f'{wheel.name}: {wheel.stat().st_size} bytes, SHA-256 {wheel_sha} (FIRST TAKE: to compare with the value PyPI gives, then to pin)')
    found = {}
    with zip_guard.open_zip(str(wheel)) as z:
        for kind, member in MODELS.items():
            try:
                info = z.getinfo(member)
            except KeyError:
                raise SystemExit(f'{member}: not in the wheel; the models of this trial are those of rapidocr 3.10.1')
            if info.file_size > MAX_MODEL:
                raise SystemExit(f'{member}: too large for a model of this trial')
            data = z.read(info)
            name = member.rsplit('/', 1)[-1]
            (out / name).write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            found[kind] = {'path': str(out / name), 'sha256': digest, 'bytes': len(data), 'member': member}
            print(f'{kind}: {member}, {len(data)} bytes, SHA-256 {digest} (FIRST TAKE)')
    (out / 'models.json').write_text(json.dumps({'wheel': wheel.name, 'wheel_bytes': wheel.stat().st_size, 'wheel_sha256': wheel_sha, 'models': found}, indent=1) + '\n', encoding='utf-8')


def config():
    """The settings of the installed library, printed for the log: what the Rust program copies (thresholds, sizes, order of the channels) is read there."""
    import rapidocr
    root = Path(rapidocr.__file__).resolve().parent
    for name in ('config.yaml', 'default_models.yaml'):
        f = root / name
        if f.is_file() and f.stat().st_size < 200000:
            lines = f.read_text(encoding='utf-8', errors='replace').splitlines()
            print(f'----- rapidocr/{name} ({len(lines)} lines; the first 150)')
            print('\n'.join(lines[:150]))
        else:
            print(f'----- rapidocr/{name}: absent')


def lock(path):
    names = sorted(set(re.findall(r'^name = "([A-Za-z0-9_.-]+)"$', path.read_text(encoding='utf-8'), re.M)))
    bad = [n for n in names if n in NETWORK_CRATES]
    print(f'{path}: {len(names)} crates')
    if bad:
        raise SystemExit(f"REFUSED: the lock file names crate(s) able to reach a network: {', '.join(bad)}")
    print('no crate of the network list')


def imports(exe, out):
    """What the compiled program asks of the system. Windows: the names of the libraries in the file; elsewhere: its undefined dynamic symbols (nm)."""
    data = exe.read_bytes()
    if data[:2] == b'MZ':
        dlls = sorted({m.group(0).decode().lower() for m in re.finditer(rb'[A-Za-z0-9_.-]{2,40}\.[dD][lL][lL]', data)})
        bad = [d for d in dlls if d in NETWORK_DLLS]
        said = {'kind': 'libraries named in the file', 'found': dlls, 'network': bad}
    else:
        r = subprocess.run(['nm', '-D', '--undefined-only', str(exe)] if sys.platform.startswith('linux') else ['nm', '-u', str(exe)], capture_output=True, text=True)
        symbols = sorted({l.split()[-1].split('@')[0].lstrip('_') for l in r.stdout.splitlines() if l.strip()})
        if r.returncode or not symbols:
            raise SystemExit(f'nm could not read the program: {r.stderr.strip()[-300:]}')
        bad = [s for s in symbols if s in NETWORK_SYMBOLS]
        said = {'kind': 'undefined dynamic symbols', 'count': len(symbols), 'network': bad}
    (out / 'imports.json').write_text(json.dumps(said, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(said)[:3000])
    if bad:
        raise SystemExit(f"REFUSED: the program imports from the network side of the system: {', '.join(bad)}")
    print('nothing of the network is imported')


def checked(got):
    """The output of the Rust program, validated before it is used: types, bounds, scores between 0 and 1."""
    lines = got.get('lines') if isinstance(got, dict) else None
    if got.get('schema') != 1 or not isinstance(lines, list) or len(lines) > MAX_LINES:
        raise SystemExit('sog-ocr: output not of the expected form')
    for l in lines:
        if not (isinstance(l, dict) and isinstance(l.get('text'), str) and len(l['text']) <= MAX_TEXT and isinstance(l.get('score'), (int, float)) and 0 <= l['score'] <= 1):
            raise SystemExit('sog-ocr: a line not of the expected form')
    return got


def read_python(pixels, width, height):
    import numpy
    image = numpy.frombuffer(pixels, dtype=numpy.uint8).reshape(height, width, 3)
    try:
        from rapidocr_onnxruntime import RapidOCR      # the engine of the suite today (Python 3.11 and 3.12 only)
        name = 'rapidocr-onnxruntime'
        engine = RapidOCR()
        started = time.perf_counter()
        result, _ = engine(image)
        lines = [{'text': r[1], 'score': float(r[2])} for r in (result or [])]
    except ImportError:
        from rapidocr import RapidOCR                  # its successor
        name = 'rapidocr'
        engine = RapidOCR()
        started = time.perf_counter()
        result = engine(image)
        lines = [{'text': t, 'score': float(s)} for t, s in zip(result.txts or (), result.scores or ())]
    return name, lines, int((time.perf_counter() - started) * 1000)


def read(engine, out, exe=None, no_network=False, threads=1, bands=1):
    size = json.loads((out / 'page.json').read_text(encoding='utf-8'))
    row = {'engine': engine, 'python': sys.version.split()[0]}
    tag = engine
    if engine == 'rust':
        if not (1 <= threads <= 16 and 1 <= bands <= 8):
            raise SystemExit('--threads is 1 to 16 (or all), --bands is 1 to 8')
        if (threads, bands) != (1, 1):
            tag = f'rust-t{threads}b{bands}'      # one more reading of the same page, beside the one on a single thread
        m = json.loads((out / 'models.json').read_text(encoding='utf-8'))['models']
        cmd = [exe, '--size', f"{size['width']}x{size['height']}", '--rgb', str(out / 'page.rgb'), '--out', str(out / 'rust-out.json')]
        for kind in ('det', 'cls', 'rec'):
            cmd += [f'--{kind}', m[kind]['path'], f'--{kind}-sha256', m[kind]['sha256']]
        cmd += ['--threads', str(threads), '--bands', str(bands)]
        if no_network:
            import getpass
            cmd = ['sudo', 'unshare', '-n', '--', 'sudo', '-u', getpass.getuser(), '--'] + cmd      # the program and nothing else, and not as root
        started = time.perf_counter()
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        row.update({'name': f"sog-ocr (tract), {threads} thread{'s' if threads > 1 else ''}" + (f', detector in {bands} bands' if bands > 1 else ''), 'no_network': no_network, 'exit': r.returncode, 'ms': int((time.perf_counter() - started) * 1000), 'stderr': r.stderr.strip()[-1500:],
                    'exe_bytes': os.path.getsize(exe), 'models_bytes': sum(v['bytes'] for v in m.values())})
        if r.returncode == 0:
            got = checked(json.loads((out / 'rust-out.json').read_text(encoding='utf-8')))
            row.update({'lines': [{'text': l['text'], 'score': l['score']} for l in got['lines']], 'detail': {k: got[k] for k in ('detector_size', 'boxes', 'characters', 'ms')}})
        else:
            row['lines'] = []
            print(f'sog-ocr: exit {r.returncode}\n{r.stderr.strip()[-3000:]}')
    else:
        name, lines, ms = read_python((out / 'page.rgb').read_bytes(), size['width'], size['height'])
        row.update({'name': name, 'exit': 0, 'ms': ms, 'lines': lines})
    (out / f'rows-{tag}.json').write_text(json.dumps(row, indent=1) + '\n', encoding='utf-8')
    print(f"{tag} ({row['name']}): {len(row['lines'])} line(s) in {row['ms']} ms")
    for l in row['lines']:
        print(f"   {l['score']:.3f}  {l['text']!r}")


def judge(out):
    known = json.loads((out / 'expected.json').read_text(encoding='utf-8'))
    spaced = [k for k in known if k['spaces']]
    table = ['| Engine | Read | Cells given back exactly | ...of those with spaces | Right letters, spaces lost | Inside a longer line | Time |', '|---|---|---|---|---|---|---|']
    detail, rows = [], []
    for engine in ['old', 'new', 'rust'] + sorted(f.stem[5:] for f in out.glob('rows-rust-t*b*.json')):
        f = out / f'rows-{engine}.json'
        if not f.is_file():
            table.append(f'| {engine} | not run | | | | | |')
            continue
        row = json.loads(f.read_text(encoding='utf-8'))
        texts = [l['text'].strip() for l in row['lines']]
        # a line that was read answers ONE cell: a table repeats its cells ('TF' three times), and two right ones must not hide a wrong third
        left, exact, lost, inside, missing = list(texts), [], [], [], []
        for k in known:
            if k['text'] in left:
                left.remove(k['text'])
                exact.append(k)
        for k in known:
            if any(k is e for e in exact):
                continue
            same = [t for t in left if t.replace(' ', '') == k['text'].replace(' ', '')]
            longer = [t for t in left if k['text'] in t]
            if same:
                left.remove(same[0])
                lost.append(k)
            elif longer:
                inside.append(k)
            else:
                missing.append(k['text'])
        said = 'read' if row['exit'] == 0 else f"exit {row['exit']}"
        table.append(f"| {engine}: {row['name']} (Python {row['python']}) | {said}, {len(texts)} lines | **{len(exact)} / {len(known)}** | **{sum(k['spaces'] for k in exact)} / {len(spaced)}** | {len(lost)} | {len(inside)} | {row['ms']} ms |")
        detail += [f"**{engine}** — spaces lost: {', '.join(repr(k['text']) for k in lost) or 'none'}; inside a longer line: {', '.join(repr(k['text']) for k in inside) or 'none'}; not found: {', '.join(repr(t) for t in missing) or 'none'}; read and answering no cell: {', '.join(repr(t) for t in left) or 'none'}", '']
        if row['engine'] == 'rust' and row['exit'] == 0:
            ms = row['detail']['ms']
            detail += [f"{engine}, where the time goes (ms): models loaded {ms['load']}; detector {ms['detect']}, of which prepared {ms.get('detect_prepare', '?')}; "
                       f"lines cut and turned {ms.get('orient', '?')}; recogniser {ms['recognise']}, of which prepared {ms.get('recognise_prepare', '?')}", '']
        if engine == 'rust':
            detail += [f"sog-ocr: program {row.get('exe_bytes', 0) / 1e6:.1f} MB, three models {row.get('models_bytes', 0) / 1e6:.1f} MB; run with no network: {'yes' if row.get('no_network') else 'not proven here'}"
                       + (f"; {row['stderr']}" if row['exit'] else ''), '']
        rows.append(row)
    text = '\n'.join([f"### Optical reading, three engines on the same pixels ({os.environ.get('RUNNER_OS', 'local')} {os.environ.get('RUNNER_ARCH', '')})", '',
                      f'An invented procedure table: {len(known)} known cells and lines, {len(spaced)} of them with spaces.', ''] + table + [''] + detail)
    (out / 'summary.md').write_text(text + '\n', encoding='utf-8')
    print(text)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(text + '\n')


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')      # a line that was read may hold any character; the console of Windows is not UTF-8
    if len(argv) >= 3 and argv[1] == 'page':
        page(Path(argv[2]))
    elif len(argv) >= 3 and argv[1] == 'render':
        render(Path(argv[2]))
    elif len(argv) >= 4 and argv[1] == 'models':
        models(Path(argv[2]), Path(argv[3]))
    elif len(argv) >= 2 and argv[1] == 'config':
        config()
    elif len(argv) >= 3 and argv[1] == 'lock':
        lock(Path(argv[2]))
    elif len(argv) >= 4 and argv[1] == 'imports':
        imports(Path(argv[2]), Path(argv[3]))
    elif len(argv) >= 4 and argv[1] == 'read' and argv[2] in ('old', 'new', 'rust'):
        rest = argv[4:]
        given = lambda key, default: rest[rest.index(key) + 1] if key in rest[:-1] else default
        threads = given('--threads', '1')
        read(argv[2], Path(argv[3]), exe=given('--exe', None), no_network='--no-network' in rest,
             threads=min(os.cpu_count() or 1, 16) if threads == 'all' else int(threads), bands=int(given('--bands', '1')))
    elif len(argv) >= 3 and argv[1] == 'judge':
        judge(Path(argv[2]))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv)
