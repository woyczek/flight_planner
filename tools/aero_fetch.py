"""Téléchargement des données aéronautiques libres d'autres pays dans les sous-dossiers du dossier SIA (data/sia/), lues
ensuite par la base SIA (shared/sia_base.js, lecteurs de shared/aero_sources.js). Voir
docs/technique/DONNEES_AERO_ETRANGER.md (sources, licences).

Fournisseurs :
  openaip  exports par pays d'openAIP (CC BY-NC 4.0 : usage non commercial, attribution « © openAIP ») :
           data/sia/openaip/<pays>_<couche>.geojson — couches asp (espaces), apt (aérodromes), nav (balises),
           rpp (points de report VFR) ;
  faa      FAA ADDS (domaine public) : data/sia/geojson/faa_<couche>.geojson — sua (espaces à usage spécial : MOA, R,
           W, A, P), mtr (routes d'entraînement militaire IR / VR / SR, en couloirs à la lecture), class (classes B, C, D,
           E) ;
  enaire   ENAIRE, Espagne (AIP en AIXM 5.1) : data/sia/aixm5/LE_…_Airspace.xml et …_EnRoute.xml (dernier amendement
           publié sur la page des données numériques ; les versions précédentes sont retirées) ;
  dfs      DFS Allemagne, « AIP Datasets », jeu « ED Routes » (routes ATS, AIXM 5.1, CC BY 4.0, crédit DFS) → data/sia/zones/de/dfs_ED_Routes.xml
  ukmil    UK Military AIP (AIDU, OGL v3.0) : ENR-5-2.pdf (adresse fixe) lu par tools/ukmil_aip.py →
           data/sia/zones/gb/ukmil_enr52.geojson (zones de vol à basse altitude, VATA, TVAA) et ukmil_aara-tracks.xml
           (zones de ravitaillement en vol en axes IP → CP) ; le PDF est gardé à côté (ukmil_ENR-5-2.pdf) ;
  nat      tracks NAT du jour (Atlantique Nord, système de routes organisées) : message de Shanwick et de Gander tel
           que publié par la FAA (nms.aim.faa.gov/datanat/nat.json) → data/sia/zones/nat/nat_tracks.json (lettre,
           points — noms de points ou « 63/20 » = 63° N 020° W —, niveaux est et ouest, validité) ;
  navcan   NAV CANADA, Designated Airspace Handbook : édition en vigueur (dah<AAAAMMJJ>.pdf, trouvée sur la page des
           guides opérationnels) lue par tools/navcan_dah.py → data/sia/zones/ca/navcan_dah.geojson (zones dangereuses,
           réglementées, consultatives) ; le PDF est gardé à côté (navcan_dah.pdf).
Le Royaume-Uni (NATS, AIXM 5.1) demande une inscription : fichier à déposer à la main dans data/sia/aixm5/.

Idempotent : un fichier déjà présent est demandé avec If-Modified-Since (304 : rien de téléchargé), un contenu identique
n'est jamais réécrit (date du fichier et base aéronautique inchangées), un jeu ENAIRE déjà présent n'est pas retéléchargé
et un PDF inchangé n'est pas relu. Chaque fichier du compte rendu porte « unchanged » (vrai : rien n'a changé).

Usage (racine du dépôt) :
  python tools/aero_fetch.py openaip gb de es      pays (codes ISO à deux lettres)
  python tools/aero_fetch.py faa [sua mtr class]
  python tools/aero_fetch.py enaire
  python tools/aero_fetch.py ukmil
  python tools/aero_fetch.py navcan
  python tools/aero_fetch.py nat
  option --data <dossier> : dossier des données (défaut : data/)
Appelé aussi par le lanceur (POST /__setup/aero-fetch) pour les boutons de Paramètres › Maintenance › Données
aéronautiques.
"""
import contextlib, datetime, email.utils, http.client, json, os, re, ssl, sys, threading, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import outbound  # noqa: E402 (le User-Agent du lanceur, chaque échec dit en console)
import safe_json  # noqa: E402 (la lecture bornée d'un JSON non fiable : une seule garde pour tout le dépôt)
import data_root  # noqa: E402 (où est le dossier des données : UNE fonction)
import net_hosts  # noqa: E402 (les tables fermées des hôtes : l'adresse du RAD est vérifiée contre `RAD_HOST` avant la requête)

UA = {'User-Agent': outbound.UA}
TIMEOUT = 120          # secondes : le temps d'une requête (chaque lecture de la socket une fois connecté)
CONNECT_TIMEOUT = 15   # secondes : la connexion (TCP, puis la poignée de main TLS) — un hôte muet ne tient plus l'unique emplacement de travail deux minutes par requête
OPENAIP = 'https://s3.openaip.net/openaip-system-exports/{cc}_{layer}.geojson'
OPENAIP_LAYERS = ('asp', 'apt', 'nav', 'rpp')
FAA = 'https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/{svc}/FeatureServer/0/query'
FAA_LAYERS = {'sua': 'Special_Use_Airspace', 'mtr': 'MTRSegment', 'class': 'Class_Airspace'}
FAA_PAGE = {'class': 250}  # objets par page (classes : contours très détaillés, le service expire au-delà)
# contours simplifiés par le service (≈ 50 m, 5 décimales) : assez pour les cartes de mission, 10 à 50 fois plus léger
FAA_SIMPLIFY = {'maxAllowableOffset': 0.0005, 'geometryPrecision': 5}
ENAIRE = 'https://aip.enaire.es/AIP/'
ENAIRE_KINDS = ('Airspace', 'EnRoute')
NAT_URL = 'https://nms.aim.faa.gov/datanat/nat.json'
DFS = 'https://aip.dfs.de/datasets/rest/'     # DFS « AIP Datasets » (API REST v1.2) : les métadonnées à cette adresse, un jeu à <adresse><amendement>/<nom du fichier>
ENR51_HOST = 'https://www.sia.aviation-civile.gouv.fr/'     # SOG-0462 lot B : l'eAIP du SIA (le même hôte que les procédures)
ENR51_PAGE_BYTES = 16 * 1024 * 1024     # la page fait 6,7 Mo (cycle du 29 oct. 2026)
ENR17_PAGE_BYTES = 4 * 1024 * 1024      # SOG-0530 : la page ENR 1.7 fait 178 Ko (cycle du 29 oct. 2026)
DFS_SETS = {'Routes': ('ED Routes', 'Routes'), 'Waypoints': ('ED Waypoints', 'Waypoints'), 'Navaids': ('ED Navaids', 'Navaids'), 'Airspace': ('ED Airspace StrokedBorders', 'Airspace_StrokedBorders'), 'AirportHeliport': ('ED AirportHeliport', 'AirportHeliport'), 'Runway': ('ED Runway', 'Runway')}      # DFS lots 1 et 2 : jeu → (nom de la fiche des métadonnées, début du nom de fichier) ; « StrokedBorders » : géométries résolues dans le fichier (l'autre jeu, « ReferencedBorders », renvoie à des frontières à part) ; lot 3 : les terrains et les pistes ; les SID / STAR (ED Procedure, 83 Mo) ne passent pas par ici : travail du lanceur à part
DFS_KINDS = tuple(DFS_SETS)
DFS_FILES = {k: re.compile(r'^ED_' + DFS_SETS[k][1] + r'_\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2}_[a-z]+\.xml\Z', re.A) for k in DFS_KINDS}      # un motif PAR jeu, en ASCII (re.A : « \d » n'accepte pas les chiffres d'une autre écriture)
MAX_BYTES = 200 * 1024 * 1024  # 200 Mo au plus par réponse : au-delà, le téléchargement s'arrête (le fichier présent est gardé)
CHUNK = 1024 * 1024


class Failure(str):
    """Un échec d'une prise, DIT en une phrase, qui porte en plus ce que la carte de la source doit montrer (SOG-0368 : `pages` { read, of, missing? } et `stopped`, la phrase du refus de l'hôte) : classify() les garde dans l'entrée de la vue."""
    pages = None
    stopped = None


FAILURE_CODES = ('host', 'absent', 'network', 'size', 'read', 'disk')      # LA liste fermée des causes qu'un échec peut porter pour l'écran (29 déc. 2026, phrase de la France : BUGS, condition 1) ; un autre mot devient `read`, jamais un texte


class Coded(str):
    """Une phrase du Journal qui porte en plus le CODE fermé de sa cause (`code` ∈ FAILURE_CODES) : l'écran dit le code dans la langue du pilote, jamais la phrase. Ce n'est PAS un `Failure` : sa phrase n'atteint pas l'écran (classify la traite comme avant)."""
    code = 'read'


def coded(text, code):
    f = Coded(text)
    f.code = code if code in FAILURE_CODES else 'read'
    return f


def failure(text, pages=None, stopped=None):
    f = Failure(text)
    f.pages, f.stopped = pages, stopped
    return f


class TooLarge(OSError):
    """Réponse plus grande que MAX_BYTES : lecture arrêtée, rien n'est écrit (une erreur réseau pour l'appelant)."""


def _bounded(base):
    """La classe de connexion `base` avec sa connexion bornée à CONNECT_TIMEOUT (au plus le temps de la requête) ; une fois connectée (TLS compris), la socket reprend le temps de la requête."""
    class Bounded(base):
        def connect(self):
            whole = self.timeout
            if isinstance(whole, (int, float)) and not isinstance(whole, bool):
                self.timeout = min(whole, CONNECT_TIMEOUT)
            try:
                super().connect()
            finally:
                self.timeout = whole
            if self.sock is not None and isinstance(whole, (int, float)):
                self.sock.settimeout(whole)
    return Bounded


class _Http(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_bounded(http.client.HTTPConnection), req)


class _Https(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_bounded(http.client.HTTPSConnection), req, context=self._context)


_OPENERS = {}


def _open(req, timeout, quiet):
    """La requête par un ouvreur du lanceur (outbound : User-Agent, redirections sur le même hôte, console) qui n'écrit pas les codes
    de quiet : un 304 n'est jamais un échec (la copie locale est bonne), un 404 / 410 d'un export facultatif une absence attendue."""
    op = _OPENERS.get(quiet) or _OPENERS.setdefault(quiet, outbound.opener(_Http(), _Https(), quiet=quiet))
    return op.open(req, timeout=timeout)


class TooSlow(OSError):
    """Un corps qui n'arrive pas dans le délai MURAL demandé (un serveur qui le goutte à goutte tient la socket sans jamais dépasser TIMEOUT) : lecture arrêtée, rien n'est gardé."""


class Cancelled(Exception):
    """Le travail qui télécharge cède à un geste (ou est annulé) : levée ENTRE deux blocs du corps d'une réponse (jamais au milieu d'un octet), rien n'est écrit du fichier en cours ; ce qui était déjà écrit entier reste."""


_cut = threading.local()


@contextlib.contextmanager
def cancelling(fn):
    """Dans ce bloc, le téléchargement de CE fil demande `fn()` (le travail est-il annulé ?) avant chaque bloc de 64 Ko : vrai, et `Cancelled` est levée. Le délai d'une cession est ainsi borné par UN bloc, jamais par le fichier
    (un fichier recommencé n'est PAS repris : le corps n'est écrit qu'entier, voir write ; sa requête est comptée de nouveau par le plafond de regen/slices.py)."""
    before = getattr(_cut, 'fn', None)
    _cut.fn = fn
    try:
        yield
    finally:
        _cut.fn = before


def _body(r, limit=None, wall=None):
    """Le corps d'une réponse, lu par morceaux et arrêté au plafond (un serveur qui ne dit pas la taille, ou ment) : TooLarge. `limit` : un plafond plus bas (une page d'un eAIP : quelques Mo), jamais plus haut que MAX_BYTES. `wall` : un délai MURAL en secondes (SOG-0746, bloc d'un paquet) : le corps est alors lu par `read1` (une lecture de socket à la fois) par petits morceaux et l'échéance est contrôlée à chacun : TooSlow."""
    cap = min(limit or MAX_BYTES, MAX_BYTES)
    size = r.headers.get('Content-Length')
    if size and size.isdigit() and int(size) > cap:
        raise TooLarge(f'réponse de {int(size) // 1048576} Mo, plus de {max(cap // 1048576, 1)} Mo : téléchargement arrêté')
    parts, n = [], 0
    start = time.monotonic()
    stop = getattr(_cut, 'fn', None)      # la cession : demandée avant chaque bloc, de 64 Ko (un seul bloc d'attente pour le geste)
    read = (getattr(r, 'read1', None) or r.read) if wall or stop else r.read
    step = 65536 if wall or stop else CHUNK
    while True:
        if stop and stop():
            raise Cancelled('téléchargement cédé')
        part = read(step)
        if not part:
            return b''.join(parts)
        n += len(part)
        if n > cap:
            raise TooLarge(f'réponse de plus de {max(cap // 1048576, 1)} Mo : téléchargement arrêté')
        parts.append(part)
        if wall and time.monotonic() - start > wall:
            raise TooSlow('le corps de la réponse met trop de temps à arriver : téléchargement arrêté')


class PageRefused(OSError):
    """Une réponse que `get(html=True)` refuse : `why` en un mot (« redirection », « type »)."""

    def __init__(self, why):
        super().__init__(why)
        self.why = why


def get(url, since=None, absent_ok=False, copy=None, limit=None, timeout=None, html=False, wall=None, types=None):
    """Corps de la réponse ; None si le serveur répond 304 (rien de plus récent que since, date du fichier local copy) : la copie est
    bonne, et un 304 n'est jamais écrit dans la console du lanceur. Un 304 sans copie derrière lui (aucune condition envoyée, ou copy
    disparue entre-temps) redemande une fois sans condition (Cache-Control: no-cache) au lieu d'échouer ; un second 304 est alors une
    erreur. absent_ok : un 404 / 410 est une absence attendue (un export facultatif), levée comme avant mais jamais écrite dans la console."""
    headers = dict(UA)
    if since:
        headers['If-Modified-Since'] = email.utils.formatdate(since, usegmt=True)
    absent = (404, 410) if absent_ok else ()
    try:
        with _open(urllib.request.Request(url, headers=headers), TIMEOUT if timeout is None else timeout, (304, *absent)) as r:      # `html` : une page d'eAIP (sia_pages) : l'adresse reçue est celle demandée (aucune redirection suivie) et le type est text/html, sinon PageRefused ; `timeout` : une relecture bornée (SOG-0394 lot C : la connexion et chaque lecture de la socket)
            if (html or types) and r.geturl() != url:
                raise PageRefused('redirection')
            if (html or types) and r.headers.get_content_type() not in (types or ('text/html',)):      # `types` : la liste fermée des types d'un document unique à adresse fixe (fixed_document) ; `html` : celui d'une page d'eAIP
                raise PageRefused('type')
            return _body(r, limit, wall)
    except urllib.error.HTTPError as e:
        if e.code != 304:
            raise
        if since and (copy is None or os.path.exists(copy)):
            return None
    with _open(urllib.request.Request(url, headers={**UA, 'Cache-Control': 'no-cache'}), TIMEOUT if timeout is None else timeout, absent) as r:
        return _body(r, limit)


def mtime(path):
    """Date du fichier local (secondes), None s'il est absent : sert à If-Modified-Since."""
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def same(path, data):
    """Vrai si le fichier existe déjà avec exactement ce contenu."""
    try:
        if os.path.getsize(path) != len(data):
            return False
        with open(path, 'rb') as f:
            return f.read() == data
    except OSError:
        return False


def write(path, data):
    """Écriture atomique (fichier temporaire puis remplacement) : une lecture de la base ne voit jamais un fichier tronqué.
    Contenu identique au fichier présent : rien n'est réécrit (sa date ne change pas, la base n'a pas à être refaite) ;
    renvoie vrai si le fichier a été écrit."""
    if same(path, data):
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.part'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)
    return True


def openaip(data, countries, layers=OPENAIP_LAYERS, absent=None, known=()):
    """Exports d'openAIP par pays et couche. Une couche qu'openAIP n'a pas pour ce pays (403, 404) est absente, jamais un échec :
    rien dans errors, son nom (« kh_rpp ») ajouté à absent quand la liste est donnée ; une couche de known (absente ce cycle, déjà
    vue) n'est pas redemandée. Un 5xx, un délai ou une réponse illisible restent des échecs, dits par fichier."""
    out, errors = [], []
    for cc in countries:
        cc = cc.strip().lower()
        if not re.fullmatch(r'[a-z]{2}', cc):
            errors.append(failure(f'code pays invalide : {cc}'))
            continue
        for layer in layers:
            name = f'{cc}_{layer}.geojson'
            path = os.path.join(data, 'sia', 'openaip', name)
            if f'{cc}_{layer}' in known:  # absente ce cycle : pas redemandée
                if absent is not None:
                    absent.append(f'{cc}_{layer}')
                continue
            try:
                body = get(OPENAIP.format(cc=cc, layer=layer), since=mtime(path), absent_ok=True, copy=path)
            except urllib.error.HTTPError as e:
                if e.code in (403, 404):  # couche absente pour ce pays
                    if absent is not None:
                        absent.append(f'{cc}_{layer}')
                    continue
                errors.append(failure(f'{cc}_{layer} : HTTP {e.code}'))
                continue
            except OSError as e:
                errors.append(f'{cc}_{layer} : {e}')
                continue
            if body is None:  # 304 : le fichier présent est à jour
                out.append({'name': name, 'bytes': os.path.getsize(path), 'unchanged': True})
                continue
            changed = write(path, body)
            out.append({'name': name, 'bytes': len(body), 'features': len(json.loads(body).get('features', [])), 'unchanged': not changed})
    return out, errors


def nasr(data):
    """Le NASR de la FAA (SOG-0153 d) : le cycle en vigueur lu sur la page de l'abonnement, les trois jeux CSV (FIX, AWY, NAV : adresses calculées par tools/faa_nasr.py) lus et convertis en faa_nasr.geojson (points et voies de la zone us) ; le fichier est remplacé seulement s'il change."""
    import faa_nasr
    issue, refused, used = None, '', None
    try:
        issue = faa_nasr.current_cycle(get(faa_nasr.PAGE).decode('utf-8', 'replace'))
    except OSError as e:
        refused = str(e)                      # SOG-0219 : la page de la FAA (faa.gov) répond HTTP 403 au lanceur, qui se déclare tel qu'il est (jamais un autre navigateur) : le cycle est alors CALCULÉ
    if issue:
        cycles = [issue]
    else:                                     # les cycles du NASR suivent le calendrier AIRAC : celui en vigueur, puis le précédent, lus sur le serveur des jeux (nfdc.faa.gov, une autre adresse que la page)
        import aero_cycles
        now = datetime.date.today()
        cur = aero_cycles.airac_start(now)
        cycles = [cur, aero_cycles.airac_start(datetime.date.fromisoformat(cur) - datetime.timedelta(days=1))]
    last = None
    for cycle in cycles:
        try:
            blobs = [get(faa_nasr.url(k, cycle)) for k in ('FIX', 'AWY', 'NAV')]
        except OSError as e:
            last = e
            continue
        issue = cycle
        break
    else:
        cycle, blobs, partial = faa_nasr.deposited_latest(data)     # les trois jeux CHOISIS à la main par l'utilisateur (« Choisir le fichier… », data/local/upload/) : le repli quand la FAA refuse le lanceur, quel que soit leur cycle
        if blobs:
            issue = cycle
            used = faa_nasr.deposited_date(data, cycle)      # lus faute de réseau : la ligne du résultat dit DEPUIS QUAND (un dépôt ancien n'est jamais pris pour une lecture du jour)
    if not issue or not blobs:
        why = (f'la page du NASR refuse l’accès automatique ({refused}) ; ' if refused else 'cycle en vigueur introuvable sur la page du NASR ; ') + \
            f'les jeux du cycle {" ou ".join(cycles)} ne répondent pas non plus sur {faa_nasr.HOST} ({last}) : points et voies des États-Unis non mis à jour, ceux déjà là sont gardés. ' + \
            f'Repli : télécharger l’abonnement NASR complet du cycle (28DaySubscription_Effective_<AAAA-MM-JJ>.zip, page de l’abonnement {faa_nasr.PAGE}) dans un navigateur, puis « Choisir le fichier… » sur la ligne des États-Unis (Données) ; les trois jeux CSV (FIX, AWY, NAV) pris un à un restent admis' + \
            ''.join(f' ; déjà déposés pour {c} : {", ".join(ks)}, il manque {", ".join(k for k in faa_nasr.KINDS if k not in ks)}' for c, ks in partial.items() if len(ks) < 3)
        raise ValueError(why)
    g, n, m = faa_nasr.convert(*blobs, issue)
    body = json.dumps(g, separators=(',', ':')).encode('utf-8')
    name = faa_nasr.NAME + '.geojson'
    changed = write(os.path.join(data, 'sia', 'geojson', name), body)
    return {'name': name, 'bytes': len(body), 'features': n + m, 'unchanged': not changed, **({'deposited': used} if used else {})}


def faa(data, layers=('sua', 'mtr')):
    """Couches ArcGIS de la FAA, lues par pages (le service rend au plus 2000 objets par requête) ; « nasr » : le NASR (points et voies)."""
    out, errors = [], []
    for layer in layers:
        if layer == 'nasr':
            try:
                out.append(nasr(data))
            except (OSError, ValueError) as e:
                errors.append(f'faa_nasr : {e}')
            continue
        svc = FAA_LAYERS.get(layer)
        if not svc:
            errors.append(failure(f'couche FAA inconnue : {layer}'))
            continue
        feats, offset, size = [], 0, FAA_PAGE.get(layer, 2000)
        try:
            while True:
                q = urllib.parse.urlencode({'where': '1=1', 'outFields': '*', 'f': 'geojson', 'resultOffset': offset, 'resultRecordCount': size, **FAA_SIMPLIFY})
                for attempt in range(3):  # 502 / 504 passagers du service : deux nouveaux essais
                    try:
                        page = json.loads(get(FAA.format(svc=svc) + '?' + q))
                        break
                    except urllib.error.HTTPError as e:
                        if e.code not in (502, 503, 504) or attempt == 2:
                            raise
                if page.get('error'):  # erreur rendue en réponse ordinaire (quota dépassé, requête refusée)
                    err = page['error']
                    raise ValueError(f"service FAA : {err.get('code', '')} {err.get('message', '')}".strip())
                got = page.get('features', [])
                feats += got
                offset += len(got)
                if not got or not (page.get('exceededTransferLimit') or page.get('properties', {}).get('exceededTransferLimit')):
                    break
        except (OSError, ValueError) as e:
            errors.append(f'faa_{layer} : {e}')
            continue
        name = f'faa_{layer}.geojson'
        body = json.dumps({'type': 'FeatureCollection', 'features': feats}, separators=(',', ':')).encode('utf-8')
        changed = write(os.path.join(data, 'sia', 'geojson', name), body)
        out.append({'name': name, 'bytes': len(body), 'features': len(feats), 'unchanged': not changed})
    return out, errors


def enaire(data):
    """Derniers jeux AIXM 5.1 d'ENAIRE (espaces, en route), d'après les liens de la page des données numériques."""
    out, errors = [], []
    try:
        page = get(ENAIRE + 'DatosDigitales-en.html').decode('utf-8', 'replace')
    except OSError as e:
        return out, [f'ENAIRE : {e}']
    from proc_pdf import safe_path
    folder = os.path.join(data, 'sia', 'aixm5')
    for kind in ENAIRE_KINDS:
        # le nom vient de la page du serveur : motif strict, puis chemin résolu sous sia/aixm5 (jamais de « \ », « / » ni « .. »)
        names = re.findall(r'href="contenido_Datasets/(LE_[A-Za-z0-9._-]+?_AIP_DS_FULL_' + kind + r'\.xml)"', page)
        if not names:
            errors.append(failure(f'ENAIRE : jeu {kind} introuvable sur la page'))
            continue
        name, pattern = names[0], re.compile(r'LE_[A-Za-z0-9._-]+_AIP_DS_FULL_' + kind + r'\.xml')
        try:
            path = safe_path(folder, name, pattern)
        except ValueError as e:
            errors.append(f'ENAIRE : {e}')
            continue
        if path.exists():  # amendement en vigueur déjà là : rien à télécharger
            out.append({'name': name, 'bytes': path.stat().st_size, 'unchanged': True})
            continue
        try:
            body = get(ENAIRE + 'contenido_Datasets/' + urllib.parse.quote(name))
        except OSError as e:
            errors.append(f'{name} : {e}')
            continue
        changed = write(str(path), body)
        for old in os.listdir(folder):  # amendements précédents du même jeu (même contrôle avant de retirer)
            if old != name and pattern.fullmatch(old):
                try:
                    os.remove(safe_path(folder, old, pattern))
                except ValueError:
                    pass
        out.append({'name': name, 'bytes': len(body), 'unchanged': not changed})
    return out, errors


DFS_PROC_FILE = re.compile(r'^ED_Procedure_(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})_[a-z]+\.xml\Z', re.A)
DFS_PROC_LIMIT = 120 * 1024 * 1024      # le jeu « ED Procedure » fait 83 Mo (29 oct. 2026) : un plafond de téléchargement POSÉ EXPLICITEMENT (Sécurisation), pas le défaut de 200 Mo


def dfs_procedure(data):
    """Le jeu « ED Procedure » de la DFS (SID, STAR, approches ; AIXM 5.1 ; 83 Mo ; DFS lot 3) : { path, effective (date d'entrée en vigueur, AAAA-MM-JJ), bytes, unchanged } ou { error } ; l'amendement en vigueur (n° 0), la somme SHA-512 des
    métadonnées vérifiée AVANT toute écriture, le fichier sous un nom FIXE `data/local/dfs/dfs_ED_Procedure.xml` (ni servi ni synchronisé : la construction de la base ne le lit pas, il fait 83 Mo) ; le nom du fichier du serveur n'est jamais un chemin."""
    import hashlib
    try:
        meta, bad = safe_json.loads(get(DFS).decode('utf-8'))
        if bad:
            raise ValueError('métadonnées illisibles')
    except (OSError, ValueError) as e:
        return {'error': f'DFS : {e}'}

    def leaves(items):
        for it in items if isinstance(items, list) else []:
            if isinstance(it, dict) and it.get('type') == 'group':
                yield from leaves(it.get('items'))
            elif isinstance(it, dict):
                yield it
    release = None
    for amdt in meta.get('Amdts', []) if isinstance(meta, dict) else []:
        if isinstance(amdt, dict) and amdt.get('Amdt') == 0:
            for leaf in leaves((amdt.get('Metadata') or {}).get('datasets')):
                if leaf.get('name') == 'ED Procedure':
                    release = next((r for r in leaf.get('releases') or [] if isinstance(r, dict) and r.get('type') == 'AIXM 5.1'), None)
    name = release.get('filename') if release else None
    check = ((release or {}).get('checksum') or {}).get('value')
    m = DFS_PROC_FILE.fullmatch(name) if isinstance(name, str) else None
    if not (m and isinstance(check, str) and re.fullmatch(r'[0-9a-f]{128}', check)):
        return {'error': 'DFS : le jeu « ED Procedure » (AIXM 5.1) n’est pas dans les métadonnées (format changé ?)'}
    path = os.path.join(data, 'local', 'dfs', 'dfs_ED_Procedure.xml')
    try:
        with open(path, 'rb') as f:
            if hashlib.sha512(f.read()).hexdigest() == check:
                return {'path': path, 'effective': m.group(2), 'bytes': os.path.getsize(path), 'unchanged': True}
    except OSError:
        pass
    try:
        body = get(DFS + '0/' + name, limit=DFS_PROC_LIMIT)
    except OSError as e:
        return {'error': f'{name} : {e}'}
    if hashlib.sha512(body).hexdigest() != check:
        return {'error': f'{name} : la somme SHA-512 ne correspond pas aux métadonnées : rien n’est écrit'}
    changed = write(path, body)
    return {'path': path, 'effective': m.group(2), 'bytes': len(body), 'unchanged': not changed}


def dfs(data, kinds=None):
    """Les données ATS de l'Allemagne (DFS, jeux « ED Routes », « ED Waypoints », « ED Navaids » et « ED Airspace StrokedBorders », AIXM 5.1, licence CC BY 4.0, crédit DFS) : l'amendement en vigueur (n° 0 des métadonnées), chaque jeu vérifié par sa somme SHA-512, rangé sous un nom STABLE de zones/de/
    (dfs_ED_Routes.xml, dfs_ED_Waypoints.xml, dfs_ED_Navaids.xml, dfs_ED_Airspace.xml : un fichier par jeu, l'amendement suivant le remplace). Les routes n'ont pas de points (leurs extrémités sont nommées par la référence) : les deux autres jeux les donnent (SOG-0462 suite, DFS lot 1 ; Q-0111 : ni les aérodromes, ni les pistes,
    ni les SID/STAR d'ici la réponse de l'utilisateur). La somme du fichier présent est comparée à celle des métadonnées : identique, rien n'est téléchargé (15 Mo pour les routes, 10 pour les points, 4,5 pour les balises, 20 pour les espaces) ; un jeu qui échoue est dit et les autres sont tout de même pris. Un nom de fichier du serveur qui n'a pas la forme attendue pour SON jeu n'est jamais un chemin."""
    import hashlib
    try:
        meta, bad = safe_json.loads(get(DFS).decode('utf-8'))
        if bad:
            raise ValueError('métadonnées illisibles')
    except (OSError, ValueError) as e:
        return [], [f'DFS : {e}']

    def leaves(items):
        for it in items if isinstance(items, list) else []:
            if isinstance(it, dict) and it.get('type') == 'group':
                yield from leaves(it.get('items'))
            elif isinstance(it, dict):
                yield it
    found = {}
    for amdt in meta.get('Amdts', []) if isinstance(meta, dict) else []:
        if isinstance(amdt, dict) and amdt.get('Amdt') == 0:
            for leaf in leaves((amdt.get('Metadata') or {}).get('datasets')):
                for kind in DFS_KINDS:
                    if leaf.get('name') == DFS_SETS[kind][0]:
                        found[kind] = next((r for r in leaf.get('releases') or [] if isinstance(r, dict) and r.get('type') == 'AIXM 5.1'), None)
    files, errors = [], []
    for kind in DFS_KINDS:
        if kinds is not None and kind not in kinds:      # les jeux demandés seulement (regen/slices.py : un jeu est une couche) ; sans `kinds`, tous
            continue
        release = found.get(kind)
        name = release.get('filename') if release else None
        check = ((release or {}).get('checksum') or {}).get('value')
        if not (isinstance(name, str) and DFS_FILES[kind].fullmatch(name) and isinstance(check, str) and re.fullmatch(r'[0-9a-f]{128}', check)):
            errors.append(failure(f'DFS : le jeu « {DFS_SETS[kind][0]} » (AIXM 5.1) n’est pas dans les métadonnées (format changé ?)'))
            continue
        local = f'dfs_ED_{kind}.xml'
        path = os.path.join(data, 'sia', 'zones', 'de', local)
        try:
            with open(path, 'rb') as f:
                if hashlib.sha512(f.read()).hexdigest() == check:
                    files.append({'name': local, 'bytes': os.path.getsize(path), 'unchanged': True})
                    continue
        except OSError:
            pass
        try:
            body = get(DFS + '0/' + name)
        except OSError as e:
            errors.append(f'{name} : {e}')
            continue
        if hashlib.sha512(body).hexdigest() != check:
            errors.append(failure(f'{name} : la somme SHA-512 ne correspond pas aux métadonnées : rien n’est écrit'))
            continue
        changed = write(path, body)
        files.append({'name': local, 'bytes': len(body), 'unchanged': not changed})
    return files, errors


def airac_folder(cycle):
    """Le dossier de l'eAIP de France d'un cycle (« AAAA-MM-JJ ») sur le disque du SIA, adresse COMPLÈTE d'un dossier : une forme FERMÉE bâtie du cycle seul (date validée par motif, chiffres ASCII, mois 1 à 12), jamais une adresse prise d'une page."""
    m = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})', str(cycle), re.A)      # chiffres ASCII seulement
    if not m or not 1 <= int(m[2]) <= 12:
        raise ValueError(f'cycle AIRAC « AAAA-MM-JJ » attendu, reçu : {cycle!r}')
    mon = ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC')[int(m[2]) - 1]
    return f'{ENR51_HOST}media/dvd/eAIP_{m[3]}_{mon}_{m[1]}/FRANCE/AIRAC-{m[1]}-{m[2]}-{m[3]}/'


def enr51_url(cycle, page='5.1'):
    """L'adresse d'une page ENR de l'eAIP de France d'un cycle (« 2026-10-29 ») : l'ENR 5.1 par défaut (SOG-0462), l'ENR 1.7 pour SOG-0530 : le disque du SIA, le dossier AIRAC du cycle, jamais une adresse prise d'une page (même règle que proc_sia.eaip_url) ; `page` est « 5.1 » ou « 1.7 » et rien d'autre."""
    if page not in ('5.1', '1.7'):
        raise ValueError(f'page ENR non prévue : {page!r}')
    return f'{airac_folder(cycle)}html/eAIP/FR-ENR-{page}-fr-FR.html'


def enr51(data, today=None):
    """L'ENR 5.1 de l'AIP de France (zones interdites, réglementées et dangereuses : nature du danger, horaires, organisme et conditions de pénétration), UNE page de l'eAIP du SIA par cycle (SOG-0462 lot B ; Q-0103 : l'utilisateur
    l'a admis) : lue par tools/sia_enr51.py et rangée en zones/fr/enr51_fr_<cycle>.json (textes tels que le SIA les écrit, jamais traduits) ; le fichier du cycle déjà là : rien n'est demandé ; le fichier d'un cycle plus ancien est retiré
    une fois le nouveau écrit. Le cycle est celui en vigueur (aero_cycles.airac_start)."""
    import aero_cycles
    import sia_enr51
    cycle = aero_cycles.airac_start(today)
    folder = os.path.join(data, 'sia', 'zones', 'fr')
    name = f'enr51_fr_{cycle}.json'
    path = os.path.join(folder, name)
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        return [{'name': name, 'bytes': os.path.getsize(path), 'unchanged': True}], []
    try:
        page = get(enr51_url(cycle), limit=ENR51_PAGE_BYTES)
        zones = sia_enr51.parse(page)
    except (OSError, ValueError) as e:
        return [], [f'ENR 5.1 : {e}']
    if not zones:
        return [], ['ENR 5.1 : aucune zone lue (mise en page changée ?)']
    doc = {'schema': 1, 'zone': 'fr', 'cycle': cycle, 'source': 'SIA — AIP de France, ENR 5.1', 'zones': zones}
    body = json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    write(path, body)
    try:
        for old in os.listdir(folder):
            if re.fullmatch(r'enr51_fr_\d{4}-\d{2}-\d{2}\.json', old) and old != name:
                os.remove(os.path.join(folder, old))
    except OSError:
        pass
    return [{'name': name, 'bytes': len(body), 'unchanged': False, 'zones': len(zones)}], []


def enr17(data, today=None):
    """L'ENR 1.7.5 de l'AIP de France (le tableau des niveaux de croisière : IFR et VFR sous le FL195, IFR dans l'UTA), UNE page de l'eAIP du SIA par cycle (SOG-0530 ; Q-0130 : l'utilisateur a désigné l'ENR 1.7 comme la source, « à récupérer pendant une mise à jour » ; même hôte que l'ENR 5.1) :
    lue par tools/sia_enr17.py et rangée en route/levels_fr.json (le moteur de route la lit ; JAMAIS en zones/fr : la base des zones y lit tout fichier enr51_*) ; un seul fichier, qui porte son cycle : le fichier du cycle en vigueur déjà là, rien n'est demandé ;
    une page qui ne se lit pas exactement (la mise en page a changé) n'écrit RIEN et le dit : le moteur n'a alors pas de tableau et le dit à son tour (jamais une table devinée)."""
    import aero_cycles
    import sia_enr17
    cycle = aero_cycles.airac_start(today)
    name = 'levels_fr.json'
    path = os.path.join(data, 'route', name)
    import safe_json      # SOG-0468 (a) : l'UNE lecture bornée des fichiers JSON du dépôt de données (K469 interdit une garde propre) ; le fichier du cycle déjà là : rien n'est demandé
    held, why = safe_json.read(path, 65536)      # le fichier vient du dépôt de données (non fiable) : borné, jamais d'exception ; une raison (absent, trop gros, illisible) est une relecture de la page
    if not why and isinstance(held, dict) and held.get('cycle') == cycle:
        return [{'name': name, 'folder': 'route', 'bytes': os.path.getsize(path), 'unchanged': True}], []
    try:
        levels = sia_enr17.parse(get(enr51_url(cycle, '1.7'), limit=ENR17_PAGE_BYTES))
    except (OSError, ValueError) as e:
        return [], [f'ENR 1.7 : {e}']
    doc = {'schema': 1, 'zone': 'fr', 'cycle': cycle, 'source': 'SIA — AIP de France, ENR 1.7.5', 'tracks': {'lower': ['000-179', '180-359'], 'upper': ['090-269', '270-089']}, **levels}
    body = json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
    changed = write(path, body)
    return [{'name': name, 'folder': 'route', 'bytes': len(body), 'unchanged': not changed}], []


# Les CINQ pages de l'eAIP de France que la lecture des routes HTML demande (22 déc. 2026, l'ergonome ; membres du profil sia_eaip_html), relatives au dossier du cycle : une LISTE FERMÉE,
# jamais un nom pris d'une page ni d'une requête (pas la 3.3). Le plafond d'une page est celui du lecteur (aip.package.MAX_MEMBER), celui du total le double.
SIA_PAGES = ('html/FR-cover-fr-FR.html', 'html/eAIP/FR-GEN-0.1-fr-FR.html', 'html/eAIP/FR-GEN-2.1-fr-FR.html', 'html/eAIP/FR-ENR-4.4-fr-FR.html', 'html/eAIP/FR-ENR-3.2-fr-FR.html')
SIA_PAGE_BYTES = 8 * 1024 * 1024
SIA_PAGES_BYTES = 16 * 1024 * 1024
SIA_PAGE_WALL = 120      # secondes : le temps MURAL d'UNE page (un serveur qui la goutte à goutte tient la socket sans jamais dépasser TIMEOUT : TooSlow, la prise s'arrête)
SIA_PAGES_REFUSED = 'Pages de l’eAIP du SIA ({why}) : aucune n’est prise ; la base se construit sans les routes HTML de la France.'      # LA phrase d'un arrêt : le code seul, jamais le texte de l'exception


def sia_code(why):
    """La cause fermée d'un arrêt de la prise des cinq pages (`why` : le code que `_sia_page` ou la prise écrit) : le refus de l'hôte (403, 429) → host ; la page absente (404, 410) → absent ; un autre HTTP, le réseau, le délai → network ; la taille → size ; le type ou la redirection → read ; le disque → disk."""
    m = re.fullmatch(r'HTTP (\d{3})', str(why))
    if m:
        return 'host' if m[1] in ('403', '429') else 'absent' if m[1] in ('404', '410') else 'network'
    return {'réseau': 'network', 'délai': 'network', 'taille': 'size', 'disque': 'disk'}.get(str(why), 'read')


def sia_refused(why):
    """LA phrase d'un arrêt, avec le code fermé de sa cause."""
    return coded(SIA_PAGES_REFUSED.format(why=why), sia_code(why))


def sia_page_url(cycle, member):
    """L'adresse d'UNE des cinq pages : le dossier du cycle (airac_folder) et un membre de SIA_PAGES, rien d'autre."""
    if member not in SIA_PAGES:
        raise ValueError(f'page de l’eAIP non prévue : {member!r}')
    return airac_folder(cycle) + member


def _sia_page(url, limit):
    """Le corps d'UNE page, une requête (deux seulement si le serveur redirige vers le même hôte : la redirection est alors REFUSÉE après coup) (get : l'ouvreur du lanceur, le même hôte, le User-Agent du lanceur, le corps lu par blocs jusqu'au plafond ; html=True : ni redirection ni autre type que text/html). Rend (octets, None) ou (None, la raison en un mot)."""
    try:
        return get(url, limit=limit, html=True, wall=SIA_PAGE_WALL), None
    except urllib.error.HTTPError as e:
        return None, f'HTTP {e.code}'
    except PageRefused as e:
        return None, e.why
    except TooLarge:
        return None, 'taille'
    except TooSlow:
        return None, 'délai'
    except (OSError, ValueError):
        return None, 'réseau'


def sia_pages(data, today=None):
    """Les cinq pages de l'eAIP de France du cycle en vigueur (SIA_PAGES), UNE fois par cycle, TOUT OU RIEN : une page qui échoue (le moindre code, un type, un plafond, un délai, le réseau) arrête la prise entière sans second essai,
    rien n'est posé et l'ancien cycle reste. Une demande à la fois, une requête par page (deux si le serveur redirige vers le même hôte : la redirection est alors refusée après coup), aucune reprise ; les pages BRUTES (jamais lues ici : l'analyse est celle de l'enfant borné de la lecture des routes HTML) sont écrites dans un
    dossier temporaire exclusif de data/local/sia-pages/ puis le dossier du cycle le remplace d'un coup (data/local/ n'est ni suivi, ni synchronisé, ni servi) ; les cycles plus anciens sont retirés une fois le nouveau posé."""
    import aero_cycles
    import shutil
    import tempfile
    cycle = aero_cycles.airac_start(today)
    root = os.path.join(data, 'local', 'sia-pages')
    final = os.path.join(root, cycle)
    names = [m.rsplit('/', 1)[-1] for m in SIA_PAGES]
    held = [os.path.join(final, n) for n in names]
    if all(os.path.isfile(p) and os.path.getsize(p) > 0 for p in held):
        return [{'name': n, 'folder': f'local/sia-pages/{cycle}', 'bytes': os.path.getsize(p), 'unchanged': True} for n, p in zip(names, held)], []
    try:
        os.makedirs(root, exist_ok=True)
        for left in os.listdir(root):      # les restes d'une prise interrompue (un plantage) : seulement `.new-*` de CE dossier, jamais un lien
            full = os.path.join(root, left)
            if left.startswith('.new-') and os.path.isdir(full) and not os.path.islink(full) and not getattr(os.path, 'isjunction', lambda q: False)(full):
                shutil.rmtree(full, ignore_errors=True)
        tmp = tempfile.mkdtemp(prefix='.new-', dir=root)      # créé de façon exclusive, à nous seuls
    except OSError:
        return [], [sia_refused('disque')]
    files, total = [], 0
    try:
        for member, name in zip(SIA_PAGES, names):
            body, why = _sia_page(sia_page_url(cycle, member), SIA_PAGE_BYTES)
            if why is None and (not body or total + len(body) > SIA_PAGES_BYTES):
                why = 'taille'
            if why is not None:
                return [], [sia_refused(why)]      # un seul arrêt pour tout le passage
            total += len(body)
            try:
                with open(os.path.join(tmp, name), 'xb') as f:
                    f.write(body)
            except OSError:
                return [], [sia_refused('disque')]
            files.append({'name': name, 'folder': f'local/sia-pages/{cycle}', 'bytes': len(body), 'unchanged': False})
        try:
            if os.path.isdir(final):
                shutil.rmtree(final)      # un cycle incomplet (une page manquait) : il est remplacé en entier
            os.replace(tmp, final)
        except OSError:
            return [], [sia_refused('disque')]
        try:
            for old in os.listdir(root):
                if re.fullmatch(r'\d{4}-\d{2}-\d{2}', old) and old != cycle:
                    shutil.rmtree(os.path.join(root, old), ignore_errors=True)
        except OSError:
            pass
        return files, []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)      # ce qui reste du temporaire (un arrêt) ; vide quand le dossier a été posé


HOST_SAID_NO = re.compile(r'HTTP(?: Error)? (?:403|429)\b|réponse refusée')      # le refus de l'hôte (« HTTP Error 429: … » d'urllib, « HTTP 403 » des prises à adresse fixe)


def enr51_pages(data, today=None, listed=False):
    """Les pages de l'eAIP de France d'un cycle que la suite lit (même hôte, une page chacune, une fois par cycle) : l'ENR 5.1 (enr51) puis l'ENR 1.7 (enr17, SOG-0530 : le tableau des niveaux de croisière), puis les cinq pages des routes HTML (sia_pages, 22 déc. 2026). UN seul appel pour le dispatcher
    (fetch) ET pour base/fetch (tools/regen/base_sources.py) : SOG-0568, base/fetch n'appelait que enr51 et ne lisait jamais l'ENR 1.7 (route/levels_fr.json restait absent). L'une qui échoue ne retient pas l'autre."""
    files, errors, pages, pages_errors = [], [], [], []
    for name, step in (('enr51', lambda: enr51(data, today)), ('enr17', lambda: enr17(data, today)), ('list', lambda: helistations_list(data) if listed else ([], [])), ('pages', lambda: sia_pages(data, today))):      # ENR 5.1, ENR 1.7, la liste des codes des hélistations (22 déc. 2026, P4 B : UN document du même hôte, à l'adresse du catalogue), puis les cinq pages des routes HTML (tout ou rien) ; l'arrêt d'une prise ne retient pas les autres
        got, bad = step()
        files += got
        errors += bad
        if name == 'pages':
            pages, pages_errors = got, bad
        if any(HOST_SAID_NO.search(str(e)) for e in bad):      # 22 déc. 2026 (Sécurisation, décision C, condition 4) : un 403 ou un 429 de l'hôte arrête les requêtes RESTANTES de cette mise à jour, sans reprise (un 404 n'arrête que son document)
            break
    if not pages_errors and len(pages) == 5:      # la LECTURE des cinq pages (AeroDB, tools/aero_eaip_html.py) seulement si les cinq sont là, sans erreur (donc jamais après l'arrêt de l'hôte) : elle ne lit que data/local/sia-pages/<cycle>/, jamais le réseau
        import aero_eaip_html
        read, read_errors = aero_eaip_html.take(data, today)
        files, errors = files + read, errors + [coded(x, 'disk' if x == getattr(aero_eaip_html, 'WRITE_FAILED', None) else 'read') for x in read_errors]      # le code fermé de la cause (l'écran de la France, 29 déc. 2026) ; la phrase reste celle d'avant
    return files, errors


# P4 (22 déc. 2026, décisions d'hôte écrites de l'ergonome A et B) : DEUX familles de documents à ADRESSE FIXE, un document par adresse, jamais une adresse lue d'une page. Prise par le lanceur seul, dans une construction ou une mise à jour de la base
# lancée par un geste (B) ; le RAD (A, puis A-bis du 23 déc. 2026) aussi SANS geste, au besoin d'un vol (rad_archive, jugé avant tout réseau par le verbe route/rad-take) ; arrêt sur 403, 404 ou 429 (aucune reprise, aucun déguisement) ; taille bornée ; type fermé ; aucune redirection suivie.
HELISTATIONS_URL = 'https://www.sia.aviation-civile.gouv.fr/media/news/file//c/o/code_helistations_m_tropole_12_juin_2025.pdf'      # B : l'adresse que tient le catalogue (frame/aerodb/catalogue.js, source sia_helistations) ; une date d'édition y figure : elle périmera (404)
HELISTATIONS_REL = 'local/upload/helistations-sia.pdf'      # où le verbe helistations/import (tools/regen/helistations.py) lit SON document : le même nom
HELISTATIONS_BYTES = 8 * 1024 * 1024      # le plafond du verbe
RAD_BASE = 'https://www.nm.eurocontrol.int/RAD/assets/AIRAC-RAD_DATA/'      # A-bis (23 déc. 2026) : l'hôte et le chemin de la décision
RAD_URLS = (RAD_BASE + 'CURRENT_AIRAC/AIRAC.zip', RAD_BASE + 'AIRAC+1/AIRAC+1.zip')      # A : le cycle en cours et le suivant (adresses fixes, sans compte)
RAD_RELS = ('local/rad/current.zip', 'local/rad/next.zip')      # sur le poste SEULEMENT (data/local/ n'est ni suivi, ni synchronisé, ni servi)
RAD_SLOTS = ('current', 'next')      # les deux emplacements, dans l'ordre de RAD_URLS et de RAD_RELS


def _rad_cap():
    """The bound of an archive of the RAD, taken and read: ONE constant, the one of the reader (`rad_archive_book.MAX_ARCHIVE`, 64 MiB), read when it is needed and never held a second time here (two bounds for one archive was one too many: at 32 MiB a second real take could fall on `too-large` again). The reader imports the engine of the route: that import is made here at the use, never at the load of this module."""
    import rad_archive_book
    return rad_archive_book.MAX_ARCHIVE


RAD_MEMO = 'local/rad/.take.json'      # la mémoire de la prise : par cycle et par emplacement, l'issue, le statut, l'empreinte, les validateurs (sur le poste seulement)
RAD_MEMO_BYTES = 64 * 1024      # lue par safe_json ; au-delà, comme absente
RAD_MEMO_CYCLES = 6      # les cycles les plus récents gardés dans la mémoire
RAD_HOLD_S = 24 * 3600      # un 429, et le 404 du cycle suivant (pas encore publié) : retenus 24 h
RAD_NET_WAIT_S = 600      # une panne de réseau : un nouvel essai après 10 minutes…
RAD_NET_TRIES = 3      # …et trois essais au plus par cycle
_RAD_LOCK = threading.Lock()
_RAD_SEEN = {}      # (dossier de données, cycle, emplacement) -> le dernier enregistrement de CE processus : la mémoire du processus, quand data/local/rad/.take.json ne s'écrit pas (disque plein, dossier en lecture seule) la borne tient quand même (Sécurisation, C1)
DOC_WALL = 300      # secondes : le temps mural d'un document
ZIP_TYPES = ('application/zip', 'application/x-zip-compressed', 'application/octet-stream')
PDF_TYPES = ('application/pdf', 'application/octet-stream')


def fixed_document(data, rel, url, limit, magic, types):
    """UN document à adresse fixe, posé à `path` (atomique ; contenu identique : rien n'est réécrit). Rend (entrée | None, erreur | None) ; l'entrée est { name, folder, bytes, unchanged }. UNE requête, aucune reprise (deux seulement si le serveur redirige vers le même hôte : l'ouvreur la suit, `get` la refuse après coup) ; une redirection est refusée,
    le type doit être l'un de `types`, le corps commence par `magic` et tient dans `limit` : sinon rien n'est écrit et le fichier présent est gardé. Un 403, un 404 ou un 429 s'arrête net (« HTTP n » : classify le range en 'http').
    `rel` : le chemin sous data/ (jamais hors de data/local/)."""
    path = os.path.join(data, *rel.split('/'))
    folder = os.path.dirname(rel)
    try:
        body = get(url, since=mtime(path), copy=path, limit=limit, html=False, wall=DOC_WALL, types=types)
    except urllib.error.HTTPError as e:
        return None, f'HTTP {e.code} : le document n’est pas pris (arrêt, aucune reprise)'
    except PageRefused as e:
        return None, f'réponse refusée ({e.why}) : le document n’est pas pris'
    except TooLarge:
        return None, 'document trop gros : il n’est pas pris'
    except TooSlow:
        return None, 'délai dépassé : le document n’est pas pris'
    except (OSError, ValueError):
        return None, 'réseau : le document n’est pas pris'
    name = os.path.basename(path)
    if body is None:      # 304 : la copie est bonne
        return {'name': name, 'folder': folder, 'bytes': os.path.getsize(path), 'unchanged': True}, None
    if not body or not body.startswith(magic):
        return None, 'le document reçu n’est pas du bon format : il n’est pas pris'
    try:
        changed = write(path, body)
    except OSError:
        return None, 'disque : le document n’est pas pris'
    return {'name': name, 'folder': folder, 'bytes': len(body), 'unchanged': not changed}, None


def helistations_list(data):
    """B : la liste des codes des hélistations du SIA, UN document (HELISTATIONS_URL), posé là où le verbe helistations/import le lit. Une requête conditionnelle (If-Modified-Since). Un 404 : l'adresse porte une date d'édition et a périmé : l'appelant dit le geste à la main."""
    entry, error = fixed_document(data, HELISTATIONS_REL, HELISTATIONS_URL, HELISTATIONS_BYTES, b'%PDF-', PDF_TYPES)
    return ([entry] if entry else []), ([error] if error else [])


def _rad_rec(v, now):
    """Un enregistrement de la mémoire, relu comme une entrée NON FIABLE : une forme fermée ou rien (None) ; son heure `at` ne dépasse pas maintenant + 24 h (une heure d'un futur lointain, écrite à la main, tiendrait l'adresse des siècles : l'enregistrement est ignoré)."""
    if not isinstance(v, dict) or v.get('out') not in ('ok', 'http', 'format', 'too-large', 'too-slow', 'network', 'write'):
        return None
    status, at, tries, size = v.get('status'), v.get('at'), v.get('tries'), v.get('size')
    num = lambda x, lo, hi: type(x) is int and lo <= x <= hi
    text = lambda x, rx: isinstance(x, str) and (x == '' or re.fullmatch(rx, x) is not None)
    if not ((status is None or num(status, 100, 599)) and (size is None or num(size, 0, 10 ** 13)) and num(at, 0, int(now) + RAD_HOLD_S) and num(tries, 0, 99) and text(v.get('sha256'), r'[0-9a-f]{64}') and text(v.get('lm'), r'[\x20-\x7e]{1,200}') and text(v.get('etag'), r'[\x20-\x7e]{1,200}')):
        return None
    return {'out': v['out'], 'status': status, 'at': at, 'tries': tries, 'sha256': v['sha256'], 'lm': v['lm'], 'etag': v['etag'], 'size': size}


def _rad_memo(data, now):
    """La mémoire de la prise : { cycle: { emplacement: enregistrement } }. Lue par safe_json (bornée), chaque champ revalidé ; un fichier absent ou illisible : une mémoire vide."""
    held, why = safe_json.read(os.path.join(data, *RAD_MEMO.split('/')), RAD_MEMO_BYTES)
    cycles = held.get('cycles') if not why and isinstance(held, dict) and held.get('v') == 1 else None
    out = {}
    for cycle, slots in (cycles.items() if isinstance(cycles, dict) else ()):
        if isinstance(cycle, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', cycle) and isinstance(slots, dict):
            for slot in RAD_SLOTS:
                rec = _rad_rec(slots.get(slot), now)
                if rec:
                    out.setdefault(cycle, {})[slot] = rec
    root = os.path.normcase(os.path.abspath(data))
    for (r, cycle, slot), rec in list(_RAD_SEEN.items()):      # la mémoire du processus passe devant un enregistrement plus ancien du fichier (ou absent)
        if r == root and (out.get(cycle, {}).get(slot) or {'at': -1})['at'] < rec['at']:
            out.setdefault(cycle, {})[slot] = rec
    return out


def _rad_hold(memo, cycle, slot, now):
    """L'enregistrement qui interdit une requête MAINTENANT, ou None. Une adresse qui a répondu (200, 403, 404, un autre statut, une redirection, un mauvais type, une page qui n'est pas une archive, une taille refusée) n'est pas redemandée dans le cycle ;
    un 429, et le 404 du cycle suivant (pas encore publié), sont retenus 24 h (de quelque cycle qu'ils viennent) ; une panne de réseau (ou d'écriture) : un nouvel essai après RAD_NET_WAIT_S, RAD_NET_TRIES au plus par cycle."""
    for rec in (r.get(slot) for r in memo.values()):
        if rec and rec['out'] == 'http' and (rec['status'] == 429 or (rec['status'] == 404 and slot == 'next')) and now - rec['at'] < RAD_HOLD_S:
            return rec
    mine = memo.get(cycle, {}).get(slot)
    if mine is None or (mine['out'] == 'http' and (mine['status'] == 429 or (mine['status'] == 404 and slot == 'next'))):
        return None      # rien d'enregistré, ou un refus de 24 h déjà jugé plus haut (échu : on peut redemander)
    if mine['out'] in ('network', 'too-slow', 'write'):
        return mine if mine['tries'] >= RAD_NET_TRIES or now - mine['at'] < RAD_NET_WAIT_S else None
    return mine


def _sha_file(path):
    import hashlib
    h = hashlib.sha256()
    try:
        if os.path.getsize(path) > _rad_cap():
            return ''
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(CHUNK), b''):
                h.update(chunk)
    except (OSError, ImportError):
        return ''
    return h.hexdigest()


def _rad_prior(memo, cycle, slot, path):
    """L'enregistrement des validateurs à envoyer à la PREMIÈRE demande d'un cycle : le plus récent d'un cycle plus ancien, pour cet emplacement, qui a une empreinte et un validateur ET dont le fichier posé est bien celui-là (sinon un 304 laisserait un fichier qui n'est pas le sien)."""
    best = max(((c, r[slot]) for c, r in memo.items() if c != cycle and slot in r and r[slot]['out'] == 'ok' and r[slot]['sha256'] and (r[slot]['lm'] or r[slot]['etag'])), default=None)
    return best[1] if best and _sha_file(path) == best[1]['sha256'] else None


def _rad_said(out, rec, entry=None):
    """La réponse de rad_archive pour un enregistrement : unchanged (a répondu, bon), refused (l'hôte a répondu non, ou autre chose que l'archive), failed (pas de réponse : réseau, délai, écriture)."""
    state = 'unchanged' if rec['out'] == 'ok' else 'failed' if rec['out'] in ('network', 'too-slow', 'write') else 'refused'
    return {**out, 'state': state, 'reason': None if rec['out'] == 'ok' else rec['out'], 'status': rec['status'], 'sha256': rec['sha256'], 'size': rec.get('size'), 'entry': entry}


def rad_remembered(data, today=None, now=None):
    """Ce que la mémoire dit du cycle en vigueur, par emplacement : { current | next: { state, reason, status } } (les codes de rad_archive) ; un emplacement jamais demandé ce cycle n'y est pas. Une lecture : aucun réseau, rien n'est écrit."""
    import aero_cycles
    memo = _rad_memo(data, time.time() if now is None else now).get(aero_cycles.airac_start(today), {})
    return {slot: {k: _rad_said({}, rec)[k] for k in ('state', 'reason', 'status')} for slot, rec in memo.items()}


def rad_archive(data, date=None, today=None, now=None):
    """A-bis (23 déc. 2026) : UNE archive du RAD d'EUROCONTROL pour un vol daté `date` : CURRENT_AIRAC pour une date du cycle en vigueur, AIRAC+1 seulement pour une date du cycle suivant ; hors des deux : aucune requête. Sur le poste (data/local/rad/), sans compte, sans témoin,
    avec l'en-tête du lanceur ; aucune redirection suivie, type fermé, début `PK\\x03\\x04`, taille bornée (_rad_cap : la borne du lecteur). Les octets reçus sont GARDÉS (le lecteur est un autre pas : un échec de lecture ne les jette pas).
    La MÉMOIRE (data/local/rad/.take.json, écriture atomique, par cycle et par emplacement) décide, jamais la date du fichier : voir _rad_hold. Au premier appel d'un cycle, l'empreinte et les validateurs (Last-Modified, ETag) de l'archive précédente de cet emplacement sont envoyés en
    requête conditionnelle : un 304 ou les mêmes octets laissent le fichier tel quel. Rend { slot, cycle, state: taken | unchanged | refused | failed, reason: None | http | format | too-large | too-slow | network | write | cycle, status, sha256, requests, entry }, des codes : aucune phrase.
    `today` et `now` : l'horloge, pour les cas."""
    import aero_cycles
    import hashlib
    now = time.time() if now is None else now
    cycle = aero_cycles.airac_start(today)
    want = aero_cycles.airac_start(date) if date is not None else cycle
    following = aero_cycles.airac_start(datetime.date.fromisoformat(cycle) + datetime.timedelta(days=28))
    slot = 'current' if want == cycle else 'next' if want == following else None
    out = {'slot': slot, 'cycle': cycle, 'state': 'refused', 'reason': 'cycle', 'status': None, 'sha256': '', 'requests': 0, 'entry': None}
    if slot is None:
        return out
    path = os.path.join(data, *RAD_RELS[RAD_SLOTS.index(slot)].split('/'))
    entry = lambda changed: {'name': os.path.basename(path), 'folder': os.path.dirname(RAD_RELS[RAD_SLOTS.index(slot)]), 'bytes': os.path.getsize(path), 'unchanged': not changed} if os.path.isfile(path) else None
    with _RAD_LOCK:      # une seule prise à la fois dans ce processus : deux travaux ne demandent jamais la même adresse ensemble
        memo = _rad_memo(data, now)
        held = _rad_hold(memo, cycle, slot, now)
        if held is not None and not (held['out'] == 'ok' and not os.path.isfile(path)):      # une archive répondue mais retirée du disque est redemandée (rien d'autre ne l'est)
            return _rad_said(out, held, entry(False) if held['out'] == 'ok' else None)
        prior = _rad_prior(memo, cycle, slot, path)
        cond = {**({'If-None-Match': prior['etag']} if prior and prior['etag'] else {}), **({'If-Modified-Since': prior['lm']} if prior and prior['lm'] else {})}
        rec = {'out': 'ok', 'status': None, 'at': int(now), 'tries': 0, 'sha256': '', 'lm': '', 'etag': '', 'size': None}
        changed, body = False, None
        url = RAD_URLS[RAD_SLOTS.index(slot)]
        known = net_hosts.allowed(net_hosts.RAD_HOST, url)      # l'adresse est de l'hôte de la table fermée, en https : sinon aucune requête
        out['requests'] = 1 if known else 0
        try:
            if not known:
                raise PageRefused('hôte')
            cap = _rad_cap()
            with _open(urllib.request.Request(url, headers={**UA, **cond}), TIMEOUT, (304,)) as r:
                rec['status'] = getattr(r, 'status', None) or 200
                if r.geturl() != url:
                    raise PageRefused('redirection')      # aucune redirection suivie
                if r.headers.get_content_type() not in ZIP_TYPES:
                    raise PageRefused('type')
                for key, name in (('lm', 'Last-Modified'), ('etag', 'ETag')):
                    v = r.headers.get(name) or ''
                    rec[key] = v if re.fullmatch(r'[\x20-\x7e]{1,200}', v) else ''
                declared = r.headers.get('Content-Length') or ''
                rec['size'] = int(declared) if declared.isascii() and declared.isdigit() and len(declared) <= 13 else None      # the size the host DECLARES (a number, nothing of the text): kept for a refusal too, so that a bound is chosen on a measure, not a guess
                body = _body(r, cap, DOC_WALL)
        except urllib.error.HTTPError as e:
            if e.code == 304 and prior:
                rec.update(status=304, sha256=prior['sha256'], lm=prior['lm'], etag=prior['etag'])      # la copie posée est bonne
            elif e.code == 408 or 500 <= e.code <= 599:
                rec.update(out='network', status=e.code)      # une panne du site (un 503 de maintenance) n'est pas une réponse : reprise après RAD_NET_WAIT_S, trois essais au plus par cycle (Sécurisation, C2)
            else:
                rec.update(out='http', status=e.code)
        except PageRefused:
            rec['out'] = 'format'
        except TooLarge:
            rec['out'] = 'too-large'
        except TooSlow:
            rec['out'] = 'too-slow'
        except (OSError, ValueError, ImportError):      # ImportError: the reader cannot be loaded, so the bound is not known: nothing was asked, the take is retried later like a network failure
            rec.update(out='network', status=None)
        if rec['out'] == 'ok' and body is not None:
            if not body or not body.startswith(b'PK\x03\x04'):
                rec.update(out='format', sha256='', lm='', etag='')      # une page de protection, ou autre chose qu'une archive : rien n'est posé
            else:
                try:
                    changed = write(path, body)
                    rec['sha256'] = hashlib.sha256(body).hexdigest()
                except OSError:
                    rec.update(out='write', sha256='', lm='', etag='')
        if rec['out'] in ('network', 'too-slow', 'write'):
            before = memo.get(cycle, {}).get(slot)
            rec['tries'] = (before['tries'] if before and before['out'] in ('network', 'too-slow', 'write') else 0) + 1
        if rec['out'] not in ('ok', 'http', 'format', 'too-large'):
            rec.update(sha256='', lm='', etag='')
        memo.setdefault(cycle, {})[slot] = rec
        keep = sorted(memo)[-RAD_MEMO_CYCLES:]
        root = os.path.normcase(os.path.abspath(data))
        _RAD_SEEN[(root, cycle, slot)] = rec
        for k in [k for k in _RAD_SEEN if k[0] == root and k[1] not in keep]:
            del _RAD_SEEN[k]      # les cycles les plus récents seulement, comme le fichier
        try:
            write(os.path.join(data, *RAD_MEMO.split('/')), json.dumps({'v': 1, 'cycles': {c: memo[c] for c in keep}}, separators=(',', ':'), sort_keys=True).encode('ascii'))
        except OSError:
            pass      # la mémoire ne s'écrit pas : la prochaine demande redemandera ; rien d'autre n'est perdu
        said = _rad_said(out, rec, entry(changed) if rec['out'] == 'ok' else None)
        return {**said, 'state': 'taken' if changed else said['state'], 'requests': out['requests']}


# the datum of the coordinates of the Irish AIP, DECLARED here with its reference (the schema of a source profile has no field for it): the page GEN 2.1 is not fetched, a change of it is not seen
AIRNAV_DATUM = 'WGS84'
AIRNAV_DATUM_REFERENCE = 'WGS-84: ICAO Annex 15 horizontal reference system, stated in the AIP of Ireland, GEN 2.1; declared in the code, not read at each edition'
AIRNAV_PAGE_BYTES = 4 * 1024 * 1024      # each page asked to AirNav (Sécurisation): the reader refuses the ENR 3.3 and 4.1 beyond 1 000 000 characters, 4 bytes each at most; beyond, the download stops and the file in place stays
AIRNAV_REFUSED = "AirNav Ireland : édition en vigueur refusée à la lecture (page changée ?) ; rien n’est remplacé."      # the ONE sentence of a refused reading (the ergonomist, 4 Dec 2026): not a word of the exception reaches a screen


def airnav_refused(e):
    """La cause d'une lecture refusée va au JOURNAL du lanceur (sa console), bornée et sans caractère de contrôle (elle peut porter un identifiant lu sur la page) ; l'écran n'a que la phrase fixe, rendue ici."""
    import console_log
    cause = ''.join(c if c.isprintable() else ' ' for c in str(e)[:200])
    console_log.emit(f'AirNav Ireland : lecture refusée : {type(e).__name__} : {cause}')
    return AIRNAV_REFUSED


def airnav_has_direction(path):
    """SOG-0777 : le fichier de l'édition a-t-il été lu AVEC le sens des voies (`directionAudit`), avec les notes de niveau (`levelNotes`) ET avec les balises de l'ENR 4.1 (`navaidJoin`) ? Lu par safe_json, borné à 8 Mio, jamais d'exception : un fichier illisible n'a aucune de ces marques."""
    held, why = safe_json.read(path, 8 * 1024 * 1024)
    return not why and isinstance(held, dict) and all(k in held for k in ('directionAudit', 'levelNotes', 'navaidJoin'))


def airnav(data):
    """eAIP d'Irlande (AirNav Ireland) : l'édition en vigueur (adresse lue sur la page AIM, contrôlée), ses pages ENR 4.4, ENR 3.3 et ENR 4.1 lues (tools/airnav_eaip.py) et rangées en GeoJSON dans zones/ie/
    (airnav_ie_enr_AAAAMMJJ.geojson : la date de l'édition est son cycle). L'édition déjà présente n'est pas relue ; les éditions précédentes du même jeu sont retirées."""
    import airnav_eaip
    folder = os.path.join(data, 'sia', 'zones', 'ie')
    try:
        cur = airnav_eaip.current_issue(get(airnav_eaip.AIM, limit=AIRNAV_PAGE_BYTES).decode('utf-8', 'replace'))
        if not cur:
            return [], ['AirNav Ireland : édition en vigueur introuvable sur la page AIM (page changée ?)']
        url, issue = cur
        name = airnav_eaip.out_name(issue)
        path = os.path.join(folder, name)
        if os.path.exists(path) and airnav_has_direction(path):  # l'édition en vigueur est déjà là, lue AVEC le sens : rien à lire (SOG-0777 : un fichier lu avant le sens est relu ; l'écriture est tout ou rien : un refus ou un échec laisse le fichier en place)
            return [{'name': name, 'bytes': os.path.getsize(path), 'edition': issue, 'unchanged': True}], []
        e44 = get(airnav_eaip.page_url(url, airnav_eaip.PAGES[0]), limit=AIRNAV_PAGE_BYTES).decode('utf-8', 'replace')
        e33 = get(airnav_eaip.page_url(url, airnav_eaip.PAGES[1]), limit=AIRNAV_PAGE_BYTES).decode('utf-8', 'replace')
        e41 = get(airnav_eaip.page_url(url, airnav_eaip.PAGES[2]), limit=AIRNAV_PAGE_BYTES).decode('utf-8', 'replace')
    except (OSError, ValueError) as e:
        return [], [f'AirNav Ireland : {e}']
    try:
        g, n, m = airnav_eaip.convert(e44, e33, issue, navaid_page=e41, datum=AIRNAV_DATUM, datum_reference=AIRNAV_DATUM_REFERENCE)
    except (ValueError, TypeError, AttributeError) as e:      # all or nothing: nothing is written, the file in place stays; the two other types are what a tag with an attribute without a value raises in the readers (Q-0209)
        return [], [airnav_refused(e)]
    g['navaidJoin'] = {'datum': AIRNAV_DATUM, 'reference': AIRNAV_DATUM_REFERENCE}      # the mark that the file was read WITH the ENR 4.1: airnav_has_direction looks for it, and the gain « airways better read » is that piece
    body = json.dumps(g, ensure_ascii=False).encode('utf-8')
    changed = write(path, body)
    from proc_pdf import safe_path
    for old in os.listdir(folder):  # les éditions précédentes (même contrôle de nom avant de retirer)
        if old != name and airnav_eaip.OUT_RE.fullmatch(old):
            try:
                os.remove(safe_path(folder, old, airnav_eaip.OUT_RE))
            except ValueError:
                pass
    return [{'name': name, 'bytes': len(body), 'features': n + m, 'edition': issue, 'unchanged': not changed}], []


def _site_get(url, limit):
    """`(corps, adresse finale)` d'UNE page d'un site d'éditeur (SOG-0744, lot C ; `aip.site_fetch`) par l'ouvreur du lanceur : `outbound.UA` et rien d'autre (ni cookie ni en-tête d'identification), une redirection n'est suivie que sur le MÊME hôte (`outbound.SameHost` refuse AVANT que la requête parte), le corps est lu par morceaux et arrêté à `limit` (TooLarge → SiteError « too-large »), délai de TIMEOUT. Appelé par les seuls travaux d'ÉCRITURE du lanceur (base/fetch), jamais par une route de lecture de la page."""
    from aip import site_fetch
    try:
        with _open(urllib.request.Request(url, headers=dict(UA)), TIMEOUT, ()) as r:
            return _body(r, limit), r.geturl()
    except TooLarge:
        raise site_fetch.SiteError('too-large', 'une page du site dépasse la borne') from None


BLOCK_WALL = 180      # secondes : le délai MURAL d'UN bloc d'un paquet (8 Mio : 45 Ko/s au moins) ; TIMEOUT ne borne que chaque lecture de la socket


def _range_get(url, first, last):
    """`(statut, Content-Range, corps)` d'UNE requête `Range: bytes=first-last` (SOG-0746, lot E ; `aip.package_fetch`) par le même ouvreur que `_site_get` : `outbound.UA` et le seul en-tête `Range`, ni cookie ni Referer, une redirection n'est suivie que sur le MÊME hôte. Seul un 206 a son corps lu (par morceaux, arrêté à la taille demandée : TooLarge → SiteError « too-large ») ; un 200 ou tout autre statut est fermé SANS que son corps soit lu. Appelé par les seuls travaux d'ÉCRITURE du lanceur (base/package), jamais par une route de lecture de la page."""
    from aip import site_fetch
    try:
        with _open(urllib.request.Request(url, headers={**UA, 'Range': f'bytes={first}-{last}'}), TIMEOUT, ()) as r:
            status = getattr(r, 'status', None) or r.getcode()
            if status != 206:
                return status, None, b''
            return status, r.headers.get('Content-Range'), _body(r, last - first + 1, BLOCK_WALL)
    except TooLarge:
        raise site_fetch.SiteError('too-large', 'le site envoie plus que ce qui a été demandé') from None


class PackageOpener:
    """L'ouvreur de `aip.package_fetch` : la page (`_site_get`) et un bloc (`_range_get`) ; les cas en donnent un autre, fabriqué."""
    page = staticmethod(_site_get)
    range = staticmethod(_range_get)


SITE_SAYS = {'refused':'le site refuse la requête (403, 429 ou page de protection) : la prise s\'arrête, rien n\'est contourné ; déposez le fichier à la main',
             'changed': 'le site n\'est plus celui que le profil attend', 'too-large': 'une page du site dépasse la borne', 'network': 'le site ne répond pas ou répond une erreur'}


def aip_site(data, source, today=None, get=None):
    """L'eAIP d'un État pris sur le site de son éditeur par son PROFIL (SOG-0744, lot C ; aip/site_fetch.py) : l'édition COURANTE lue sur la page des éditions, les pages du profil UNE À LA FOIS (jamais en parallèle), arrêt au premier refus, DIT ; le jeu est écrit comme tout jeu d'un profil (`base_upload._write_pdf_enr`). L'édition déjà présente n'est pas relue : seule la page des éditions est demandée. `get` : l'ouvreur (les cas en donnent un faux)."""
    from aip import common, sets, site_fetch, sources, site_cache, sites
    import base_upload
    profile = sources.load().get(source)
    label = (profile or {}).get('publisher', source)
    if profile is None or 'fetch' not in profile.get('intake', ()):
        return [], [f'{label} : ce profil n\'est pas pris sur un site']
    rule, day = sets.Rule(profile), today or datetime.date.today()
    folder = os.path.join(data, 'sia', 'zones', profile['zone'])
    seen = {}

    def held(edition):
        seen['edition'] = edition
        try:
            names = [name for name in os.listdir(folder)
                     if (dates := rule.dates_of(name)) is not None
                     and dates[rule.start].isoformat() == edition
                     and os.path.isfile(os.path.join(folder, name))]
        except OSError:
            names = []
        if names:
            seen['name'] = max(names)
        return bool(names) and not transport.needs_revalidation(edition)
    try:
        try:
            transport = site_cache.cached_get(data, source, get or _site_get, refresh_urls=(sites.site_of(profile['host'])['home'],), refresh_all=True, discovery_urls=(sites.site_of(profile['host'])['home'],))
        except (OSError, ValueError):
            return [], [failure(f'{label} : le cache local refuse la prise ; rien n’a été téléchargé ni installé')]
        got = site_fetch.acquire(profile, transport, day, held)
    except site_fetch.SiteError as e:
        return [], [failure(f'{label} : {SITE_SAYS.get(e.reason, e.reason)}', stopped=e.reason == 'refused' and e.message or None)]
    except common.Refusal as r:
        return [], [f'{label} : {r.message} ({r.reason})']
    if got is None:
        name = seen['name']
        return [{'name': name, 'bytes': os.path.getsize(os.path.join(folder, name)), 'edition': seen['edition'], 'unchanged': True, 'cache': dict(transport.cache_stats)}], []
    g, n_points, n_legs, info, (eff, dep), proof = got
    name = rule.file_name(**{rule.start: eff, **({'deposit': dep} if 'deposit' in rule.names else {})})
    packet = {'source': source, 'zone': profile['zone'], 'name': name, source: {'geojson': g, 'points': n_points, 'segments': n_legs, 'info': info, 'effective': eff, 'deposited': dep, 'today': day}}
    try:
        base_upload._write_pdf_enr(os.path.realpath(data), packet, sum(f['bytes'] for f in proof['files']), proof['signature'], source)
    except base_upload.Refused as r:
        return [], [f'{label} : {r.message or r.reason} ({r.code or r.reason})']
    return [{'name': name, 'bytes': os.path.getsize(os.path.join(folder, name)), 'features': n_points + n_legs, 'edition': proof['edition'], 'unchanged': False, 'cache': dict(transport.cache_stats)}], []


def lgs(data, today=None, get=None):
    """Lettonie (Latvijas Gaisa Satiksme, ais.lgs.lv) : l'eAIP par son profil (aip_site)."""
    return aip_site(data, 'lgs', today, get)


def avinor(data, today=None, get=None):
    """Norvège (Avinor, aim-prod.avinor.no) : l'eAIP par son profil (aip_site)."""
    return aip_site(data, 'avinor', today, get)


def eans(data, today=None, get=None):
    """Estonian public eAIP pages; existing package reader and ordinary writer."""
    return aip_site(data, 'eans', today, get)


def fintraffic(data, today=None, get=None):
    """Finlande (Fintraffic ANS, www.ais.fi) : la COLLECTION des PDF de l'ENR 3.2 prise sur le site de l'éditeur, dans la MÊME réserve que le dépôt, puis assemblée comme un dépôt (SOG-0744 lot C ; aip/site_collection.py) : l'index de l'éditeur (le menu) dit les voies, les PDF sont pris UNE requête à la fois, le jeu dit « vérifiée contre l'index » quand les voies lues sont celles de l'index. Les conditions de Sécurisation : ce fournisseur n'est appelé que par un travail d'ÉCRITURE du lanceur (base/fetch), jamais par une route de lecture ; il refuse tant qu'une fusion interrompue attend dans data/ (une réserve et un jeu y sont écrits) ; l'ouvreur est celui des autres sites (`_site_get`) ; un refus du site arrête la prise et est dit."""
    from aip import site_collection, site_fetch, sets, sources, site_cache, sites
    import base_upload
    import data_sync
    profile = sources.load().get('fintraffic')
    label = (profile or {}).get('publisher', 'fintraffic')
    if profile is None or 'fetch' not in profile.get('intake', ()) or not (profile.get('layout') or {}).get('atomicCollection'):
        return [], [f'{label} : ce profil n\'est pas une collection prise sur un site']
    if data_sync.merge_pending(data):
        return [], [f'{label} : une fusion interrompue attend dans data/ : rien n\'est pris']
    try:
        try:
            transport = site_cache.cached_get(data, 'fintraffic', get or _site_get, refresh_urls=(sites.site_of(profile['host'])['home'],), refresh_all=True, discovery_urls=(sites.site_of(profile['host'])['home'],))
        except (OSError, ValueError):
            return [], [failure(f'{label} : le cache local refuse la prise ; rien n’a été téléchargé ni installé')]
        got = site_collection.take(profile, data, transport, today)
    except site_fetch.SiteError as e:
        return [], [failure(f'{label} : {SITE_SAYS.get(e.reason, e.reason)}', stopped=e.reason == 'refused' and e.message or None)]
    except base_upload.Refused as r:
        return [], [f'{label} : {r.message or r.reason} ({r.code or r.reason})']
    folder = os.path.join(data, 'sia', 'zones', profile['zone'])
    if got['unchanged']:      # l'édition en vigueur est déjà posée et vérifiée contre l'index : rien n'a été relu
        rule = sets.Rule(profile)
        try:
            names = [n for n in os.listdir(folder) if rule.dates_of(n) is not None]
            name = max(names, key=lambda n: (rule.dates_of(n)[rule.start].isoformat(), n))
            return [{'name': name, 'bytes': os.path.getsize(os.path.join(folder, name)), 'edition': got['edition'], 'unchanged': True, 'cache': dict(transport.cache_stats)}], []
        except (OSError, ValueError):      # le jeu posé a disparu entre le test et la liste (nettoyé par ailleurs) : une erreur dite, jamais une exception du travail
            return [], [f'{label} : le jeu installé n\'est plus dans data/ ; relancez la mise à jour']
    result = got['result']
    return [{'name': result['name'], 'bytes': os.path.getsize(os.path.join(folder, result['name'])), 'features': result['points'] + result['segments'], 'edition': got['edition'], 'pieces': got['pieces'], 'unchanged': False, 'cache': dict(transport.cache_stats)}], []


def eaip_candidates(prof, downloads):
    """Les eAIP pris à la main qui SE PRÉSENTENT dans les dossiers du lanceur, sans rien lire de leur contenu : [(chemin, nom, date du fichier)] — un zip qui porte une ISO ou le dossier de l'eAIP, une image .iso, un dossier avec `eAIP/html/eAIP/` ; au plus 40.
    C'est ce que base/status regarde pour dire « un fichier attend dans Téléchargements » (pickup-waiting) ; eaip_manual les lit."""
    import zipfile
    import zip_guard
    import eaip_annexe15 as core
    out = []
    for folder in (downloads() if callable(downloads) else []):
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        for n in names:
            p = os.path.join(folder, n)
            low = n.lower()
            looks = False
            try:
                if os.path.isdir(p) and not os.path.islink(p):
                    looks = os.path.isdir(os.path.join(p, 'eAIP', 'html', 'eAIP')) or os.path.isdir(os.path.join(p, 'html', 'eAIP'))
                elif low.endswith('.iso') and os.path.isfile(p):
                    looks = True
                elif low.endswith('.zip') and os.path.isfile(p) and os.path.getsize(p) <= core.PKG_MAX_BYTES:
                    with zip_guard.open_zip(p) as zf:
                        infos = zf.infolist()
                        looks = (len(infos) <= 2 and any(i.filename.lower().endswith('.iso') for i in infos)) or any('eaip/html/eaip' in i.filename.replace('\\', '/').lower() for i in infos[:5000])
                if looks:
                    out.append((p, n, os.path.getmtime(p)))
            except (OSError, zipfile.BadZipFile, ValueError):
                continue
            if len(out) >= 40:
                return out
    return out


def eaip_pick(found):
    """L'édition à prendre parmi les eAIP lus ([(édition, date du fichier, nom, pages…)]) : la plus récente DÉJÀ EN VIGUEUR, sinon la plus proche à venir."""
    import datetime
    today = datetime.date.today().isoformat()
    inforce = sorted((m for m in found if m[0] <= today), key=lambda m: (m[0], m[1]))
    return inforce[-1] if inforce else sorted(found, key=lambda m: (m[0], m[1]))[0]


def eaip_manual(prof, downloads):
    """Les eAIP PRIS À LA MAIN que le lanceur trouve pour ce profil, dans les dossiers qu'il connaît (`downloads()` : data/local/upload/, Téléchargements…) — jamais un chemin venu de la page : un zip qui porte une ISO ou le dossier de l'eAIP
    (quel que soit son nom de Windows : « EAIP ISO (1).zip »), une image .iso, un dossier extrait (eAIP/html/eAIP/ à son premier niveau). Rend ([(édition, date du fichier, nom, (page ENR 4.4, pages de routes))], [refus en clair]) :
    un candidat qui ressemble à un eAIP mais n'est pas celui du profil, ou qui ne se lit pas, est un refus DIT (« ISO illisible : … »), pas un silence ; ce qui n'y ressemble pas (un autre zip) n'est pas regardé."""
    import eaip_annexe15 as core
    found, refused = [], []
    for p, n, mtime in eaip_candidates(prof, downloads):
        try:
            page44, routes, issue = core.read_package(prof, p)
            found.append((issue, mtime, n, (page44, routes), p))
        except (ValueError, OSError) as e:
            refused.append(f'{n} : {e}')
    return found, refused


def eaip_tables(data, key, downloads=None):
    """Un eAIP à tableaux d'Annexe 15 (tools/eaip_annexe15.py, profil `key`). D'abord le fichier PRIS À LA MAIN (zip, ISO, dossier : voir eaip_manual), la plus récente des éditions déjà EN VIGUEUR (sinon la plus proche à venir, dite) ; à défaut, le site : l'ENR 4.4
    lu d'abord (sa date d'entrée en vigueur, dans son titre, est l'édition) ; si l'édition est déjà là, rien d'autre n'est lu ; sinon les pages de routes. Le GeoJSON est écrit dans zones/<zone>/ sous la date de l'édition (son cycle), les éditions précédentes
    du même jeu sont retirées. Les adresses du site sont celles du profil (hôte et base fixes), jamais celles d'une page. Un fichier pris à la main dont une route n'est pas nommée dans l'édition est dit (`skipped`)."""
    import datetime
    import eaip_annexe15 as core
    prof = core.PROFILES[key]
    label = prof['label'].split(' (')[0]
    folder = os.path.join(data, 'sia', 'zones', prof['zone'])
    out_re = core.out_re(prof)
    manual, refused = eaip_manual(prof, downloads)
    p44, routes, issue, how = None, None, None, ''
    if manual:
        pick = eaip_pick(manual)
        issue, how, (p44, routes) = pick[0], pick[2], pick[3]
    if p44 is None:
        tried = None
        try:
            tried = core.page_url(prof, prof['points'])
            p44 = get(tried).decode('utf-8', 'replace')
            issue = core.issue_of_title(p44)
            if not issue:
                return [], [f'{label} : date d’entrée en vigueur introuvable dans le titre de l’ENR 4.4 (page changée ?)'] + [f'fichier non pris : {r}' for r in refused]
            if os.path.exists(os.path.join(folder, core.out_name(prof['name'], issue))):  # l'édition en vigueur est déjà là : rien d'autre à lire
                name = core.out_name(prof['name'], issue)
                return [{'name': name, 'bytes': os.path.getsize(os.path.join(folder, name)), 'edition': issue, 'unchanged': True}], []
            routes = []
            for n in prof['routes']:
                tried = core.page_url(prof, n)
                routes.append(get(tried).decode('utf-8', 'replace'))
        except (OSError, ValueError) as e:
            hint = f' ; ou prendre le fichier à la main : le zip ou l’image ISO de l’AIP, ou son dossier extrait, dans Téléchargements ou par « Choisir le fichier… »'
            return [], [f'{label} : {e}' + (f' (adresse essayée : {tried})' if tried else '') + f'{hint} ; rien n’a été écrit'] + [f'fichier non pris : {r}' for r in refused]
    name = core.out_name(prof['name'], issue)
    path = os.path.join(folder, name)
    try:
        g, n, m = core.convert_tables(prof, p44, routes, issue)
    except ValueError as e:
        return [], [f'{label} : {e}']
    body = json.dumps(g, ensure_ascii=False).encode('utf-8')
    changed = write(path, body)
    from proc_pdf import safe_path
    for old in os.listdir(folder):  # les éditions précédentes (même contrôle de nom avant de retirer)
        if old != name and out_re.fullmatch(old):
            try:
                os.remove(safe_path(folder, old, out_re))
            except ValueError:
                pass
    entry = {'name': name, 'bytes': len(body), 'features': n + m, 'edition': issue, 'unchanged': not changed}
    if how:
        entry['from'] = how          # pris à la main : le nom du fichier ou du dossier (jamais un chemin)
        if issue > datetime.date.today().isoformat():
            entry['future'] = True   # édition pas encore en vigueur : seule celle-là était là
        if issue < __import__('aero_cycles').airac_start():
            entry['older_than_cycle'] = True    # prise mais signalée : l'édition lue est plus ancienne que le cycle AIRAC en vigueur (l'écran le dit, jamais une coche « à jour » muette)
    if g.get('skipped'):
        entry['skipped'] = g['skipped']
    if refused:
        entry['refused'] = refused[:5]      # des fichiers qui ressemblaient à un eAIP et n'ont pas été pris, dits en clair (la source n'échoue pas pour autant)
    return [entry], []


def _pause(seconds):
    """La pause entre deux requêtes d'une prise sur un site tiers (avians_site) : un nom à part pour que les essais ne dorment pas."""
    time.sleep(seconds)


def avians(data, downloads=None, today=None):
    """eAIP d'Islande (Avians) : l'ENR 4.4 et les pages de routes de l'ENR 3.2 (tools/avians_eaip.py, avians_site.py ; SOG-0368). L'édition est LUE sur la page des éditions, la liste des pages de routes dans le sommaire, UNE requête à la fois avec une pause, arrêt au premier refus de l'hôte ;
    la prise qui échoue (rien d'écrit) se replie sur les pages DÉPOSÉES à la main dans data/local/upload/ (reconnues par leur contenu), ce poste seulement. Chaque entrée dit `pages: { read, of }`.
    Règles d'écriture (Sécurisation, 16 nov. 2026) : un dépôt à la main n'a pas d'édition (sa date est celle du DÉPÔT, plafonnée à aujourd'hui : `datedBy: 'file'`, fichier avians_is_enr_dep_AAAAMMJJ.geojson, aucun cycle) et ne remplace JAMAIS une édition prise sur le site ;
    une prise PARTIELLE (refus au milieu) n'est écrite que s'il n'y a rien de meilleur (le même fichier d'édition, plus complet, ou une autre édition, restent) ; les éditions précédentes ne sont retirées que par une prise COMPLÈTE."""
    import avians_eaip
    import avians_site
    import eaip_annexe15 as core
    prof = core.PROFILES['is']
    folder = os.path.join(data, 'sia', 'zones', prof['zone'])
    entries, errors = avians_site.from_site(lambda url, limit: get(url, limit=limit), folder, today=today, sleep=lambda s: _pause(s))
    by_hand = False
    if not entries:
        refused = []
        hand, hand_errors = avians_eaip.from_deposit([os.path.join(data, 'local', 'upload')], today, refused)
        if hand:
            entries, errors, by_hand = hand, [], True
        else:
            # SOG-0838 : les pages déposées à la main et REFUSÉES passent en PREMIER (l'écran ne montre que la première erreur : le pilote qui a déposé une page veut savoir pourquoi elle ne sert pas), puis l'échec du site
            lead = [f'{avians_eaip.SOURCE.split(" (")[0]} : pages déposées à la main {avians_eaip.refused_line(refused)}'] if refused else []
            return [], lead + errors + ['ou déposer à la main les pages enregistrées (l’ENR 4.4 et les pages de routes de l’ENR 3.2) : elles sont reconnues par leur contenu'] if errors else hand_errors
    entry = entries[0]
    if entry.get('unchanged'):
        return entries, []
    from proc_pdf import safe_path
    out_re = re.compile(r'^' + re.escape(prof['name']) + r'_(dep_)?(\d{8})\.geojson\Z', re.A)      # les éditions du site et les dépôts à la main
    present = {}
    try:
        for n in os.listdir(folder):
            m = out_re.fullmatch(n)
            if m:
                present[n] = (bool(m.group(1)), m.group(2))
    except OSError:
        pass
    partial_site = []
    pages = entry.get('pages') or {}
    complete = pages.get('read') is not None and pages.get('read') == pages.get('of')
    label = avians_eaip.SOURCE.split(' (')[0]
    if by_hand:
        partial_site = [n for n, (dep, _) in present.items() if not dep and _partial(os.path.join(folder, n))]      # SOG-0368 (audit 217) : un fichier du site PARTIEL (pages lues < attendues) ne bloque pas un dépôt complet : il est remplacé
        site_files = sorted(n for n, (dep, _) in present.items() if not dep and n not in partial_site)
        if site_files:      # la date d'un dépôt est celle du dépôt : elle ne dit rien de l'édition, elle ne remplace pas une édition COMPLÈTE prise sur le site
            return [], [f'{label} : une édition prise sur le site est déjà là ({site_files[-1]}) ; les pages déposées à la main ne la remplacent pas (leur date est celle du dépôt, pas celle de l’édition). Elles sont gardées dans data/local/upload/']
    elif not complete:
        better = [n for n, (dep, d) in present.items() if n != entry['name'] or _read_of(os.path.join(folder, n)) > pages.get('read', 0)]
        if better:      # rien n'est écrit : ni ce partiel, ni le retrait d'une édition complète
            return [], [failure(f'{label} : {pages.get("read")} page(s) de routes lue(s) sur {pages.get("of")} ; l’hôte a refusé' + (f' ({entry["stopped"]})' if entry.get('stopped') else '') + f' ; le fichier déjà là ({sorted(better)[-1]}) est gardé, rien n’a été écrit', pages=dict(pages), stopped=entry.get('stopped'))]
    body = entry.pop('body')
    path = os.path.join(folder, entry['name'])
    entry['bytes'] = len(body)
    entry['unchanged'] = not write(path, body)
    if by_hand or complete:
        for old, (dep, day) in present.items():      # une prise complète retire les éditions précédentes ET les dépôts ; un dépôt ne retire que les dépôts (jamais une édition du site : refusé plus haut)
            if old != entry['name'] and (not by_hand or dep or old in partial_site) and (by_hand or dep or day < entry['name'].rsplit('_', 1)[1][:8]):
                try:
                    os.remove(safe_path(folder, old, out_re))
                except ValueError:
                    pass
    return [entry], []


def _partial(path):
    """Le fichier de zone Avians déjà là est-il PARTIEL (le compte écrit dit moins de pages lues que d'attendues) ? Faux s'il est illisible, trop gros ou sans compte : on ne le prend pas pour partiel."""
    try:
        if os.path.getsize(path) > 16 * 1024 * 1024:
            return False
        with open(path, encoding='utf-8') as f:
            pg = (json.load(f) or {}).get('pages') or {}
        return isinstance(pg.get('read'), int) and isinstance(pg.get('of'), int) and pg['read'] < pg['of']
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def _read_of(path):
    """Le nombre de pages de routes lues d'un fichier de zone Avians déjà là (0 s'il est illisible, trop gros, ou sans compte)."""
    try:
        if os.path.getsize(path) > 16 * 1024 * 1024:
            return 0
        with open(path, encoding='utf-8') as f:
            return int(((json.load(f) or {}).get('pages') or {}).get('read') or 0)
    except (OSError, ValueError, TypeError, AttributeError):
        return 0


def navpt(data, downloads=None):
    """eAIP du Portugal (NAV Portugal) : ENR 4.4, ENR 3.1 et ENR 3.3 (tools/eaip_annexe15.py, profil pt), pris à la main (zip, ISO, dossier) ou sur le site."""
    return eaip_tables(data, 'pt', downloads)


def unchanged_outputs(folder, pdf, outputs):
    """Compte rendu « rien n'a changé » d'un PDF déjà lu (le PDF et ses sorties présentes), sinon None."""
    names = [pdf] + [o for o in outputs if os.path.exists(os.path.join(folder, o))]
    if len(names) < 2:
        return None
    return [{'name': n, 'bytes': os.path.getsize(os.path.join(folder, n)), 'unchanged': True} for n in names]


def ukmil(data):
    """UK Mil AIP ENR 5.2 : PDF téléchargé, lu (zones, AARA) et rangé dans zones/gb/ avec ses deux sorties."""
    import ukmil_aip
    folder = os.path.join(data, 'sia', 'zones', 'gb')
    outputs = ('ukmil_enr52.geojson', 'ukmil_aara-tracks.xml')
    pdf = os.path.join(folder, 'ukmil_ENR-5-2.pdf')
    used = None
    try:
        raw = get(ukmil_aip.URL, since=mtime(pdf), copy=pdf)
    except OSError as e:
        deposited = os.path.join(data, 'local', 'upload', 'ENR-5-2.pdf')      # le PDF choisi à la main (« Choisir le fichier… ») quand le serveur refuse le lanceur
        try:
            with open(deposited, 'rb') as f:
                raw = f.read(MAX_BYTES)
            used = datetime.date.fromtimestamp(os.path.getmtime(deposited)).isoformat()      # lu faute de réseau : la ligne du résultat dit depuis quand
        except OSError:
            tls = isinstance(getattr(e, 'reason', e), ssl.SSLError) or 'SSL' in str(e)
            return [], [f'UK Mil AIP : {e}' + (' (la connexion est coupée pendant la poignée de main TLS, avant toute requête HTTP : l’agent n’y est pour rien)' if tls else '') +
                        f' ; repli : télécharger {ukmil_aip.URL} dans un navigateur, puis « Choisir le fichier… » sur la ligne du Royaume-Uni (Données)']
    # PDF inchangé (304, ou même contenu) et déjà lu : ni relecture du PDF ni réécriture
    done = unchanged_outputs(folder, 'ukmil_ENR-5-2.pdf', outputs) if raw is None or same(pdf, raw) else None
    if done:
        return done, []
    if raw is None:  # 304 sans sorties lues : le PDF présent est relu
        with open(pdf, 'rb') as f:
            raw = f.read()
    changed = write(pdf, raw)      # le PDF reçu est gardé d'abord (même si sa lecture échoue), puis lu par un ENFANT borné : jamais dans le lanceur (3e audit de Sécurisation, n° 1)
    import ukmil_isolated
    try:
        g, xml, edition, n = ukmil_isolated.convert(data, pdf)
    except Exception as e:  # PDF d'une autre forme ou qui dure trop : on le garde quand même pour consultation ; l'écran n'a qu'une phrase FIXE, la cause va à la console
        g, xml, edition, n = None, None, '', {}
        import console_log
        console_log.emit(f'UK Mil AIP : lecture refusée : {type(e).__name__} : {getattr(e, "reason", "")}')
        err = [ukmil_isolated.sentence(e)]
    else:
        err = [] if n.get('zones') else ['UK Mil AIP : aucune zone lue dans l’ENR 5.2 (mise en page changée ?)']
    out = []
    out.append({'name': 'ukmil_ENR-5-2.pdf', 'bytes': len(raw), 'unchanged': not changed, **({'deposited': used} if used else {})})
    if g and n.get('zones'):
        body = json.dumps(g, ensure_ascii=False).encode('utf-8')
        changed = write(os.path.join(folder, 'ukmil_enr52.geojson'), body)
        out.append({'name': 'ukmil_enr52.geojson', 'bytes': len(body), 'features': n['zones'], 'unchanged': not changed})
    if xml and n.get('aara'):
        body = xml.encode('utf-8')
        changed = write(os.path.join(folder, 'ukmil_aara-tracks.xml'), body)
        out.append({'name': 'ukmil_aara-tracks.xml', 'bytes': len(body), 'features': n['aara'], 'unchanged': not changed})
    return out, err


def navcan(data):
    """NAV CANADA DAH : édition en vigueur (adresse datée, lue sur la page des guides) téléchargée, lue et rangée dans zones/ca/."""
    import navcan_dah
    folder = os.path.join(data, 'sia', 'zones', 'ca')
    pdf = os.path.join(folder, 'navcan_dah.pdf')
    try:
        url = navcan_dah.current_url(get(navcan_dah.PAGE).decode('utf-8', 'replace'))
        if not url:
            return [], ['NAV CANADA : aucun lien vers le DAH sur la page des guides opérationnels (page changée ?)']
        raw = get(url, since=mtime(pdf), copy=pdf)  # adresse datée : une nouvelle édition répond toujours 200
    except OSError as e:
        return [], [f'NAV CANADA : {e}']
    # édition inchangée (304, ou même contenu) et déjà lue : ni relecture du PDF ni réécriture
    done = unchanged_outputs(folder, 'navcan_dah.pdf', ('navcan_dah.geojson',)) if raw is None or same(pdf, raw) else None
    if done:
        return done, []
    if raw is None:  # 304 sans sortie lue : le PDF présent est relu
        with open(pdf, 'rb') as f:
            raw = f.read()
    try:
        g, edition, n = navcan_dah.convert(raw)
    except Exception as e:  # PDF d'une autre forme : on le garde quand même pour consultation
        g, edition, n = None, '', {}
        err = [f'NAV CANADA : PDF illisible ({e})']
    else:
        err = [] if n.get('zones') else ['NAV CANADA : aucune zone lue dans le DAH (mise en page changée ?)']
    changed = write(pdf, raw)
    out = [{'name': 'navcan_dah.pdf', 'bytes': len(raw), 'edition': edition, 'url': url, 'unchanged': not changed}]
    if g and n.get('zones'):
        body = json.dumps(g, ensure_ascii=False).encode('utf-8')
        changed = write(os.path.join(folder, 'navcan_dah.geojson'), body)
        out.append({'name': 'navcan_dah.geojson', 'bytes': len(body), 'features': n['zones'], 'edition': edition, 'unchanged': not changed})
    return out, err


def nat_parse(messages):
    """Tracks d'une liste de messages NAT de la FAA ([{ icao_id, condition_message, start_datetime, end_datetime }]) :
    [{ id, route: [jetons], east: [niveaux], west: [niveaux], nar: [routes], by, from, to }], dans l'ordre des lettres."""
    tracks = {}
    for m in messages:
        cur = None
        for raw in str(m.get('condition_message') or '').replace('\r', '').split('\n'):
            line = raw.strip().rstrip('-').strip()
            t = re.fullmatch(r'([A-Z]) ((?:[A-Z0-9]{2,5}|\d{2,4}/\d{2,3})(?: (?:[A-Z0-9]{2,5}|\d{2,4}/\d{2,3}))+)', line, re.A)
            if t:
                cur = tracks[t.group(1)] = {'id': t.group(1), 'route': t.group(2).split(), 'east': [], 'west': [], 'nar': [],
                                            'by': m.get('icao_id') or '', 'from': m.get('start_datetime') or '',
                                            'to': m.get('end_datetime') or ''}
                continue
            if not cur:
                continue
            for key, label in (('east', 'EAST LVLS'), ('west', 'WEST LVLS'), ('nar', 'NAR')):
                if line.startswith(label):
                    cur[key] = [x for x in line[len(label):].split() if x != 'NIL']
    return [tracks[k] for k in sorted(tracks)]


NAT_PAST = 'nat_past.json'      # SOG-0394 : les routes qui sortent de nat_tracks.json à une relecture, gardées à côté (le moteur seul les lit)
NAT_PAST_DAYS = 3               # une route gardée est retirée trois jours après la FIN de sa validité (pas après son début : les routes à venir sont gardées aussi)
NAT_PAST_MAX = 120              # au plus 120 routes gardées ; les plus anciennes (fin de validité) partent d'abord
NAT_PAST_BYTES = 1_000_000      # un fichier plus gros n'est pas lu (il est refait)
_NAT_ID = re.compile(r'[A-Z]{1,2}', re.A)      # re.A : jamais de chiffres ou de lettres d'une autre écriture (`int()` les accepte, le moteur ne les attend pas)
_NAT_POINT = re.compile(r'[A-Z][A-Z0-9]{1,6}|\d{2}(?:\d{2})?/\d{2,3}', re.A)      # un repère nommé ou une coordonnée NAT (« 5530/20 », « 57/30 ») : la forme que lit le moteur (nat_layer)
_NAT_DATE = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', re.A)


def _utc():
    return datetime.datetime.now(datetime.timezone.utc)


def _nat_date(text):
    """Un instant « 2026-11-17T11:30:00Z » → datetime UTC ; None sinon."""
    if not isinstance(text, str) or not _NAT_DATE.fullmatch(text):
        return None
    try:
        return datetime.datetime.strptime(text, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def nat_clean(t):
    """Une route lue dans un fichier (ENTRÉE NON FIABLE : le fichier peut venir d'un autre poste) → la route nettoyée { id, route, east, west, nar, by, from, to }, ou None : une lettre, des repères, des niveaux entiers de 100 à 600 et des dates de la forme exacte ;
    aucun nom, aucun chemin, aucun autre champ n'est repris tel quel."""
    if not isinstance(t, dict) or not isinstance(t.get('id'), str) or not _NAT_ID.fullmatch(t['id']):
        return None
    route = t.get('route')
    if not isinstance(route, list) or not 2 <= len(route) <= 40 or not all(isinstance(p, str) and _NAT_POINT.fullmatch(p) for p in route):
        return None

    def levels(raw):
        out = []
        for x in raw if isinstance(raw, list) else []:
            if isinstance(x, (str, int)) and not isinstance(x, bool) and re.fullmatch(r'\d{3}', str(x), re.A) and 100 <= int(x) <= 600:
                out.append(str(int(x)))
        return sorted(set(out))
    east, west = levels(t.get('east')), levels(t.get('west'))
    if not (east or west):
        return None
    nar = [x for x in (t.get('nar') if isinstance(t.get('nar'), list) else [])[:12] if isinstance(x, str) and re.fullmatch(r'[A-Z0-9]{2,8}', x, re.A)]
    by = t.get('by') if isinstance(t.get('by'), str) and re.fullmatch(r'[A-Z]{4}', t['by'], re.A) else ''
    frm, to = (t.get(k) if _nat_date(t.get(k)) else '' for k in ('from', 'to'))
    if not (frm or to):
        return None      # sans aucune date, une route gardée ne se purge jamais : écartée
    return {'id': t['id'], 'route': list(route), 'east': east, 'west': west, 'nar': nar, 'by': by, 'from': frm, 'to': to}


def nat_key(t):
    """La clé d'une route : (lettre, début de validité, sens)."""
    d = _nat_date(t.get('from'))      # la date est canonique : la publication de la source (dates brutes) et le fichier relu (dates nettoyées) ont la MÊME clé
    return (t['id'], d.strftime('%Y-%m-%dT%H:%M:%SZ') if d else '', 'east' if t['east'] and not t['west'] else 'west' if t['west'] and not t['east'] else 'both')


def nat_read(path):
    """Les routes d'un fichier de routes NAT, nettoyées (nat_clean) ; [] si le fichier manque, est trop gros ou illisible. Au plus 400 routes lues."""
    doc, why = safe_json.read(path, NAT_PAST_BYTES)      # absent, trop gros, à imbrication profonde ou NaN : un fichier illisible (le moteur ne s'arrête pas)
    if why:
        return []
    rows = doc.get('tracks') if isinstance(doc, dict) else None
    return [x for x in (nat_clean(t) for t in (rows[:400] if isinstance(rows, list) else [])) if x]


def nat_keep(old, new, past, now):
    """Les routes à GARDER : celles de `past` (déjà gardées) et de `old` (le fichier qui va être remplacé) qui ne sont pas dans `new` (la nouvelle publication), SANS doublon de clé (lettre, début, sens), purgées trois jours après la fin de leur validité
    (à défaut de fin, après leur début), au plus NAT_PAST_MAX (les plus anciennes par fin de validité partent d'abord) ; triées par début puis lettre."""
    here = {nat_key(t) for t in new}
    kept = {}
    for t in [*past, *old]:      # le fichier remplacé est le plus récent : il l'emporte sur une copie gardée de même clé
        k = nat_key(t)
        if k not in here:
            kept[k] = t
    limit = now - datetime.timedelta(days=NAT_PAST_DAYS)
    live = [t for t in kept.values() if (_nat_date(t['to']) or _nat_date(t['from'])) >= limit]
    live.sort(key=lambda t: (t['to'] or t['from'], t['from'], t['id']), reverse=True)
    return sorted(live[:NAT_PAST_MAX], key=lambda t: (t['from'], t['id']))


def nat_past(folder, new):
    """SOG-0394 : AVANT l'écrasement de nat_tracks.json par la publication `new`, les routes qui en sortent (ou qui y étaient déjà gardées) sont rangées dans nat_past.json à côté (écriture atomique) ; rend le nombre de routes gardées."""
    old = nat_read(os.path.join(folder, 'nat_tracks.json'))
    past = nat_read(os.path.join(folder, NAT_PAST))
    keep = nat_keep(old, new, past, _utc())      # la publication est lue telle que la source la donne : la clé de chaque route y est la même
    if not keep and not os.path.isfile(os.path.join(folder, NAT_PAST)):
        return 0
    body = json.dumps({'source': 'routes retirées de nat_tracks.json (tools/aero_fetch.py nat), gardées pour le moteur de route', 'tracks': keep}, ensure_ascii=False, indent=1).encode('utf-8')
    write(os.path.join(folder, NAT_PAST), body)
    return len(keep)


_NAT_LOCK = threading.Lock()


def nat(data, timeout=None, job=None):
    """Tracks NAT en vigueur (FAA) → zones/nat/nat_tracks.json ; le fichier n'est réécrit que si les tracks changent. `job` (SOG-0841, lot 2 : le travail repris seul) : la LECTURE réseau court dans un fil d'aide que le travail attend en regardant l'arrêt
    (aucune écriture ni verrou dans ce fil) ; les ÉCRITURES (nat_past.json avant nat_tracks.json) tiennent dans son bouclier ; une cession rend `Cancelled`, sans rien avoir écrit."""
    kw = {'timeout': timeout} if timeout else {}      # sans borne demandée : l'appel est celui d'avant le lot C (un faux réseau n'a pas à connaître `timeout`)
    try:
        raw = job.wait_for(lambda: get(NAT_URL, **kw), 'base/update', NAT_URL) if job is not None else get(NAT_URL, **kw)
        msgs = json.loads(raw)
    except (OSError, ValueError) as e:
        return [], [f'NAT (FAA) : {e}']
    msgs = [m for m in msgs if isinstance(m, dict) and m.get('transaction_type', 'NAT_TRACK') == 'NAT_TRACK']
    tracks = nat_parse(msgs)
    if not tracks:
        return [], ['NAT (FAA) : aucun track dans le message publié (format changé ?)']
    doc = {'source': 'FAA NMS — ' + NAT_URL, 'tracks': tracks,
           'messages': [{'by': m.get('icao_id') or '', 'id': m.get('notam_number_formatted') or '', 'part': m.get('part_no'),
                         'from': m.get('start_datetime') or '', 'to': m.get('end_datetime') or ''} for m in msgs]}
    body = json.dumps(doc, ensure_ascii=False, indent=1).encode('utf-8')
    folder = os.path.join(data, 'sia', 'zones', 'nat')
    with (job.shield() if job is not None else contextlib.nullcontext()), _NAT_LOCK:      # SOG-0394 (lot C) : une seule écriture à la fois (la relecture du calcul, dépassée à 4 s, peut encore courir quand le verbe `nat` de la page écrit) : jamais deux nat_past.json qui se croisent
        try:
            nat_past(folder, tracks)      # SOG-0394 : AVANT l'écrasement
        except OSError as e:
            return [], [f'NAT (FAA) : les routes retirées n\'ont pas pu être gardées ({e})']      # rien n'est écrasé sans avoir gardé ce qui sort
        changed = write(os.path.join(folder, 'nat_tracks.json'), body)
    return [{'name': 'nat_tracks.json', 'bytes': len(body), 'features': len(tracks), 'unchanged': not changed}], []


def fetch(data, provider, args=()):
    """Point d'entrée commun (ligne de commande, lanceur) : { ok, files, errors }."""
    args = [a for a in args if a]
    if provider == 'openaip':
        files, errors = openaip(data, args or ['gb'])
    elif provider == 'faa':
        files, errors = faa(data, args or ['sua', 'mtr', 'nasr'])
    elif provider == 'enaire':
        files, errors = enaire(data)
    elif provider == 'ukmil':
        files, errors = ukmil(data)
    elif provider == 'navcan':
        files, errors = navcan(data)
    elif provider == 'airnav':
        files, errors = airnav(data)
    elif provider == 'avians':
        files, errors = avians(data)
    elif provider in ('lgs', 'avinor', 'fintraffic', 'eans'):      # SOG-0744 lot C : un eAIP (ou une collection de PDF : la Finlande) pris sur le site de son éditeur par son profil, UNE requête à la fois
        files, errors = globals()[provider](data)
    elif provider == 'dfs':
        files, errors = dfs(data)
    elif provider == 'enr51':
        files, errors = enr51_pages(data)      # SOG-0530 : l'ENR 5.1 puis, du même hôte, la page ENR 1.7 (le tableau des niveaux de croisière)
    elif provider == 'nat':
        files, errors = nat(data)
    else:
        return {'ok': False, 'files': [], 'errors': [failure(f'fournisseur inconnu : {provider[:40]}')]}
    return {'ok': bool(files) and not errors, 'files': files, 'errors': errors}


SCREEN_FAILED = 'The download failed (the detail is on the console of the launcher).'      # the ONE sentence that stands for the text of an exception on a screen (ALPHA 7)


def for_screen(result, data=''):
    """`fetch()` as the launcher answers a page (POST /__setup/aero-fetch; ALPHA 7, « le lanceur donne le CODE, l'écran a les MOTS »): a `Failure` (a sentence written by the suite) goes through, cleaned (the data folder is « data », any user folder « ~ ») ;
    any other error is the text of an exception (« ENAIRE : [Errno 13] … 'C:\\Users\\…' ») : the page gets ONE constant sentence and the console of the launcher the detail, cleaned."""
    errors = []
    for item in result.get('errors') or []:
        try:      # never a way to lose the answer: whatever fails here (an import, the cleaning, the console), the constant sentence comes out
            import data_sync
            text = data_sync.clean_text(str(item), data)
        except Exception:
            errors.append(SCREEN_FAILED)
            continue
        if isinstance(item, Failure):
            errors.append(text)
            continue
        try:
            import console_log
            console_log.emit(f'aero-fetch : {text}')
        except Exception:
            pass
        errors.append(SCREEN_FAILED)
    return {**result, 'errors': errors}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    argv = sys.argv[1:]
    over = None
    if '--data' in argv:
        i = argv.index('--data')
        over = argv[i + 1]
        del argv[i:i + 2]
    data = data_root.resolve(ROOT, over)
    if not argv:
        print(__doc__)
        return 1
    r = fetch(data, argv[0], argv[1:])
    for f in r['files']:
        print(f"  {f['name']} : {f['bytes'] // 1024} Ko" + (f", {f['features']} objets" if 'features' in f else '') + (' (inchangé)' if f.get('unchanged') else ''))
    for e in r['errors']:
        print('  erreur :', e)
    return 0 if r['files'] else 1


if __name__ == '__main__':
    sys.exit(main())
