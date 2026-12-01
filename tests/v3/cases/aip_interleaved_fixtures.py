"""Invented interleaved PDF tables and positioned cells, never original data."""
from cases.aip_pdf_fixtures import modules, word


def profile(wrapped=False):
    """Use fictional names, positions and columns for both parameter variants."""
    return {'id': 'modelais', 'zone': 'xx', 'kind': 'enr', 'publisher': 'Model AIS', 'country': 'XLAND',
            'contents': ['points', 'airways'], 'rank': 'primary', 'cadence': 'editions', 'licence': 'personal',
            'intake': ['deposit-pdf'], 'file': 'modelais_xx_enr_{amendment}_{deposit}.geojson',
            'reader': 'interleaved_rnav', 'cases': ['K860'], 'layout': {'parts': ['3.2'], 'bounds': [40, 50, 0, 20],
            'pointMarkers': [] if wrapped else [ord('@')], 'sourceTags': ['XY'], 'routeTotals': wrapped,
            'bandFormat': 'stacked' if wrapped else 'slash', 'directionMode': 'series-by-direction',
            'oddWords': ['Odd'] if wrapped else ['Impair', 'Odd'], 'evenWords': ['Even'] if wrapped else ['Pair', 'Even'],
            'directionColumns': [280, 320, 320, 360], 'directionHeader': 'series', 'directionAnchor': [30000, 70, 150],
            'pointWindow': [80, 190], 'routeWindow': [80, 110], 'distanceColumn': [210, 250]}}


def page(body=None, number=1, wrapped=False, date='12 NOV 26', amdt='05/26'):
    """Print two fictional endpoints exactly one NM apart and their own leg."""
    if body is None:
        if wrapped:
            body = 'Z860 MODELBOUND\nNORTHBOUND\nTotal DIST: 1,0 NM\nABCDE\n(FIR BDRY)\n450000N 0100000E\nREF 090/20 NM\nRNAV 5 000/180 1,0 NM FL 2003 000 ft AMSL Odd Even\nFGHIJ 450100N 0100000EREF 090/20 NM'
        else:
            body = 'Z860\n@ ABCDE *XY 450000.0000N 0100000.0000E\n(RNAV 5) 000/180 1.0 NM FL200 / 3000 FT AMSL2900 FT AMSL\n@ FGHIJ 450100N 0100000E'
    return f'AIP XLAND\nMODEL AIS\nENR 3.2-{number}\n{body}\n{date}\nAIRAC AIP AMDT {amdt}'


def native(flow='FB', wrapped=False, offset=0):
    """Place source names, compact coordinates, distance and independent flow cells."""
    words = [word('series', 300, 100), word('Z860', 100, 160), word('ABCDE', 100, 200),
             word('450000.0000N', 125, 210), word('0100000.0000E', 175, 210), word('FGHIJ', 100, 300),
             word('450100N', 125, 310), word('0100000E', 175, 310), word('1,0' if wrapped else '1.0', 230, 250)]
    for label, x, local, english in [('F', 300, 'Impair', 'Odd'), ('B', 340, 'Pair', 'Even')]:
        if label in flow:
            if not wrapped:
                words.extend([word(local, x, 246), word('/', x + 10, 246)])
            words.append(word(english, x, 256 if not wrapped else 250))
        elif wrapped:
            words.append(word('-', x, 250))
    for value in words:
        value['x0'] += offset; value['x1'] += offset
    return [{'page': 1, 'width': 600, 'height': 800, 'words': words,
             'rules': [{'x0': 270 + offset, 'x1': 370 + offset, 'top': y} for y in (230, 280)]}]


def read(texts=None, evidence=None, settings=None, wrapped=False):
    """Run the registered family solely on invented arguments."""
    readers, _ = modules()
    return readers.load('interleaved_rnav').read(texts if texts is not None else [page(wrapped=wrapped)], settings or profile(wrapped), native=evidence)


def converted(texts=None, evidence=None, settings=None, deposit='2026-12-01'):
    """Run the shared derivative conversion without installing a source."""
    readers, common = modules()
    from aip.sets import Rule
    settings = settings or profile()
    return common.convert(readers.load('interleaved_rnav'), settings, Rule(settings), texts or [page()], deposit, native=evidence)
