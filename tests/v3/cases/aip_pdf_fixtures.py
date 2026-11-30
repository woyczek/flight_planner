"""Invented PDF tables and positioned words; no deposited chart is a fixture."""
import copy
import importlib
import sys
from lib import ROOT


def modules():
    """Load the pure reader tools as the launcher does, without reading any PDF."""
    path = str(ROOT / 'tools')
    if path not in sys.path:
        sys.path.insert(0, path)
    return importlib.import_module('aip.readers'), importlib.import_module('aip.common')


def profile(family='compact_rnav'):
    """Return a fictional State whose constants differ from every real profile."""
    mode = {'compact_rnav': 'arrows-by-series', 'symbol_rnav': 'minimum-by-direction', 'spaced_rnav': 'series-by-direction'}[family]
    return {'id': 'modelais', 'zone': 'xx', 'kind': 'enr', 'publisher': 'Model AIS', 'country': 'XLAND',
            'contents': ['points', 'airways'], 'rank': 'primary', 'cadence': 'airac', 'licence': 'personal',
            'intake': ['deposit-pdf'], 'file': 'modelais_xx_enr_{effective}_{deposit}.geojson',
            'reader': family, 'cases': ['K800'], 'layout': {'parts': ['3.2'], 'bounds': [40, 50, 0, 20],
            'directionMode': mode, 'directionLabels': ['odd', 'even'] if family == 'compact_rnav' else ['F', 'B'],
            'directionColumns': [280, 320, 320, 360], 'directionHeader': 'Odd',
            'directionAnchor': [30000, 70, 150], 'pointWindow': [80, 180], 'routeWindow': [80, 180]}}


def page(family='compact_rnav', body=None, number=1, sequence=1):
    """Print two fictional fixes one minute of latitude apart and their own leg."""
    if family == 'compact_rnav':
        body = body or 'Z801\n(RNAV 1)\nABCDE\n450000N 0100000E\nFGHIJ\n450100N 0100000E\n000°/180°\n1.0\nFL 200\nFL 100\nClass C\nTotal DIST:\n1.0 NM'
        return f'AIP XLAND\nMODEL AIS\nENR 3.2 - {number}\n{body}\n12 NOV 26\nAIRAC AMDT 05/26'
    if family == 'symbol_rnav':
        body = body or "1 2 3 4 5 6\nZ801\n(RNAV 1)\n▲ ABCDE\n45°00'00''N 010°00'00''E\n000/180\n1.0\nFL 200\nFL 100\n▲ FGHIJ\n45°01'00''N 010°00'00''E"
        return f'AIP XLAND\nENR 3.2 Z801 - {sequence}\nAIRAC effective date 12 NOV 2026\nModel AIS (A05/26)\n{body}'
    body = body or 'Z801\n(RNAV 1)\nR ABCDE\n45 00 00 N 010 00 00 E\n000°\n180° 1.0 NM\nFL200\nFL100\nMEA = 11000 ft\nMOCA = 10000 ft\nC FGHIJ\n45 01 00 N 010 00 00 E'
    return f'AIP XLAND\nMODEL AIS\nENR 3.2 - {number}\n{body}\n12 NOV 2026\nAMDT 005 2026'


def word(text, x, y, font='ModelSymbol'):
    """Return one fully bounded native word centred on x."""
    return {'text': text, 'font': font, 'x0': x - 5, 'x1': x + 5, 'top': y, 'bottom': y + 8}


def native(family='compact_rnav', flow='FB'):
    """Place coordinates, header and directional cells in an invented ruled table."""
    words = [word('Odd', 300, 100), word('Z801', 100, 160), word('ABCDE', 100, 200),
             word('450000N', 120, 211), word('0100000E', 160, 211), word('FGHIJ', 100, 300),
             word('450100N', 120, 311), word('0100000E', 160, 311)]
    for label, x in [('F', 300), ('B', 340)]:
        if label not in flow:
            continue
        if family == 'compact_rnav':
            words.append(word('↓' if label == 'F' else '↑', x, 250))
        elif family == 'symbol_rnav':
            words.extend([word('↓' if label == 'F' else '↑', x, 250), word('FL110' if label == 'F' else 'FL120', x, 250)])
        else:
            words.append(word('Odd' if label == 'F' else 'Even', x, 250))
    return [{'page': 1, 'width': 600, 'height': 800, 'words': words,
             'rules': [{'x0': 270, 'x1': 370, 'top': y} for y in (230, 280)]}]


def read(family='compact_rnav', text=None, evidence=None, settings=None):
    """Read the supplied fictional table through the closed family registry."""
    readers, _ = modules()
    return readers.load(family).read([text or page(family)], settings or profile(family), native=evidence)


def refuses(c, reason, fn):
    """Require the exact closed refusal reason, not an arbitrary exception."""
    _, common = modules()
    try:
        fn()
    except common.Refusal as exc:
        c.eq(exc.reason, reason, what='refusal')
    else:
        c.eq('accepted', reason, what='refusal')


def changed(value):
    """Copy a nested invented fixture before testing damaged evidence."""
    return copy.deepcopy(value)
