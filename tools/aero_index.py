"""Index en mémoire de la base aéronautique publiée (data/sia/base), tenu par le lanceur pour la page (aerodb).

Mesuré sur la base de l'utilisateur (83 zones, 18/12/2026) : chercher un identifiant dans le navigateur faisait ouvrir les zones une
à une, jusqu'à toutes (coordsAll, nearestOf), et la suggestion d'un terrain lisait l'index léger ET la méta de chaque zone :
près de 700 requêtes et 29 Mo de JSON pour un seul terrain. Le lanceur lit la base une fois et répond en une requête :

  · where(ident) → les zones dont un cycle publié porte cet identifiant (aérodrome, balise, point, VRP) ; la page n'ouvre
    que celles-là, avec ses propres règles (cycle en vigueur, cycle plus ancien quand une sorte est vide) ;
  · lite() → l'index léger des terrains (aeroindex.json) de chaque zone, au cycle que la page lirait (aerodb.js pickCycle : le
    plus récent en vigueur, sinon le premier) : la suggestion d'un terrain sans ouvrir une seule zone ; la page ne s'en sert que
    si ce cycle est bien le sien.

Tous les cycles publiés d'une zone sont indexés (SOG-0735 : une sorte vide au cycle en vigueur est lue au cycle précédent).
La base est une ENTRÉE NON FIABLE : chaque fichier est lu borné (tools/safe_json.py), un fichier illisible est sauté.
L'index est refait en fond quand un fichier de la base change (signature : taille et date) ; pendant ce temps, et avant le
premier calcul, les réponses disent `ready: False` et la page garde son chemin d'avant (aucune attente).
"""
import os
import re
import threading
import time
import unicodedata

import safe_json

ZONE_RX = re.compile(r'[a-z0-9_-]{1,40}\Z')
CYCLE_RX = re.compile(r'\d{4}-\d{2}-\d{2}\Z')
WHOLE_RX = re.compile(r'(\d{4}-\d{2}-\d{2})\.json\Z')
KINDS = ('aerodromes', 'navaids', 'points', 'vrp')       # les sortes de lieux que la page cherche par identifiant (aerodb.js coordsAll)
MAX_BYTES = 96 * 1024 * 1024        # un fichier de la base au-delà : sauté (le plus gros mesuré : 10 Mo d'aérodromes)
MAX_IDENT = 12                      # un identifiant plus long n'est pas un code (balise, point, terrain : 2 à 7 signes)
CHECK_S = 5.0                       # la signature de la base est relevée au plus toutes les 5 s (des milliers de stat sinon)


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
        self.checked = 0.0          # dernier relevé de signature (time.monotonic)
        self.building = None        # le fil qui construit, s'il tourne
        self.took = None            # durée du dernier calcul (s), pour la console et les mesures
        self.files = 0              # fichiers lus au dernier calcul

    # ---- la liste des fichiers de la base
    def _files(self):
        """[(zone, cycle, sorte | 'whole', chemin)] des fichiers utiles de la base, et leur signature (chemin, taille, date)."""
        out, sig = [], []
        try:
            zones = sorted(os.scandir(self.base), key=lambda e: e.name)
        except OSError:
            return out, ()
        for ze in zones:
            if not ZONE_RX.match(ze.name) or not ze.is_dir(follow_symlinks=False):
                continue
            try:
                entries = sorted(os.scandir(ze.path), key=lambda e: e.name)
            except OSError:
                continue
            for ce in entries:
                m = WHOLE_RX.match(ce.name)
                if m and ce.is_file(follow_symlinks=False):          # format entier (lot A de la V2) : un fichier par cycle
                    out.append((ze.name, m.group(1), 'whole', ce.path))
                    continue
                if not CYCLE_RX.match(ce.name) or not ce.is_dir(follow_symlinks=False):
                    continue
                for kind in KINDS + ('aeroindex',):
                    out.append((ze.name, ce.name, kind, os.path.join(ce.path, kind + '.json')))
        for _z, _c, _k, p in out:
            try:
                st = os.stat(p)
                sig.append((p, st.st_size, st.st_mtime_ns))
            except OSError:
                pass
        return out, tuple(sig)

    # ---- le calcul
    def _build(self, files, sig):
        """Lit la base et remplace l'index (sous le verrou, d'un coup : une réponse voit l'ancien OU le nouveau, jamais un mélange)."""
        t0 = time.perf_counter()
        where, lite, read, cycles = {}, {}, 0, {}
        for zone, cycle, _k, _p in files:
            cycles.setdefault(zone, set()).add(cycle)
        has_lite = {(z, c) for z, c, k, p in files if k == 'aeroindex' and os.path.isfile(p)}

        def add(ident, zone):
            k = fold(ident)
            if k and len(k) <= MAX_IDENT:
                where.setdefault(k, set()).add(zone)

        for zone, cycle, kind, path in files:
            if not os.path.isfile(path):
                continue
            # aérodromes d'un cycle découpé qui a son index léger : l'index léger suffit (la page cherche un code par lui, aerodb.js aerodromesFor)
            if kind == 'aerodromes' and (zone, cycle) in has_lite:
                continue
            doc, why = safe_json.read(path, MAX_BYTES)
            read += 1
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
            self.where_map, self.lite_map, self.sig = where, lite, sig
            self.cycles = {z: sorted(c) for z, c in cycles.items()}
            self.took, self.files = round(time.perf_counter() - t0, 2), read

    def _run(self, files, sig):
        """Le fil du calcul : ne lève jamais (un calcul raté laisse l'index d'avant, ou aucun)."""
        try:
            self._build(files, sig)
        except Exception:      # jamais un fil qui meurt en emportant le lanceur : la page garde son chemin d'avant
            pass
        finally:
            with self.lock:
                self.building = None

    def ensure(self):
        """Vrai si l'index est prêt et à jour ; sinon lance (une fois) son calcul en fond et rend Faux sans attendre."""
        now = time.monotonic()
        with self.lock:
            if self.building is not None:
                return False
            if self.where_map is not None and now - self.checked < CHECK_S:
                return True
            self.checked = now
        files, sig = self._files()
        with self.lock:
            if self.where_map is not None and sig == self.sig:
                return True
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
        with self.lock:
            zones = sorted(self.where_map.get(k, ())) if k and len(k) <= MAX_IDENT else []
        return {'ready': True, 'zones': zones}

    def lite(self, today=None):
        """{ ready, zones: { zone: { cycle, fields, rows } } } : l'index léger des terrains de chaque zone, au cycle que la page lirait
        (`today` : « AAAA-MM-JJ », UTC par défaut) ; une zone dont ce cycle n'a pas d'index léger n'y est pas (la page la lit comme avant)."""
        if not self.ensure():
            return {'ready': False}
        today = today or time.strftime('%Y-%m-%d', time.gmtime())
        out = {}
        with self.lock:
            for zone, by in self.lite_map.items():
                cycle = pick_cycle(self.cycles.get(zone, []), today)
                if cycle in by:
                    out[zone] = {'cycle': cycle, **by[cycle]}
        return {'ready': True, 'zones': out}


_indexes = {}
_indexes_lock = threading.Lock()


def for_data(data_dir):
    """L'index du dossier de données `data_dir` (un par dossier servi : --data change le dossier)."""
    with _indexes_lock:
        return _indexes.setdefault(os.path.normcase(os.path.abspath(data_dir)), AeroIndex(data_dir))
