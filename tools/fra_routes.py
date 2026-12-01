"""Workstation FRA scan, check and compute/recheck tools (standard library only).

No acquisition or installation. The existing route engine remains the judge.
Reports distinguish local conformance from missing evidence and IFPS validation.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re

import safe_json
from route_engine import fra

MAX_BOOK_BYTES = 64 * 1024 * 1024
MAX_COMPRESSED_BYTES = 8 * 1024 * 1024
MAX_ROWS = 200000


def load_books(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_COMPRESSED_BYTES:
        raise ValueError('FRA book missing or above the compressed size limit')
    raw = path.read_bytes()
    if len(raw) > MAX_COMPRESSED_BYTES:
        raise ValueError('FRA book above the compressed size limit')
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        decoded = stream.read(MAX_BOOK_BYTES + 1)
    if len(decoded) > MAX_BOOK_BYTES:
        raise ValueError('FRA book above the expanded size limit')
    books, why = safe_json.loads(decoded)
    if why or not isinstance(books, list) or not 1 <= len(books) <= 24:
        raise ValueError('Invalid FRA book collection')
    total = 0
    for book in books:
        if not isinstance(book, dict) or not isinstance(book.get('rows'), list):
            raise ValueError('Invalid FRA book shape')
        date.fromisoformat(book['start'])
        total += len(book['rows'])
    if total > MAX_ROWS:
        raise ValueError('Too many FRA rows')
    return books, hashlib.sha256(raw).hexdigest()


def utc(value):
    when = datetime.fromisoformat(value.replace('Z', '+00:00'))
    return when.astimezone(timezone.utc).replace(tzinfo=None) if when.tzinfo else when


def coordinate_ok(value, latitude):
    if not isinstance(value, str) or not re.fullmatch(r'[NS]\d{6}' if latitude else r'[EW]\d{7}', value, re.A):
        return False
    digits = value[1:]
    degrees, minutes, seconds = int(digits[:-4]), int(digits[-4:-2]), int(digits[-2:])
    maximum = 90 if latitude else 180
    return minutes < 60 and seconds < 60 and (degrees < maximum or degrees == maximum and minutes == seconds == 0)


def row_problems(row):
    if not isinstance(row, dict) or not isinstance(row.get('row'), int) or isinstance(row['row'], bool):
        return ['row-shape']
    values = row.get('v')
    if not isinstance(values, list) or len(values) != 15 or any(not isinstance(v, str) or len(v) > 4000 for v in values):
        return ['cells-shape']
    if values[0] == 'DEL':
        return ['deleted']
    problems = []
    if not values[2].strip() or not values[5].strip():
        problems.append('missing-point-or-area')
    if not coordinate_ok(values[3], True) or not coordinate_ok(values[4], False):
        problems.append('coordinates')
    limits = values[11].split('/')
    band = [fra.limit(v) for v in limits]
    if len(band) != 2 or any(v is None or not 0 <= v <= 66000 for v in band) or band[0] > band[1]:
        problems.append('vertical-band')
    if values[6] not in ('-', '', 'E', 'X', 'EX', 'I') or values[7] not in ('-', '', 'A', 'D', 'AD', 'DA'):
        problems.append('roles')
    if values[10] not in ('-', '', 'ALL', 'ALL/ALL', 'EVEN', 'ODD', 'EVEN/ODD', 'ODD/EVEN'):
        problems.append('flos')
    clock = values[12]
    if clock != 'H24':
        match = re.fullmatch(r'(\d{2}):(\d{2})\s*-\s*(\d{2}):(\d{2})', clock, re.A)
        if not match or any(int(match[n]) >= (24 if n in (1, 3) else 60) for n in range(1, 5)):
            problems.append('time-unread')
    if values[14].strip():
        problems.append('remarks-unread')
    return problems


def scan(books, when):
    day = when.date()
    selected = [b for b in books if date.fromisoformat(b['start']) <= day < date.fromisoformat(b['start']) + timedelta(days=28)]
    out = {'date': when.isoformat() + 'Z', 'available_cycles': sorted(b['start'] for b in books),
           'active_books': len(selected), 'status': 'ready' if len(selected) == 1 else 'missing-cycle' if not selected else 'ambiguous-cycle',
           'areas': [], 'findings': [], 'counts': {}, 'scope': 'point workbook; not airspace or NPZ geometry'}
    if len(selected) != 1:
        return out
    book = selected[0]
    out['source'] = {key: book.get(key) for key in ('file', 'start', 'sha256')}
    areas, counts, seen_rows, positions = defaultdict(Counter), Counter(), set(), defaultdict(set)
    for row in book['rows']:
        problems = row_problems(row)
        number = row.get('row') if isinstance(row, dict) else None
        if not isinstance(number, int) or isinstance(number, bool):
            number = None
        if number in seen_rows:
            problems.append('duplicate-row')
        if number is not None:
            seen_rows.add(number)
        counts['rows'] += 1
        if problems:
            counts.update(problems)
            out['findings'].append({'row': number, 'codes': problems})
            continue
        v = row['v']
        positions[v[2]].add((v[3], v[4]))
        a = areas[v[5]]
        a['readable_rows'] += 1
        for role, name in (('E', 'entries'), ('X', 'exits'), ('I', 'intermediate')):
            if role in v[6]:
                a[name] += 1
        for role, name in (('D', 'departure'), ('A', 'arrival')):
            if role in v[7]:
                a[name] += 1
        if not fra.time_ok(v[12], when):
            a['closed_at_time'] += 1
    counts['ambiguous_point_names'] = sum(len(v) > 1 for v in positions.values())
    out['counts'] = dict(counts)
    out['areas'] = [{'area': key, **dict(value)} for key, value in sorted(areas.items())]
    out['findings_total'] = len(out['findings'])
    out['findings'] = out['findings'][:200]
    out['findings_truncated'] = out['findings_total'] > len(out['findings'])
    return out


def judgement(primary):
    """Never interpret engine.ok (execution success) as route conformance."""
    if not isinstance(primary, dict) or not primary.get('ok') or primary.get('error') or not primary.get('legs'):
        return 'no-route'
    if primary.get('verdict') == 'violates' or primary.get('violations') or any(i.get('level') == 'ERREUR' for i in primary.get('issues', [])):
        return 'violates'
    if primary.get('verdict') != 'conform' or primary.get('data_gaps') or primary.get('unverifiable') or primary.get('gaps') or primary.get('truncated'):
        return 'unverifiable'
    return 'locally-conform'


def used_source_findings(books, when, primary):
    """Check every workbook row used by a FRA leg, including findings beyond the scan's display cap."""
    used = {number for leg in primary.get('legs', []) if leg.get('kind') == 'FRA' for number in leg.get('fra_rows', [])}
    active = [b for b in books if date.fromisoformat(b['start']) <= when.date() < date.fromisoformat(b['start']) + timedelta(days=28)]
    if len(active) != 1:
        return [{'codes': ['missing-or-ambiguous-cycle']}]
    by_row = defaultdict(list)
    for row in active[0]['rows']:
        if isinstance(row, dict) and isinstance(row.get('row'), int):
            by_row[row['row']].append(row)
    findings = []
    for number in sorted(used):
        rows = by_row.get(number, [])
        codes = ['missing-row'] if not rows else ['duplicate-row'] if len(rows) != 1 else row_problems(rows[0])
        if codes:
            findings.append({'row': number, 'codes': codes})
    if any(leg.get('kind') == 'FRA' and len(leg.get('fra_rows') or []) != 2 for leg in primary.get('legs', [])):
        findings.append({'codes': ['missing-leg-provenance']})
    return findings


def run_route(request, data, rad_file, fra_file, *, calculate, solver=None):
    from route_engine import plan
    request = plan.check_request(request)
    if not all(request.get(k) for k in ('dep', 'arr', 'date', 'fl')):
        raise ValueError('Explicit dep, arr, date and fl are required')
    if not 10 <= request['fl'] <= 660:
        raise ValueError('fl: 10 to 660')
    if request.get('unable_rnav') or request.get('enable_fra') is False:
        raise ValueError('FRA requires RNAV and enable_fra')
    if not calculate and not request.get('route', '').strip():
        raise ValueError('check requires a route')
    if calculate and request.get('route', '').strip():
        raise ValueError('compute takes via, not a prewritten route')
    request.update(mode='calculate' if calculate else 'validate', enable_fra=True, require_fra=True, alternatives=False, proposals=False)
    if solver is None:
        from route_engine import rad_diagnostics
        with rad_diagnostics.capture() as evidence:
            out = run_route(request, data, rad_file, fra_file, calculate=calculate, solver=plan.compute)
            out['rad_diagnostics'] = rad_diagnostics.report(evidence, out['checked'])
            return out
    result = solver(request, data, rad_file, fra_file)
    primary = result.get('primary') or {}
    checked = primary
    rechecked = False
    if calculate and primary.get('route') and primary.get('legs'):
        check = dict(request, mode='validate', route=primary['route'])
        checked = (solver(check, data, rad_file, fra_file).get('primary') or {})
        rechecked = True
    states = [judgement(primary), judgement(checked)]
    verdict = next((s for s in ('violates', 'no-route', 'unverifiable') if s in states), 'locally-conform')
    fra_legs = sum(leg.get('kind') == 'FRA' for leg in checked.get('legs', []))
    if verdict == 'locally-conform' and not fra_legs:
        verdict = 'no-fra-route'
    return {'schema': 1, 'action': 'compute' if calculate else 'check', 'request': request, 'verdict': verdict,
            'fra_legs': fra_legs, 'ifps_validated': False, 'written_route_rechecked': rechecked,
            'computed': primary if calculate else None, 'checked': checked,
            'scope': 'Existing engine checks only; see checked.not_verified and checked.limitation'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('scan', 'check', 'compute'))
    parser.add_argument('--data', type=Path, default=Path(__file__).resolve().parents[1] / 'data')
    parser.add_argument('--date', help='Explicit ISO UTC time for scan')
    parser.add_argument('--request', type=Path, help='Engine request JSON for check/compute')
    parser.add_argument('--out', type=Path, required=True, help='New report file, never an installed data file')
    args = parser.parse_args(argv)
    try:
        if args.out.exists():
            raise ValueError('Report already exists; choose a new output file')
        fra_file, rad_file = args.data / 'route/fra.json.gz', args.data / 'route/rad.json.gz'
        books, digest = load_books(fra_file)
        if args.action == 'scan':
            if not args.date:
                raise ValueError('scan requires --date')
            report = scan(books, utc(args.date))
            code = 0 if report['status'] == 'ready' else 2
        else:
            if not args.request:
                raise ValueError('check/compute requires --request')
            request, why = safe_json.read(args.request, 64 * 1024)
            if why or not isinstance(request, dict):
                raise ValueError('Request missing, invalid or above 64 KiB')
            audit = scan(books, utc(request.get('date', '')))
            if audit['status'] != 'ready' or audit['counts'].get('cells-shape') or audit['counts'].get('row-shape'):
                raise ValueError('No unambiguous readable FRA book at the requested date')
            report = run_route(request, str(args.data), str(rad_file), str(fra_file), calculate=args.action == 'compute')
            if load_books(fra_file)[1] != digest:
                raise ValueError('FRA input changed during computation; rerun on a stable data set')
            report['scan'] = audit
            report['used_source_findings'] = used_source_findings(books, utc(request['date']), report['checked'])
            if report['used_source_findings'] and report['verdict'] == 'locally-conform':
                report['verdict'] = 'unverifiable'
            code = 0 if report['verdict'] == 'locally-conform' else 2
        report['fra_file_sha256'] = digest
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write('\n')
        print(f"{args.action}: {report.get('verdict', report.get('status'))} -> {args.out}")
        return code
    except (OSError, ValueError, KeyError, TypeError, EOFError) as error:
        parser.exit(1, f'FRA tools: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
