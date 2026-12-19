"""Le VERROU du paquet Windows « tout en un » (data.11, lot 1) : UN format texte, UN analyseur strict, la fermeture des dépendances, les refus.

Ce module ne fait QUE lire et juger un texte : aucun réseau, aucun sous-processus, aucune écriture, aucun import d'une bibliothèque qu'il décrit ; bibliothèque standard seulement. Il n'est appelé par rien au démarrage
(lot 1 : du travail non branché ; la fabrication, le consentement, le téléchargement et le lanceur viennent aux lots suivants). Conditions de Sécurisation (19/12/2026) : P1, P2, P13, V2, V3, V4, V5, W1.

Le fichier (tools/python_package.lock, un fichier texte, aucun binaire) est sa propre forme CANONIQUE : l'analyseur refuse tout fichier qui n'est pas, octet pour octet (fins de ligne CRLF d'un dépôt Windows mises à part),
ce que `canonical()` rend de ce qu'il a lu. Donc : ni note, ni ligne vide, ni espace en trop, ni ordre libre. Les lignes, dans cet ordre :

  meta format=1 date=AAAA-MM-JJ python=3.X.N
  python version=3.X.N url=https://www.python.org/ftp/python/3.X.N/python-3.X.N-embed-amd64.zip size=… sha256=… licence=…
  pkg name=… version=… url=https://files.pythonhosted.org/packages/xx/yy/<60 hexa>/<roue>.whl size=… sha256=… licence=… embeds=… requires=…       (triées par nom)
  floor name=… min=…                                                                                                                                 (une par paquet, triées par nom)

  · `name` est la forme normalisée (PEP 503 : minuscules, « - »), dans la liste FERMÉE NAMES ; `version` et `min` sont des versions EXACTES de chiffres et de points (jamais « >= », « ~= », « * ») ;
  · l'URL d'une roue est contrôlée par un motif strict, l'hôte exact files.pythonhosted.org, et le nom de la roue (nom, version, étiquette) doit dire ce que dit la ligne ; une sdist, une étiquette hors liste, une roue à
    numéro de construction sont refusées ; celle de Python est www.python.org, la version exacte 3.X.N, X AU MOINS le plancher de tools/python_floor.py (MIN_PYTHON), lu à chaque analyse : la branche du paquet est celle de la ligne `meta`, jamais une branche figée ici, et les étiquettes
    de roue admises suivent cette branche (cp3X, abi3 jusqu'à 3X) ;
  · `requires` liste, normalisés et triés, tous les Requires-Dist évalués par celui qui fait le verrou pour la branche du verrou (cp3X) / win_amd64 (« - » si aucun) ; le verrou est CLOS : chacun est une ligne `pkg` du verrou (P2) ;
  · `licence` et `embeds` (les bibliothèques embarquées dans la roue : OpenSSL, PDFium, libjpeg…) ne portent que des jetons de la liste FERMÉE LICENCES, joints par « + » (P13) : une AGPL, une GPL, une clause non
    commerciale, ou un jeton inconnu, refusent le verrou entier ;
  · `floor` : la version minimale de compatibilité de chaque paquet (V5) ; un paquet du verrou sous son propre plancher est refusé.

Le refus est TOUJOURS un code fermé (LockRefused.code, REASONS) et un numéro de ligne : jamais un morceau du fichier, jamais un texte venu d'ailleurs. Le fichier est lu BORNÉ (MAX_BYTES avant lecture), en ASCII strict ;
un fichier entier est refusé pour un seul écart (un verrou douteux ne fabrique rien)."""
import datetime
import hashlib
import os
import re
import stat
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import python_floor  # noqa: E402  (le plancher de Python : lu à chaque analyse, copié nulle part)

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'python_package.lock')       # le verrou du dépôt : la fabrication du PROCHAIN paquet, et la date d'un paquet plus récent (V3) ; jamais lu pour juger un paquet déjà fait
FORMAT = '1'
MAX_BYTES = 32768
MAX_LINES = 120
MAX_LINE = 600
MAX_PACKAGES = 24
MAX_WHEEL = 120 * 1024 ** 2          # une roue : 120 Mo au plus
MAX_PYTHON = 40 * 1024 ** 2          # le Python embarquable : 40 Mo au plus
MAX_TOTAL = 200 * 1024 ** 2          # le plafond global de P5, MESURÉ par le verrou : la somme des tailles qu'il déclare
MIN_YEAR = 2026
MAX_YEAR = 2100       # une date en 2999 rendrait « un paquet plus récent existe » vrai pour toujours (Sécurisation, remarque 2 du lot 1)
HOSTS = ('www.python.org', 'files.pythonhosted.org')      # les deux seuls hôtes que le paquet contacte (P4)
NAMES = ('cffi', 'charset-normalizer', 'cryptography', 'pdfminer-six', 'pdfplumber', 'pillow', 'pycparser', 'pypdf', 'pypdfium2')      # la liste FERMÉE : le groupe PDF et ce que sa fermeture trouve
ROOTS = ('pdfminer-six', 'pdfplumber', 'pillow', 'pypdf', 'pypdfium2')      # les cinq que l'utilisateur lit (les quatre autres n'y sont que par fermeture) : tous doivent y être
LICENCES = ('Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'FTL', 'HPND', 'IJG', 'MIT', 'MIT-CMU', 'PSF-2.0', 'Zlib')      # la liste FERMÉE (P13) ; ni GPL, ni AGPL, ni « non commercial » n'y entrent
REASONS = {
    'size': 'fichier trop gros ou illisible',
    'encoding': 'fichier non ASCII, ou fins de ligne non admises',
    'format': 'fichier qui n\u2019est pas la forme canonique (ligne vide, espace, note, ordre)',
    'lines': 'trop de lignes, ligne trop longue ou fichier vide',
    'kind': 'ligne d\u2019un genre inconnu ou hors de sa place',
    'keys': 'clés absentes, en trop ou dans le désordre',
    'meta': 'ligne meta refusée (format, date ou version de Python)',
    'python': 'ligne python refusée (adresse, version, taille ou empreinte)',
    'name': 'nom hors de la liste fermée, ou répété',
    'version': 'version qui n\u2019est pas exacte',
    'url': 'adresse hors du motif strict, ou qui ne dit pas la roue de la ligne',
    'tag': 'étiquette de roue hors de la liste (sdist, roue d\u2019une autre plate-forme)',
    'sha256': 'empreinte qui n\u2019est pas 64 chiffres hexadécimaux',
    'bytes': 'taille hors des bornes',
    'total': 'tailles dont la somme dépasse le plafond',
    'licence': 'licence hors de la liste fermée (ou GPL, AGPL, non commerciale)',
    'requires': 'dépendance mal écrite',
    'closure': 'dépendance absente du verrou : le verrou n\u2019est pas clos',
    'roots': 'un paquet que l\u2019utilisateur lit manque',
    'floor': 'plancher absent, en trop, mal écrit, ou paquet sous son plancher',
}
_VERSION = re.compile(r'[0-9]{1,9}(?:\.[0-9]{1,9}){0,3}')
_SHA = re.compile(r'[0-9a-f]{64}')
_DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')
_PYVER = re.compile(r'3\.([1-9][0-9]?)\.(?:0|[1-9][0-9]?)')
_VALUE = re.compile(r'[A-Za-z0-9._/:+,-]{1,400}')
_PYURL = re.compile(r'https://www\.python\.org/ftp/python/(3\.[1-9][0-9]?\.(?:0|[1-9][0-9]?))/python-(3\.[1-9][0-9]?\.(?:0|[1-9][0-9]?))-embed-amd64\.zip')
_WHEEL = re.compile(r'https://files\.pythonhosted\.org/packages/[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{60}/([A-Za-z0-9_.+-]{1,200}\.whl)')
_ABI3 = re.compile(r'cp3([0-9]{1,2})-abi3-win_amd64')
_NUMBER = re.compile(r'[1-9][0-9]{0,12}')
KEYS = {
    'meta': ('format', 'date', 'python'),
    'python': ('version', 'url', 'size', 'sha256', 'licence'),
    'pkg': ('name', 'version', 'url', 'size', 'sha256', 'licence', 'embeds', 'requires'),
    'floor': ('name', 'min'),
}


class LockRefused(ValueError):
    """Le verrou est refusé : un code FERMÉ (REASONS) et le numéro de la ligne (0 : le fichier entier). Aucun contenu du fichier n'entre dans le message."""

    def __init__(self, code, line=0):
        self.code = code if code in REASONS else 'format'
        self.line = line if isinstance(line, int) and 0 <= line <= MAX_LINES else 0
        ValueError.__init__(self, f'verrou refuse : {self.code}' + (f' (ligne {self.line})' if self.line else ''))


def normalize(name):
    """La forme normalisée d'un nom de paquet (PEP 503)."""
    return re.sub(r'[-_.]+', '-', name).lower()


def _ver(value):
    return tuple(int(x) for x in value.split('.'))


def _date(value, code='meta', line=0):
    if not _DATE.fullmatch(value):
        raise LockRefused(code, line)
    try:
        d = datetime.date(int(value[:4]), int(value[5:7]), int(value[8:10]))
    except ValueError:
        raise LockRefused(code, line) from None
    if not MIN_YEAR <= d.year <= MAX_YEAR:
        raise LockRefused(code, line)
    return d


def _number(value, low, high, code, line):
    if not _NUMBER.fullmatch(value) or not low <= int(value) <= high:
        raise LockRefused(code, line)
    return int(value)


def _licences(value, line):
    """Une liste de jetons joints par « + » ; « - » : aucun (embeds seulement)."""
    if value == '-':
        return ()
    tokens = value.split('+')
    if not tokens or any(t not in LICENCES for t in tokens) or tokens != sorted(set(tokens)):
        raise LockRefused('licence', line)
    return tuple(tokens)


def python_minor(version):
    """Le « X » d'un Python « 3.X.N » du verrou, ou None : la forme n'est pas celle-là, ou X est SOUS le plancher de tools/python_floor.py (MIN_PYTHON, relu à chaque appel : le plancher n'est copié nulle part)."""
    m = _PYVER.fullmatch(version) if isinstance(version, str) else None
    if not m or python_floor.MIN_PYTHON[0] != 3 or int(m.group(1)) < python_floor.MIN_PYTHON[1]:
        return None
    return int(m.group(1))


def _tag_ok(tag, minor):
    """Une étiquette de roue admise POUR LA BRANCHE 3.`minor` : la roue de cette branche (cp3X), abi3 jusqu'à elle, ou sans code natif ; jamais celle d'une autre branche."""
    if tag in ('py3-none-any', f'cp3{minor}-cp3{minor}-win_amd64', 'py3-none-win_amd64'):
        return True
    m = _ABI3.fullmatch(tag)
    return bool(m) and 0 <= int(m.group(1)) <= minor


def _fields(kind, rest, line):
    """{ clé: valeur } d'une ligne « genre k=v k=v … » : les clés EXACTEMENT celles du genre, dans l'ordre, une espace entre deux, chaque valeur au jeu de caractères fermé."""
    keys = KEYS[kind]
    parts = rest.split(' ')
    if len(parts) != len(keys):
        raise LockRefused('keys', line)
    out = {}
    for key, part in zip(keys, parts):
        head, sep, value = part.partition('=')
        if head != key or sep != '=' or not _VALUE.fullmatch(value) or '=' in value:
            raise LockRefused('keys', line)
        out[key] = value
    return out


def _wheel_url(url, name, version, line, minor):
    m = _WHEEL.fullmatch(url)
    if not m:
        raise LockRefused('url', line)
    parts = m.group(1)[:-len('.whl')].split('-')
    if len(parts) != 5:                       # nom-version-py-abi-plateforme : un numéro de construction (6 parties) n'est pas admis
        raise LockRefused('url', line)
    if normalize(parts[0]) != name or parts[1] != version:
        raise LockRefused('url', line)
    if not _tag_ok('-'.join(parts[2:]), minor):
        raise LockRefused('tag', line)


def parse(text):
    """Le verrou lu : { date, python: { version, url, size, sha256, licence }, packages: { nom: { … } }, floors: { nom: version }, fingerprint } ; LockRefused (code fermé, ligne) au premier écart.

    `text` est le contenu du fichier (str) ; les fins de ligne CRLF d'un dépôt Windows sont ramenées à LF AVANT l'analyse, l'empreinte est celle de la forme canonique."""
    if not isinstance(text, str):
        raise LockRefused('encoding')
    if len(text) > MAX_BYTES:
        raise LockRefused('size')
    try:
        text.encode('ascii')
    except UnicodeEncodeError:
        raise LockRefused('encoding') from None
    text = text.replace('\r\n', '\n')
    if '\r' in text or '\t' in text or '\x00' in text:
        raise LockRefused('encoding')
    if not text.endswith('\n') or text.endswith('\n\n'):
        raise LockRefused('format')
    lines = text[:-1].split('\n')
    if not lines or len(lines) > MAX_LINES or any(len(x) > MAX_LINE for x in lines):
        raise LockRefused('lines')
    lock = {'packages': {}, 'floors': {}}
    last = {'pkg': '', 'floor': ''}
    seen = []
    for number, raw in enumerate(lines, 1):
        kind, sep, rest = raw.partition(' ')
        if not sep or kind not in KEYS or raw != raw.strip() or '  ' in raw:
            raise LockRefused('kind' if kind not in KEYS else 'format', number)
        f = _fields(kind, rest, number)
        if kind == 'meta':
            if seen or f['format'] != FORMAT or python_minor(f['python']) is None:
                raise LockRefused('meta', number)
            lock['date'] = _date(f['date'], 'meta', number).isoformat()
            lock['python_version'] = f['python']
        elif kind == 'python':
            if seen != ['meta']:
                raise LockRefused('kind', number)
            m = _PYURL.fullmatch(f['url'])
            if not m or m.group(1) != m.group(2) or m.group(1) != f['version'] or f['version'] != lock['python_version']:
                raise LockRefused('python', number)
            if not _SHA.fullmatch(f['sha256']):
                raise LockRefused('sha256', number)
            lock['python'] = {'version': f['version'], 'url': f['url'], 'size': _number(f['size'], 1, MAX_PYTHON, 'bytes', number), 'sha256': f['sha256'], 'licence': _licences(f['licence'], number)}
            if lock['python']['licence'] == ():
                raise LockRefused('licence', number)
        elif kind == 'pkg':
            if 'python' not in lock or 'floor' in seen:
                raise LockRefused('kind', number)
            name = f['name']
            if name not in NAMES or name in lock['packages'] or name <= last['pkg']:
                raise LockRefused('name', number)
            if not _VERSION.fullmatch(f['version']):
                raise LockRefused('version', number)
            _wheel_url(f['url'], name, f['version'], number, python_minor(lock['python_version']))
            if not _SHA.fullmatch(f['sha256']):
                raise LockRefused('sha256', number)
            licence = _licences(f['licence'], number)
            if not licence:
                raise LockRefused('licence', number)
            requires = () if f['requires'] == '-' else tuple(f['requires'].split(','))
            if requires and (any(r not in NAMES or r == name for r in requires) or list(requires) != sorted(set(requires))):
                raise LockRefused('requires', number)
            last['pkg'] = name
            lock['packages'][name] = {'version': f['version'], 'url': f['url'], 'size': _number(f['size'], 1, MAX_WHEEL, 'bytes', number), 'sha256': f['sha256'],
                                      'licence': licence, 'embeds': _licences(f['embeds'], number), 'requires': requires}
            if len(lock['packages']) > MAX_PACKAGES:
                raise LockRefused('lines', number)
        else:
            if not lock['packages']:
                raise LockRefused('kind', number)
            name = f['name']
            if name not in lock['packages'] or name in lock['floors'] or name <= last['floor'] or not _VERSION.fullmatch(f['min']):
                raise LockRefused('floor', number)
            last['floor'] = name
            lock['floors'][name] = f['min']
        if kind not in seen:
            seen.append(kind)
    if seen != ['meta', 'python', 'pkg', 'floor'] or set(lock['floors']) != set(lock['packages']):
        raise LockRefused('floor' if 'pkg' in seen else 'kind')
    if any(p not in lock['packages'] for p in ROOTS):
        raise LockRefused('roots')
    for name, p in lock['packages'].items():
        if any(r not in lock['packages'] for r in p['requires']):
            raise LockRefused('closure')
        if _ver(p['version']) < _ver(lock['floors'][name]):
            raise LockRefused('floor')
    if lock['python']['size'] + sum(p['size'] for p in lock['packages'].values()) > MAX_TOTAL:
        raise LockRefused('total')
    if canonical(lock) != text:
        raise LockRefused('format')
    lock['fingerprint'] = hashlib.sha256(canonical(lock).encode('ascii')).hexdigest()
    return lock


def canonical(lock):
    """Le texte canonique d'un verrou lu : celui que `parse` accepte ; l'empreinte (`fingerprint`) est son sha256 ; c'est aussi lui que la fabrication donnera à pip, régénéré des valeurs analysées (P1)."""
    py = lock['python']
    out = [f"meta format={FORMAT} date={lock['date']} python={lock['python_version']}",
           f"python version={py['version']} url={py['url']} size={py['size']} sha256={py['sha256']} licence={'+'.join(py['licence'])}"]
    for name in sorted(lock['packages']):
        p = lock['packages'][name]
        out.append(f"pkg name={name} version={p['version']} url={p['url']} size={p['size']} sha256={p['sha256']} licence={'+'.join(p['licence'])} "
                   f"embeds={'+'.join(p['embeds']) or '-'} requires={','.join(p['requires']) or '-'}")
    for name in sorted(lock['floors']):
        out.append(f"floor name={name} min={lock['floors'][name]}")
    return '\n'.join(out) + '\n'


def read(path=None):
    """Le verrou d'un fichier : lu BORNÉ (MAX_BYTES + 1 octets, jamais plus), un vrai fichier (ni lien, ni jonction, ni dossier), ASCII strict ; LockRefused sinon. Aucun chemin n'est dit dans le refus."""
    path = path or FILE
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400 or not stat.S_ISREG(st.st_mode) or st.st_size > MAX_BYTES:
            raise LockRefused('size')
        with open(path, 'rb') as f:
            now = os.fstat(f.fileno())      # le fichier OUVERT est celui que lstat a jugé (un lien posé entre les deux : refusé ; st_ino / st_dev quand le système les donne)
            if not stat.S_ISREG(now.st_mode) or (st.st_ino and now.st_ino and (st.st_ino, st.st_dev) != (now.st_ino, now.st_dev)):
                raise LockRefused('size')
            raw = f.read(MAX_BYTES + 1)
    except OSError:
        raise LockRefused('size') from None
    if len(raw) > MAX_BYTES:
        raise LockRefused('size')
    try:
        return parse(raw.decode('ascii'))
    except UnicodeDecodeError:
        raise LockRefused('encoding') from None


def folder_name(lock):
    """Le nom du dossier du Python d'un paquet, CONSTRUIT de la date et des 8 premiers chiffres de l'empreinte du verrou (W1) : python-AAAA-MM-JJ-<8 hexa>, jamais copié d'un texte."""
    return f"python-{lock['date']}-{lock['fingerprint'][:8]}"


def below_floor(copy, repo):
    """Les paquets de la COPIE du paquet (celle qu'il a fabriquée) sous le plancher du verrou du DÉPÔT (V5) : [nom] triés ; un paquet que le dépôt exige et que la copie n'a pas y est aussi.
    Le plancher refuse la lecture, il ne bloque pas le lanceur."""
    out = []
    for name, minimum in repo['floors'].items():
        have = copy['packages'].get(name)
        if not have or _ver(have['version']) < _ver(minimum):
            out.append(name)
    return sorted(out)


def newer(copy, repo):
    """Vrai si le verrou du dépôt est PLUS RÉCENT que la copie (V3, première condition : par la date de chacun, strictement) ; un dépôt plus vieux, de même date ou illisible (None) : faux (V4).
    La seconde condition (une information déjà lue par un geste du pilote donne un paquet à l'empreinte de ce verrou) n'est pas ici."""
    if not copy or not repo:
        return False
    return repo['date'] > copy['date']
