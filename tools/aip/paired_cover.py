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
        self.amendment = {'EM.number': [], 'EM.year': []}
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
            if data.get('name') in self.amendment:
                values = self.amendment[data['name']]
                if len(values) >= 128:
                    raise Refusal('bad-values', 'edition metadata count bound')
                values.append(data.get('content'))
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


def authority_statement(box):
    value=box.get('authorityStatement')
    if isinstance(value,str):return value if 1<=len(value)<=240 else None
    if not isinstance(value,list) or not 1<=len(value)<=3 or any(not isinstance(s,str) or not 1<=len(s)<=80 or s!=s.strip()for s in value):return None
    text=' '.join(value)
    return text if len(text)<=240 else None


def datum(members, profile, issue):
    """Qualify new declarations from supplied GEN 2.1, never coordinates alone."""
    box = profile.get('layout', {})
    source = members.get('datum')
    if box.get('datum') != 'WGS84' or box.get('datumRef') != 'GEN 2.1' or not isinstance(source, str):
        raise Refusal('bad-values', 'an explicit GEN 2.1 datum original is required')
    own = Metadata(members['gen'])
    reference = Metadata(source)
    ownership=box.get('datumOwner','authority')
    if ownership=='dc-coverage':
        from aip.scoped_annex import Head
        own_head,ref_head=Head(members['gen']),Head(source)
        valid_owner=(own_head.fields['DC.coverage']==[box.get('sourceCoverage',profile.get('country'))] and len(own_head.fields['DC.publisher'])==1 and own_head.fields==ref_head.fields)
    elif ownership=='publisher':
        from aip.scoped_annex import Head
        own_head,ref_head=Head(members['gen'],blank_coverage=True),Head(source,blank_coverage=True)
        statement=authority_statement(box)
        from proc_html_cells import capture
        valid_owner=(isinstance(statement,str) and 1<=len(statement)<=240 and own_head.fields['DC.publisher']==[box.get('sourcePublisher',profile.get('publisher'))] and own_head.fields['DC.coverage']==[''] and own_head.fields==ref_head.fields and any(p['text']==statement for p in capture(members['gen'].encode('utf-8'))['paragraphs']) and profile.get('country','').casefold() in statement.casefold())
    elif ownership=='authority':
        valid_owner=(len(own.authority)==1 and len(reference.authority)==1 and isinstance(own.authority[0],str) and re.fullmatch(r'[A-Z]{2}',own.authority[0]) and own.authority==reference.authority)
    else:raise Refusal('bad-values','closed datum ownership namespace required')
    if (not valid_owner or len(reference.values)!=1 or not isinstance(reference.values[0],str) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',reference.values[0])):
        raise Refusal('not-enr','GEN datum authority or effective date is unknown')
    from datetime import date
    try:
        if date.fromisoformat(reference.values[0]) > date.fromisoformat(issue):
            raise ValueError('future reference')
    except ValueError:
        raise Refusal('bad-values', 'GEN datum date is invalid or later than the package') from None
    from proc_html_cells import capture
    mode=box.get('datumCapture')
    if mode not in (None,'cell-alignment'):raise Refusal('bad-values','closed datum capture required')
    try:
        if mode=='cell-alignment' or box.get('datumStatement')in ('survey-wgs84','published-aip-wgs84'):
            from aip.presentation_attrs import capture as capture_presentation
            raw=capture_presentation(source,visible_only=box.get('datumStatement')in ('survey-wgs84','published-aip-wgs84'))
        else:raw = capture(source.encode('utf-8'))
    except ValueError:
        raise Refusal('bad-values', 'GEN datum markup unread') from None
    if not any(re.search(r'\bGEN 2[.]1\b', h['text']) for h in raw['headings']):
        raise Refusal('not-enr', 'the datum original is not GEN 2.1')
    supported = ('Published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System — 1984 (WGS-84).', 'Datum: WGS84', 'All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System–1984 (WGS-84) geodetic reference datum.', '3.1 The World Geodetic System – 1984 (WGS-84) is used as the horizontal reference system. Geographical coordinates, indicating latitude and longitude, are expressed in terms of WGS-84 geodetic reference datum.')
    if ownership=='dc-coverage':supported+=('3.1 The geographical co-ordinates indicating Latitude and Longitude are expressed in terms of the World Geodetic System of 1984 (WGS84) geodetic reference datum.',)
    scope = profile.get('country')
    if isinstance(scope, str) and 1 <= len(scope) <= 80 and re.fullmatch(r'[A-Za-z][A-Za-z -]{0,79}', scope):
        supported += ('In the ' + scope + ' all published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System — 1984 (WGS-84) geodetic reference datum.',)
    found = False
    blocks = list(raw['paragraphs']) + [cell for table in raw['tables'] for row in table['rows'] for cell in row]
    for p in blocks:
        text = p['text']
        if re.search(r'\b(?:ED50|Pulkovo|Potsdam)\b', text, re.I) or re.match(r'^Datum(?:\s+|[:=])', text) and text not in supported:
            raise Refusal('bad-values', 'foreign or unsupported printed datum')
        if box.get('datumStatement')=='airspace-wgs84' and re.fullmatch(r"(?:[0-9]{1,2}(?:[.][0-9]{1,2}){1,4} )?Geographic co-ordinates for all airspaces and international airports' locations are based upon the World Geodetic System - 1984 \(WGS 84\) geodetic reference datum[.] Published co-ordinates meet the accuracy requirements specified in ICAO DOC 10066[.] Other geographic co-ordinates including those for domestic airports are based upon unverified survey data[.] Accuracy requirements are not necessarily satisfied[.]",text):found=True
        if box.get('datumStatement')=='compact-wgs84' and re.fullmatch(r'(?:[0-9]{1,2}(?:[.][0-9]{1,2}){1,4} )?All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System-1984\(WGS-84\) geodetic reference datum[.]',text):found=True
        if box.get('datumStatement')=='conditional-wgs84' and re.fullmatch(r'All (?:public|published) geographical co-?ordinates indicating latitude and longitude are expressed in terms of the World Geodetic system *[-–—] *1984 \(WGS *- *84\) geodetic reference datum except where indicated that the International 1909 spheroid is still extant[.]',text):found=True
        survey=re.fullmatch(r'(?:[0-9]{1,2}(?:[.][0-9]{1,2}){1,4} )?The World Geodetic (?:Survey|System) of 1984 \(WGS-84\) is the authori[sz]ed geodetic reference datum in ([A-Za-z][A-Za-z -]{0,79})[.] Geographical coordinates indicating latitude and longitude are expressed in terms of WGS-84[.] The application of WGS-84 is by survey or mathematical conversion of coordinates[.]',text)
        if box.get('datumStatement')=='survey-wgs84' and survey and survey[1].casefold()==str(scope).casefold():found=True
        if box.get('datumStatement')=='published-aip-wgs84' and text=='All geographical coordinates indicating latitude and longitude published in AIP and aeronautical charts are expressed in terms of the World Geodetic System-1984 (WGS-84) geodetic reference datum.':found=True
        canonical = lambda value: re.sub(r'System\s*[-–—]\s*1984', 'System–1984', value)
        if canonical(text) in tuple(canonical(value) for value in supported):
            found = True
        if box.get('datumStatement')=='coordinate-datum' and re.fullmatch(r'[0-9]{1,2}(?:[.][0-9]{1,2}){1,4} The geographical co-ordinates indicating Latitude and Longitude are expressed in terms of the World Geodetic System[-–—]1984 \(WGS-84\) geodetic reference datum[.]',text):found=True
        area=box.get('datumArea')
        global_statement=re.fullmatch(r'(?:[0-9]{1,2}(?:[.][0-9]{1,2}){1,4} )?All published geographical co-?ordinates (?:in the|within) ([A-Za-z][A-Za-z -]{0,79}) indicating latitude and longitude are expressed in terms of (?:the )?World Geodetic System *[-–—] *1984 \(WGS-84\) geodetic reference datum[.]',text)
        if isinstance(area,str) and global_statement and global_statement[1]==area:found=True
        if box.get('datumStatement')=='area-unparenthesized' and isinstance(area,str):
            named=re.fullmatch(r'All published geographical coordinates in the ([A-Za-z][A-Za-z -]{0,79}) indicating latitude and longitude are expressed in terms of the World Geodetic System *[-–—] *1984 WGS-84 geodetic reference datum[.]',text)
            if named and named[1]==area:found=True
    statement=box.get('datumStatement','paragraph')
    if statement not in ('paragraph','horizontal-table','coordinate-datum','area-unparenthesized','conditional-wgs84','compact-wgs84','airspace-wgs84','survey-wgs84','published-aip-wgs84'):
        raise Refusal('bad-values','closed datum statement layout required')
    if statement=='horizontal-table':
        found=False
        for table in raw['tables']:
            active=False
            for row in table['rows']:
                words=[c['text'] for c in row if c['text']]
                if 'HORIZONTAL REFERENCE SYSTEM' in words and '2.1.3' in words:
                    active=True
                elif active:
                    if words==['WGS-84 sauf mention contraire.','WGS-84 unless otherwise stated.']:
                        found=True
                    active=False
    if not found:
        raise Refusal('bad-values', 'WGS84 declaration not read in GEN 2.1')


def metadata_edition(members, profile):
    """Full visible issue date with amendment read from the supplied GEN metadata."""
    if not isinstance(members, dict) or not isinstance(profile, dict):
        raise Refusal('not-enr', 'bounded package identity required')
    cover, gen, points, routes = (members.get(k) for k in ('cover', 'gen', 'points', 'routes'))
    pages = routes if isinstance(routes, list) else [routes]
    if (not all(isinstance(s, str) and len(s) <= 2000000 for s in (cover, gen, points))
            or not 1 <= len(pages) <= 64 or any(not isinstance(s, str) or len(s) > 8000000 for s in pages)):
        raise Refusal('bad-values', 'bounded edition members required')
    shown = ' '.join(lines_of(text_of(cover)))
    owner = shown + ' ' + ' '.join(lines_of(text_of(gen)))
    if (not isinstance(profile.get('country'), str) or not profile['country']
            or not isinstance(profile.get('publisher'), str) or not profile['publisher']
            or profile['country'].casefold() not in shown.casefold() or profile['publisher'].casefold() not in owner.casefold()):
        raise Refusal('not-enr', 'source country or publisher not printed')
    dates = re.findall(r'\bEffective Date\s*:\s*([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?![0-9])', shown, re.I)
    meta = Metadata(gen)
    nums, years = meta.amendment['EM.number'], meta.amendment['EM.year']
    if (len(dates) != 1 or len(meta.values) != 1 or len(nums) != 1 or len(years) != 1
            or not isinstance(nums[0], str) or not re.fullmatch(r'[0-9]{1,3}', nums[0]) or int(nums[0]) == 0
            or not isinstance(years[0], str) or not re.fullmatch(r'(?:20)?[0-9]{2}', years[0])):
        raise Refusal('no-amendment', 'unambiguous source amendment metadata required')
    issue = core.date_of(*dates[0])
    year = dates[0][2]
    if issue is None or meta.values[0] != issue or years[0] not in (year, year[-2:]):
        raise Refusal('no-amendment', 'visible issue date and GEN metadata disagree')
    visible_amdt = re.findall(r'\bAMDT ([0-9]{1,3})/([0-9]{2}|20[0-9]{2})(?![0-9])', shown)
    if visible_amdt and (len(visible_amdt) != 1 or int(visible_amdt[0][0]) != int(nums[0]) or visible_amdt[0][1] not in (year, year[-2:])):
        raise Refusal('no-amendment', 'visible and metadata amendments disagree')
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
    return {'latest': {'date': issue, 'amdt': nums[0] + '/' + year}, 'pages': 1 + len(pages)}


def full_year_parts(members, profile):
    """Independent declared part titles with one fully printed cover edition."""
    if not isinstance(members, dict) or not isinstance(profile, dict):
        raise Refusal('not-enr', 'bounded package parts required')
    parts = (profile.get('layout') or {}).get('parts')
    routes = members.get('routes');routes = [routes] if isinstance(routes, str) else routes
    if (not isinstance(parts,list) or not 1 <= len(parts) <= 3
            or any(p not in ('3.1','3.2','3.3') for p in parts) or len(set(parts)) != len(parts)
            or not isinstance(routes,list) or not 1 <= len(routes) <= 64
            or any(not isinstance(p,str) or len(p) > 8000000 for p in routes)
            or any(not isinstance(members.get(k),str) or len(members[k]) > 2000000 for k in ('cover','gen','points'))
            or sum(map(len,routes)) > 64*1024*1024):
        raise Refusal('bad-values', 'declared source parts bound')
    from aip.html_tables import cover_edition
    seen=set();latest=None
    for page in routes:
        heads=[s[4:] for s in lines_of(text_of(page))[:8] if re.fullmatch(r'ENR 3[.][123]',s)]
        if len(heads)!=1 or heads[0] not in parts:
            raise Refusal('not-enr', 'unambiguous declared source part required')
        part=heads[0];seen.add(part)
        local={**profile,'layout':{**profile['layout'],'parts':[part]}}
        result=cover_edition({**members,'routes':[page]},local)
        if latest is not None and latest!=result['latest']:
            raise Refusal('no-amendment','source part editions disagree')
        latest=result['latest']
    if seen!=set(parts):
        raise Refusal('not-enr','declared source part missing')
    if Metadata(members['gen']).values != [latest['date']]:
        raise Refusal('no-amendment','cover and GEN effective dates disagree')
    return {'latest':latest,'pages':1+len(routes)}
