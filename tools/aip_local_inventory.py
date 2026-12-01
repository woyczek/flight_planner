"""Inventory of the loose chart PDFs kept on the workstation, for the next national readers (SOG-0746, lot E).

A command line tool, with NO network: it walks `<data>/local/**/*.pdf`, keeps the files whose NAME carries the code of an aerodrome of the authorities asked for (`EG`, `EI`…), and writes a manifest `<data>/local/aip_inventory/<authorities>.json` with the size and the SHA-256 of each file. The names only GROUP the claims of an aerodrome: they establish neither the owner of the source, nor the type of the chart, nor the currency of the publication, nor that a reader ever interpreted the file (the manifest says so: `read: false`, `sourceOwnershipVerified: false`, `fullAip: false`).

Bounds: 20 000 files, 64 MB a file (a file that is a link, outside `local/`, too large or not a PDF is SKIPPED and said), a file that changes while it is hashed stops the run, 12 authorities, 40 airports required. Nothing is read but the bytes of the files that are hashed; nothing is opened as a PDF, nothing is installed.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import secrets
from pathlib import Path

MAX_FILES = 20000
MAX_PDF_BYTES = 64 * 1024 * 1024


def scan(data, authorities=('EG', 'EI'), required=()):
    """The manifest of the chart PDFs retained under `<data>/local`; ValueError for a request outside the bounds or a file that changes while it is hashed."""
    if not authorities or len(authorities) > 12 or any(not re.fullmatch('[A-Z]{2}', x, re.A) for x in authorities):
        raise ValueError('explicit EAD authority prefixes required')
    if len(required) > 40 or any(not re.fullmatch('[A-Z]{4}', x, re.A) or x[:2] not in authorities for x in required):
        raise ValueError('required airport claim outside selected authorities')
    root = Path(data).resolve()
    local = root / 'local'
    if local.is_symlink() or not local.is_dir():
        raise ValueError('retained local directory unavailable')
    pattern = re.compile(r'(?<![A-Z])((?:' + '|'.join(authorities) + r')[A-Z]{2})(?![A-Z])', re.A)
    files, airports, skipped = [], {}, []
    for path in sorted(local.rglob('*.pdf')):
        match = pattern.search(path.name)
        if not match:
            continue
        if len(files) + len(skipped) >= MAX_FILES:
            raise ValueError('chart inventory outside document bound')
        relative = path.relative_to(root).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(local) or path.stat().st_size > MAX_PDF_BYTES:
            skipped.append({'file': relative, 'reason': 'path-or-size'})
            continue
        digest, size = hashlib.sha256(), 0
        with path.open('rb') as f:
            header = f.read(5)
            if header != b'%PDF-':
                skipped.append({'file': relative, 'reason': 'not-pdf'})
                continue
            digest.update(header)
            size = len(header)
            while block := f.read(128 * 1024):
                size += len(block)
                if size > MAX_PDF_BYTES:
                    raise ValueError('chart changed or exceeded size while hashing')
                digest.update(block)
        if size != path.stat().st_size:
            raise ValueError('chart changed while hashing')
        entry = {'file': relative, 'airportClaim': match[1], 'bytes': size, 'sha256': digest.hexdigest()}
        files.append(entry)
        airports.setdefault(match[1], []).append(entry)
    return {'schema': 1, 'read': False, 'scope': 'retained loose PDFs; filename airport claims only', 'sourceOwnershipVerified': False, 'fullAip': False, 'authorities': list(authorities),
            'generatedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'files': files, 'skipped': skipped,
            'airports': {code: {'copies': len(rows), 'distinctOriginals': len({x['sha256'] for x in rows})} for code, rows in sorted(airports.items())},
            'missingRequired': [code for code in required if code not in airports]}


def write(path, value):
    """The manifest, written whole or not at all (an exclusive temporary file, then a rename); a link is never written through."""
    if path.is_symlink():
        raise ValueError('metadata output is a symbolic link')
    part = path.with_name('.inventory-' + secrets.token_hex(6) + '.part')
    try:
        with part.open('x', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        os.replace(part, path)
    finally:
        if part.exists():
            part.unlink()


def main(argv=None):
    """The command line: `python tools/aip_local_inventory.py --data <data> [--authorities EG EI] [--required EGLL …]`; prints one line of JSON, exit code 0 when the manifest is written."""
    parser = argparse.ArgumentParser(description='Inventory/hash local chart originals without interpreting or installing them.')
    parser.add_argument('--data', required=True)
    parser.add_argument('--authorities', nargs='+', default=['EG', 'EI'])
    parser.add_argument('--required', nargs='*', default=[])
    args = parser.parse_args(argv)
    try:
        report = scan(args.data, tuple(args.authorities), tuple(args.required))
        root = Path(args.data).resolve()
        folder = root / 'local' / 'aip_inventory'
        if folder.is_symlink():
            raise ValueError('inventory destination is a symbolic link')
        folder.mkdir(parents=True, exist_ok=True)
        if not folder.resolve().is_relative_to(root):
            raise ValueError('inventory destination outside data root')
        target = folder / ('-'.join(args.authorities) + '.json')
        write(target, report)
        result = {'ok': True, 'manifest': str(target), 'airports': report['airports'], 'missingRequired': report['missingRequired'], 'read': False, 'fullAip': False}
    except (OSError, ValueError) as error:
        result = {'ok': False, 'error': str(error)[:250]}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
