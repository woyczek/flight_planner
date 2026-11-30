"""Fictional route pages for the marked and split PDF families."""
from cases import aip_pdf_fixtures as shared


def profile(family='marked_rnav'):
    """Use a fictional marker, State, publisher and column layout."""
    value = shared.profile(); value['reader'] = family; value['cases'] = ['K810' if family == 'marked_rnav' else 'K820']
    value['layout']['pointMarkers'] = [ord('#')]
    if family == 'marked_rnav':
        value['layout']['trackPrefix'] = '(RNAV)'
    else:
        value['layout']['atomicCollection'] = True
    return value


def marked(body=None, route='Z810', sequence=1, day='12 NOV 2026', amdt='005'):
    """Print an invented prefixed-track table with its dated route footer."""
    if body is None:
        body = '# ABCDE\n45 00 00.00N 010 00 00.00E\n(RNAV) 000 / 180\n1.0\nFL200\nFL100\n# FGHIJ\n45 01 00.00N 010 00 00.00E'
    return f'AIP XLAND\nMODEL AIS\n{route}\n{body}\nENR 3.2 - {route} - {sequence}\n{day}\nAMDT {amdt}'


def split(body=None, sequence=1, route='Z810', day='12 NOV 2026', amdt='005/2026'):
    """Print an invented per-route page with separate compact coordinate rows."""
    if body is None:
        body = f'{route} Route total length: 1.0 NM\n# ABCDE\n450000N\n0100000E\n000°\n180°\n1.0 NM\nFL200\nFL100\n# FGHIJ\n450100N\n0100000E'
    return f'AIP XLAND\nENR 3.2 {route} - {sequence}\nWEF {day}\nMODEL AIS {amdt}\n{body}'


def native(flow='FB'):
    """Match the source route and source coordinates in the shared invented grid."""
    value = shared.native(flow=flow)
    value[0]['words'][1]['text'] = 'Z810'
    return value


def read(family='marked_rnav', texts=None, evidence=None, settings=None):
    """Call the registered reader with invented arguments only."""
    readers, _ = shared.modules()
    if texts is None:
        texts = [marked() if family == 'marked_rnav' else split()]
    return readers.load(family).read(texts, settings or profile(family), native=evidence)


def converted(family='marked_rnav', texts=None, evidence=None, deposit='2026-11-30'):
    """Exercise the shared dated derivative without writing or installing it."""
    readers, common = shared.modules()
    from aip.sets import Rule
    settings = profile(family)
    return common.convert(readers.load(family), settings, Rule(settings), texts or [marked() if family == 'marked_rnav' else split()], deposit, native=evidence)
