"""The coordinator of the inline serial coding tables (the layout `serial-inline` of proc_layouts; the first State is Croatia): it joins the three pure readers.

  * the TABLE is read from the PHYSICAL cells of the page: the boxes of the characters (tools/pdf_charboxes_child.py under pdf_guard), the thirteen measured columns
    (proc_serial_positions.cells), the coding reader (proc_inline_tab.parse_cells). The text rows only say the kind of the procedures and the runways. There is no
    second reading from the text rows: a page whose cells cannot be read is said unread, never guessed;
  * the table prints NO position. They come from the coordinate tables of the documents of the SAME aerodrome (proc_point_table), joined by the printed identifier,
    from a table that prints its datum WGS-84 only. An identifier printed at two positions is not retained. A point that is not found stays without position: the
    layout requires positions (proc_geometry), so its procedure is kept « doubt, unresolved » and is never presented as complete.

Standard library only; the PDF is opened by the bounded child alone."""
import os
import re
import shutil
import tempfile

import proc_point_table
import proc_serial_positions
import safe_json
from proc_inline_tab import parse_cells

MAX_CELL_PAGES = 40                         # the coding pages of ONE aerodrome read through the child (one process a page)
MAX_SOURCE_BYTES = 32 * 1024 ** 2           # a document of the cache that is copied for the child
MAX_CHARS_NATIVE = 50_000                   # the characters of one page, as the child and the reader of the cells bound them
NO_CELLS = 'table NON retenue : les cellules de la page n’ont pas été lues (lecture native indisponible)'
OVER_PAGES = 'table NON retenue : plus de pages de codage que le plafond d’un terrain'
NO_KIND = 'table NON retenue : le type SID ou STAR n’est pas dit sans équivoque par la page'
TIMED_OUT = 'table NON retenue : lecture abandonnée (délai dépassé)'
CHILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pdf_charboxes_child.py')


class CellsError(ValueError):
    """A page whose cells are not read; the message is one of the FIXED sentences above, never a text of the document or of a library."""


def payload_of(result):
    """The answer of pdf_guard for ONE page of the child (its bodies, in order) → the payload of schema 1 of that page; CellsError when a body is not the expected JSON."""
    chars = []
    try:
        for body in result['texts']:
            part = safe_json.loads(body)[0]      # None for what is not strict JSON (NaN and Infinity included) or is nested too deep: refused below
            if not isinstance(part, dict) or set(part) != {'schema', 'chars'} or type(part['schema']) is not int or part['schema'] != 1 or not isinstance(part['chars'], list):
                raise ValueError('body')
            chars += part['chars']
            if len(chars) > MAX_CHARS_NATIVE:
                raise ValueError('bound')
    except (ValueError, KeyError, TypeError):
        raise CellsError(NO_CELLS) from None
    if not chars:
        raise CellsError(NO_CELLS)
    return {'schema': 1, 'chars': chars}


def reader(data, folder):
    """`cells_of(file name, page index from 0)` for the documents of ONE aerodrome in `folder`: the document is copied under data/local/upload/ (the folder that
    pdf_guard accepts), read by the child, and the copy is removed. At most MAX_CELL_PAGES pages."""
    import pdf_guard
    asked = [0]
    ready = [None]
    stopped = [False]                        # one page abandoned on time stops the aerodrome: the next ones would each wait the whole limit again

    def cells_of(name, index):
        if stopped[0]:
            raise CellsError(TIMED_OUT)
        asked[0] += 1
        if asked[0] > MAX_CELL_PAGES:
            raise CellsError(OVER_PAGES)
        if ready[0] is None:                 # the version of PDFium is judged once for the aerodrome (the child judges it again itself)
            ready[0] = pdf_guard.judge('pypdfium2', pdf_guard.versions(['pypdfium2'])['pypdfium2']) == 'ok'
        if not ready[0]:
            raise CellsError(f'table NON retenue : pypdfium2 absent ou hors des bornes. {pdf_guard.HOW_TO}')
        source = os.path.join(str(folder), os.path.basename(name))
        upload = os.path.join(str(data), 'local', 'upload')
        copy = None
        try:
            if os.path.islink(source) or not os.path.isfile(source) or os.path.getsize(source) > MAX_SOURCE_BYTES:
                raise CellsError(NO_CELLS)
            os.makedirs(upload, exist_ok=True)
            handle, copy = tempfile.mkstemp(prefix='cells', suffix='.pdf', dir=upload)
            os.close(handle)
            shutil.copyfile(source, copy)
            return payload_of(pdf_guard.read_text(data, copy, index, 1, child=CHILD))
        except pdf_guard.PdfError as e:
            stopped[0] = e.reason == 'timeout'
            raise CellsError(TIMED_OUT if e.reason == 'timeout' else NO_CELLS) from None
        except OSError:
            raise CellsError(NO_CELLS) from None
        finally:
            if copy is not None:
                try:
                    os.remove(copy)
                except OSError:
                    pass
    return cells_of


def reader_beside(out, folder):
    """The reader of cells of one aerodrome when the EAD cache `out` is <data>/local/ead (the launcher, and the tool run on a data folder); None elsewhere: pdf_guard
    only opens a copy under <data>/local/upload/, so a cache kept outside a data folder has no cells."""
    path = os.path.abspath(str(out))
    local = os.path.dirname(path)
    if (os.path.basename(path), os.path.basename(local)) != ('ead', 'local'):
        return None
    return reader(os.path.dirname(local), folder)


def identity(rows, hint=None):
    """(kind, runways) of a page: what its text rows print, else the kind of the page before (a continuation prints the table alone); CellsError when the kind is
    not SID or STAR without doubt (a page that names both is not guessed)."""
    text = ' '.join(rows).upper()
    kinds = [k for k, token in (('STAR', 'STANDARD ARRIVAL'), ('SID', 'STANDARD DEPARTURE')) if token in text]
    if not kinds and hint in ('SID', 'STAR'):
        kinds = [hint]
    if len(kinds) != 1:
        raise CellsError(NO_KIND)
    return kinds[0], list(dict.fromkeys(re.findall(r'\bRWY\s+([0-9]{2}[LRC]?)\b', text)))[:8]


def read(rows, cells_of, name, index, hint=None):
    """ONE coding page → { kind, tables, warnings } like the analysers of proc_layouts; a refused procedure or page says « NON retenue »."""
    try:
        if cells_of is None:
            raise CellsError(NO_CELLS)
        kind, runways = identity(rows, hint)
        parsed = parse_cells(proc_serial_positions.cells(cells_of(name, index)), kind, runways)
    except CellsError as e:
        return {'kind': 'MIXED', 'tables': [], 'warnings': [str(e)]}
    except (ValueError, OverflowError, KeyError, TypeError):      # the reader of the cells refuses the page: unsupported columns, missing heading, malformed box
        return {'kind': 'MIXED', 'tables': [], 'warnings': ['table NON retenue : les colonnes de la page ne sont pas celles du tableau de codage']}
    parsed['warnings'] = [w.replace('NON retained', 'NON retenue').replace(' native cell condition(s)', ' cellule(s) non lue(s)') for w in parsed['warnings']]
    return parsed


def positions(pages_of):
    """The positions that the coordinate tables of the documents of one aerodrome print: ({ identifier: (lat, lon) }, warnings, { file: pages (from 1) that gave points }).
    Only the points that have an identifier and a table that prints WGS-84; an identifier printed at two positions is dropped, never chosen."""
    found, where, dropped = {}, {}, []
    for name in sorted(pages_of):
        for number, rows in enumerate(pages_of[name], 1):
            for point in proc_point_table.read(rows)['points']:
                if point['id'] is None or point['datum'] != 'WGS84':
                    continue
                at = (round(point['lat'], 6), round(point['lon'], 6))
                where.setdefault(name, set()).add(number)
                if found.setdefault(point['id'], at) != at and point['id'] not in dropped:
                    dropped.append(point['id'])
    for ident in dropped:
        del found[ident]
    return found, [f'point {ident} : deux positions publiées différentes, non retenu' for ident in dropped], {k: sorted(v) for k, v in where.items()}
