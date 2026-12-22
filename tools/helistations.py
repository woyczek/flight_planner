"""The heliports of the SIA list (SOG-0844): the reader of THE document of the SIA (the list of the codes of the heliports of mainland France, a PDF), and the file that is derived from it.

The shape of the document (Q-0335, read once on 9 Dec 2026 by the agreement of the ergonomist; nothing of its content is kept here): a text per page; a header of four bilingual columns repeated on every page (the plain name of the
heliport, the former identifier, the former VAC H name, the new identifier and the new VACH name); ONE LINE PER HELIPORT, the columns separated by single spaces:
`<NAME in capitals, no accent, free words> <former identifier LFH + number> [<former VAC H name H + 3 letters>] <new identifier LF + 3 digits>`. The former VAC H name is sometimes missing. The line is read FROM THE END (the
extraction keeps no column border); a line that does not end with a new identifier (the header, « Page n / N », the title of a section, a blank) is not a row. No position is in the list: the base of AeroDB holds it.

What is kept: EVERY row of the list (the user, 22 Dec 2026: « on garde un code pour toutes les helistations du SIA »; version 2 of the file): the NEW identifier, the former one as an alias, the published name, the date of the edition,
and ONE closed fact, `hospital` (true or false), computed by the CLOSED hospital pattern of 7 Dec (the user's own, unchanged): the name, with accents and case folded, holds `hospitalier` or `hopital` followed by a space or by the end
of the name (not « CHU », not a clinic). No position, no VAC H name. The medical-mission layer (`hospitalHeliports()`) keeps reading the hospital rows only; the link of the codes reads them all.
The derived file `data/helistations/fr.json`: { schema: 'helistations-sia', version: 2, country: 'fr', edition: 'AAAA-MM-JJ', helistations: [{ id, alias?, name, hospital }] }; `alias` is absent when the list gives no former identifier.
Version 1 (the hospital rows only, no `hospital` key) is still read by the page until the next take; it is never written again.
The document is the one file that the user takes from his Downloads (`code_helistations_*.pdf`, the most recent): the verb copies it, bounded, to the one name under data/local/upload/ (the bounded child reads nothing else).
The PDF is read in the bounded child of `tools/pdf_guard.py` (never pypdf here). Standard library only."""
import os
import re
import sys
import unicodedata

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

SCHEMA = 'helistations-sia'
VERSION = 2
OLD_VERSION = 1                                                 # the file of the first lot (hospital rows only): read by the page, never written
PATTERN = 'code_helistations_*.pdf'                             # the name of the document in Downloads (lower case compared; the browser may add « (1) »)
NAME = re.compile(r'^[\w .()+-]{1,150}\Z', re.A)
LIST_URL = 'https://www.sia.aviation-civile.gouv.fr/media/news/file//c/o/code_helistations_m_tropole_12_juin_2025.pdf'      # the address of the list that the user gave (SOG-0844), the same as `page.url` of the source `sia_helistations` of the catalogue (a case compares them); the launcher takes the document there (P4, 23 Dec 2026)
LIST_NAME = LIST_URL.rsplit('/', 1)[1]                          # the last component of the address; the edition of the list is read from it
UPLOAD_NAME = 'helistations-sia.pdf'                            # the PDF where the launcher keeps it, under data/local/upload/ (never published)
MAX_ITEMS = 3000                                                # the list of mainland France holds some hundreds of heliports, all of them kept: a file over this is not this list
MAX_PAGES = 200
MAX_NAME = 120
NEW = re.compile(r'LF\d{3}', re.A)
OLD = re.compile(r'LFH\d{1,3}', re.A)
OLD_VAC = re.compile(r'H[A-Z]{3}', re.A)
HOSPITAL = re.compile(r'(?:hospitalier|hopital)(?: |$)')
MONTHS = {'janvier': 1, 'fevrier': 2, 'mars': 3, 'avril': 4, 'mai': 5, 'juin': 6, 'juillet': 7, 'aout': 8, 'septembre': 9, 'octobre': 10, 'novembre': 11, 'decembre': 12}
EDITION = re.compile(r'\d{4}-\d{2}-\d{2}', re.A)
KEYS = ('schema', 'version', 'country', 'edition', 'helistations')


class Refused(ValueError):
    """A file or a document that is not the list (the message is said as it is)."""


def fold(text):
    """Accents and case folded, white space folded to one space, stripped: NFKD, combining marks removed, casefold."""
    t = unicodedata.normalize('NFKD', str(text)[:400])
    t = ''.join(ch for ch in t if not unicodedata.combining(ch)).casefold()
    return re.sub(r'\s+', ' ', t).strip()


def clean_text(text, limit=MAX_NAME):
    """A published name: no control, bidirectional or invisible character, no `<` or `>`, white space folded, bounded."""
    t = re.sub(r'[؜​-‏‪-‮⁠-⁤⁦-⁯￹-￻﻿]', '', str(text))
    t = re.sub(r'[\x00-\x1f\x7f-\x9f<>]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()[:limit]


def edition_of(name):
    """The date of the edition from the last component of the address (« …_12_juin_2025.pdf » → '2025-06-12'), or None."""
    m = re.search(r'(?:^|_)(\d{1,2})_([a-z]+)_(\d{4})(?:\.|$)', re.sub(r' \(\d{1,3}\)(?=\.[a-z]+$)', '', fold(os.path.basename(str(name)))).replace(' ', '_'), re.A)      # « … (1).pdf »: the copy that a browser numbers
    if not m or m.group(2) not in MONTHS or not 1 <= int(m.group(1)) <= 31:
        return None
    return '%s-%02d-%02d' % (m.group(3), MONTHS[m.group(2)], int(m.group(1)))


def is_hospital(name):
    return bool(HOSPITAL.search(fold(name)))


def row_of(line):
    """(id, alias, name) of one line of text, or None when the line is not a row (it does not end with a new identifier, or it has no name)."""
    t = line.split()
    if len(t) < 2 or not NEW.fullmatch(t[-1]):
        return None
    ident, j, alias = t[-1], len(t) - 2, ''
    if j >= 1 and OLD_VAC.fullmatch(t[j]) and OLD.fullmatch(t[j - 1]):      # the former VAC H name is only taken after the former identifier that it goes with
        j -= 1
    if j >= 0 and OLD.fullmatch(t[j]):
        alias, j = t[j], j - 1
    name = clean_text(' '.join(t[:j + 1]))
    return (ident, alias, name) if name else None


def rows(texts):
    """(rows, rejected): every row of the list, in the order of the document; a row with no name is counted, not kept."""
    out, rejected = [], 0
    for text in texts[:MAX_PAGES]:
        for line in str(text).splitlines():
            t = line.split()
            if len(t) >= 1 and NEW.fullmatch(t[-1]):
                r = row_of(line)
                if r:
                    out.append(r)
                else:
                    rejected += 1
    return out, rejected


def compile_doc(texts, edition):
    """(doc, stats) from the texts of the pages: every heliport of the list, one per new identifier (the first one stays, the others are counted `duplicates`), sorted by identifier, each with its `hospital` fact.
    stats: { listed (rows of the list), kept (rows of the file), hospital (of them, the hospital ones), duplicates, rejected }."""
    if not isinstance(edition, str) or not EDITION.fullmatch(edition):
        raise Refused('edition')
    found, rejected = rows(texts)
    if not found:
        raise Refused('not-the-list')
    kept, duplicates = {}, 0
    for ident, alias, name in found:
        if ident in kept:
            duplicates += 1
            continue
        kept[ident] = {'id': ident, **({'alias': alias} if alias else {}), 'name': name, 'hospital': is_hospital(name)}
    if len(kept) > MAX_ITEMS:
        raise Refused('too-many')
    doc = {'schema': SCHEMA, 'version': VERSION, 'country': 'fr', 'edition': edition, 'helistations': [kept[k] for k in sorted(kept)]}
    return doc, {'listed': len(found), 'kept': len(kept), 'hospital': sum(1 for h in kept.values() if h['hospital']), 'duplicates': duplicates, 'rejected': rejected}


def check(doc):
    """The document, or Refused: the exact shape that compile_doc writes (the file of the data repository is untrusted: a key more, a shape of another kind, an identifier out of its form, a duplicate)."""
    if not isinstance(doc, dict) or set(doc) != set(KEYS) or doc['schema'] != SCHEMA or doc['version'] != VERSION or doc['country'] != 'fr':
        raise Refused('shape')
    if not isinstance(doc['edition'], str) or not EDITION.fullmatch(doc['edition']) or not isinstance(doc['helistations'], list) or len(doc['helistations']) > MAX_ITEMS:
        raise Refused('shape')
    seen = set()
    for h in doc['helistations']:
        if not isinstance(h, dict) or not set(h) <= {'id', 'alias', 'name', 'hospital'} or not {'id', 'name', 'hospital'} <= set(h) or not isinstance(h['hospital'], bool) or not isinstance(h['id'], str) or not NEW.fullmatch(h['id']) or h['id'] in seen:
            raise Refused('shape')
        if 'alias' in h and (not isinstance(h['alias'], str) or not OLD.fullmatch(h['alias'])):
            raise Refused('shape')
        if not isinstance(h['name'], str) or not h['name'] or h['name'] != clean_text(h['name']):
            raise Refused('shape')
        seen.add(h['id'])
    return doc


def read_pdf(data, path):
    """The texts of the pages of the PDF at `path` (a file of data/local/upload/), read in the bounded child of pdf_guard; Refused('unreadable') when it cannot be read."""
    import pdf_guard
    try:
        res = pdf_guard.read_many(str(data), [str(path)], pack=1, timeout=180)[0]
    except (pdf_guard.PdfError, OSError, ValueError):
        raise Refused('unreadable') from None
    if not isinstance(res, dict) or 'error' in res or not isinstance(res.get('texts'), list) or not 1 <= len(res['texts']) <= MAX_PAGES or not all(isinstance(t, str) for t in res['texts']):
        raise Refused('unreadable')
    return res['texts']
