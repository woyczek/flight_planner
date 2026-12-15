"""The table « model of the register → candidate ICAO codes » (SOG-0341 lot 5a): from the (maker, model) of a row of the French register, the codes of Doc 8643 that the model can be, so that the screen proposes a type
instead of making the pilot search for it.

THE RULE (version RULE, written here and nowhere else; no score, no alias table):
  n(x)        = x in capitals, accents removed, only the letters A-Z and the digits 0-9 kept;
  a Doc word  = a word (A-Z, 0-9) of a ManufacturerCode of Doc 8643; it is SIGNIFICANT when it has at least 3 characters and occurs in fewer than COMMON distinct ManufacturerCodes of the Doc (« AIRCRAFT », « AVIATION »,
                « COMPANY » are common, a make is not: the list is computed from the Doc, never written);
  the key of a type of the Doc = n(first word of its ModelFullName), the word being skipped when it is a word of its own ManufacturerCode, kept when it has at least MIN_KEY characters and a digit;
  a row (M, L) of the register, M being the maker (empty when k-anonymity left it out) and L the model, FITS a type of the Doc when
      (1) a significant word of the ManufacturerCode of the type is a word of M or of L, and
      (2) n(L), or n(L) without its leading words as long as each of them is a significant word of M or L, begins with the key of the type, and the end of the key falls on a boundary of L: its end, a character that is not a letter
          or a digit, or a change between a letter and a digit (« DR 400-120 » fits the key DR400; « 1720 » does not fit the key 172);
  the candidates of the row are the codes of the types that fit with the LONGEST key; at most MAX_CODES of them, else the row is not in the table.
  K-ANONYMITY OF THE MODEL (Sécurisation, lot 5a): the rule only looks at the BEGINNING of the model, the rest passes (« CESSNA 172 DUPONT JEAN »); a line whose maker is empty (shared by fewer than MIN_MAKER aircraft)
  is written only when its model is carried by at least MIN_MAKER aircraft of the register. Counted by `build` before writing, checked again by `rebuild` at write and at read; a line that fails is not written.
The table holds one line per distinct (maker, model) with at least one candidate: `[maker, model, [codes]]`. The maker is the one the register keeps AFTER k-anonymity (a maker shared by fewer than MIN_MAKER aircraft
is empty, as in the register); a line is rebuilt and revalidated at write like the register itself (`registry_fr.publish`); no registration, no serial number, no aerodrome, no count goes in. It is published beside the
register in the private repository of the group only (never in the archive), and kept on this workstation under data/local/registry/. The Doc 8643 comes from the cache of this workstation (© ICAO, read here, never
published as such: only the codes that a model can be).
Standard library only; every file read is untrusted data (bounded, strict)."""
import collections
import json
import os
import re
import sys
import unicodedata

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import registry_fr as R

RULE = 1
OUT_NAME = 'fr_models.json'
SOURCE = 'Registre français des immatriculations, DGAC ; OACI Doc 8643 (© OACI)'
COLUMNS = ['CONSTRUCTEUR', 'MODELE', 'CODES']
MIN_KEY = 3
COMMON = 20
MAX_CODES = 7
MAX_ROWS = 60000
MAX_BYTES = 4 * 1024 * 1024
MAX_DOC_BYTES = 16 * 1024 * 1024
MAX_DOC_ENTRIES = 30000
CODE = re.compile(r'[A-Z0-9]{2,4}')
WORD = re.compile(r'[A-Z0-9]+')
DOC_PATH = ('AircraftDB', 'icao_doc8643_cache', 'icao_doc8643_types.json')


def _up(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s.upper()) if not unicodedata.combining(c))


def _words(s):
    return WORD.findall(_up(s))


def _n(s):
    """n(x) and, for each kept character, its place in the capitals text (to see what follows a prefix)."""
    text = _up(s)
    kept = [(c, i) for i, c in enumerate(text) if c.isascii() and c.isalnum()]
    return ''.join(c for c, _i in kept), [i for _c, i in kept], text


def _boundary(text, idx, k):
    end = idx[k - 1] + 1
    if end >= len(text):
        return True
    a, b = text[end - 1], text[end]
    return not (b.isascii() and b.isalnum()) or a.isdigit() != b.isdigit()


def read_types(path):
    """The types of the Doc 8643 cache of this workstation: [(ModelFullName, ManufacturerCode, Designator)], bounded and strict (an entry that is not of the form is left out); [] when absent or unreadable."""
    try:
        if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) > MAX_DOC_BYTES:
            return []
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
    except (OSError, ValueError, RecursionError, MemoryError):
        return []
    out = []
    for t in (doc if isinstance(doc, list) else [])[:MAX_DOC_ENTRIES]:
        if isinstance(t, dict) and all(isinstance(t.get(k), str) for k in ('ModelFullName', 'ManufacturerCode', 'Designator')) and CODE.fullmatch(t['Designator']) and len(t['ModelFullName']) <= 120 and len(t['ManufacturerCode']) <= 120:
            out.append((t['ModelFullName'], t['ManufacturerCode'], t['Designator']))
    return out


def _index(types):
    """(significant(word), by_head): the keys of the types, by their first two characters."""
    count = collections.Counter()
    for m in {t[1] for t in types}:
        for w in set(_words(m)):
            count[w] += 1
    significant = lambda w: len(w) >= 3 and count[w] < COMMON  # noqa: E731
    by_head = collections.defaultdict(list)
    for name, maker, code in types:
        mine = {w for w in _words(maker) if significant(w)}
        toks = name.split()
        if len(toks) > 1 and _n(toks[0])[0] in {_n(w)[0] for w in _words(maker)}:
            toks = toks[1:]
        key = _n(toks[0])[0] if toks else ''
        if len(key) >= MIN_KEY and any(c.isdigit() for c in key):
            by_head[key[:2]].append((key, code, mine))
    return significant, by_head


def fits(maker, model, significant, by_head):
    """The candidate codes of the row (maker, model) by the rule: a sorted list (empty when nothing fits or more than MAX_CODES do)."""
    mine = {w for w in _words(maker) + _words(model) if significant(w)}
    nl, idx, text = _n(model)
    starts, at = {0}, 0
    for w in _words(model):      # the leading words that are significant words of the maker or of the model (« MORANE SAULNIER MS 502 »): the key may follow any of them
        if w not in mine or not nl.startswith(w, at) or len(nl) <= at + len(w):
            break
        at += len(w)
        starts.add(at)
    found = [e for st in starts for e in by_head.get(nl[st:st + 2], []) if nl.startswith(e[0], st) and _boundary(text, idx, st + len(e[0])) and e[2] & mine]
    if not found:
        return []
    longest = max(len(e[0]) for e in found)
    codes = sorted({e[1] for e in found if len(e[0]) == longest})
    return codes if len(codes) <= MAX_CODES else []


def build(rows, types):
    """The lines of the table from the rows of the register (rebuilt: five cells, k-anonymity applied) and the types of the Doc: [[maker, model, [codes]]], sorted, one per distinct (maker, model)."""
    significant, by_head = _index(types)
    carried = collections.Counter(r[2] for r in rows)
    seen, out = set(), []
    for r in rows:
        key = (r[1], r[2])
        if key in seen:
            continue
        seen.add(key)
        if not r[1] and carried[r[2]] < R.MIN_MAKER:
            continue
        codes = fits(r[1], r[2], significant, by_head)
        if codes:
            out.append([r[1], r[2], codes])
    out.sort()
    return out


def rebuild(doc, rows):
    """The lines of a table read from a file (or about to be written), rebuilt as untrusted input: exactly the three columns, a maker that is empty or one that the register keeps (shared by at least MIN_MAKER
    aircraft among `rows`, the rows of the register; with `rows` None the makers are not compared), a model of the register's form, one to MAX_CODES codes of the form of a designator, distinct lines. (lines, date) or None."""
    if not isinstance(doc, dict) or doc.get('columns') != COLUMNS or doc.get('rule') != RULE or not isinstance(doc.get('rows'), list) or len(doc['rows']) > MAX_ROWS:
        return None
    kept = carried = None
    if rows is not None:
        who = collections.defaultdict(set)
        for r in rows:
            who[r[1]].add(r[0])
        kept = {m for m, s in who.items() if m and len(s) >= R.MIN_MAKER}
        carried = collections.Counter(r[2] for r in rows)
    out, seen = [], set()
    for r in doc['rows']:
        if not (isinstance(r, list) and len(r) == 3 and isinstance(r[0], str) and isinstance(r[1], str) and isinstance(r[2], list) and 1 <= len(r[2]) <= MAX_CODES
                and all(isinstance(c, str) and CODE.fullmatch(c) for c in r[2])):
            continue
        maker, model = R._clean(r[0]), R._clean(r[1])
        if not model or (kept is not None and maker and maker not in kept) or (carried is not None and not maker and carried[model] < R.MIN_MAKER) or (maker, model) in seen:
            continue
        seen.add((maker, model))
        out.append([maker, model, sorted(set(r[2]))])
    out.sort()
    date = doc.get('date') if isinstance(doc.get('date'), str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', doc['date'], re.A) else ''
    return out, date


def _document(lines, date):
    return {'schema': 1, 'source': SOURCE, 'date': date, 'rule': RULE, 'columns': COLUMNS, 'rows': lines}


def _write(folder, root, doc):
    """Atomically, under `folder`, which is neither a link nor outside `root` (the data repository can hold a link committed by a pilot)."""
    path = os.path.join(folder, OUT_NAME)
    tmp = path + '.tmp'
    try:
        if any(R._is_link(x) for x in (folder, path, tmp)) or (os.path.lexists(folder) and not os.path.isdir(folder)):
            raise R.RegistryError('write')
        os.makedirs(folder, exist_ok=True)
        if root is not None and os.path.normcase(os.path.realpath(folder)) != os.path.join(os.path.normcase(os.path.realpath(root)), R.REPO_FOLDER):
            raise R.RegistryError('write')
        body = json.dumps(doc, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')
        if len(body) > MAX_BYTES:
            raise R.RegistryError('size')
        try:
            with open(tmp, 'wb') as f:
                f.write(body)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            try:
                if os.path.lexists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
    except OSError:
        raise R.RegistryError('write') from None
    return len(body)


def update(data_dir, publish, root=None):
    """The table made from the register kept on this workstation (`data/local/registry/fr_immat.json`) and the Doc 8643 cache of the suite (`root`/AircraftDB/icao_doc8643_cache/): written under data/local/registry/ and,
    when `publish`, in the registry folder of the data repository. { lines, published } | { lines: 0, why: 'no-doc' | 'no-register' | ... } — never an exception, nothing guessed when the Doc is absent."""
    local = os.path.join(str(data_dir), 'local', 'registry')
    types = read_types(os.path.join(root or os.path.dirname(TOOLS), *DOC_PATH))
    if not types:
        return {'lines': 0, 'why': 'no-doc'}
    try:
        with open(os.path.join(local, R.OUT_NAME), encoding='utf-8') as f:
            rows, _blanked, date = R.rebuild(json.load(f))
    except (OSError, ValueError, RecursionError, MemoryError):
        return {'lines': 0, 'why': 'no-register'}
    except R.RegistryError as e:
        return {'lines': 0, 'why': e.code}
    lines = build(rows, types)
    checked = rebuild(_document(lines, date), rows)      # what is written is rebuilt like what is read, the makers compared with the register's
    if checked is None or len(checked[0]) != len(lines):
        return {'lines': 0, 'why': 'invalid'}
    doc = _document(checked[0], date)
    try:
        _write(local, None, doc)
        if publish:
            _write(os.path.join(str(data_dir), R.REPO_FOLDER), str(data_dir), doc)
    except R.RegistryError as e:
        return {'lines': len(lines), 'published': False, 'why': e.code}
    return {'lines': len(lines), 'published': bool(publish)}


_cache = {}


def _load(path, key_name, register):
    """The table of `path`, rebuilt like at write against the rows of `register` (the register of the same place, already rebuilt: its makers are kept, its models counted); None without a register to compare with."""
    if not register or not isinstance(register.get('rows'), list):
        return None
    try:
        if R._is_link(path) or not os.path.isfile(path):
            return None
        st = os.stat(path)
        if st.st_size > MAX_BYTES:
            return None
    except OSError:
        return None
    key = (path, st.st_mtime_ns, st.st_size, id(register))
    if _cache.get(key_name, (None,))[0] != key:
        try:
            with open(path, encoding='utf-8') as f:
                got = rebuild(json.load(f), register['rows'])
        except (OSError, ValueError, RecursionError, MemoryError, IndexError, TypeError, KeyError):
            return None
        _cache[key_name] = (key, None if got is None else {(m, l): c for m, l, c in got[0]})
    return _cache[key_name][1]


def load(data_dir):
    """The table kept on this workstation as { (maker, model): [codes] }, or None."""
    local = os.path.join(str(data_dir), 'local', 'registry')
    return _load(os.path.join(local, OUT_NAME), 'local', R.load(local))


def load_published(data_dir):
    """The table PUBLISHED in the data repository, as untrusted data (any pilot can write there): neither the folder nor the file is a link, the folder is the real one; { (maker, model): [codes] } or None."""
    folder = os.path.join(str(data_dir), R.REPO_FOLDER)
    try:
        if R._is_link(folder) or not os.path.isdir(folder) or os.path.normcase(os.path.realpath(folder)) != os.path.join(os.path.normcase(os.path.realpath(str(data_dir))), R.REPO_FOLDER):
            return None
    except OSError:
        return None
    return _load(os.path.join(folder, OUT_NAME), 'published', R.load_published(str(data_dir)))
