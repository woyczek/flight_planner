"""Import des classeurs EUROCONTROL du calcul de route (SOG-0081) : le RAD (Route Availability Document, « Rolling RAD ») et les points significatifs FRA, vers les deux fichiers compilés que le moteur lit,
data/route/rad.json.gz et data/route/fra.json.gz. Bibliothèque standard seulement (xlsx.py).

Formats (ceux de RouteSim 2, import_rad.py, que ce module reproduit à l'identique) :
  rad.json.gz : [ { file, title, start (AAAA-MM-JJ, « Valid From » de la couverture), end_exclusive (start + 28 j), sha256 (du classeur), headers { feuille: [en-têtes] }, sheets { feuille: [ { row, v: [textes], strike_removed } ] } } ]
  fra.json.gz : [ { file, start (« Effective Date » de la couverture), sha256, rows: [ { row, v: [15 textes] } ] } ]
Le texte barré est retiré (la ligne reste, `strike_removed` le dit). Un cycle déjà dans le fichier compilé est REMPLACÉ par le classeur du même cycle ; les cycles que le classeur ne porte pas restent (une donnée compilée
n'est jamais purgée). Licence : documents EUROCONTROL NM (RAD, FRA points) : usage de la compagnie, données publiées dans son dépôt privé seulement (SOURCES).

Lectures BORNÉES (troisième audit de Sécurisation, 23/12/2026, n° 7 et n° 4) :
  · read_books(path) → (livres, code) : l'UNE lecture d'un fichier compilé, pour le moteur (engine.Rad, fra.Fra) et pour l'import (load) ; au plus BOOKS_MAX octets DÉCOMPRESSÉS lus du gzip,
    puis safe_json.loads_strict (BOOKS_DEPTH niveaux, NaN, clés répétées refusés) ; le code est fermé ('' lu, 'missing', 'unreadable', 'invalid', ou celui de loads_strict : too-large, too-deep…),
    jamais un texte du fichier. Un livre refusé : le moteur fait comme sans livre qui couvre la date ;
  · read_book_bounded(path) : un classeur lu dans un ENFANT BORNÉ (book_child.py, lancé par pdf_guard._run_child : python -I, dossier vide, environnement nettoyé, mémoire et délai bornés, tout l'arbre
    arrêté) ; le lanceur ne reçoit que (genre, entrée) revalidés, ou XlsxError à code fermé ; le classeur lu reste où il est, intact (l'enfant ne fait que le lire).
"""
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import zlib

import safe_json

from . import xlsx

# Les bornes d'un fichier compilé (rad.json.gz, fra.json.gz : TOUS les cycles importés, jamais purgés) : un cycle du RAD fait quelques Mo de JSON (quelques dizaines de milliers de lignes
# d'annexes, ~17 textes courts chacune), la borne en laisse de nombreux. Le JSON écrit par `write` a 6 niveaux (liste, livre, feuilles, feuille, ligne, valeurs) : 32 est une marge large,
# jamais une imbrication qui ferait tomber `json`.
BOOKS_MAX = 128 * 1024 * 1024
BOOKS_DEPTH = 32
READ_CHUNK = 1 << 20
# L'enfant qui lit un classeur (read_book_bounded). Mémoire : celle des lecteurs de PDF (pdf_guard.MEMORY_LIMIT), le classeur est lu en flux et ses budgets (xlsx.MAX_CELLS…) tiennent bien en deçà.
# Délai : un RAD réel se lit en quelques secondes ; au-delà de 180 s, c'est un classeur qui n'en est pas un. Réponse : xlsx.MAX_TEXT signes (au plus 3 octets UTF-8 chacun) et le décor JSON de
# xlsx.MAX_CELLS cellules tiennent sous 128 Mo.
CHILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'book_child.py')
CHILD_TIMEOUT = 180
CHILD_MEMORY = 2 * 1024 ** 3
CHILD_OUT = 128 * 1024 * 1024
DATE = re.compile(r'\d{4}-\d{2}-\d{2}')


class BookRefused(ValueError):
    """Un fichier compilé que l'import refuse de RÉÉCRIRE (`code` : too-large) : le relire vide et y fusionner un cycle en perdrait les autres (une donnée compilée n'est jamais purgée)."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code

MONTHS = {m: i + 1 for i, m in enumerate(['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'])}
RAD_NAME = re.compile(r'^RAD_\d{4}_v[\d_]+\.xlsx$', re.I)
FRA_NAME = re.compile(r'^eurocontrol-airac-\d{4}-fra-points-[A-Za-z0-9-]+\.xlsx$', re.I)
PICKUP_NAME = re.compile(RAD_NAME.pattern + '|' + FRA_NAME.pattern, re.I)


def kind_of(sheet_names):
    """'rad' (feuilles Cover et Annex …), 'fra' (feuille « FRA Points »), None sinon."""
    names = {n.strip().lower() for n in sheet_names}
    if 'fra points' in names:
        return 'fra'
    if 'cover' in names and any(n.startswith('annex') for n in names):
        return 'rad'
    return None


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _texts(cells):
    return [t.replace('_x000D_', '').strip() for t, struck in cells]


def rad_book(path, book):
    """L'entrée du RAD d'un classeur déjà lu (xlsx.sheets)."""
    by = dict(book)
    cover = by.get('Cover') or by.get('COVER')
    if cover is None:
        raise ValueError('feuille Cover absente')
    flat = [t for _, cells in cover for t, _s in cells if t]
    title = flat[0] if flat else ''
    m = re.search(r'Valid From\s+(\d{2}/\d{2}/\d{4})', ' '.join(flat))
    if not m:
        raise ValueError('date de couverture absente (Valid From)')
    start = dt.datetime.strptime(m.group(1), '%d/%m/%Y').date()
    out = {'file': os.path.basename(path), 'title': title, 'start': str(start), 'end_exclusive': str(start + dt.timedelta(days=28)), 'sha256': _sha(path), 'sheets': {}, 'headers': {}}
    for name, rows in book:
        if name.lower() == 'cover':
            continue
        header = next((cells for r, cells in rows if r == 1), [])
        out['headers'][name] = [t.replace('\n', ' ') for t, _s in header]
        records = []
        for r, cells in rows:
            if r < 2:
                continue
            values = _texts(cells)
            if any(values):
                records.append({'row': r, 'v': values, 'strike_removed': any(s for _t, s in cells)})
        out['sheets'][name] = records
    return out


def fra_book(path, book):
    """L'entrée des points FRA d'un classeur déjà lu."""
    by = {n.lower(): rows for n, rows in book}
    cover = by.get('cover', [])
    flat = ' '.join(t for _, cells in cover for t, _s in cells if t)
    m = re.search(r'Effective Date\s*-\s*(\d{1,2})\s+([A-Za-z]{3})\w*\s+(\d{4})', flat)
    if not m or m.group(2).upper() not in MONTHS:
        raise ValueError('date d’entrée en vigueur absente (Effective Date)')
    start = dt.date(int(m.group(3)), MONTHS[m.group(2).upper()], int(m.group(1)))
    rows = []
    for r, cells in by['fra points']:
        if r < 2:
            continue
        values = _texts(cells)
        if any(values):
            rows.append({'row': r, 'v': values})
    return {'file': os.path.basename(path), 'start': str(start), 'sha256': _sha(path), 'rows': rows}


def used_sheets(kind, names):
    """Les feuilles que rad_book / fra_book lisent (les seules que read_book fait lire) : la couverture et les annexes du RAD, la couverture et la feuille « FRA Points » des points FRA."""
    keep = (lambda n: n == 'cover' or n.startswith('annex')) if kind == 'rad' else (lambda n: n in ('cover', 'fra points'))
    return {n for n in names if isinstance(n, str) and keep(n.strip().lower())}


def read_book(path):
    """('rad' | 'fra', entrée) d'un classeur ; ValueError s'il n'est ni l'un ni l'autre ou s'il est illisible (xlsx.XlsxError, code fermé, pour un classeur refusé). Le genre se décide sur les
    NOMS des feuilles (xlsx.sheet_names), puis seules les feuilles utilisées sont lues (used_sheets) : une autre feuille n'est jamais décompressée.
    Lecture DANS le processus : aucun chemin automatique (le lanceur, un travail, l'import, la prise du RAD) ne doit l'appeler ainsi — ils passent par read_book_bounded, qui l'appelle
    dans l'enfant borné ; seuls l'enfant (book_child.py) et les cas l'appellent directement."""
    names = xlsx.sheet_names(path)
    kind = kind_of([n for n in names if isinstance(n, str)])
    if kind is None:
        raise ValueError('ni un classeur RAD (feuilles Cover et Annex), ni des points FRA (feuille FRA Points)')
    book = xlsx.sheets(path, only=used_sheets(kind, names))
    return kind, (rad_book if kind == 'rad' else fra_book)(path, book)


def read_books(path):
    """(livres, code) d'un fichier compilé (voir l'en-tête) : (la liste, '') s'il est lu ; (None, code fermé) sinon. Jamais d'exception."""
    parts, size = [], 0
    try:
        with gzip.open(path, 'rb') as f:
            while size <= BOOKS_MAX:
                chunk = f.read(min(READ_CHUNK, BOOKS_MAX + 1 - size))      # jamais plus de BOOKS_MAX + 1 octets décompressés : une bombe s'arrête là
                if not chunk:
                    break
                parts.append(chunk)
                size += len(chunk)
    except FileNotFoundError:
        return None, 'missing'
    except MemoryError:
        return None, 'too-large'
    except (OSError, EOFError, zlib.error):
        return None, 'unreadable'
    if size > BOOKS_MAX:
        return None, 'too-large'
    books, why = safe_json.loads_strict(b''.join(parts), BOOKS_MAX, depth=BOOKS_DEPTH)
    if why:
        return None, why
    return (books, '') if isinstance(books, list) else (None, 'invalid')


def load(path):
    """Les livres compilés de `path` pour l'import : la liste vide s'il manque ou s'il est illisible (l'import le réécrit propre) ; BookRefused s'il est trop gros (rien n'est réécrit)."""
    books, why = read_books(path)
    if why == 'too-large':
        raise BookRefused(why)
    return [] if why else books


def _date(text):
    """Une date AAAA-MM-JJ valide, ou None."""
    if not isinstance(text, str) or not DATE.fullmatch(text):
        return None
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def _records(rows, keys):
    """Les lignes rendues par l'enfant ont-elles la forme écrite par rad_book / fra_book ?"""
    return isinstance(rows, list) and all(isinstance(r, dict) and set(r) == keys and type(r['row']) is int and r['row'] >= 2 and isinstance(r['v'], list)
                                          and all(isinstance(t, str) for t in r['v']) and ('strike_removed' not in keys or type(r['strike_removed']) is bool) for r in rows)


def _checked(path, res):
    """(genre, entrée) de la réponse de l'enfant (une ENTRÉE NON FIABLE), revalidée champ par champ ; le nom et l'empreinte sont ceux que le lanceur calcule lui-même. XlsxError sinon."""
    if isinstance(res, dict) and set(res) == {'error'}:
        raise xlsx.XlsxError(res['error'] if res['error'] in xlsx.CODES else 'invalid')
    if not isinstance(res, dict) or set(res) != {'kind', 'entry'} or not isinstance(res['entry'], dict):
        raise xlsx.XlsxError('invalid')
    kind, e = res['kind'], res['entry']
    start = _date(e.get('start'))
    if kind == 'rad':
        ok = (set(e) == {'file', 'title', 'start', 'end_exclusive', 'sha256', 'sheets', 'headers'} and start is not None and isinstance(e['title'], str)
              and e['end_exclusive'] == str(start + dt.timedelta(days=28)) and isinstance(e['sheets'], dict) and isinstance(e['headers'], dict)
              and all(isinstance(n, str) and _records(rows, {'row', 'v', 'strike_removed'}) for n, rows in e['sheets'].items())
              and all(isinstance(n, str) and isinstance(h, list) and all(isinstance(t, str) for t in h) for n, h in e['headers'].items()))
    elif kind == 'fra':
        ok = set(e) == {'file', 'start', 'sha256', 'rows'} and start is not None and _records(e['rows'], {'row', 'v'})
    else:
        ok = False
    if not ok:
        raise xlsx.XlsxError('invalid')
    return kind, dict(e, file=os.path.basename(path), sha256=_sha(path))


def read_book_bounded(path, child=None):
    """('rad' | 'fra', entrée) d'un classeur lu dans l'enfant borné (voir l'en-tête) ; XlsxError à code fermé sinon : too-large (budgets du classeur, délai, réponse trop grosse), refused
    (DOCTYPE), encoding (une partie qui n'est pas du texte UTF-8), invalid (ni RAD ni FRA, illisible, réponse d'une autre forme), unreadable (l'enfant s'est arrêté : mémoire, accès). `child` : un autre script d'enfant (les cas seulement)."""
    import pdf_guard      # le lanceur de l'enfant borné (tools/pdf_guard.py, comme regen/basulm.py) : importé ici seulement, le moteur n'en a pas besoin
    try:
        res = pdf_guard._run_child(lambda out: [os.path.abspath(path), out], CHILD_TIMEOUT, CHILD_MEMORY, child=child or CHILD, max_out=CHILD_OUT)
    except pdf_guard.PdfError as e:
        raise xlsx.XlsxError('too-large' if e.reason in ('timeout', 'output') else 'unreadable') from None
    try:
        return _checked(path, res)
    except OSError:
        raise xlsx.XlsxError('unreadable') from None


def merge(old, entries):
    """Les entrées déjà compilées, remplacées par celles du même cycle (`start`), triées par cycle."""
    by = {b['start']: b for b in old if isinstance(b, dict) and 'start' in b}
    for e in entries:
        by[e['start']] = e
    return [by[k] for k in sorted(by)]


def write(path, books):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.new'
    with gzip.open(tmp, 'wt', encoding='utf-8') as f:
        json.dump(books, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, path)
