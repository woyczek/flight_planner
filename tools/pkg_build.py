"""L'ASSEMBLAGE du paquet Windows « tout en un » (data.11, lot 4) : le Python embarquable et les roues vérifiées, posés dans UN dossier daté, puis le marqueur « complet » EN DERNIER.

Aucun réseau, aucun sous-processus (il ne lance ni pip, ni le Python qu'il fabrique) ; bibliothèque standard seulement. Il n'est appelé par rien au démarrage (lot 4 : du travail non branché). Conditions de Sécurisation
(19/12/2026) : P6 (une extraction maison, au même but que pip : rien de ce que la roue ne déclare pas), P7, P8, P9, P10, P13, V1, V2, W1, W2.

`assemble(lock, files, parent)` : `files` est ce que rend pkg_fetch.fetch_all ({ nom: chemin } des fichiers déjà vérifiés ; ils sont revérifiés ICI, taille et sha256 du verrou) ; le paquet est construit dans un dossier VOISIN
(`<parent>/<nom>.building`), jamais dans le dossier final ; il contient :
  · le Python embarquable, extrait (les mêmes bornes que pour une roue : nombre, tailles, noms sûrs, ni lien, ni chiffrement) ; son python3XY._pth (XY : la branche du verrou) est EXACTEMENT l'original plus UNE ligne, relative, `Lib\\site-packages` (P9),
    `#import site` restant commenté : ni .pth, ni sitecustomize, ni usercustomize ne sont traités ;
  · Lib\\site-packages : les roues, extraites par ce module (pas de pip dans le paquet) : chaque octet est haché en l'écrivant et comparé à RECORD ; tout fichier est dans RECORD avec le bon hash et la bonne taille, et aucun
    fichier n'est hors de RECORD (sauf RECORD, INSTALLER, REQUESTED) ; aucun nom absolu, aucun `..`, aucun lien ; AUCUN lanceur, AUCUN script ;
  · licenses/ : le texte de licence de Python et ceux de chaque dist-info (P13) ;
  · python_package.lock : la COPIE du verrou de cette fabrication (sa forme canonique : même empreinte que le verrou du dépôt) ;
  · package.complete : le marqueur, écrit en DERNIER (date, empreinte de la copie, version de Python, et le sha256 de la liste des fichiers : chemin relatif et taille) ; puis le dossier est RENOMMÉ `python-AAAA-MM-JJ-<8 hexa>`.
Un dossier final qui existe déjà n'est jamais écrasé (refus 'exists') ; une erreur vide le dossier en construction.

`verify(folder)` est le contrôle de CHAQUE démarrage (V2, lot 5) : la copie du verrou passe le MÊME analyseur que le verrou du dépôt, le nom du dossier est CONSTRUIT (W1) de sa date et de son empreinte, le marqueur porte la même
empreinte et la même date (W2), la liste des fichiers (chemin relatif, taille : un `stat`, JAMAIS un hachage de 85 Mo) donne le même sha256 que le marqueur ; un lien ou une jonction dans l'arbre refuse. Tout écart : un code
fermé, jamais un chemin ni un contenu. La version de Python du dossier est lue par le lanceur en l'appelant (lot 5)."""
import base64
import csv
import errno
import hashlib
import io
import os
import re
import shutil
import stat
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pkg_lock  # noqa: E402
import pkg_wheel  # noqa: E402
import zip_guard  # noqa: E402     # le Python et les roues téléchargés sont des entrées non fiables : annuaire borné (zip_guard) AVANT d'être construit

MARKER = 'package.complete'
COPY = 'python_package.lock'
SITE = 'Lib\\site-packages'
MAX_WALK = 60000                      # le nombre d'entrées de l'arbre d'un paquet jugé au démarrage
MAX_PTH = 2048
CHUNK = 64 * 1024
REASONS = {
    'file': 'fichier absent, de la mauvaise taille ou d\u2019une empreinte qui n\u2019est pas celle du verrou',
    'archive': 'archive refusée (entrées, bornes, lien, chiffrement)',
    'pth': 'python3XY._pth absent ou qui n\u2019est pas la forme connue',
    'record': 'un fichier hors de RECORD, ou dont le hash ou la taille diffèrent de RECORD',
    'exists': 'le dossier du paquet existe déjà : jamais écrasé',
    'io': 'écriture impossible',
    'lock': 'la copie du verrou ne passe pas l\u2019analyseur, ou n\u2019est pas la forme canonique',
    'name': 'le nom du dossier n\u2019est pas celui que construisent la date et l\u2019empreinte de la copie',
    'marker': 'marqueur absent, mal formé, ou d\u2019une autre empreinte, d\u2019une autre date ou d\u2019une autre version de Python',
    'list': 'la liste des fichiers n\u2019est pas celle du marqueur, ou l\u2019arbre porte un lien',
}
_MARKER = re.compile(r'package format=1 date=([0-9]{4}-[0-9]{2}-[0-9]{2}) lock=([0-9a-f]{64}) python=(3\.[1-9][0-9]?\.(?:0|[1-9][0-9]?)) files=([0-9a-f]{64})\n')
_PTH_LINE = re.compile(r'(?:python3[0-9]{2}\.zip|\.|#.*|)')
_MEMBER = re.compile(r'[^\x00-\x1f\\:]{1,240}')


SETTLE_TRIES, SETTLE_PAUSE = 5, 0.2      # 5 essais à 0,2 s : le temps qu'un antivirus ou un indexeur relâche un fichier ou un dossier TOUT JUSTE écrit (Windows refuse alors de le rouvrir ou de le renommer) ; au-delà, c'est une vraie panne


def _settle(op, *args):
    """`op(*args)`, REESSAYE (SETTLE_TRIES fois, SETTLE_PAUSE entre deux) sur PermissionError seulement : toute autre erreur, et la derniere PermissionError, remontent telles quelles."""
    for attempt in range(SETTLE_TRIES):
        try:
            return op(*args)
        except PermissionError:
            if attempt == SETTLE_TRIES - 1:
                raise
            time.sleep(SETTLE_PAUSE)


def _read_head(path, limit):
    with open(path, 'rb') as f:
        return f.read(limit)


def _write_bytes(path, data):
    with open(path, 'wb') as f:
        f.write(data)


def _os_cause(exc):
    """Le NOM de l'erreur systeme (EACCES, ENOENT, EACCES/32 avec le code Windows), jamais son texte ni un chemin : ce que BuildRefused('io') garde pour qui cherche la panne (.cause, interne, jamais affiche)."""
    name = errno.errorcode.get(getattr(exc, 'errno', None), type(exc).__name__)
    win = getattr(exc, 'winerror', None)
    return re.sub(r'[^A-Za-z0-9_/]', '', f'{name}/{win}' if isinstance(win, int) else name)[:40]


class BuildRefused(RuntimeError):
    """Un refus d'assemblage ou de contrôle : un code FERMÉ (REASONS), jamais un chemin ni un contenu."""

    def __init__(self, code, cause=''):
        self.code = code if code in REASONS else 'io'
        self.cause = cause      # le code FERMÉ de la roue refusée (pkg_wheel), quand le refus vient d'elle, ou, pour 'io', le NOM de l'erreur système (_os_cause) ; jamais un texte ni un chemin, jamais affiché
        RuntimeError.__init__(self, f'paquet refuse : {self.code}')


def pth_text(original):
    """Le python3XY._pth du paquet : EXACTEMENT l'original (octets, fins de ligne comprises) plus UNE ligne relative, `Lib\\site-packages` ; BuildRefused('pth') si l'original n'est pas la forme connue : ASCII, 2 Ko au plus,
    des lignes « pythonNNN.zip », « . », vides ou en commentaire seulement, « #import site » présent ET commenté (jamais « import site » actif : les .pth et usercustomize seraient traités), une seule fin de ligne."""
    try:
        text = original.decode('ascii')
    except (UnicodeDecodeError, AttributeError):
        raise BuildRefused('pth') from None
    if not text or len(text) > MAX_PTH or ('\r\n' in text and re.search(r'(?<!\r)\n', text)) or re.search(r'\r(?!\n)', text):
        raise BuildRefused('pth')
    eol = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(eol)
    if lines[-1] == '':
        lines.pop()
    if any(not _PTH_LINE.fullmatch(ln) for ln in lines) or '#import site' not in lines or any(ln.strip().startswith('import') for ln in lines):
        raise BuildRefused('pth')
    if not any(ln.startswith('python3') and ln.endswith('.zip') for ln in lines) or '.' not in lines:
        raise BuildRefused('pth')
    return original + (b'' if text.endswith(eol) else eol.encode()) + SITE.encode('ascii') + eol.encode()


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(CHUNK), b''):
            h.update(block)
    return h.hexdigest()


def _plain(path):
    st = os.lstat(path)
    return not (stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400)


def _extract(zip_path, dest, records=None):
    """Extrait une archive DÉJÀ jugée par pkg_wheel.check_entries dans `dest` ; chaque entrée est lue au plus de sa taille déclarée (un en-tête qui ment : refus) ; rend { chemin relatif: (sha256 hexa, taille) } des fichiers écrits."""
    wrote = {}
    try:
        with zip_guard.open_zip(zip_path) as z:
            infos, _names = pkg_wheel.check_entries(z)
            root = os.path.realpath(dest)
            for i in infos:
                n = i.orig_filename
                if not _MEMBER.fullmatch(n):
                    raise BuildRefused('archive')
                target = os.path.realpath(os.path.join(dest, *n.split('/')))
                if os.path.commonpath([root, target]) != root:
                    raise BuildRefused('archive')
                if n.endswith('/'):
                    os.makedirs(target, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(target), exist_ok=True)
                h, count = hashlib.sha256(), 0
                with z.open(i) as src, open(target, 'xb') as out:
                    while True:
                        block = src.read(min(CHUNK, i.file_size - count + 1))
                        if not block:
                            break
                        count += len(block)
                        if count > i.file_size:
                            raise BuildRefused('archive')
                        h.update(block)
                        out.write(block)
                if count != i.file_size:
                    raise BuildRefused('archive')
                wrote[n] = (h.hexdigest(), count)
    except (pkg_wheel.WheelRefused, zip_guard.TooManyMembers):
        raise BuildRefused('archive') from None
    except (zipfile.BadZipFile, OSError):
        raise BuildRefused('io') from None
    return wrote


def verify_record(raw, wrote, dist):
    """Compare le texte de RECORD (CSV : chemin, sha256=<base64 sans bourrage>, taille) aux fichiers `wrote` de CETTE roue."""
    seen = {}
    try:
        rows = list(csv.reader(io.StringIO(raw.decode('utf-8'))))
    except (UnicodeDecodeError, csv.Error):
        raise BuildRefused('record') from None
    for row in rows:
        if len(row) != 3 or row[0] in seen or '..' in row[0].split('/') or row[0].startswith('/'):
            raise BuildRefused('record')
        seen[row[0]] = row
    free = {f'{dist}/RECORD', f'{dist}/INSTALLER', f'{dist}/REQUESTED'}
    for name, (hexa, size) in wrote.items():
        if name in free:
            continue
        row = seen.get(name)
        if not row:
            raise BuildRefused('record')
        want = 'sha256=' + base64.urlsafe_b64encode(bytes.fromhex(hexa)).rstrip(b'=').decode('ascii')
        if row[1] != want or row[2] != str(size):
            raise BuildRefused('record')
    for name, row in seen.items():
        if name not in wrote and row[1] != '':      # une ligne de RECORD qui désigne un fichier que la roue n'a pas porté (sans hash : RECORD lui-même, un .pyc)
            raise BuildRefused('record')
    return True


def file_list(folder):
    """[(chemin relatif, taille)] triés de l'arbre `folder`, sans le marqueur : un `stat` par entrée, JAMAIS un hachage de contenu ; BuildRefused('list') pour un lien, une jonction ou un arbre démesuré."""
    out = []
    try:
        for base, dirs, names in os.walk(folder):
            for n in dirs + names:
                p = os.path.join(base, n)
                if not _plain(p):
                    raise BuildRefused('list')
            for n in names:
                p = os.path.join(base, n)
                rel = os.path.relpath(p, folder).replace('\\', '/')
                if rel != MARKER:
                    out.append((rel, os.lstat(p).st_size))
            if len(out) > MAX_WALK:
                raise BuildRefused('list')
    except OSError:
        raise BuildRefused('list') from None
    return sorted(out)


def list_digest(entries):
    """Le sha256 de la liste (chemin relatif, taille) : le marqueur porte celui-ci."""
    return hashlib.sha256(''.join(f'{p}\t{s}\n' for p, s in entries).encode('utf-8')).hexdigest()


def marker_text(lock, entries):
    return f"package format=1 date={lock['date']} lock={lock['fingerprint']} python={lock['python_version']} files={list_digest(entries)}\n"


def _copy_checked(src, dst, item):
    """Copie `src` dans `dst` (créé en exclusif) en HACHANT ce qui est copié : au plus la taille du verrou + 1 octet lus ; taille et sha256 du verrou exigés ; BuildRefused('file') sinon. Rend `dst`."""
    h, count = hashlib.sha256(), 0
    try:
        with open(src, 'rb') as f, open(dst, 'xb') as out:
            while True:
                block = f.read(min(CHUNK, item['size'] - count + 1))
                if not block:
                    break
                count += len(block)
                if count > item['size']:
                    raise BuildRefused('file')
                h.update(block)
                out.write(block)
    except OSError:
        raise BuildRefused('file') from None
    if count != item['size'] or h.hexdigest() != item['sha256']:
        raise BuildRefused('file')
    return dst


def assemble(lock, files, parent):
    """Construit le paquet dans `parent` et rend { folder, name, longest, fingerprint } ; BuildRefused au premier écart, et ALORS rien ne reste (le dossier en construction est vidé, le dossier final n'existe pas)."""
    plan = [('python', lock['python'], files.get('python'))] + [(n, lock['packages'][n], files.get(n)) for n in sorted(lock['packages'])]
    for name, item, path in plan:
        if not path or not os.path.isfile(path) or not _plain(path) or os.path.getsize(path) != item['size']:
            raise BuildRefused('file')
    name = pkg_lock.folder_name(lock)
    final, build = os.path.join(parent, name), os.path.join(parent, name + '.building')
    private = build + '.in'      # N3 : un dossier créé pour l'occasion, HORS du paquet : ce qui est jugé et extrait est CETTE copie, hachée en la copiant, jamais le fichier qui reste dans files/ entre-temps
    if os.path.lexists(final):
        raise BuildRefused('exists')
    for stale in (build, private):
        if os.path.lexists(stale):
            shutil.rmtree(stale, ignore_errors=True)
    try:
        os.makedirs(build)
        os.makedirs(private)
        copies = {}
        for pname, item, path in plan:
            copies[pname] = _copy_checked(path, os.path.join(private, f'{len(copies)}.in'), item)
        results = {pname: pkg_wheel.inspect(copies[pname], pname, lock['packages'][pname], lock['python_version']) for pname in sorted(lock['packages'])}      # rien n'est posé avant que CHAQUE roue soit jugée et le verrou clos pour de vrai
        pkg_wheel.check_closure(lock, results)
        _extract(copies['python'], build)
        pth = [n for n in os.listdir(build) if re.fullmatch(r'python3[0-9]{2}\._pth', n)]
        if len(pth) != 1:
            raise BuildRefused('pth')
        pth_path = os.path.join(build, pth[0])
        original = _settle(_read_head, pth_path, MAX_PTH + 1)      # le fichier vient d'etre extrait : un antivirus peut le tenir un instant (_settle)
        _settle(_write_bytes, pth_path, pth_text(original))
        site = os.path.join(build, *SITE.split('\\'))
        os.makedirs(site)
        os.makedirs(os.path.join(build, 'licenses', 'python'))
        if not os.path.isfile(os.path.join(build, 'LICENSE.txt')):
            raise BuildRefused('file')      # L4-2 : P13 exige le texte de la licence de Python, jamais un oubli en silence
        _settle(shutil.copyfile, os.path.join(build, 'LICENSE.txt'), os.path.join(build, 'licenses', 'python', 'LICENSE.txt'))
        for pname in sorted(lock['packages']):
            wrote = _extract(copies[pname], site)
            dist = [n.split('/')[0] for n in wrote if n.split('/')[0].endswith('.dist-info')]
            dist = sorted(set(dist))
            if len(dist) != 1:
                raise BuildRefused('record')
            verify_record(_settle(_read_head, os.path.join(site, *f'{dist[0]}/RECORD'.split('/')), pkg_wheel.MAX_META + 1), wrote, dist[0])
            for n in wrote:
                if n.startswith(f'{dist[0]}/') and re.search(r'(?:^|/)(?:licen[sc]e|copying|notice)[^/]*$', n, re.I):
                    out = os.path.join(build, 'licenses', pname, os.path.basename(n))
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    _settle(shutil.copyfile, os.path.join(site, *n.split('/')), out)
        with open(os.path.join(build, COPY), 'wb') as f:
            f.write(pkg_lock.canonical(lock).encode('ascii'))
        entries = file_list(build)
        longest = max(len(name) + 1 + len(p) for p, _s in entries)
        with open(os.path.join(build, MARKER), 'wb') as f:      # EN DERNIER
            f.write(marker_text(lock, entries).encode('ascii'))
        _settle(os.rename, build, final)      # le dossier vient d'etre ecrit : meme raison
    except BuildRefused:
        shutil.rmtree(build, ignore_errors=True)
        raise
    except pkg_wheel.WheelRefused as exc:      # un refus d'assemblage reste UN type : BuildRefused('archive'), la cause de la roue dans .cause
        shutil.rmtree(build, ignore_errors=True)
        raise BuildRefused('archive', exc.code) from None
    except OSError as exc:
        shutil.rmtree(build, ignore_errors=True)
        raise BuildRefused('io', _os_cause(exc)) from None      # la cause : le nom de l'erreur systeme, interne
    finally:
        shutil.rmtree(private, ignore_errors=True)
    return {'folder': final, 'name': name, 'longest': longest, 'fingerprint': lock['fingerprint']}


def verify(folder):
    """Le contrôle de chaque démarrage : { name, date, fingerprint, python } du paquet `folder`, ou BuildRefused. La copie du verrou passe le MÊME analyseur ; nom, marqueur et liste des fichiers égaux."""
    try:
        copy = pkg_lock.read(os.path.join(folder, COPY))
    except pkg_lock.LockRefused:
        raise BuildRefused('lock') from None
    if os.path.basename(os.path.normpath(folder)) != pkg_lock.folder_name(copy):
        raise BuildRefused('name')
    mpath = os.path.join(folder, MARKER)
    try:
        if not os.path.isfile(mpath) or not _plain(mpath) or os.path.getsize(mpath) > 512:
            raise BuildRefused('marker')
        with open(mpath, 'rb') as f:
            m = _MARKER.fullmatch(f.read(513).decode('ascii'))
    except (OSError, UnicodeDecodeError):
        raise BuildRefused('marker') from None
    if not m or m.group(1) != copy['date'] or m.group(2) != copy['fingerprint'] or m.group(3) != copy['python_version']:
        raise BuildRefused('marker')
    if list_digest(file_list(folder)) != m.group(4):
        raise BuildRefused('list')
    return {'name': os.path.basename(os.path.normpath(folder)), 'date': copy['date'], 'fingerprint': copy['fingerprint'], 'python': copy['python_version']}
