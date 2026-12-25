"""Reprendre les données d'une ancienne installation : COPIE depuis le disque (SOG-0978, voie « j'ai encore l'ancienne installation sur cet ordinateur »).

Bibliothèque standard seulement. Le dossier désigné est une ENTRÉE NON FIABLE : il peut contenir n'importe quoi (un autre poste, une archive dézippée, un fichier
piégé). Règles :
  · l'ancienne installation n'est JAMAIS modifiée (aucune écriture, aucun déplacement, aucune suppression chez elle) ;
  · la copie va dans un dossier temporaire à côté de la destination, puis est mise en place d'un coup (renommage) : une interruption ou un échec ne laisse rien
    à moitié, la destination est intacte ;
  · jamais copiés : le dossier interne de git (`.git`), tout lien (symbolique, jonction), tout fichier spécial, tout ce qui s'exécute (programmes, scripts, pages,
    `.js` hors du format des fichiers de données), le repère `.defa_instance` (le lanceur écrit le sien), un nom que le disque de destination refuserait ;
  · aucune coupe silencieuse : un plafond atteint ou un fichier écarté est RENDU (nombre et nom, jamais un chemin), avant la copie par `plan` et après par `carry` ;
  · la place libre est vérifiée AVANT le premier fichier ;
  · un fichier déjà présent à destination n'est jamais remplacé (compté et rendu).
Les codes sont FERMÉS (l'écran les met en mots, quatre langues) : jamais une phrase libre, jamais un chemin. Les secrets sont un geste à part (`carry_secrets`)."""
import hashlib
import mimetypes
import os
import re
import shutil
import stat
import threading
import time

import data_guard
import nosim_dirs
import safe_json
import xplane_net

MIB = 1024 ** 2
CAPS = {'file': 8 * 1024 * MIB, 'total': 64 * 1024 * MIB, 'files': 2_000_000, 'depth': 40, 'name': 255, 'listed': 200}
MARGIN = 512 * MIB      # la place libre exigée EN PLUS de ce qui se copie
MARK = '.defa_instance'
SKIP_CODES = ('link', 'git', 'program', 'page', 'script', 'type', 'name', 'size', 'total', 'count', 'depth', 'special', 'unreadable')
PROGRAM_EXT = frozenset(('.exe', '.dll', '.com', '.bat', '.cmd', '.ps1', '.psm1', '.vbs', '.vbe', '.wsf', '.msi', '.scr', '.lnk', '.jar', '.sh', '.py', '.pyw', '.pyc', '.pyd', '.so',
                         '.dylib', '.app', '.command', '.hta', '.reg', '.cpl', '.msc', '.apk', '.deb', '.rpm', '.bin', '.elf', '.appimage', '.url', '.desktop'))
PAGE_EXT = frozenset(('.html', '.htm', '.xhtml', '.xht', '.svg', '.svgz', '.xml', '.xsl', '.xslt', '.mht', '.mhtml', '.shtml'))
# a LIST OF WHAT IS DATA, not a list of what is forbidden (Sécurisation, 25 Dec 2026, C2): a folder that is not trusted is filtered by a white list ; anything else is « type » (said by name, never copied).
# `.js` is data only when data_guard reads it as the data format.
DATA_EXT = frozenset(('.json', '.jsonl', '.ndjson', '.geojson', '.csv', '.tsv', '.txt', '.md', '.yaml', '.yml', '.kml', '.gpx', '.gz', '.zip', '.xlsx', '.ods', '.sqlite', '.sqlite3', '.db', '.dat', '.pbf',
                      '.cbor', '.parquet', '.lnmperf', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.tif', '.tiff', '.pdf', '.js'))
BROWSER_RUNS = ('html', 'xhtml', 'svg', '/xml', '+xml', 'xsl', 'javascript', 'ecmascript', 'wasm', 'x-sh', 'x-msdownload', 'x-httpd')      # the types a browser or a system runs or renders with its own rules


def runs_in_browser(ext):
    """Vrai si ce suffixe désigne un type que le navigateur exécute ou rend avec ses propres règles (html, xhtml, svg, xml, xsl, javascript, wasm…), d'après mimetypes."""
    kind = (mimetypes.types_map.get(ext) or mimetypes.types_map.get(ext.lower()) or mimetypes.guess_type('x' + ext.lower())[0] or '').lower()
    return any(t in kind for t in BROWSER_RUNS)


MAGIC = (b'MZ', b'\x7fELF', b'\xfe\xed\xfa\xce', b'\xfe\xed\xfa\xcf', b'\xce\xfa\xed\xfe', b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe', b'#!')      # PE, ELF, Mach-O, Java/universal, script
RESERVED = frozenset(('con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(1, 10)), *(f'lpt{i}' for i in range(1, 10))))
BAD_CHARS = frozenset('<>:"|?*\\/') | {chr(i) for i in range(32)}


def _link(st):
    """Un lien, ou un point d'analyse Windows (jonction, lien symbolique de dossier) : jamais suivi."""
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def _name_ok(name, caps):
    """Un nom que le disque de destination accepte sur tous les systèmes : pas de caractère interdit (« : » ouvrirait un flux de données NTFS), pas de nom réservé de Windows,
    pas de point ou d'espace final, pas plus de `caps['name']` caractères."""
    stem = name.split('.', 1)[0].lower()
    return bool(name) and len(name) <= caps['name'] and not (BAD_CHARS & set(name)) and not name.endswith((' ', '.')) and stem not in RESERVED


def looks_like_suite(folder):
    """Le dossier est-il une installation de la suite à reprendre ? `tools/launch.py` (fichier ordinaire) et `data/` (dossier, pas un lien), sans rien lire d'autre."""
    try:
        a, b = os.lstat(os.path.join(folder, 'tools', 'launch.py')), os.lstat(os.path.join(folder, 'data'))
    except OSError:
        return False
    return stat.S_ISREG(a.st_mode) and stat.S_ISDIR(b.st_mode) and not _link(a) and not _link(b)


def candidates(homes, skip=(), max_dirs=3000, depth=2):
    """Les anciennes installations trouvées sous `homes` (dossiers de l'utilisateur : accueil, Téléchargements, Bureau, Documents), à `depth` niveaux au plus et `max_dirs` dossiers
    regardés au plus ; [{ path, name, when }], le plus récent d'abord. `skip` : dossiers à ne jamais proposer (la suite qui tourne, sa destination). Rien n'est lu dans les fichiers."""
    skip = {os.path.normcase(os.path.realpath(s)) for s in skip if s}
    seen, out, looked = set(), [], [0]

    def visit(folder, level):
        real = os.path.normcase(os.path.realpath(folder))
        if real in seen or looked[0] >= max_dirs:
            return
        seen.add(real)
        looked[0] += 1
        if real not in skip and looks_like_suite(folder):
            try:
                when = os.stat(os.path.join(folder, 'data')).st_mtime
            except OSError:
                when = 0
            out.append({'path': folder, 'name': os.path.basename(os.path.normpath(folder)) or folder, 'when': when})
            return
        if level >= depth:
            return
        try:
            with os.scandir(folder) as it:
                subs = sorted(e.path for e in it if not e.name.startswith('.') and e.is_dir(follow_symlinks=False))
        except OSError:
            return
        for sub in subs:
            visit(sub, level + 1)
    for home in homes:
        if home and os.path.isdir(home):
            visit(home, 0)
    return sorted(out, key=lambda c: -c['when'])


def _kind(path, name, size, caps):
    """Pourquoi ce fichier ne se copie pas (code fermé de SKIP_CODES), ou None : par son nom, puis par ses premiers octets, puis (`.js`) par le contrôle des fichiers de données."""
    ext = os.path.splitext(name)[1].lower()
    if ext in PROGRAM_EXT:
        return 'program'
    if ext in PAGE_EXT or (ext != '.js' and runs_in_browser(ext)):
        return 'page'
    if ext not in DATA_EXT:
        return 'type'
    try:
        with open(path, 'rb') as f:
            head = f.read(8)
    except OSError:
        return 'unreadable'
    if head.startswith(MAGIC):
        return 'program'
    if ext == '.js' and not data_guard.check_file(path)[0]:
        return 'script'
    return None


def page_path(path):
    """Ce fichier (son chemin) est-il d'un type que le navigateur rend avec ses propres règles ? Un `.js` n'en est pas un ici : c'est un script de données, servi comme tel."""
    ext = os.path.splitext(path.lower().rstrip('. '))[1]
    return ext != '.js' and runs_in_browser(ext)


def plan(old, caps=None):
    """Ce que `carry` copierait de `<old>/data` : { ok, files: [(chemin relatif, taille)], bytes, skipped: [{ name, why }] (au plus caps['listed'] noms), skipped_n, skipped_by: { code: n },
    partial }. Rien n'est écrit. `ok` faux : { code } parmi 'folder' (ce n'est pas une installation de la suite), 'empty'."""
    caps = {**CAPS, **(caps or {})}
    if not looks_like_suite(old):
        return {'ok': False, 'code': 'folder'}
    root = os.path.join(old, 'data')
    files, skipped, by, total = [], [], {}, 0

    def skip(name, why):
        by[why] = by.get(why, 0) + 1
        if len(skipped) < caps['listed']:
            skipped.append({'name': name, 'why': why})
    stack = [(root, '', 0)]
    while stack:
        folder, rel, level = stack.pop()
        try:
            with os.scandir(folder) as it:
                entries = sorted(it, key=lambda e: e.name)
        except OSError:
            skip(os.path.basename(folder), 'unreadable')
            continue
        for e in entries:
            name = e.name
            try:
                st = e.stat(follow_symlinks=False)
            except OSError:
                skip(name, 'unreadable')
                continue
            if name == '.git':
                skip(name, 'git')
            elif name == MARK:
                continue      # le repère du lanceur : le lanceur écrit le sien, rien à dire
            elif _link(st):
                skip(name, 'link')
            elif not _name_ok(name, caps):
                skip(name[:60], 'name')
            elif stat.S_ISDIR(st.st_mode):
                if level + 1 > caps['depth']:
                    skip(name, 'depth')
                else:
                    stack.append((e.path, f'{rel}{name}/', level + 1))
            elif not stat.S_ISREG(st.st_mode):
                skip(name, 'special')
            elif st.st_size > caps['file']:
                skip(name, 'size')
            else:
                why = _kind(e.path, name, st.st_size, caps)
                if why:
                    skip(name, why)
                elif len(files) >= caps['files']:
                    skip(name, 'count')
                elif total + st.st_size > caps['total']:
                    skip(name, 'total')
                else:
                    kept = os.lstat(e.path)      # scandir ne donne pas (st_dev, st_ino) sous Windows (0, 0) : l'identité se lit par lstat
                    files.append((rel + name, st.st_size, (kept.st_dev, kept.st_ino)))
                    total += st.st_size
    files.sort()
    return {'ok': True, 'files': files, 'bytes': total, 'skipped': skipped, 'skipped_n': sum(by.values()), 'skipped_by': by,
            'partial': any(k in by for k in ('size', 'total', 'count', 'depth'))}


def _linked_path(path, base):
    """Un élément du chemin SOUS `base` (le dossier data/ de l'ancienne installation, lui exclu : ses parents peuvent être des liens légitimes, comme Documents sous OneDrive) est-il un lien ou une jonction ?"""
    here, stop = os.path.abspath(path), os.path.normcase(os.path.abspath(base))
    while os.path.normcase(here) != stop:
        try:
            if _link(os.lstat(here)):
                return True
        except OSError:
            return True
        up = os.path.dirname(here)
        if up == here:
            return True
        here = up
    return False


def _same_or_inside(a, b):
    a, b = os.path.normcase(os.path.realpath(a)), os.path.normcase(os.path.realpath(b))
    return a == b or a.startswith(b + os.sep) or b.startswith(a + os.sep)


def _empty(folder):
    """Le dossier de destination n'a-t-il rien à garder ? (absent, vide, ou rien d'autre que le repère du lanceur)."""
    try:
        return not [n for n in os.listdir(folder) if n != MARK]
    except FileNotFoundError:
        return True
    except OSError:
        return False


def carry(old, dest, caps=None, progress=None, cancelled=None, clock=time.strftime, free=None):
    """Copie `<old>/data` vers `dest` (le dossier des données de la nouvelle installation). `progress` : dict mis à jour { files_done, files_total, bytes_done, bytes_total, state } ;
    `cancelled()` : vrai pour interrompre (tout est retiré, `dest` intact) ; `free(folder)` : la place libre (shutil.disk_usage par défaut). Rend { ok, code, copied, bytes, present, skipped, skipped_n,
    skipped_by, partial } ; échec : { ok: False, code } parmi 'folder' (pas une installation), 'same' (l'ancienne installation EST la destination ou la contient), 'link' (la destination est un lien),
    'space' (+ need, free), 'cancelled', 'io' (une écriture a échoué : rien n'est resté)."""
    progress = progress if progress is not None else {}
    free = free or (lambda p: shutil.disk_usage(p).free)
    cancelled = cancelled or (lambda: False)
    caps = {**CAPS, **(caps or {})}
    dest = os.path.abspath(dest)
    parent = os.path.dirname(dest)
    if os.path.islink(dest) or os.path.islink(parent):
        return {'ok': False, 'code': 'link'}
    p = plan(old, caps)
    if not p['ok']:
        return p
    if _same_or_inside(old, dest) or _same_or_inside(os.path.join(old, 'data'), dest):
        return {'ok': False, 'code': 'same'}
    os.makedirs(parent, exist_ok=True)
    try:
        room = free(parent)
    except OSError:
        return {'ok': False, 'code': 'io'}
    if room < p['bytes'] + MARGIN:
        return {'ok': False, 'code': 'space', 'need': p['bytes'] + MARGIN, 'free': room}
    stage = os.path.join(parent, f'.data_reprise_{clock("%Y-%m-%d_%H%M%S")}_{os.getpid()}')
    result = {'ok': False, 'code': 'io', 'copied': 0, 'bytes': 0, 'present': 0, 'skipped': p['skipped'], 'skipped_n': p['skipped_n'], 'skipped_by': p['skipped_by'], 'partial': p['partial']}
    progress.update(state='copying', files_done=0, files_total=len(p['files']), bytes_done=0, bytes_total=p['bytes'], name='')
    moved = []
    try:
        os.mkdir(stage)
        for rel, size, ident in p['files']:
            if cancelled():
                result['code'] = 'cancelled'
                return result
            _copy_one(os.path.join(old, 'data', *rel.split('/')), os.path.join(stage, *rel.split('/')), size, ident, os.path.join(old, 'data'), caps, progress, cancelled)
            progress.update(files_done=progress['files_done'] + 1, name=rel.rsplit('/', 1)[-1])
        if cancelled():
            result['code'] = 'cancelled'
            return result
        progress.update(state='placing')
        placed = False
        if _empty(dest):
            try:      # jamais une suppression récursive (C3) : le repère du lanceur retiré, puis rmdir ; un dossier qui n'est plus vide (le lanceur y écrit) passe à la fusion, rien n'est supprimé
                if os.path.lexists(dest):
                    try:
                        os.remove(os.path.join(dest, MARK))
                    except OSError:
                        pass
                    os.rmdir(dest)
                os.replace(stage, dest)
                placed = True
            except OSError:
                placed = False
        if placed:
            result['copied'] = len(p['files'])
        else:
            result['present'] = _merge(stage, dest, moved)
            result['copied'] = len(p['files']) - result['present']
        result['bytes'] = p['bytes']
        result.update(ok=True, code='')
    except _Stopped:
        result['code'] = 'cancelled'
    except OSError:
        _undo(moved)
        result['code'] = 'io'
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        progress.update(state='done' if result['ok'] else 'failed')
    return result


class _Stopped(Exception):
    """L'interruption demandée pendant la copie d'un gros fichier."""


def _copy_one(src, dst, size, ident, base, caps, progress, cancelled):
    """Un fichier : celui que le plan a vu (même chemin réel sans lien ni jonction, même identité st_dev/st_ino quand le système en donne une, MÊME taille), vérifié APRÈS l'ouverture ; lu par morceaux, écrit sans droit
    d'exécution, daté comme l'original. Un fichier remplacé entre le plan et la copie : OSError, rien n'est posé (Sécurisation C1)."""
    if _linked_path(src, base) or os.path.normcase(os.path.realpath(src)) != os.path.normcase(os.path.join(os.path.realpath(base), os.path.relpath(src, base))):
        raise OSError('a link took the place of a folder or a file')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(src, flags)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or _link(st) or st.st_size != size or (ident[1] and (st.st_dev, st.st_ino) != tuple(ident)):
            raise OSError('not the file the plan saw')
        out = os.open(dst, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o666)
        wrote = 0
        with os.fdopen(fd, 'rb') as f, os.fdopen(out, 'wb') as g:
            fd = -1
            while True:
                if cancelled():
                    raise _Stopped()
                chunk = f.read(MIB)
                if not chunk:
                    break
                wrote += len(chunk)
                if wrote > size:      # le fichier a grandi depuis le plan : jamais plus que ce qui a été annoncé
                    raise OSError('file grew')
                g.write(chunk)
                progress['bytes_done'] = progress.get('bytes_done', 0) + len(chunk)
            if wrote != size:
                raise OSError('file shrank')
            g.flush()
            os.fsync(g.fileno())
        os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns))
    finally:
        if fd != -1:
            os.close(fd)


def _merge(stage, dest, moved):
    """Met en place les fichiers du dossier temporaire dans une destination qui a déjà du contenu : un fichier déjà présent n'est JAMAIS remplacé (compté), les autres sont renommés. `moved` garde ce qui a été
    placé (annulé par `_undo` si une écriture échoue)."""
    present = 0
    for folder, _dirs, names in os.walk(stage):
        target = os.path.join(dest, os.path.relpath(folder, stage))
        os.makedirs(target, exist_ok=True)
        for name in names:
            final = os.path.join(target, name)
            if os.path.lexists(final):
                present += 1
                continue
            os.replace(os.path.join(folder, name), final)
            moved.append(final)
    return present


def _undo(moved):
    """Retire ce qu'une mise en place interrompue avait déjà posé (la destination retrouve son contenu d'avant : seuls des fichiers absents d'avant avaient été ajoutés)."""
    for path in reversed(moved):
        try:
            os.remove(path)
        except OSError:
            pass


class Gesture:
    """L'état du geste dans le lanceur : les ancien dossiers PROPOSÉS (par identifiant, jamais un chemin vers la page), la copie en cours (un seul fil, un seul travail à la fois) et son avancement."""

    def __init__(self):
        self.lock = threading.Lock()
        self.ids = {}
        self.progress = {}
        self.thread = None
        self.result = None
        self.cancel = threading.Event()

    @staticmethod
    def ident(path):
        return hashlib.sha256(('defa-reprise:' + os.path.normcase(os.path.realpath(path))).encode('utf-8', 'surrogatepass')).hexdigest()[:12]

    def offer(self, homes, skip):
        """Les anciennes installations trouvées, pour l'écran : [{ id, name, when }] ; l'identifiant se retient ici, le chemin ne quitte pas le lanceur."""
        found = candidates(homes, skip)
        with self.lock:
            self.ids = {self.ident(f['path']): f['path'] for f in found}
        return [{'id': self.ident(f['path']), 'name': f['name'], 'when': f['when']} for f in found]

    def pick(self, ident=None, folder=None, skip=()):
        """(chemin, nom) du dossier choisi : un identifiant proposé, ou un dossier désigné à la main (forme vérifiée par le lanceur avant) ; (None, '') si ce n'est pas une installation de la suite ou si c'est
        une de `skip` (celle qui tourne)."""
        path = self.ids.get(ident) if ident else folder
        if not path or not looks_like_suite(path) or any(_same_or_inside(path, s) for s in skip if s):
            return None, ''
        return path, os.path.basename(os.path.normpath(path)) or 'data'

    def busy(self):
        return bool(self.thread and self.thread.is_alive())

    def start(self, old, dest, caps=None, after=None):
        """Lance la copie dans un fil ; rend False si une copie est déjà en cours. `after(result)` : appelé à la fin (réindexer)."""
        with self.lock:
            if self.busy():
                return False
            self.cancel.clear()
            self.result = None
            self.progress = {'state': 'starting', 'files_done': 0, 'files_total': 0, 'bytes_done': 0, 'bytes_total': 0, 'name': ''}

            def run():
                try:
                    result = carry(old, dest, caps, progress=self.progress, cancelled=self.cancel.is_set)
                except Exception:      # noqa: BLE001 — le fil ne meurt jamais sans rendre un résultat : l'écran lit « io »
                    result = {'ok': False, 'code': 'io'}
                self.result = result
                self.progress['state'] = 'done' if result.get('ok') else 'failed'
                if after:
                    after(result)
            self.thread = threading.Thread(target=run, name='data-carry', daemon=True)
            self.thread.start()
        return True

    def status(self):
        return {'busy': self.busy(), 'progress': dict(self.progress), 'result': self.result}


def folder_name(path):
    """Le nom d'un dossier : son dernier élément (« Documents » pour C:\\Users\\x\\Documents), la racine d'un disque telle quelle (« C: »), '' pour un dossier inconnu."""
    if not path:
        return ''
    path = os.path.normpath(path)
    return os.path.basename(path) or os.path.splitdrive(path)[0] or os.sep


def _homes():
    """Où chercher une ancienne installation : Documents, Bureau, Téléchargements, OneDrive\\Documents, puis l'accueil (vide sans profil, comme sous le faux profil d'un essai)."""
    home = nosim_dirs.home()
    return [os.path.join(home, d) for d in ('Documents', 'Desktop', 'Downloads', os.path.join('OneDrive', 'Documents'))] + [home] if home else []


def _path_ok(folder):
    """Un dossier tapé : la forme d'abord (UNC, préfixe de périphérique), puis le faux profil d'un essai."""
    folder = os.path.expanduser(folder)
    return not xplane_net.path_shape(folder) and nosim_dirs.allowed(os.path.abspath(folder))


def _room(folder):
    """La place libre là où se mettra le dossier de données."""
    parent = os.path.dirname(os.path.abspath(folder))
    return shutil.disk_usage(parent).free if os.path.isdir(parent) else 0


def answer(gesture, a, env):
    """La réponse du lanceur à une demande de l'écran (corps JSON `a`) : { action } parmi find, plan, start, cancel, secrets-offer, secrets. `env` : { skip (dossiers jamais proposés), data, secrets, homes (liste, vide sans
    profil), path_ok(dossier tapé) -> bool, room(dossier) -> octets libres, trial (bool), services, user_fields, write, after(résultat) }. Une installation se désigne par `id` (proposée) ou `folder` (tapé) ; la réponse ne
    porte jamais un chemin."""
    action = str(a.get('action') or '')
    if env['trial'] and action != 'find':
        return {'ok': False, 'code': 'trial'}      # un lanceur d'essai (--data) n'écrit jamais dans un dossier de données qui n'est pas le sien
    if action == 'find':
        homes = env['homes'] if 'homes' in env else _homes()
        return {'ok': True, 'candidates': gesture.offer(homes, env['skip']) if homes else []}
    if action == 'cancel':
        gesture.cancel.set()
        return {'ok': True}
    folder = str(a.get('folder') or '').strip()
    if folder:
        folder = os.path.abspath(os.path.expanduser(folder)) if env.get('path_ok', _path_ok)(folder) else ''
    old, name = gesture.pick(str(a.get('id') or ''), folder, env['skip'])
    if not old:
        return {'ok': False, 'code': 'folder'}
    if action == 'plan':
        p = plan(old)
        if not p['ok']:
            return p
        return {'ok': True, 'name': name, 'files': len(p['files']), 'bytes': p['bytes'], 'free': env.get('room', _room)(env['data']), 'need': p['bytes'] + MARGIN, 'skipped': p['skipped'], 'skippedN': p['skipped_n'],
                'skippedBy': p['skipped_by'], 'partial': p['partial'], 'empty': _empty(env['data'])}
    if action == 'start':
        if not gesture.start(old, env['data'], after=env['after']):
            return {'ok': False, 'code': 'busy'}      # une copie est déjà en cours : un seul travail à la fois
        return {'ok': True, 'name': name}
    if action == 'secrets-offer':
        return {'ok': True, 'name': name, 'names': offered_secrets(old, env['services'])}
    if action == 'secrets':
        names, over = (a.get(k) for k in ('names', 'overwrite'))
        names, over = ([str(n) for n in v][:300] if isinstance(v, list) else [] for v in (names, over))
        return {'ok': True, **carry_secrets(old, env['secrets'], names, env['services'], env['user_fields'], env['write'], overwrite=over)}
    return {'ok': False, 'code': 'action'}


CARRY = Gesture()      # le geste du lanceur : les dossiers proposés par identifiant, la copie en cours (un seul à la fois)


# ---- secrets : un GESTE À PART (clés et jetons), jamais avec les données ----
SECRET_MAX = 64 * 1024
USER_NAME = re.compile(r'[A-Z0-9]{2,5}\.json')


def offered_secrets(old, services):
    """Les noms de fichiers de secrets que l'ancienne installation porte et que cette version sait lire : `<service>.json` pour un service de `services` ({ service: { champ: ... } }) et `users/<TRI>.json`.
    Un fichier ordinaire, sans lien, de 64 Kio au plus, qui se lit en JSON objet. Rend la liste triée de noms (jamais un contenu, jamais un chemin)."""
    base = os.path.join(old, 'secrets')
    out = []

    def usable(path):
        try:
            st = os.lstat(path)
        except OSError:
            return False
        if not stat.S_ISREG(st.st_mode) or _link(st) or st.st_size > SECRET_MAX:
            return False
        value, why = safe_json.read(path, SECRET_MAX)
        return not why and isinstance(value, dict)
    for service in sorted(services):
        if usable(os.path.join(base, f'{service}.json')):
            out.append(f'{service}.json')
    users = os.path.join(base, 'users')
    try:
        names = sorted(n for n in os.listdir(users) if USER_NAME.fullmatch(n))
    except OSError:
        names = []
    out.extend(f'users/{n}' for n in names[:200] if usable(os.path.join(users, n)))
    return out


def _shape(value, fields):
    """Le contenu qu'on garde : seulement les champs connus (texte de 500 signes au plus) et la date de chaque champ, jamais un champ inconnu."""
    kept = {k: str(v)[:500] for k, v in value.items() if k in fields and isinstance(v, str)}
    dates = value.get('savedAt')
    if isinstance(dates, dict):
        saved = {k: str(v)[:40] for k, v in dates.items() if k in kept and isinstance(v, str)}
        if saved:
            kept['savedAt'] = saved
    return kept


def carry_secrets(old, dest, names, services, user_fields, write, overwrite=()):
    """Copie les secrets NOMMÉS (`names`, pris dans `offered_secrets`) de l'ancienne installation vers le dossier `dest` : relus, remis à la forme connue (champs connus seulement) et écrits par `write(path, bytes)`
    (state_roots.write_secret : 0600, fichier temporaire puis remplacement). Un fichier déjà présent à destination n'est écrit que si son nom est dans `overwrite` (confirmé). L'ancienne installation n'est pas modifiée ;
    rien n'est écrit dans un journal. Rend { copied: [noms], skipped: [{ name, why }] } ; why : 'unknown' (nom hors liste), 'unreadable', 'exists'."""
    import json
    allowed = set(offered_secrets(old, services))
    copied, skipped = [], []
    for name in names:
        if name not in allowed:
            skipped.append({'name': str(name)[:60], 'why': 'unknown'})
            continue
        src = os.path.join(old, 'secrets', *name.split('/'))
        target = os.path.join(dest, *name.split('/'))
        value, why = safe_json.read(src, SECRET_MAX)
        if why or not isinstance(value, dict):
            skipped.append({'name': name, 'why': 'unreadable'})
            continue
        if name.startswith('users/'):
            shaped = {svc: _shape(v, user_fields.get(svc, {})) for svc, v in value.items() if svc in user_fields and isinstance(v, dict)}
            shaped = {k: v for k, v in shaped.items() if v}
        else:
            shaped = _shape(value, services[name[:-5]])
        if not shaped:
            skipped.append({'name': name, 'why': 'unreadable'})
            continue
        if os.path.lexists(target) and name not in overwrite:
            skipped.append({'name': name, 'why': 'exists'})
            continue
        write(target, json.dumps(shaped, ensure_ascii=False, indent=1).encode('utf-8'))
        copied.append(name)
    return {'copied': copied, 'skipped': skipped}
