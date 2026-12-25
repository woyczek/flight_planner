"""Le CONTENU d'une roue du paquet Windows « tout en un » (data.11, lot 3) : jugé AVANT toute installation, sur un fichier local, sans l'ouvrir en dehors de son archive.

Aucun réseau, aucun sous-processus ; bibliothèque standard seulement (zipfile ne sert qu'à LIRE : rien n'est extrait ici). Il n'est appelé par rien au démarrage (lot 3 : du travail non branché). Conditions de Sécurisation
(19/12/2026) : P7 (le contenu d'une roue), P13 (les licences), P2 (la fermeture recalculée, jamais crue) et la remarque 3 du lot 1 (« les jetons de licence du verrou sont des DÉCLARATIONS : les recouper avec les
dist-info, refuser sur écart ; la fermeture recalculée depuis les METADATA »).

`inspect(path, name, entry)` juge la roue `path` pour la ligne `name` du verrou (`entry` : la ligne analysée par pkg_lock) et rend { requires, licence, files } ou lève WheelRefused (un code FERMÉ, jamais un nom d'entrée ni un
morceau du fichier). Refusés :
  · le fichier : pas un vrai fichier (lien, jonction), taille différente de celle du verrou, pas une archive zip, chiffrée, méthode de compression autre que « stocké » ou « deflate » ;
  · les entrées : trop nombreuses, nom absolu, lettre de lecteur, antislash, « .. », segment vide, caractère de contrôle, nom répété, lien symbolique, taille d'une entrée ou somme décompressée hors des bornes,
    rapport de compression d'une bombe ;
  · ce qu'une roue n'a pas à porter : un .pth, sitecustomize, usercustomize, un dossier *.data (scripts, données hors du paquet), un lanceur .exe fabriqué à l'installation n'a pas lieu d'être dans la roue ;
  · METADATA : Name et Version égaux à ceux du verrou ; WHEEL : Wheel-Version 1.x, Root-Is-Purelib cohérent avec l'étiquette du verrou, l'étiquette du verrou parmi les Tag ;
  · les dépendances : les Requires-Dist, ÉVALUÉES pour le Python du verrou / win_amd64 (extras exclus), égales à `requires` du verrou, chacune satisfaite par la version du verrou (un marqueur ou une borne que l'évaluateur ne sait pas lire
    refuse la roue : jamais de supposition) ;
  · les licences : les jetons de `licence` du verrou égaux à ceux que la roue DÉCLARE (License-Expression, sinon License, sinon des classifieurs sans ambiguïté), et au moins un License-File présent dans le dist-info
    (le texte de la licence voyage avec le paquet) ; les licences embarquées (`embeds`) exigent un License-File de plus que celui de la roue ou un dossier de licences (cf. docs/technique/WINDOWS_PACKAGE_LOCK.md)."""
import os
import re
import stat
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pkg_lock  # noqa: E402
import zip_guard  # noqa: E402     # une roue est une entrée non fiable : son annuaire est borné (zip_guard) AVANT d'être construit

MAX_ENTRIES = 8000
MAX_ENTRY = 150 * 1024 ** 2            # une entrée décompressée : 150 Mo au plus
MAX_TOTAL = 400 * 1024 ** 2            # la somme décompressée d'une roue : 400 Mo au plus
MAX_RATIO = 200                        # une entrée de plus d'1 Mo qui se décompresse plus de 200 fois est une bombe
MAX_NAME = 240
MAX_META = 1024 ** 2                   # METADATA / WHEEL lus bornés
MAX_TEXT_READ = 16 * 1024              # d'un texte de licence, le début seulement : de quoi lire une ligne « SPDX-License-Identifier »
_SPDX = re.compile(r'SPDX-License-Identifier:[ \t]*([^\r\n]{1,200})')
_SHOWN = re.compile(r'[A-Za-z0-9_.+-]{1,60}')      # un nom de fichier de roue n'est montré qu'en cette forme (une entrée non fiable : jamais un texte libre à l'écran)
RESERVED = {'con', 'prn', 'aux', 'nul', 'conin$', 'conout$', *(f'com{k}' for k in '123456789\u00b9\u00b2\u00b3'), *(f'lpt{k}' for k in '123456789\u00b9\u00b2\u00b3')}      # les noms que Windows prend pour un PÉRIPHÉRIQUE, avec ou sans extension
BADCHARS = set('<>"|?*')               # les caractères qu'un nom Windows ne porte pas
REASONS = {
    'file': 'fichier qui n\u2019est pas une roue lisible de la taille du verrou',
    'entry': 'entrée refusée (nom, lien, chiffrement, méthode, doublon)',
    'bounds': 'nombre ou taille des entrées hors des bornes (bombe)',
    'forbidden': 'contenu qu\u2019une roue du paquet n\u2019a pas à porter (.pth, sitecustomize, *.data)',
    'metadata': 'METADATA ou WHEEL qui ne dit pas ce que dit le verrou',
    'tag': 'étiquette ou Root-Is-Purelib incohérents avec le verrou',
    'requires': 'dépendances de la roue différentes de celles du verrou, ou marqueur illisible',
    'licence': 'licence déclarée par la roue différente de celle du verrou, ou aucun texte de licence',
}
ENV = {'python_version': None, 'python_full_version': None, 'platform_python_implementation': 'CPython', 'implementation_name': 'cpython',
       'sys_platform': 'win32', 'platform_system': 'Windows', 'os_name': 'nt', 'platform_machine': 'AMD64', 'extra': ''}      # win_amd64, extras exclus ; les deux versions de Python viennent de celle du verrou (jamais d'une branche figée ici)
VERSIONS = ('python_version', 'python_full_version')
_TOKEN = re.compile(r'\s*(?:(\()|(\))|(==|!=|<=|>=|~=|<|>)|("[^"]*"|\'[^\']*\')|([A-Za-z_][A-Za-z0-9_.]*))')
_REQ = re.compile(r'\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(?:\(([^)]*)\)|([<>=!~][^;]*))?\s*(?:;(.*))?')
_SPEC = re.compile(r'\s*(==|!=|<=|>=|~=|<|>)\s*([0-9]+(?:\.[0-9]+){0,3})\s*')


class WheelRefused(ValueError):
    """La roue est refusée : un code FERMÉ (REASONS), rien du contenu."""

    def __init__(self, code):
        self.code = code if code in REASONS else 'file'
        ValueError.__init__(self, f'roue refusee : {self.code}')


def _ver(text):
    return tuple(int(x) for x in text.split('.'))


def _cmp(a, op, b):
    return {'==': a == b, '!=': a != b, '<': a < b, '<=': a <= b, '>': a > b, '>=': a >= b}[op]


def evaluate(marker, python_full='3.12.0'):
    """Vrai ou faux : un marqueur de dépendance (PEP 508) pour le Python du verrou (`python_full`, « 3.X.N » : python_version en est les deux premiers nombres) / win_amd64 sans extra ; WheelRefused('requires') si l'évaluateur ne sait pas le lire (jamais « supposé vrai »)."""
    env = dict(ENV, python_full_version=python_full, python_version='.'.join(python_full.split('.')[:2]))
    toks, pos = [], 0
    text = marker.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise WheelRefused('requires')
        pos = m.end()
        toks.append(next(g for g in m.groups() if g is not None))
    state = {'i': 0}

    def peek():
        return toks[state['i']] if state['i'] < len(toks) else None

    def take():
        state['i'] += 1
        return toks[state['i'] - 1]

    def value():
        t = take() if peek() is not None else None
        if t is None:
            raise WheelRefused('requires')
        if t[0] in '"\'':
            return ('str', t[1:-1])
        if t in env:
            return ('var', t)
        raise WheelRefused('requires')

    def atom():
        if peek() == '(':
            take()
            v = orx()
            if peek() != ')':
                raise WheelRefused('requires')
            take()
            return v
        a = value()
        op = take() if peek() is not None else None
        if op not in ('==', '!=', '<', '<=', '>', '>=', '~='):
            raise WheelRefused('requires')
        b = value()
        if op == '~=':
            raise WheelRefused('requires')
        va, vb = (env[a[1]] if a[0] == 'var' else a[1]), (env[b[1]] if b[0] == 'var' else b[1])
        names = {a[1] if a[0] == 'var' else None, b[1] if b[0] == 'var' else None}
        if names & set(VERSIONS):
            try:
                return _cmp(_ver(va), op, _ver(vb))
            except ValueError:
                raise WheelRefused('requires') from None
        if op not in ('==', '!='):
            raise WheelRefused('requires')
        return _cmp(va, op, vb)

    def andx():
        v = atom()
        while peek() == 'and':
            take()
            w = atom()
            v = v and w
        return v

    def orx():
        v = andx()
        while peek() == 'or':
            take()
            w = andx()
            v = v or w
        return v
    result = orx()
    if state['i'] != len(toks):
        raise WheelRefused('requires')
    return result


def satisfied(version, spec):
    """Vrai si `version` (chiffres et points) satisfait une borne « >=1.2,<2 » ; WheelRefused('requires') pour une forme qu'on ne sait pas lire."""
    spec = spec.strip()
    if not spec:
        return True
    have = _ver(version)
    for part in spec.split(','):
        m = _SPEC.fullmatch(part)
        if not m or m.group(1) == '~=':
            raise WheelRefused('requires')
        if not _cmp(have, m.group(1), _ver(m.group(2))):
            return False
    return True


def requirements(lines, python_full='3.12.0'):
    """{ nom normalisé: borne } des Requires-Dist qui s'appliquent au Python du verrou / win_amd64 sans extra ; un nom répété est refusé."""
    out = {}
    for line in lines:
        m = _REQ.fullmatch(line.strip())
        if not m:
            raise WheelRefused('requires')
        name, spec = pkg_lock.normalize(m.group(1)), (m.group(2) or m.group(3) or '')
        satisfied('0', spec)      # la borne est LUE ici (une forme illisible refuse la roue), jugée contre la version du verrou par check_closure
        if m.group(4) is not None and not evaluate(m.group(4), python_full):
            continue
        if name in out:
            raise WheelRefused('requires')
        out[name] = spec
    return out


def _headers(raw):
    """Les champs d'un METADATA / WHEEL (en-têtes de courrier) avant la première ligne vide : { nom: [valeurs] }."""
    out, last = {}, None
    for line in raw.decode('utf-8', 'replace').replace('\r\n', '\n').split('\n'):
        if not line.strip():
            break
        if line[0] in ' \t' and last:
            out[last][-1] += ' ' + line.strip()
            continue
        key, sep, value = line.partition(':')
        if not sep:
            raise WheelRefused('metadata')
        last = key.strip().lower()
        out.setdefault(last, []).append(value.strip())
    return out


def _declared(h):
    """Les jetons de licence que la roue DÉCLARE : License-Expression (PEP 639), sinon le champ License s'il est un jeton, sinon des classifieurs sans ambiguïté ; None si elle n'en dit rien de sûr."""
    exp = h.get('license-expression')
    if exp:
        words = re.split(r'\s+(?:AND|OR)\s+|[()]|\s+', exp[0].strip())
        tokens = [w for w in words if w and w not in ('AND', 'OR')]
        return sorted(set(tokens)) if tokens and 'WITH' not in tokens else None
    lic = (h.get('license') or [''])[0].strip()
    if lic in pkg_lock.LICENCES:
        return [lic]
    unambiguous = {'License :: OSI Approved :: MIT License': 'MIT', 'License :: OSI Approved :: Apache Software License': 'Apache-2.0',
                   'License :: OSI Approved :: Python Software Foundation License': 'PSF-2.0', 'License :: OSI Approved :: Historical Permission Notice and Disclaimer (HPND)': 'HPND'}
    found = [unambiguous.get(c) for c in h.get('classifier', []) if c.startswith('License ::')]
    return sorted(set(found)) if found and all(found) else None


def check_entries(z):
    """Les entrées d'une archive ouverte, jugées SANS rien lire d'elles : ([ZipInfo], {noms}) ou WheelRefused ; les mêmes règles pour une roue et pour le Python embarquable (lot 4)."""
    infos = z.infolist()
    if not infos or len(infos) > MAX_ENTRIES:
        raise WheelRefused('bounds')
    names, folded, total = set(), set(), 0
    for i in infos:
        n = i.orig_filename      # le nom TEL QUE L'ARCHIVE LE PORTE : zipfile remplace l'antislash par « / » sous Windows, et un antislash est refusé
        parts = n.split('/')
        if (not n or len(n) > MAX_NAME or n.startswith('/') or '\\' in n or ':' in n or any(ord(c) < 32 for c in n) or '..' in parts
                or any(p == '' for p in parts[:-1]) or n.rstrip('/').casefold() in folded):
            raise WheelRefused('entry')
        if any(ch in BADCHARS for ch in n) or any(p and (p.endswith('.') or p.endswith(' ') or p.split('.')[0].rstrip(' ').casefold() in RESERVED) for p in parts):
            raise WheelRefused('entry')      # N1 (Sécurisation) : ce que Windows ramène à autre chose : un point ou une espace en fin de nom, CON / NUL / COM1…, et les doublons de casse (comparés en minuscules)
        if i.flag_bits & 1 or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) or ((i.external_attr >> 16) & 0o170000) == 0o120000:
            raise WheelRefused('entry')
        names.add(n)
        folded.add(n.rstrip('/').casefold())
        low = n.lower()
        base = low.rsplit('/', 1)[-1]
        if base.endswith('.pth') or base in ('sitecustomize.py', 'usercustomize.py') or parts[0].lower().endswith('.data'):
            raise WheelRefused('forbidden')
        if i.file_size > MAX_ENTRY or (i.file_size > 1024 ** 2 and i.file_size > MAX_RATIO * max(i.compress_size, 1)):
            raise WheelRefused('bounds')
        total += i.file_size
    if total > MAX_TOTAL:
        raise WheelRefused('bounds')
    return infos, names


class EmbedsRefused(RuntimeError):
    """Ce que la roue porte comme texte de licence ne dit pas, ou ne confirme pas, ce que la liste dit qu'elle embarque. `code` : « unread » (des textes ne disent aucune licence : à lire à la main) ou « contradicts » (la valeur écrite à la main
    contredit ce que la roue annonce) ; `files` les noms des textes (forme sûre), `read` les jetons que la roue annonce elle-même, `hand` ce que la liste dit."""

    def __init__(self, code, files=(), read=(), hand=()):
        self.code, self.files, self.read, self.hand = code, tuple(files), tuple(read), tuple(hand)
        RuntimeError.__init__(self, f'embeds {code}')


def shown(name):
    """Le nom d'un fichier de la roue tel qu'on le dit à l'écran : son dernier élément s'il est de forme simple, « ? » sinon."""
    base = name.rsplit('/', 1)[-1]
    return base if _SHOWN.fullmatch(base) else '?'


def text_tokens(z, names, want):
    """{ nom du texte de licence (relatif au dist-info) : jetons que ce texte ANNONCE lui-même } pour chaque texte de licence du dist-info `want` : une ligne « SPDX-License-Identifier: … » dans ses premiers octets, ou son nom de fichier qui est
    un jeton de la liste fermée (« BSD-3-Clause.txt », la convention REUSE) ; () quand il ne dit rien. Un jeton annoncé hors de la liste fermée (ou une exception « WITH ») refuse la roue : une licence embarquée est jugée comme la sienne (P13)."""
    out = {}
    for n in sorted(names):
        if not n.startswith(want + '/') or n.endswith('/') or not re.search(r'(?:^|/)(?:licen[sc]e|copying|notice)[^/]*$', n, re.I) and not _is_token_name(n):
            continue
        found = set()
        try:
            with z.open(n) as f:
                head = f.read(MAX_TEXT_READ).decode('utf-8', 'replace')
        except (KeyError, OSError, RuntimeError, EOFError, zlib.error, zipfile.BadZipFile):      # un en-tête local faux ou un flux tronqué : un refus, jamais un plantage
            raise WheelRefused('file') from None
        for m in _SPDX.finditer(head):
            words = [w for w in re.split(r'\s+|[()]', m.group(1).strip()) if w and w not in ('AND', 'OR')]
            if not words or 'WITH' in words or any(w not in pkg_lock.LICENCES for w in words):
                raise WheelRefused('licence')
            found.update(words)
        base = n.rsplit('/', 1)[-1]
        for stem in (base, base.rsplit('.', 1)[0]):
            if stem in pkg_lock.LICENCES:
                found.add(stem)
        out[n[len(want) + 1:]] = tuple(sorted(found))
    return out


def _is_token_name(n):
    base = n.rsplit('/', 1)[-1]
    return base in pkg_lock.LICENCES or base.rsplit('.', 1)[0] in pkg_lock.LICENCES


def judge_embeds(declared, texts, hand=()):
    """Ce que la roue embarque : (jetons, origine) ; EmbedsRefused sinon. `declared` : la licence que la roue déclare, `texts` : text_tokens, `hand` : ce que la liste (ou le verrou) dit, () si rien.
      · la roue annonce tout elle-même (aucun texte muet, ou UN seul qui est alors le propre parce qu'AUCUN autre texte n'annonce déjà la licence de la roue, et au moins un jeton annoncé en plus de la sienne ; ou un seul texte) : ce qu'elle annonce,
        origine « read » ; une valeur de la liste doit lui être ÉGALE (l'annonce est celle de l'auteur de la roue, jamais vérifiée contre le contenu du texte) ;
      · sinon (un texte de plus qui ne dit rien) : une valeur de la liste est NÉCESSAIRE, jamais « - » quand la roue porte un second texte, et elle contient au moins ce que la roue annonce, origine « hand » ;
      · un seul texte : rien d'embarqué, et une valeur de la liste est une contradiction."""
    read = sorted({t for toks in texts.values() for t in toks} - set(declared))
    silent = sorted(n for n, toks in texts.items() if not toks)
    hand = tuple(sorted(hand))
    files = [shown(n) for n in (silent if len(texts) > 1 else sorted(texts))]
    if len(texts) <= 1:
        if hand and hand != tuple(read):
            raise EmbedsRefused('contradicts', files, read, hand)
        return tuple(read), 'read'
    own_known = any(set(toks) & set(declared) for toks in texts.values())      # le texte propre est déjà identifié : un texte muet de plus n'est PAS le propre, c'est un composant embarqué
    if (not silent or (len(silent) == 1 and not own_known)) and read:
        if hand and hand != tuple(read):
            raise EmbedsRefused('contradicts', files, read, hand)
        return tuple(read), 'read'
    if not hand:
        raise EmbedsRefused('unread', [shown(n) for n in sorted(texts)] if len(silent) < 1 else files, read)
    if not set(read) <= set(hand):
        raise EmbedsRefused('contradicts', files, read, hand)
    return hand, 'hand'


def inspect(path, name, entry, python_full='3.12.0', learn=False):
    """Juge la roue `path` de la ligne `name` du verrou (`entry`) ; { requires: [noms], licence: [jetons], files: n } ou WheelRefused.
    `learn` (« Refaire le verrou », jamais le démarrage) : `entry` n'a que url, version et size ; ce que la roue DÉCLARE (dépendances, licence) est rendu au lieu d'être comparé, tout le reste est jugé pareil."""
    try:
        st = os.lstat(path)
    except OSError:
        raise WheelRefused('file') from None
    if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400 or not stat.S_ISREG(st.st_mode) or st.st_size != entry['size']:
        raise WheelRefused('file')
    try:
        z = zip_guard.open_zip(path)
    except zip_guard.TooManyMembers:      # l'annuaire annonce trop de membres : refusé sans l'avoir construit, comme check_entries le refuse après coup
        raise WheelRefused('bounds') from None
    except (zipfile.BadZipFile, OSError):
        raise WheelRefused('file') from None
    with z:
        infos, names = check_entries(z)
        roots = {n.split('/')[0] for n in names if '/' in n and n.split('/')[0].endswith('.dist-info')}
        want = f"{entry['url'].rsplit('/', 1)[1].split('-')[0]}-{entry['version']}.dist-info"
        if roots != {want}:
            raise WheelRefused('metadata')

        def read(member):
            try:
                with z.open(f'{want}/{member}') as f:
                    raw = f.read(MAX_META + 1)
            except KeyError:
                raise WheelRefused('metadata') from None
            except (OSError, RuntimeError, EOFError, zlib.error, zipfile.BadZipFile):
                raise WheelRefused('file') from None
            if len(raw) > MAX_META:
                raise WheelRefused('bounds')
            return raw
        meta, wheel = _headers(read('METADATA')), _headers(read('WHEEL'))
        if [pkg_lock.normalize(v) for v in meta.get('name', [])] != [name] or meta.get('version') != [entry['version']]:
            raise WheelRefused('metadata')
        tag = '-'.join(entry['url'].rsplit('/', 1)[1][:-4].split('-')[2:])
        tags = wheel.get('tag', [])
        if not wheel.get('wheel-version', [''])[0].startswith('1.') or tag not in tags:
            raise WheelRefused('tag')
        if wheel.get('root-is-purelib', [''])[0].lower() != ('true' if tag.endswith('-none-any') else 'false'):
            raise WheelRefused('tag')
        need = requirements(meta.get('requires-dist', []), python_full)
        if not learn and sorted(need) != sorted(entry['requires']):
            raise WheelRefused('requires')
        declared = _declared(meta)
        if declared is None or (not learn and sorted(entry['licence']) != declared):
            raise WheelRefused('licence')
        texts = [n for n in names if n.startswith(want + '/') and not n.endswith('/') and re.search(r'(?:^|/)(?:licen[sc]e|copying|notice)[^/]*$', n, re.I)]
        listed = meta.get('license-file', [])
        if not texts or any(f'{want}/{lf}' not in names and f'{want}/licenses/{lf}' not in names for lf in listed):
            raise WheelRefused('licence')
        tokens = text_tokens(z, names, want)
        if not learn:
            try:
                if judge_embeds(declared, tokens, tuple(entry['embeds']))[0] != tuple(sorted(entry['embeds'])):
                    raise WheelRefused('licence')
            except EmbedsRefused:
                raise WheelRefused('licence') from None
    return {'requires': sorted(need), 'licence': declared, 'specs': need, 'files': len(infos), 'texts': len(texts), 'text_tokens': tokens}


def check_closure(lock, results):
    """Le verrou est clos POUR DE VRAI : `results` { nom: rendu de inspect } de TOUTES les roues ; chaque dépendance évaluée de chaque roue est une ligne du verrou et sa version satisfait la borne de la roue
    (jamais une borne lue « à peu près ») ; WheelRefused('requires') sinon. Les extras ne sont pas évalués (ils n'entrent pas dans le paquet)."""
    if set(results) != set(lock['packages']):
        raise WheelRefused('requires')
    for name, r in results.items():
        for dep, spec in r['specs'].items():
            if dep not in lock['packages'] or not satisfied(lock['packages'][dep]['version'], spec):
                raise WheelRefused('requires')
    return True
