"""Index en mémoire de la base aéronautique publiée (data/sia/base), tenu par le lanceur pour la page (aerodb).

Chercher un identifiant dans le navigateur faisait ouvrir les zones une à une, jusqu'à toutes (coordsAll, nearestOf), et la
suggestion d'un terrain lisait l'index léger ET la méta de chaque zone : une requête par zone et par sorte pour un seul terrain.
Le lanceur lit la base une fois et répond en une requête :

  · where(ident) → les zones dont un cycle publié porte cet identifiant (aérodrome, balise, point, VRP) ; la page n'ouvre
    que celles-là, avec ses propres règles (cycle en vigueur, cycle plus ancien quand une sorte est vide) ;
  · lite() → l'index léger des terrains (aeroindex.json) de chaque zone, au cycle que la page lirait (aerodb.js pickCycle : le
    plus récent en vigueur, sinon le premier) : la suggestion d'un terrain sans ouvrir une seule zone ; la page ne s'en sert que
    si ce cycle est bien le sien.

Tous les cycles publiés d'une zone sont indexés (SOG-0735 : une sorte vide au cycle en vigueur est lue au cycle précédent).
La base est une ENTRÉE NON FIABLE (tout pilote l'alimente par le dépôt des données) et le lanceur la lit seul, au démarrage : chaque
fichier est lu borné (tools/safe_json.py, MAX_BYTES), un fichier illisible est sauté (trop gros : sa zone est rendue à toute question, la page la cherche elle-même), les liens et jonctions ne sont pas suivis, et
l'index a un plafond de mémoire (MAX_IDENTS, MAX_LITE_ROWS) : au-delà, il se déclare non prêt au lieu de se remplir (revue de
Sécurisation, 18/12/2026).
La signature de la base (taille et date de chaque fichier utile, relevées par la liste des dossiers : pas un appel système de plus
par fichier) est relevée à CHAQUE question : un fichier changé fait refaire l'index en fond, et pendant ce temps, comme avant le
premier calcul, les réponses disent `ready: False` (la page cherche alors comme avant, sans attendre) ; jamais une réponse de
l'ancienne base sur la nouvelle (un identifiant qui vient d'arriver ne passe pas pour introuvable).
"""
import os
import re
import threading
import time
import unicodedata
import urllib.parse

import safe_json

ZONE_RX = re.compile(r'[a-z0-9_-]{1,40}\Z')
CYCLE_RX = re.compile(r'\d{4}-\d{2}-\d{2}\Z')
WHOLE_RX = re.compile(r'(\d{4}-\d{2}-\d{2})\.json\Z')
KINDS = ('aerodromes', 'navaids', 'points', 'vrp')       # les sortes de lieux que la page cherche par identifiant (aerodb.js coordsAll)
MAX_BYTES = 16 * 1024 * 1024        # un fichier de la base au-delà : sauté, et sa zone rendue à toute question (la page le lit). Une borne de MÉMOIRE autant que de lecture : un JSON de petits nombres
                                    # pèse en Python 5 à 10 fois sa taille ; les aérodromes d'une grande zone font quelques Mo (le double et plus)
MAX_IDENTS = 200_000                # identifiants indexés au plus (une base réelle : quelques dizaines de milliers ; 1 000 000 coûtait ~350 Mo) ; au-delà : non prêt
MAX_LITE_ROWS = 1_000_000           # lignes d'index léger gardées au plus, tous cycles (une base réelle : quelques dizaines de milliers) ; au-delà : non prêt
MAX_TOTAL = 256 * 1024 * 1024       # octets lus au plus par calcul, tous fichiers (16 Mio chacun, sans fin dans un dépôt malveillant) ; au-delà : non prêt
RETRY_S = 300.0                     # un calcul qui a échoué (mémoire, disque, défaut) n'est refait, sur la même base, qu'après 5 min (jamais à chaque question)
REPARSE = 0x400                     # FILE_ATTRIBUTE_REPARSE_POINT : sous Windows une jonction n'est pas un lien pour is_dir(follow_symlinks=False)
MAX_IDENT = 12                      # un identifiant plus long n'est pas un code (balise, point, terrain : 2 à 7 signes)
WANTED = {k + '.json' for k in KINDS + ('aeroindex',)}       # les fichiers d'un cycle découpé que l'index lit


class _TooBig(Exception):
    """La base dépasse le plafond de l'index (MAX_IDENTS, MAX_LITE_ROWS) : le calcul s'arrête, l'index se dit non prêt."""


def _plain(entry, as_dir):
    """Vrai si l'entrée est un vrai dossier (as_dir) ou un vrai fichier : ni lien ni jonction (reparse point), qui mèneraient hors de la base."""
    try:
        if entry.is_symlink() or getattr(entry.stat(follow_symlinks=False), 'st_file_attributes', 0) & REPARSE:
            return False
        return entry.is_dir(follow_symlinks=False) if as_dir else entry.is_file(follow_symlinks=False)
    except OSError:
        return False


def fold(s):
    """Le pli de la page (aerodb.js `fold`) : accents retirés (NFD sans les diacritiques U+0300 à U+036F), majuscules, sans blancs autour."""
    s = unicodedata.normalize('NFD', str(s if s is not None else ''))
    return ''.join(c for c in s if not 0x300 <= ord(c) <= 0x36f).upper().strip()


def pick_cycle(cycles, today):
    """Le cycle que la page lit pour une zone (aerodb.js pickCycle) : le plus récent déjà en vigueur, sinon le premier ; None sans cycle."""
    past = [c for c in cycles if c <= today]
    return past[-1] if past else (cycles[0] if cycles else None)


def _data_of(doc, kind):
    """La liste d'une sorte dans un fichier découpé ({ data: [...] }) ; [] si ce n'en est pas une."""
    d = doc.get('data') if isinstance(doc, dict) else None
    return d if isinstance(d, list) else []


def _lite_of(doc):
    """L'index léger d'un aeroindex.json ({ data: { fields, rows } }) ; None s'il est illisible."""
    d = doc.get('data') if isinstance(doc, dict) else None
    if not isinstance(d, dict) or not isinstance(d.get('fields'), list) or not isinstance(d.get('rows'), list):
        return None
    if not all(isinstance(f, str) for f in d['fields']) or 'icao' not in d['fields']:
        return None
    return {'fields': d['fields'], 'rows': [r for r in d['rows'] if isinstance(r, list)]}


class AeroIndex:
    """L'index d'UN dossier de données : construit en fond au premier appel, refait quand la base change."""

    def __init__(self, data_dir):
        self.base = os.path.join(data_dir, 'sia', 'base')
        self.lock = threading.Lock()
        self.where_map = None       # identifiant plié → ensemble des zones
        self.lite_map = None        # zone → { cycle: { fields, rows } }
        self.cycles = None          # zone → cycles publiés (dossiers découpés et fichiers entiers), triés
        self.sig = None             # signature de la base indexée
        self.building = None        # le fil qui construit, s'il tourne
        self.took = None            # durée du dernier calcul (s), pour la console et les mesures
        self.files = 0              # fichiers lus au dernier calcul
        self.unsure = set()         # zones dont un fichier dépasse MAX_BYTES : rendues à toute question (la page les cherche elle-même)
        self.too_big = False        # la base de signature `sig` dépasse le plafond : non prêt jusqu'à ce qu'elle change
        self.failed_at = None       # le calcul de la base `sig` a échoué (time.monotonic) : non prêt, nouvel essai après RETRY_S ou quand elle change

    # ---- la liste des fichiers de la base
    def _files(self):
        """[(zone, cycle, sorte | 'whole', chemin)] des fichiers utiles de la base, et leur signature (chemin, taille, date) : la taille et
        la date viennent de la liste du dossier (os.scandir), sans un stat par fichier."""
        out, sig = [], []

        def note(entry):
            try:
                st = entry.stat(follow_symlinks=False)
            except OSError:
                return False
            sig.append((entry.path, st.st_size, st.st_mtime_ns))
            return True
        try:
            zones = sorted(os.scandir(self.base), key=lambda e: e.name)
        except OSError:
            return out, ()
        for ze in zones:
            if not ZONE_RX.match(ze.name) or not _plain(ze, True):
                continue
            try:
                entries = sorted(os.scandir(ze.path), key=lambda e: e.name)
            except OSError:
                continue
            for ce in entries:
                m = WHOLE_RX.match(ce.name)
                if m and _plain(ce, False):          # format entier (lot A de la V2) : un fichier par cycle
                    if note(ce):
                        out.append((ze.name, m.group(1), 'whole', ce.path))
                    continue
                if not CYCLE_RX.match(ce.name) or not _plain(ce, True):
                    continue
                try:
                    files = sorted(os.scandir(ce.path), key=lambda e: e.name)
                except OSError:
                    continue
                for fe in files:
                    if fe.name in WANTED and _plain(fe, False) and note(fe):
                        out.append((ze.name, ce.name, fe.name[:-5], fe.path))
        return out, tuple(sig)

    # ---- le calcul
    def _build(self, files, sig):
        """Lit la base et remplace l'index (sous le verrou, d'un coup : une réponse voit l'ancien OU le nouveau, jamais un mélange)."""
        t0 = time.perf_counter()
        where, lite, read, cycles, rows, total = {}, {}, 0, {}, 0, 0
        unsure = set()          # zones dont un fichier dépasse la borne : l'index ne sait pas ce qu'il porte, la page, elle, le lit
        has_lite = set()        # (zone, cycle) dont l'index léger a été LU : leurs aérodromes n'ont pas à l'être (la page fait de même)
        for zone, cycle, _k, _p in files:
            cycles.setdefault(zone, set()).add(cycle)
        # l'index léger d'un cycle avant ses aérodromes : un index léger illisible fait lire aerodromes.json, comme la page (aerodb.js aerodromesFor)
        files = sorted(files, key=lambda f: f[2] != 'aeroindex')

        def add(ident, zone):
            k = fold(ident)
            if k and len(k) <= MAX_IDENT:
                if k not in where and len(where) >= MAX_IDENTS:
                    raise _TooBig
                where.setdefault(k, set()).add(zone)

        for zone, cycle, kind, path in files:
            if not os.path.isfile(path):
                continue
            # aérodromes d'un cycle découpé qui a son index léger : l'index léger suffit (la page cherche un code par lui, aerodb.js aerodromesFor)
            if kind == 'aerodromes' and (zone, cycle) in has_lite:
                continue
            try:
                total += os.path.getsize(path)
            except OSError:
                continue
            if total > MAX_TOTAL:
                raise _TooBig
            doc, why = safe_json.read(path, MAX_BYTES)
            read += 1
            if why == 'size':          # safe_json.read : la taille au-delà de la borne, relevée avant ou pendant la lecture
                unsure.add(zone)
            if why:
                continue
            if kind == 'whole':
                aero = doc.get('aero') if isinstance(doc, dict) else None
                aero = aero if isinstance(aero, dict) else {}
                for k in KINDS:
                    items = aero.get(k)
                    for x in items if isinstance(items, list) else []:
                        if isinstance(x, dict):
                            add((x.get('icao') or x.get('id')) if k == 'aerodromes' else x.get('id'), zone)
            elif kind == 'aeroindex':
                got = _lite_of(doc)
                if got:
                    has_lite.add((zone, cycle))
                    rows += len(got['rows'])
                    if rows > MAX_LITE_ROWS:
                        raise _TooBig
                    lite.setdefault(zone, {})[cycle] = got
                    i = got['fields'].index('icao')
                    for r in got['rows']:
                        if len(r) > i:
                            add(r[i], zone)
            else:
                for x in _data_of(doc, kind):
                    if isinstance(x, dict):
                        add((x.get('icao') or x.get('id')) if kind == 'aerodromes' else x.get('id'), zone)
        with self.lock:
            self.where_map, self.lite_map, self.sig, self.too_big, self.unsure, self.failed_at = where, lite, sig, False, unsure, None
            self.cycles = {z: sorted(c) for z, c in cycles.items()}
            self.took, self.files = round(time.perf_counter() - t0, 2), read

    def _run(self, files, sig):
        """Le fil du calcul : ne lève jamais (un calcul raté laisse l'index d'avant, ou aucun)."""
        try:
            self._build(files, sig)
        except Exception as e:      # jamais un fil qui meurt en emportant le lanceur ; l'index d'avant est jeté (il dirait l'ancienne base) : non prêt,
            # la page cherche comme avant. Trop gros : jusqu'au prochain changement ; autre échec (mémoire, disque, défaut) : nouvel essai après RETRY_S
            with self.lock:
                self.where_map = self.lite_map = self.cycles = None
                self.sig, self.too_big, self.failed_at = sig, isinstance(e, _TooBig), None if isinstance(e, _TooBig) else time.monotonic()
        finally:
            with self.lock:
                self.building = None

    def ensure(self):
        """Vrai si l'index est prêt et à jour (signature relevée à chaque appel) ; sinon lance (une fois) son calcul en fond et rend Faux sans attendre."""
        with self.lock:
            if self.building is not None:
                return False
        files, sig = self._files()
        with self.lock:
            if sig == self.sig and (self.too_big or self.where_map is not None):
                return not self.too_big       # la même base : prête, ou trop grosse (pas de nouveau calcul tant qu'elle ne change pas)
            if sig == self.sig and self.failed_at is not None and time.monotonic() - self.failed_at < RETRY_S:
                return False                  # la même base, dont le calcul vient d'échouer : pas de nouvel essai à chaque question
            if self.building is None:
                self.building = threading.Thread(target=self._run, args=(files, sig), daemon=True, name='aero-index')
                self.building.start()
            return False

    # ---- les réponses
    def where(self, ident):
        """{ ready, zones } : les zones qui portent l'identifiant (triées) ; ready Faux : l'index se construit, la page cherche comme avant."""
        if not self.ensure():
            return {'ready': False}
        k = fold(ident)
        with self.lock:      # relu sous le verrou : un calcul fini entre ensure() et ici a pu jeter l'index (trop gros, échec)
            if self.where_map is None:
                return {'ready': False}
            zones = sorted(set(self.where_map.get(k, ())) | self.unsure) if k and len(k) <= MAX_IDENT else []
        return {'ready': True, 'zones': zones}

    def lite(self, today=None):
        """{ ready, zones: { zone: { cycle, fields, rows } } } : l'index léger des terrains de chaque zone, au cycle que la page lirait
        (`today` : « AAAA-MM-JJ », UTC par défaut) ; une zone dont ce cycle n'a pas d'index léger n'y est pas (la page la lit comme avant)."""
        if not self.ensure():
            return {'ready': False}
        today = today or time.strftime('%Y-%m-%d', time.gmtime())
        out = {}
        with self.lock:      # relu sous le verrou, comme where
            if self.lite_map is None or self.cycles is None:
                return {'ready': False}
            for zone, by in self.lite_map.items():
                cycle = pick_cycle(self.cycles.get(zone, []), today)
                if cycle in by:
                    out[zone] = {'cycle': cycle, **by[cycle]}
        return {'ready': True, 'zones': out}


_indexes = {}
_indexes_lock = threading.Lock()


def answer(data_dir, raw_path):
    """La réponse des routes GET /__setup/aero/where?ident=… et /__setup/aero/lite du lanceur (launch.py les aiguille ici, ce poste seulement) :
    (corps, statut). `raw_path` : le chemin demandé, avec sa requête."""
    url = urllib.parse.urlparse(raw_path)
    ix = for_data(data_dir)
    if url.path.endswith('/lite'):
        return {'ok': True, **ix.lite()}, 200
    ident = (urllib.parse.parse_qs(url.query).get('ident') or [''])[0]
    return {'ok': True, **ix.where(ident[:MAX_IDENT + 1])}, 200


def for_data(data_dir):
    """L'index du dossier de données `data_dir` (un par dossier servi : --data change le dossier)."""
    with _indexes_lock:
        return _indexes.setdefault(os.path.normcase(os.path.abspath(data_dir)), AeroIndex(data_dir))
