"""Pure edition reading for a short visible cover paired with a full GEN date.
READS: supplied cover, GEN, datum, point and route HTML texts and source parameters.
WRITES: none; returns the v1-package identity to the common converter.
No clock, network, base, products or previous output.
"""
import re
from html.parser import HTMLParser
from aip.common import Refusal, lines_of
from aip.html_tables import text_of, feed_bounded
import eaip_annexe15 as core

class Metadata(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.values = []
        self.authority = []
        from proc_html_cells import preflight
        try:
            preflight(source.encode('utf-8'))
        except (ValueError, UnicodeError):
            raise Refusal('bad-values', 'edition metadata markup bound') from None
        feed_bounded(self, source)
        self.close()
    def handle_starttag(self, tag, attrs):
        if tag == 'meta':
            if len(attrs) > 24 or len({k for k, _ in attrs}) != len(attrs):
                raise Refusal('bad-values', 'ambiguous edition metadata')
            data = dict(attrs)
            if data.get('name') == 'EM.authorityCountry':
                self.authority.append(data.get('content'))
                if len(self.authority) > 1:
                    raise Refusal('not-enr', 'duplicate source authority')
            if data.get('name') == 'EM.effectiveDateStart':
                self.values.append(data.get('content'))
                if len(self.values) > 1:
                    raise Refusal('no-amendment', 'duplicate GEN edition date')


def identify(members, profile):
    if not isinstance(members, dict):
        raise Refusal('not-enr', 'missing HTML edition members')
    cover, gen, points, routes = (members.get(k) for k in ('cover', 'gen', 'points', 'routes'))
    pages = routes if isinstance(routes, list) else [routes]
    if (not all(isinstance(s, str) and len(s) <= 8000000 for s in (cover, gen, points))
            or not 1 <= len(pages) <= 64 or any(not isinstance(s, str) or len(s) > 8000000 for s in pages)):
        raise Refusal('bad-values', 'bounded edition members required')
    shown = ' '.join(lines_of(text_of(cover)))
    owner = shown + ' ' + ' '.join(lines_of(text_of(gen)))
    if not profile.get('country') or not profile.get('publisher') or profile['country'].casefold() not in shown.casefold() or profile['publisher'].casefold() not in owner.casefold():
        raise Refusal('not-enr', 'source country or publisher not printed')
    dates = re.findall(r'Effective Date\s*:\s*([0-9]{1,2}) ([A-Z]{3}) ([0-9]{2})(?![0-9])', shown, re.I)
    amendments = re.findall(r'\bAIP AMDT ([0-9]{1,3})/([0-9]{2})(?![0-9])', shown)
    meta = Metadata(gen).values
    if len(dates) != 1 or len(amendments) != 1 or len(meta) != 1 or not isinstance(meta[0], str) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}', meta[0]):
        raise Refusal('no-amendment', 'paired cover and GEN dates required')
    year = meta[0][:4]
    day, month, short = dates[0]
    issue = core.date_of(day, month, year)
    if issue != meta[0] or short != year[-2:] or amendments[0][1] != short:
        raise Refusal('no-amendment', 'cover and GEN dates disagree')
    parts = profile.get('layout', {}).get('parts') or ['3.2']
    if (not isinstance(parts, list) or not 1 <= len(parts) <= 3
            or any(p not in ('3.1', '3.2', '3.3') for p in parts) or len(set(parts)) != len(parts)
            or 'ENR 4.4' not in ' '.join(lines_of(text_of(points))[:40])):
        raise Refusal('not-enr', 'source sections do not match the declaration')
    seen = set()
    for page in pages:
        headings = [line[4:] for line in lines_of(text_of(page))[:8] if re.fullmatch(r'ENR 3[.][123]', line)]
        if len(headings) != 1 or headings[0] not in parts:
            raise Refusal('not-enr', 'unambiguous declared route section required')
        seen.add(headings[0])
    if seen != set(parts):
        raise Refusal('not-enr', 'a declared route section is missing')
    return {'latest': {'date': issue, 'amdt': amendments[0][0] + '/' + year}, 'pages': 1 + len(pages)}


def datum(members, profile, issue):
    """Qualify new declarations from supplied GEN 2.1, never coordinates alone."""
    box = profile.get('layout', {})
    source = members.get('datum')
    if box.get('datum') != 'WGS84' or box.get('datumRef') != 'GEN 2.1' or not isinstance(source, str):
        raise Refusal('bad-values', 'an explicit GEN 2.1 datum original is required')
    own = Metadata(members['gen'])
    reference = Metadata(source)
    if (len(own.authority) != 1 or len(reference.authority) != 1
            or not isinstance(own.authority[0], str) or not re.fullmatch(r'[A-Z]{2}', own.authority[0])
            or own.authority != reference.authority or len(reference.values) != 1
            or not isinstance(reference.values[0], str) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}', reference.values[0])):
        raise Refusal('not-enr', 'GEN datum authority or effective date is unknown')
    from datetime import date
    try:
        if date.fromisoformat(reference.values[0]) > date.fromisoformat(issue):
            raise ValueError('future reference')
    except ValueError:
        raise Refusal('bad-values', 'GEN datum date is invalid or later than the package') from None
    from proc_html_cells import capture
    try:
        raw = capture(source.encode('utf-8'))
    except ValueError:
        raise Refusal('bad-values', 'GEN datum markup unread') from None
    if not any(re.search(r'\bGEN 2[.]1\b', h['text']) for h in raw['headings']):
        raise Refusal('not-enr', 'the datum original is not GEN 2.1')
    supported = ('Datum: WGS84', 'All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System–1984 (WGS-84) geodetic reference datum.', '3.1 The World Geodetic System – 1984 (WGS-84) is used as the horizontal reference system. Geographical coordinates, indicating latitude and longitude, are expressed in terms of WGS-84 geodetic reference datum.')
    found = False
    blocks = list(raw['paragraphs']) + [cell for table in raw['tables'] for row in table['rows'] for cell in row]
    for p in blocks:
        text = p['text']
        if re.search(r'\b(?:ED50|Pulkovo|Potsdam)\b', text, re.I) or re.match(r'^Datum(?:\s+|[:=])', text) and text not in supported:
            raise Refusal('bad-values', 'foreign or unsupported printed datum')
        if text in supported:
            found = True
    if not found:
        raise Refusal('bad-values', 'WGS84 declaration not read in GEN 2.1')
