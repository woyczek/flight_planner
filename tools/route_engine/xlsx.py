"""Lecteur minimal de classeurs .xlsx, bibliothèque standard seulement (zipfile + xml.etree) — pour l'import des classeurs RAD et FRA d'EUROCONTROL (SOG-0081).

Pourquoi pas openpyxl : le lanceur et ses travaux n'ont que la bibliothèque standard (CLAUDE.md : seules exceptions déclarées, pypdf et l'OCR) ; ce lecteur rend ce que l'import d'origine (RouteSim 2,
import_rad.py, openpyxl) lisait : les VALEURS en cache (data_only), le texte BARRÉ retiré (style de la cellule, ou passage barré d'un texte riche), les lignes avec leur numéro.

Un classeur est une entrée NON FIABLE (troisième audit de Sécurisation, 23/12/2026, n° 4 : des bornes par feuille MULTIPLIÉES — lignes × colonnes × feuilles, chaque ligne complétée à la largeur
de sa feuille — laissaient un classeur de 242 Ko occuper 335 Mo, et 0,5 Mo en aurait pris 13 Go). Les bornes sont donc des BUDGETS du classeur ENTIER, comptés pendant la lecture et refusés dès
qu'ils sont passés, avant que les lignes ne soient construites : les cellules rendues, complétion comprise (MAX_CELLS), les octets XML décompressés de toutes ses parties (MAX_XML), les chaînes
partagées (MAX_SHARED), les signes de texte rendus (MAX_TEXT) ; par feuille, la largeur (MAX_COLS : une cellule au-delà est ignorée) et les lignes (MAX_ROWS). Les parties sont lues EN FLUX
(XMLPullParser, une ligne ou une chaîne partagée à la fois, vidée après lecture) : la mémoire suit ce qui est rendu, jamais la taille du XML. Aucune expansion : un DOCTYPE ou une ENTITY, où qu'ils
soient dans une partie, font refuser le classeur.

Un refus est une XlsxError à `code` FERMÉ (CODES) et à phrase FIXE (MESSAGES) : jamais un nom de partie, jamais un texte de cellule ; toute autre erreur de lecture (zip abîmé, XML mal formé, indice
hors liste, nombre illisible…) devient XlsxError('invalid') : aucune autre exception ne sort de `sheets`.

Le fichier s'ouvre par zip_guard.open_zip, comme tout zip qu'on n'a pas écrit (règle du relais, 23/12/2026 : tout fichier tiers est une entrée non fiable) : zipfile construit l'annuaire
central entier dès l'ouverture, avant tout budget d'ici. Le nombre d'entrées est donc lu d'abord dans l'enregistrement de fin du zip (zip_guard.directory), et un classeur de plus de
MAX_MEMBERS entrées est refusé (too-large) sans que l'annuaire soit construit ; au-delà, les plafonds de zip_guard s'appliquent aussi.

Les budgets (des classeurs réels d'EUROCONTROL, attendus par import_books) : le RAD tient en quelques dizaines de milliers de lignes de ses annexes sur ~17 colonnes (quelques centaines de milliers
de cellules, quelques millions de signes, quelques dizaines de Mo de XML) ; les points FRA, quelques milliers de lignes sur 15 colonnes. Chaque budget laisse une marge de 5 à 10 fois.

API : sheets(path, only=None) → [(nom, [ligne…])] où une ligne est (numéro, [cellules]) et une cellule (valeur texte, barrée) ; les valeurs sont celles qu'openpyxl rendrait, écrites par str() ;
`only` borne la lecture aux feuilles nommées (import_books.read_book ne lit que celles qu'il garde). sheet_names(path) → [noms des feuilles], sans lire aucune feuille.
sheets_of_zip(zf, only=None) : la même lecture sur un zipfile.ZipFile déjà ouvert — la SEULE entrée pour un autre module ; les fonctions en _ sont privées."""
import datetime as dt
import os
import re
import zipfile
import zlib
import xml.etree.ElementTree as ET

import zip_guard      # tools/ : sur le chemin de chaque appelant (book_child, import_books, regen/route)

MAX_BYTES = 64 * 1024 * 1024        # taille d'un classeur
MAX_XML = 160 * 1024 * 1024         # octets XML décompressés, TOUTES les parties lues du classeur
MAX_CELLS = 3_000_000               # cellules rendues, TOUTES les feuilles, complétion à la largeur de la feuille comprise
MAX_TEXT = 32_000_000               # signes de texte rendus, toutes les cellules
MAX_SHARED = 1_000_000              # chaînes partagées
MAX_ROWS = 200_000                  # lignes d'une feuille
MAX_COLS = 200                      # largeur d'une feuille (une cellule au-delà est ignorée)
MAX_SHEETS = 40
MAX_MEMBERS = 4_096                 # entrées du zip (un classeur réel en a quelques dizaines : ses feuilles, leurs relations, styles, thème) ; lu avant l'annuaire
MAX_HELD = 10_000                   # éléments XML tenus en mémoire depuis le dernier libéré (une ligne a au plus ~200 cellules, une chaîne partagée quelques dizaines de passages)
MAX_DEPTH = 64                      # imbrication des éléments XML (SpreadsheetML en a moins de 10)
MAX_TREE = 20_000                   # éléments d'une petite partie lue en arbre (classeur, relations, styles : quelques centaines dans un classeur réel ; l'arbre entier est tenu)
CHUNK = 1 << 16
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
PKG_REL = '{http://schemas.openxmlformats.org/package/2006/relationships}'
EPOCH = dt.datetime(1899, 12, 30)
BUILTIN_DATE_IDS = set(range(14, 23)) | {27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 45, 46, 47, 50, 51, 52, 53, 54, 55, 56, 57, 58}
DATE_FMT = re.compile(r'(?<![\\_*"\[])[dmyhs]', re.I)
MESSAGES = {'too-large': 'classeur au-delà des bornes de lecture', 'invalid': 'pas un classeur .xlsx lisible',
            'refused': 'DOCTYPE refusé', 'encoding': 'encodage refusé', 'unreadable': 'classeur illisible sur le disque'}      # « DOCTYPE refusé » et « encodage refusé » : les phrases de 9562648a21 (K2434)
CODES = tuple(MESSAGES)


class XlsxError(ValueError):
    """Un classeur refusé : `code` dans CODES, le message est la phrase fixe de ce code (rien du classeur)."""

    def __init__(self, code):
        code = code if code in MESSAGES else 'invalid'
        super().__init__(MESSAGES[code])
        self.code = code


class _Budget:
    """Les budgets du classeur entier, décomptés pendant la lecture ; `take` refuse (too-large) dès qu'un budget est passé."""

    def __init__(self):
        self.left = {'xml': MAX_XML, 'cells': MAX_CELLS, 'text': MAX_TEXT, 'shared': MAX_SHARED}

    def take(self, what, n):
        self.left[what] -= n
        if self.left[what] < 0:
            raise XlsxError('too-large')

    def room(self, what, n):
        """Refuse si `n` dépasse ce qui reste de `what`, sans le prendre (une borne vérifiée avant d'être consommée)."""
        if n > self.left[what]:
            raise XlsxError('too-large')


def _chunks(zf, name, budget):
    """Les octets décompressés de la partie `name`, par morceaux comptés sur le budget XML. Refusés (9562648a21, remarques de Sécurisation, gardées dans la lecture en flux) :
    un DOCTYPE ou une ENTITY n'importe où dans la partie (refused) ; une partie qui n'est pas du texte UTF-8 (encoding) — une marque UTF-16 / UTF-32, un octet nul n'importe où (que
    le garde des octets ASCII ne verrait pas, et qu'expat lit), une partie vide ou qui ne commence pas par `<` après une marque UTF-8 et des blancs (EBCDIC, qu'expat lit par les
    codecs de Python)."""
    budget.room('xml', zf.getinfo(name).file_size)      # la taille annoncée d'abord (zipfile n'en rend jamais plus : un en-tête qui ment se lit tronqué, CRC faux)
    tail, head = b'', b''      # head : le début de la partie tant que son premier octet utile n'est pas vu ; None ensuite
    with zf.open(name) as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                if head is not None:
                    raise XlsxError('encoding')      # vide, ou rien que des blancs
                return
            budget.take('xml', len(chunk))
            if b'\x00' in chunk:
                raise XlsxError('encoding')
            if head is not None:
                head += chunk
                if head[:2] in (b'\xff\xfe', b'\xfe\xff'):
                    raise XlsxError('encoding')
                body = (head[3:] if head[:3] == b'\xef\xbb\xbf' else head).lstrip(b' \t\r\n')
                if body:
                    if not body.startswith(b'<'):
                        raise XlsxError('encoding')
                    head = None
            look = tail + chunk
            if b'<!DOCTYPE' in look or b'<!ENTITY' in look:
                raise XlsxError('refused')
            tail = chunk[-16:]
            yield chunk


def _parse(zf, name):
    """L'arbre d'une partie lue seule, sous un budget neuf (les mêmes refus que la lecture d'un classeur) : la forme qu'appelle le cas K2434 de 9562648a21."""
    return _tree(zf, name, _Budget())


def _tree(zf, name, budget):
    """L'arbre d'une petite partie (classeur, relations, styles), lue par morceaux bornés ; au plus MAX_TREE éléments et MAX_DEPTH niveaux (too-large au-delà)."""
    parser = ET.XMLPullParser(('start', 'end'))
    count = depth = 0
    root = None

    def drain():
        nonlocal count, depth, root
        for event, el in parser.read_events():
            if event == 'end':
                depth -= 1
                continue
            count, depth = count + 1, depth + 1
            if count > MAX_TREE or depth > MAX_DEPTH:
                raise XlsxError('too-large')
            if root is None:
                root = el
    for chunk in _chunks(zf, name, budget):
        parser.feed(chunk)
        drain()
    parser.close()
    drain()
    if root is None:
        raise ET.ParseError('no element')
    return root


def _elements(zf, name, budget, tag):
    """Les éléments `tag` d'une grande partie (feuille, chaînes partagées), EN FLUX : chacun est rendu fermé puis vidé, et retiré de son parent ; un élément fermé hors d'un
    `tag` ouvert (une colonne, une fusion…) est vidé et retiré aussitôt. La mémoire d'un élément OUVERT est bornée à chaque ouverture (revue de Sécurisation, 23/12/2026) : au plus
    MAX_HELD éléments construits depuis le dernier libéré et MAX_DEPTH niveaux, sinon too-large — une ligne de millions de cellules vides ne s'accumule jamais."""
    parser = ET.XMLPullParser(('start', 'end'))
    stack = []
    held = inside = 0      # éléments construits depuis le dernier libéré ; `tag` ouverts

    def drain():
        nonlocal held, inside
        for event, el in parser.read_events():
            if event == 'start':
                stack.append(el)
                held += 1
                inside += el.tag == tag
                if held > MAX_HELD or len(stack) > MAX_DEPTH:
                    raise XlsxError('too-large')
                continue
            stack.pop()
            if el.tag == tag:
                inside -= 1
                yield el
            elif inside:
                continue                  # un enfant d'un `tag` ouvert : gardé jusqu'à sa fermeture
            el.clear()
            if stack:
                stack[-1].remove(el)
            held = 0
    for chunk in _chunks(zf, name, budget):
        parser.feed(chunk)
        yield from drain()
    parser.close()
    yield from drain()


def _strike(rpr):
    """Une propriété de police porte-t-elle <strike/> (et pas val="0") ?"""
    if rpr is None:
        return False
    s = rpr.find(NS + 'strike')
    return s is not None and s.get('val') not in ('0', 'false')


def _shared(zf, budget):
    """Chaînes partagées : [(texte, texte sans les passages barrés, barré ?)]."""
    if 'xl/sharedStrings.xml' not in zf.namelist():
        return []
    out = []
    for si in _elements(zf, 'xl/sharedStrings.xml', budget, NS + 'si'):
        budget.take('shared', 1)
        runs = si.findall(NS + 'r')
        if runs:
            parts = [(''.join(t.text or '' for t in r.findall(NS + 't')), _strike(r.find(NS + 'rPr'))) for r in runs]
            out.append((''.join(p for p, s in parts), ''.join(p for p, s in parts if not s), any(s for p, s in parts)))
        else:
            t = ''.join(x.text or '' for x in si.iter(NS + 't'))
            out.append((t, t, False))
    return out


def _styles(zf, budget):
    """Par indice de style de cellule (cellXfs) : (police barrée ?, format de date ?)."""
    if 'xl/styles.xml' not in zf.namelist():
        return []
    root = _tree(zf, 'xl/styles.xml', budget)
    fonts = [(f.find(NS + 'strike') is not None and f.find(NS + 'strike').get('val') not in ('0', 'false')) for f in (root.find(NS + 'fonts') if root.find(NS + 'fonts') is not None else [])]
    custom = {}
    nf = root.find(NS + 'numFmts')
    for x in (nf if nf is not None else []):
        custom[int(x.get('numFmtId'))] = x.get('formatCode') or ''
    out = []
    xfs = root.find(NS + 'cellXfs')
    for xf in (xfs if xfs is not None else []):
        fid, nid = int(xf.get('fontId') or 0), int(xf.get('numFmtId') or 0)
        code = custom.get(nid)
        is_date = nid in BUILTIN_DATE_IDS if code is None else bool(DATE_FMT.search(re.sub(r'"[^"]*"', '', code)))
        out.append((fonts[fid] if fid < len(fonts) else False, is_date))
    return out


def _col(ref):
    """Le numéro de colonne d'une référence (« GR12 » → 200) ; plus de trois lettres : au-delà de toute largeur lue (jamais un entier géant calculé)."""
    letters = re.match(r'[A-Z]+', ref).group(0)
    if len(letters) > 3:
        return MAX_COLS + 1
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def _number(text):
    """La valeur numérique comme openpyxl la rend : entier s'il n'a ni point ni exposant."""
    if re.fullmatch(r'-?\d+', text):
        return int(text)
    return float(text)


def _cell(c, shared, styles):
    """(texte, barré) d'une cellule <c>."""
    t, v, s = c.get('t'), c.find(NS + 'v'), int(c.get('s') or 0)
    style_struck, is_date = styles[s] if 0 <= s < len(styles) else (False, False)
    struck = style_struck
    text = ''
    if t == 's' and v is not None:
        full, kept, any_strike = shared[int(v.text)]
        text = kept if any_strike else full
        struck = struck or any_strike          # un passage barré d'un texte riche : retiré du texte, et la ligne le dit (strike_removed)
    elif t == 'inlineStr':
        text = ''.join(x.text or '' for x in c.iter(NS + 't'))
    elif t == 'b' and v is not None:
        text = 'True' if v.text == '1' else 'False'
    elif t in ('str', 'e') and v is not None:
        text = v.text or ''
    elif v is not None and v.text not in (None, ''):
        num = _number(v.text)
        text = str(EPOCH + dt.timedelta(days=num)) if is_date else str(num)
    if style_struck:
        text = ''                          # police barrée sur toute la cellule : sa valeur est retirée
    return text, struck


def _sheet(zf, part, shared, styles, budget):
    """[(numéro de ligne, [(texte, barré)…])…] d'une feuille, chaque ligne complétée jusqu'à la dernière colonne de la feuille ; le budget des cellules est tenu AVANT la construction des lignes."""
    rows, width = [], 0
    for row in _elements(zf, part, budget, NS + 'row'):
        if len(rows) >= MAX_ROWS:
            raise XlsxError('too-large')
        cells = {}
        for c in row.findall(NS + 'c'):
            n = _col(c.get('r'))
            if n > MAX_COLS:
                continue
            text, struck = _cell(c, shared, styles)
            budget.take('text', len(text))
            cells[n] = (text, struck)
            width = max(width, n)
        rows.append((int(row.get('r')), cells))
        budget.room('cells', len(rows) * width)      # la largeur et les lignes ne font que croître : la complétion finale est au moins ce produit (refusée avant d'être construite)
    budget.take('cells', len(rows) * width)
    return [(r, [cells.get(i, ('', False)) for i in range(1, width + 1)]) for r, cells in rows]


def _listed(zf, budget):
    """Les feuilles annoncées par xl/workbook.xml (au plus MAX_SHEETS) : [(nom, partie)]."""
    rels = {r.get('Id'): r.get('Target') for r in _tree(zf, 'xl/_rels/workbook.xml.rels', budget).findall(PKG_REL + 'Relationship')}
    listed = _tree(zf, 'xl/workbook.xml', budget).find(NS + 'sheets')
    out = []
    for sh in list(listed if listed is not None else [])[:MAX_SHEETS]:
        target = rels.get(sh.get(REL + 'id'), '')
        out.append((sh.get('name'), target.lstrip('/') if target.startswith('/') else 'xl/' + target))
    return out


def _from_zip(zf, only, names_only=False):
    """La lecture d'un classeur déjà ouvert (privée : l'entrée publique est sheets_of_zip). Chaque partie passe par _chunks (zf.open, morceaux comptés), jamais par une lecture entière."""
    if sum(i.compress_size for i in zf.infolist()) > MAX_BYTES:
        raise XlsxError('too-large')
    budget = _Budget()
    names = set(zf.namelist())
    if 'xl/workbook.xml' not in names:
        raise XlsxError('invalid')
    if names_only:
        return [n for n, part in _listed(zf, budget) if part in names]
    shared, styles = _shared(zf, budget), _styles(zf, budget)
    return [(n, _sheet(zf, part, shared, styles, budget)) for n, part in _listed(zf, budget) if part in names and (only is None or n in only)]      # une feuille hors de `only` n'est jamais décompressée


def _guarded(read):
    """`read()` sous la garde des codes fermés : XlsxError telle quelle, toute autre erreur de lecture devenue XlsxError (jamais son texte)."""
    try:
        return read()
    except XlsxError:
        raise
    except MemoryError:
        raise XlsxError('too-large') from None
    except (zipfile.BadZipFile, zlib.error, EOFError, ET.ParseError, KeyError, IndexError, ValueError, TypeError, AttributeError, ArithmeticError, RecursionError, NotImplementedError):
        raise XlsxError('invalid') from None      # un zip abîmé, un XML mal formé, une partie absente, un indice ou un nombre illisible : jamais leur texte (un nom de partie, une valeur de cellule)
    except OSError:
        raise XlsxError('unreadable') from None


def _opened(path, read):
    """`read(zf)` sur le classeur `path`, ouvert ici : la taille du fichier, puis le nombre d'entrées lu dans l'enregistrement de fin (sans annuaire), puis zip_guard.open_zip."""
    def run():
        if os.path.getsize(path) > MAX_BYTES:
            raise XlsxError('too-large')
        members = zip_guard.directory(path)
        if members and members[0] > MAX_MEMBERS:
            raise XlsxError('too-large')
        with zip_guard.open_zip(path) as zf:
            return read(zf)
    return _guarded(run)


def sheets_of_zip(zf, only=None):
    """Les feuilles d'un classeur DÉJÀ OUVERT (`zf` : un zipfile.ZipFile, par exemple sur un io.BytesIO d'une archive lue en mémoire) : ce que sheets() rend, sous les MÊMES bornes
    (le budget du classeur entier, la mémoire d'un élément ouvert, la profondeur) et les MÊMES codes fermés (XlsxError). C'est la SEULE entrée de ce lecteur pour un autre module que
    sheets() et sheet_names() : les fonctions en _ sont privées, aucun module ne les appelle ni ne recopie la lecture des cellules (une seule lecture des classeurs dans la suite).
    `only` : comme pour sheets(). Le classeur n'est pas fermé ici : il est à l'appelant. L'appelant borne le NOMBRE d'entrées du zip : l'annuaire central est lu à
    l'ouverture du ZipFile, avant tout code d'ici (Sécurisation, 23/12/2026)."""
    return _guarded(lambda: _from_zip(zf, None if only is None else set(only)))


def sheet_names(path):
    """Les noms des feuilles du classeur, dans l'ordre (seuls xl/workbook.xml et ses relations sont lus) ; XlsxError (code fermé) sinon."""
    return _opened(path, lambda zf: _from_zip(zf, None, True))


def sheets(path, only=None):
    """[(nom de feuille, [(numéro de ligne, [(texte, barré)…])…])…] ; la ligne est complétée jusqu'à la dernière colonne de la feuille par des cellules vides ('', False). `only` : un ensemble de
    noms de feuilles, les seules lues (les autres ne sont ni décompressées ni comptées dans les budgets) ; None : toutes. XlsxError (code fermé) sinon. Ouvre le fichier et lit par sheets_of_zip."""
    return _opened(path, lambda zf: sheets_of_zip(zf, only))
