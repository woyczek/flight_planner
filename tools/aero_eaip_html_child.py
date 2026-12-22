"""The child process that reads the five pages of the public eAIP of France (the routes and the points, the profile `sia_eaip_html`; tools/aero_eaip_html.py): started `python -I` by
`pdf_guard._run_child` (empty temporary working folder, cleaned environment, memory and time bounded by its parent, the whole tree stopped). It reads the FIVE pages that the launcher
put in data/local/sia-pages/<cycle>/ and writes ONE JSON file.

Arguments: the path of the output file, the folder of the pages, the day (AAAA-MM-JJ, the day of the deposit for the dates of the set).
Output (an UNTRUSTED input for the parent, which checks its shape): { refusal: { reason, message } } when the reader refuses the pages (a code of the closed table of `aip.common.Refusal`),
else { geojson, points, segments, info, effective, deposited, size }: what `aip.common.convert_package` gives, the dates as AAAA-MM-JJ, `size` the bytes of the five pages.
It opens no network and no file other than the five pages that the profile names (their last names, in this folder: never a path of the page, never a link). Its errors are not told: the
parent sees an exit code and says « unreadable ». Standard library only (the readers of the folder aip/ are)."""
import datetime
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MAX_PAGE = 8 * 1024 * 1024      # one page (the same bound as the fetch of the launcher: tools/aero_fetch.py SIA_PAGE_BYTES)
SOURCE = 'sia_eaip_html'


def main(out, folder, day):
    from aip import common, package, readers, sets, sources
    profile = sources.load()[SOURCE]
    members, total = package.MemberTexts(), 0
    for role, value in profile['members'].items():
        texts, origins = [], []
        for name in ([value] if isinstance(value, str) else value):
            path = os.path.join(folder, name.rsplit('/', 1)[-1])      # the LAST name only, in the folder of the cycle
            if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) > MAX_PAGE:
                raise SystemExit(3)
            with open(path, 'rb') as f:
                body = f.read(MAX_PAGE + 1)
            total += len(body)
            try:
                texts.append(body.decode('utf-8', 'strict'))
            except UnicodeDecodeError:
                raise SystemExit(4) from None
            origins.append({'sha256': hashlib.sha256(body).hexdigest(), 'bytes': len(body)})
        members[role] = texts[0] if isinstance(value, str) else texts
        members.origins[role] = origins[0] if isinstance(value, str) else origins
    rule, reader = sets.Rule(profile), readers.load(profile['reader'])
    try:
        g, points, segments, info, (eff, dep) = common.convert_package(reader, profile, rule, members, datetime.date.fromisoformat(day))
    except common.Refusal as r:
        result = {'refusal': {'reason': str(r.reason)[:40], 'message': str(r.message)[:300]}}
    else:
        g['packageEditionVerified'] = True      # the edition is the one PRINTED on the cover of the page
        g.setdefault('editionVerified', False)      # the lifecycle never says that the pages are the edition in force at the publisher
        result = {'geojson': g, 'points': points, 'segments': segments, 'info': info, 'effective': eff.isoformat(), 'deposited': dep.isoformat(), 'size': total}
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
