"""Envoi d'un fichier CHOISI par l'utilisateur au lanceur du poste (SOG-0199, route POST /__setup/base/upload) — bibliothèque standard seulement.

« Si on n'a pas trouvé le fichier automatiquement, proposer de le choisir à la main » : la page (sélecteur du système) envoie les OCTETS du fichier tels quels ; le lanceur le reconnaît par son
CONTENU (jamais par un chemin venu de la page, jamais par son seul nom) ou dit pourquoi. Un fichier reconnu est posé sous son nom canonique dans data/local/upload/, un dossier que base/pickup lit comme
Téléchargements (tools/launch.py downloads_dirs) : l'envoi ne construit rien, la page enchaîne le parcours normal (plan puis prise de base/pickup, puis construction).

Contrat (frame/aerodb/INTEGRATION.md « Envoi d'un fichier choisi ») :
  · POST /__setup/base/upload, ce poste seulement (X-SOG-Setup, même origine), corps = les octets (application/octet-stream), `X-SOG-Name` = le nom du fichier choisi, ENCODÉ (encodeURIComponent : accents,
    espaces), un indice seulement (décodé, réduit à son dernier composant, jamais un chemin) ;
  · la taille est bornée par Content-Length AVANT toute lecture (MAX_BYTES : 1,5 Go) ; le corps est écrit en flux dans un fichier temporaire de data/local/upload/ (jamais en mémoire), haché au passage ;
  · reconnu par le contenu : un zip par la liste de ses membres (l'annuaire seul est lu), un JSON par son premier signe (+ son nom, pour openAIP) ; sources de base/pickup : sia, nats, lfv, openaip ; un export BASULM (KML ou GPX) par sa racine, sous le nom « basulm.kml » ou « basulm.gpx » que la page donne (SOG-0846) ;
  · réponse { ok: true, source, zone, name (le nom rangé), size, cycle?, replaced, sha256 } — replaced: false : le même fichier était déjà là, rien n'est réécrit — ou { ok: false, reason, message, expected? } ;
  · `X-SOG-Source` (facultatif, SOG-0861) = l'identifiant de la source dont la ligne a lancé le dépôt (`[a-z0-9_-]{2,24}`, connu de `sources.load()`, sinon ignoré) : il ne sert QU'À choisir le refus ; un PDF ou un zip (les 5 premiers octets du fichier reçu) que l'`intake` de ce profil ne prend pas est refusé `unrecognised` avec `code: 'form-not-taken'` et `takes` (la liste FERMÉE des formes que le profil prend : pdf, package, pages) ; sans l'en-tête rien ne change ;
    `reason` (liste FERMÉE) : too-large (413), empty (400), type (415), unrecognised (422 ; `expected` : les identifiants des sources attendues), busy (409 : un travail tourne), merge-pending (409),
    disk (507), refused (403 : appareil du réseau local, rendu par le lanceur).
Rien n'est écrit hors de data/local/upload/ ; le fichier temporaire est retiré quoi qu'il arrive."""
import datetime
import hashlib
import json
import os
import re
import secrets
import struct
import threading
import time
import urllib.parse
import zipfile

import refusals

MAX_BYTES = 1536 * 1024 * 1024          # 1,5 Go : l'eAIP suédois hors ligne fait environ 1 Go
CHUNK = 1024 * 1024
AIP_BE_TIMEOUT = 40                     # la lecture bornée d'un PDF de l'ENR 3 (secondes) : 34 pages en 2 s
MAX_MEMBERS = 200000                    # un zip de plus de membres : pas une archive attendue (son annuaire n'est pas lu)
CD_MAX = 64 * 1024 * 1024               # un annuaire de plus de 64 Mo : idem (ZipFile le charge entier en mémoire avant tout autre contrôle)
FOLDER = ('local', 'upload')
AVIANS_PDF = re.compile(r'BI-ENR (?:4\.4|3\.2 [A-Z]{1,2}\d{1,4}[A-Z]?)(?:-en-GB|-is-IS)?(?: \(\d+\))?\.pdf', re.I | re.A)      # le nom d'un PDF de l'eAIP d'Islande (SOG-0368)
ROUTE_CORE_MODULES = ('route_core_native.dll', 'libroute_core_native.so', 'libroute_core_native.dylib')      # la liste FERMÉE des modules compilés du moteur de route (31 déc. 2026) ; le verbe de Maintenance juge le contenu (système, version, empreinte), ici la FORME de l'annuaire seulement
ROUTE_CORE_LICENCES = 'THIRD_PARTY_LICENSES.txt'      # le troisième fichier du complément de la Ferme (contrat du 25/12)
ROUTE_CORE_MANIFEST_MAX = 4 * 1024      # octets déclarés du manifeste (le chargeur n'en lit pas plus : RECORD_MAX)
ROUTE_CORE_MODULE_MAX = 32 * 1024 * 1024      # octets déclarés du module (le chargeur n'en lit pas plus : MODULE_MAX)
ROUTE_CORE_LICENCES_MAX = 1024 * 1024      # octets déclarés des licences
ROUTE_CORE_BODY_MAX = 4 * 1024 * 1024      # le corps de ce zip : la Ferme le plafonne à 4 Mio ; avec l'en-tête `X-SOG-Source: route_core`, plus que cela est refusé avant d'écrire un octet
TARGET = re.compile(r'[a-z0-9_-]{2,24}')      # SOG-0861 : la forme de l'en-tête `X-SOG-Source`, testée avant tout usage
FORMS = (('pdf', b'%PDF-', 'deposit-pdf'), ('package', b'PK', 'deposit-package'), ('pages', None, 'deposit-pages'))      # la liste FERMÉE des formes : le nom dit au lecteur, les octets qui la reconnaissent, la voie de l'`intake` qui la prend
EXPECTED = ['sia', 'nats', 'lfv', 'openaip', 'faa', 'ukmil', 'eurocontrol_rad', 'navpt', 'avians', 'aimbe', 'naviair', 'enav', 'skyguide', 'austrocontrol', 'fintraffic', 'lvnl', 'eans', 'pelicandromes', 'scoop', 'route_core']       # les sources que base/pickup prend (dites avec `unrecognised`)
REASONS = ('too-large', 'empty', 'type', 'unrecognised', 'busy', 'merge-pending', 'disk', 'refused')
STATUS = {'too-large': 413, 'empty': 400, 'type': 415, 'unrecognised': 422, 'busy': 409, 'merge-pending': 409, 'disk': 507, 'refused': 403}
NATS_MEMBER = re.compile(r'^EG_(AIP|OBS|UAS)_.*?(\d{8})\.xml\Z', re.I | re.A)
SIA_MEMBER = re.compile(r'^(?:AIXM4\.5_all_FR_OM_|XML_SIA_)(\d{4}-\d{2}-\d{2})\.xml\Z', re.I | re.A)
NASR_NAME = re.compile(r'^(\d{2})_([A-Z][a-z]{2})_(\d{4})_(FIX|AWY|NAV)_CSV(?: \(\d+\))?\.zip\Z', re.A)      # « 29_Oct_2026_FIX_CSV.zip » : le nom que la FAA donne à ses jeux CSV
SUB_NAME = re.compile(r'^28DaySubscription_Effective_(\d{4}-\d{2}-\d{2})(?: \(\d+\))?\.zip\Z', re.A)      # SOG-0273 : l'abonnement NASR complet (tools/faa_nasr.py SUB_NAME, le même motif)
INNER_MEMBER = re.compile(r'^CSV_Data/\d{2}_[A-Z][a-z]{2}_\d{4}_CSV\.zip\Z', re.A)      # son zip de jeux CSV (tools/faa_nasr.py INNER_MEMBER)
BASULM_HINT = re.compile(r'basulm\.(kml|gpx)', re.I)      # SOG-0846 : le nom que la page donne à l'export BASULM choisi (la ligne des plans d'eau) ; un indice seulement
SCOOP_MAX = 30 * 1024 * 1024      # le plafond du lecteur de l'ONO (tools/regen/scoop.py MAX_BYTES) : au-delà, pas reconnu
PELICAN_MAX = 256 * 1024      # le plafond du lecteur des pélicandromes (tools/regen/pelican.py MAX_BYTES) : un fichier de quelques Ko ; au-delà, pas lu
PELICAN_SCHEMA = re.compile(r'^schema:\s*["\']?pelicandromes["\']?\s*(?:#.*)?$', re.M)      # la clé de schéma du fichier de l'auteur : l'indice qui évite de lire en entier un texte qui n'en est pas un ; le juge est le lecteur lui-même
BASULM_MAX = 20 * 1024 * 1024      # le plafond du lecteur (tools/regen/basulm.py MAX_BYTES) : au-delà, rien n'est gardé
NASR_MEMBER = {'FIX': 'FIX_BASE.csv', 'AWY': 'AWY_SEG_ALT.csv', 'NAV': 'NAV_BASE.csv'}
FRA_MEMBER = re.compile(r'^(?:.*/)?(eurocontrol-airac-(\d{4})-fra-points-[A-Za-z0-9-]+\.xlsx)\Z', re.I | re.A)      # SOG-0273 : un zip de classeurs FRA (l'historique des cycles, 41 classeurs) : seuls ceux du cycle en vigueur et du suivant sont pris, sur place
FRA_TAKE_MAX = 2                   # classeurs pris au plus dans une archive FRA : le cycle en vigueur et le suivant (décision de l'ergonome, 12/11) ; chacun borné à TAKE_MAX octets décompressés
TAKE_MAX = 32 * 1024 * 1024        # un classeur pris dans une archive : 1,6 Mo aujourd'hui
RAD_NAME = re.compile(r'^RAD_\d{4}_v[\d_]+(?: \(\d+\))?\.xlsx\Z', re.I | re.A)      # tools/route_engine/import_books.py RAD_NAME / FRA_NAME : les classeurs d'EUROCONTROL, sous leur nom d'origine
FRA_NAME = re.compile(r'^eurocontrol-airac-\d{4}-fra-points-[A-Za-z0-9-]+(?: \(\d+\))?\.xlsx\Z', re.I | re.A)
OPENAIP_NAME = re.compile(r'^(?P<cc>[a-z]{2})_(?P<layer>asp|apt|nav|rpp)(?: \(\d+\))?\.(?P<ext>geojson|json)\Z', re.A | re.I)    # base_sources.OPENAIP_FILE, sans « hot » ni xml (pas lus)


class Refused(Exception):
    """Un refus de la liste fermée : reason, message, expected (facultatif)."""

    def __init__(self, reason, message='', expected=None, code=None, source=None):
        super().__init__(reason)
        self.reason, self.message, self.expected, self.code, self.source = reason, message, expected, code, source      # `code` : le détail EN CODE d'un refus `unrecognised` que l'écran dit en toutes lettres (SOG-0541 : not-routes, no-amendment, pdf-…) ; liste fermée de tools/aim_be_enr.py REASONS + pdf-<raison de pdf_guard>


def clean_hint(raw):
    """Le nom indiqué par la page (encodé) : décodé, sans caractère de contrôle, réduit à son dernier composant (jamais un chemin), 150 caractères au plus ; '' s'il est illisible."""
    try:
        s = urllib.parse.unquote(str(raw or ''), errors='strict')
    except (UnicodeDecodeError, ValueError):
        return ''
    s = re.sub(r'[\x00-\x1f\x7f]', '', s).replace('\\', '/').rsplit('/', 1)[-1].strip()
    return s[:150]


def _date_ok(text):
    """Une date « AAAAMMJJ » ou « AAAA-MM-JJ » plausible (2000-2099) → « AAAA-MM-JJ », sinon ''."""
    m = re.fullmatch(r'(20\d\d)-?(0[1-9]|1[0-2])-?(0[1-9]|[12]\d|3[01])', text or '')
    return '-'.join(m.groups()) if m else ''


def _directory(path):
    """Voir zip_guard.directory (le même contrôle, partagé avec les zips des dossiers scannés)."""
    import zip_guard
    return zip_guard.directory(path)


EAIP_OWN = re.compile(r'(?:aucune page de |la page |trop d’objets|trop de fichiers|page trop grande|plusieurs images ISO|image ISO refusée|ni zip, ni image|fichier de plus de|ISO illisible : pas une image)')      # the sentences of tools/eaip_annexe15.read_package that carry no text of an exception (a closed list by their stem: a new sentence stays on the console until it is added here)


def _eaip_package(path, names, kind):
    """Un eAIP pris à la main (SOG-0244) reconnu par son CONTENU : un zip qui porte une image ISO ou le dossier de l'eAIP (kind 'zip', `names` : ses membres), ou une image ISO seule (kind 'iso'). Rend { source: 'navpt', zone: 'pt', name, cycle (l'édition lue dans le titre des pages) }
    ou None si ce n'est pas un paquet d'eAIP ; lève Refused avec la raison EN CLAIR si c'en est un qui n'est pas celui du Portugal ou qui ne se lit pas (« ISO illisible : … »). Rien n'est extrait : tools/eaip_annexe15.read_package lit les pages par leur titre."""
    import eaip_annexe15 as core
    if kind == 'zip':
        low = [n.replace('\\', '/').lower() for n in names]
        if not (any(n.endswith('.iso') for n in low) or any('eaip/html/eaip' in n for n in low)):
            return None
    try:
        page44, routes, issue = core.read_package(core.PROFILES['pt'], path)
    except ValueError as e:
        _said('eaip', e)      # the reader's text can carry the name of a member or a path (« ISO illisible : … ») : console only ; its FIXED sentences (SOG-0244 : « aucune page de « AIP for PORTUGAL » ») are the reason in clear and stay, cleaned
        raise Refused('unrecognised', (_own(e) if EAIP_OWN.match(str(e)) else '') or WORDS['eaip'], EXPECTED) from None
    return {'source': 'navpt', 'zone': 'pt', 'name': 'navpt_eaip.zip' if kind == 'zip' else 'navpt_eaip.iso', 'cycle': issue}


def _airac_ids(today=None):
    """Les identifiants EUROCONTROL du cycle en vigueur et du suivant (« 2611 », « 2612 » : année sur deux chiffres, numéro du cycle)."""
    import datetime
    import aero_cycles
    today = today or datetime.date.today()
    out = []
    for iso in (aero_cycles.airac_start(today), aero_cycles.airac_start(today + datetime.timedelta(days=28))):
        d = datetime.date.fromisoformat(iso)
        first = datetime.date.fromisoformat(aero_cycles.airac_start(datetime.date(d.year, 1, 1)))
        if first.year < d.year:
            first += datetime.timedelta(days=28)
        out.append(f'{d.year % 100:02d}{(d - first).days // 28 + 1:02d}')
    return out


def _pdf_first(path, data):
    """The first slice of a PDF of the ENR (at most 201 pages, by the bounded child of pdf_guard): (texts, total number of pages)."""
    import pdf_guard
    try:
        result = pdf_guard.read_text(data, path, count=201, timeout=AIP_BE_TIMEOUT)
        return result['texts'], result['pages']
    except pdf_guard.PdfError as e:
        raise Refused('unrecognised', f'PDF non lu : {_own(e, data)}', EXPECTED, code=f'pdf-{e.reason}') from None


def _pdf_rest(path, data, texts, total):
    """The pages after the first slice, in bounded slices (200) under ONE global deadline: the whole document or a refusal, never the first pages published as a country source."""
    import pdf_guard
    texts = list(texts)
    deadline = time.monotonic() + 120
    try:
        while len(texts) < total:
            count = min(200, total - len(texts))
            remaining = deadline - time.monotonic()
            if remaining < 1:
                raise pdf_guard.PdfError('timeout', 'délai global dépassé')
            part = pdf_guard.read_text(data, path, first=len(texts), count=count, timeout=min(AIP_BE_TIMEOUT, remaining))
            if time.monotonic() > deadline:
                raise pdf_guard.PdfError('timeout', 'délai global dépassé')
            if part['pages'] != total or len(part['texts']) != count:
                raise Refused('unrecognised', 'lecture incomplète', EXPECTED, code='pdf-output')
            texts.extend(part['texts'])
    except pdf_guard.PdfError as e:
        raise Refused('unrecognised', f'PDF non lu : {_own(e, data)}', EXPECTED, code=f'pdf-{e.reason}') from None
    return texts


def _pdf_enr_texts(path, data):
    """The first slice of the texts (the identification reads no more): kept under its name for the Belgian reader."""
    return _pdf_first(path, data)[0]


def _direction_native(path,data,keep=8):
    import pdf_guard
    from aip_pdf_directions import capture
    if os.path.getsize(path)>32*1024*1024:raise Refused('unrecognised','ENR positioned input exceeds bounds',EXPECTED,code='bad-values')
    try:
        with open(path,'rb') as file:body=file.read(32*1024*1024+1)
        return capture(body,data,keep=keep)
    except pdf_guard.PdfError as error:
        raise Refused('unrecognised',_own(error,data),EXPECTED,code='pdf-'+error.reason) from None
    except ValueError as error:
        _said('direction', error, data)
        raise Refused('unrecognised',WORDS['bad-values'],EXPECTED,code='bad-values') from None


def _profiled_pdf(path, data, today, texts, total):
    """SOG-0741: a PDF of the ENR read by the PROFILE that owns it — no « if the source is X » here: every profile that takes a deposit of a PDF (`intake` holds deposit-pdf) and whose reader is of the contract v1 is asked whether the printed pages are its own (the State, the publisher, the ENR heading, the amendments); one owner reads, two owners refuse, none: None (the Belgian reader, of the old contract, is asked next). The native evidence of the direction columns is taken from the original by the bounded child BEFORE the reading (a lazy evidence is ignored in silence by the readers), when the profile declares a direction layout. Rend { source, zone, name, cycle, pdf_enr, <source>: {...} } or None."""
    from aip import common, readers, sets, sources
    profiles = sources.load()
    owned, found = [], {}
    for sid in sorted(profiles):
        p = profiles[sid]
        if 'deposit-pdf' not in p['intake'] or readers.contract_of(p['reader']) != 'v1' or 'until' in sets.Rule(p).names:      # a name with an end date cannot be written from a deposit
            continue
        reader = readers.load(p['reader'])
        try:
            found[sid] = reader.identify(texts[:reader.MAX_PAGES], p)
        except common.Refusal as r:
            if r.reason == 'not-enr':
                continue      # not the pages of this State: the next profile
        except Exception:      # any other failure of a reader on pages that it did not expect: NOT its pages (closed failure, never an error up to the server)
            continue
        owned.append(sid)      # its pages (or defective pages of its State: the reading says why)
    if not owned:
        return None
    if len(owned) > 1:
        raise Refused('unrecognised', 'ce PDF ressemble à plusieurs sources (' + ', '.join(owned) + ')', EXPECTED, code='ambiguous')
    sid = owned[0]
    p = profiles[sid]
    reader = readers.load(p['reader'])
    if not isinstance(total, int) or not 1 <= total <= reader.MAX_PAGES:
        raise Refused('unrecognised', 'trop de pages pour cette source', EXPECTED, code='too-many-pages')
    if len(texts) != min(201, total):
        raise Refused('unrecognised', 'lecture incomplète', EXPECTED, code='pdf-output')
    part = (found.get(sid) or {}).get('part')
    if part is not None and part not in (p.get('layout') or {}).get('parts', ['3.2']):      # the part is known from the identification: no positioned reading for a page that gives no routes
        raise Refused('unrecognised', f'ENR {part} : cette page ne sert pas au calcul des routes', EXPECTED, code='not-routes')
    if (p.get('layout') or {}).get('atomicCollection') and found.get(sid):      # a piece of a collection (one document, one route): put in reserve, nothing is read further, nothing is installed
        ident = found[sid]
        return {'source': sid, 'zone': p['zone'], 'name': None, 'cycle': None, 'stage': {'route': ident['amendments'][0]['route'], 'date': common.day_of(ident['latest']['date']).isoformat(), 'amdt': ident['latest']['amdt'], 'pages': total}}
    texts = _pdf_rest(path, data, texts, total)
    day = today or datetime.date.today()
    native = _direction_native(path, data) if (p.get('layout') or {}).get('directionMode') else None
    rule = sets.Rule(p)
    try:
        g, n_points, n_segments, info, (eff, dep) = common.convert(reader, p, rule, texts, day, native=native)
    except common.Refusal as r:
        raise Refused('unrecognised', r.message, EXPECTED, code=r.reason) from None
    if (g.get('skipped') or {}).get('requires_collection'):
        raise Refused('unrecognised', 'ce document est une pièce d’une collection : une voie seule ne remplace pas le jeu national', EXPECTED, code='collection-required')
    g.setdefault('editionVerified', False)      # the lifecycle never says that the edition of a deposited PDF is the one in force at the publisher (the dates are the printed ones: lot A, kept for every profile)
    dates = {rule.start: eff, **({'deposit': dep} if 'deposit' in rule.names else {})}
    status = rule.status(dates, day)
    return {'source': sid, 'zone': p['zone'], 'name': rule.file_name(**dates), 'cycle': status['cycle'], 'pdf_enr': sid,
            sid: {'geojson': g, 'points': n_points, 'segments': n_segments, 'info': info, 'effective': eff, 'deposited': dep, 'today': day}}


def _profiled_package(path, today, names=None):
    """SOG-0743: a PACKAGE of an eAIP (a zip) read by the PROFILE that owns it — no « if the source is X » here: every profile that takes a deposit of a package (`intake` holds deposit-package, `members` names its pages) whose reader is of the contract v1-package owns the zip when EVERY member that it names is in the archive, under one folder. The members are read once, bounded, without extracting anything (`aip.package.read_members`); the reader says the edition and the legs; the common part checks and writes them (`aip.common.convert_package`). Two profiles that own the same zip: refused, saying which."""
    from aip import common, package, readers, sets, sources
    profiles = sources.load()
    candidates = {}
    for sid in sorted(profiles):
        p = profiles[sid]
        if 'deposit-package' not in p['intake'] or not p.get('members') or readers.contract_of(p['reader']) != 'v1-package' or 'until' in sets.Rule(p).names:
            continue
        flat = [n for v in p['members'].values() for n in ([v] if isinstance(v, str) else v)]
        if names is not None and not all(any(n.endswith(m) for n in names) for m in flat):      # the names of the archive are already read by the caller: a profile whose member is nowhere in them cannot own it (a NECESSARY test; the root test below stays the judge)
            continue
        candidates[sid] = flat
    owned = []
    if candidates:
        try:
            with package.Package(path) as pkg:      # the archive is opened ONCE for every candidate profile (K168: the directory of a zip is not built again for each profile)
                owned = [sid for sid, flat in candidates.items() if len(pkg.roots(flat)) >= 1]
        except common.Refusal:
            return None      # an archive that the package reader does not take: not a package of an eAIP
    if not owned:
        return None
    if len(owned) > 1:
        raise Refused('unrecognised', 'ce paquet ressemble à plusieurs sources (' + ', '.join(owned) + ')', EXPECTED, code='ambiguous')
    sid = owned[0]
    p = profiles[sid]
    rule, reader, day = sets.Rule(p), readers.load(p['reader']), today or datetime.date.today()
    try:
        members = package.read_members(path, p)
        g, n_points, n_segments, info, (eff, dep) = common.convert_package(reader, p, rule, members, day)
    except common.Refusal as r:
        raise Refused('unrecognised', r.message, EXPECTED, code=r.reason, source=sid) from None      # SOG-0766: the profile that owns the package is named: its refusal is noted
    g['packageEditionVerified'] = True      # the edition is the one PRINTED on the cover of the package
    g.setdefault('editionVerified', False)      # the lifecycle never says that the package is the edition in force at the publisher
    dates = {rule.start: eff, **({'deposit': dep} if 'deposit' in rule.names else {})}
    status = rule.status(dates, day)
    return {'source': sid, 'zone': p['zone'], 'name': rule.file_name(**dates), 'cycle': status['cycle'], 'pdf_enr': sid, 'raw_ext': 'zip',
            sid: {'geojson': g, 'points': n_points, 'segments': n_segments, 'info': info, 'effective': eff, 'deposited': dep, 'today': day}}


def _aim_be(path, data, today, texts=None):
    """SOG-0541 : un PDF de l'ENR 3 de l'AIP de Belgique et du Luxembourg, reconnu par le TITRE écrit dedans (jamais par son nom), lu par le sous-processus borné de pdf_guard (jamais ici). Rend { source: 'aimbe', zone: 'be', name, cycle, aimbe: { geojson, … } } ; None si le titre n'est pas celui d'une partie de l'ENR 3 ; Refused (`code`) pour une partie qui ne sert pas aux routes (ENR 3.1, 3.3, 3.4 : rien n'est lu ni gardé), un PDF sans date d'amendement lisible ou plus de deux cycles à l'avance, un PDF que la lecture n'a pas pu ouvrir."""
    import aim_be_enr
    if texts is None:
        texts = _pdf_enr_texts(path, data)
    try:
        info = aim_be_enr.identify(texts)
    except aim_be_enr.Refusal as r:
        if r.reason == 'not-enr' and not any(l.strip().startswith('ENR 3.') for t in texts[:1] for l in t.splitlines()[:10]):
            return None          # un PDF quelconque : le refus d'avant
        raise Refused('unrecognised', r.message, EXPECTED, code=r.reason) from None
    if info['part'] != '3.2':
        raise Refused('unrecognised', f'ENR {info["part"]} : cette page ne sert pas au calcul des routes', EXPECTED, code='not-routes')
    day = today or datetime.date.today()
    try:
        g, n_points, n_segments, info, (eff, dep) = aim_be_enr.convert(texts, day)
    except aim_be_enr.Refusal as r:
        raise Refused('unrecognised', r.message, EXPECTED, code=r.reason) from None
    return {'source': 'aimbe', 'zone': 'be', 'name': aim_be_enr.file_name(eff, dep), 'cycle': aim_be_enr.status(eff, dep, day)['cycle'], 'aimbe': {'geojson': g, 'points': n_points, 'segments': n_segments, 'info': info, 'effective': eff, 'deposited': dep, 'today': day}}


def _pelicandromes(path):
    """Le YAML des positions de chargement des pélicandromes de l'auteur, reconnu par son CONTENU (jamais par son nom) : un texte UTF-8 de PELICAN_MAX octets au plus, sa clé `schema` dit `pelicandromes`, et le lecteur
    du lanceur (tools/regen/pelican.py, la grammaire YAML réduite) l'accepte (schéma, version 1, datum, nombres) ; None quand ce n'est pas un tel fichier, Refused quand c'en est un que son lecteur refuse. Posé sous le nom que
    le lecteur lit (`pelicandromes_positions.yaml`, data/local/upload/) : le travail `pelican/import` le prend là comme dans Téléchargements."""
    if os.path.getsize(path) > PELICAN_MAX:
        return None
    with open(path, 'rb') as f:
        raw = f.read(PELICAN_MAX + 1)
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return None
    if '\x00' in text or not PELICAN_SCHEMA.search(text):
        return None
    from regen import pelican
    try:
        pelican.compile_file(text, {'name': 'pelicandromes_positions.yaml', 'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}, 'fr')
    except pelican.Refused as r:
        raise Refused('unrecognised', str(r)[:200], EXPECTED, code='bad-values') from None
    return {'source': 'pelicandromes', 'zone': '', 'name': 'pelicandromes_positions.yaml', 'cycle': None}


def _scoop_ono(texts):
    """L'ordre d'opérations national feux de forêt (l'ONO FDF), reconnu par son CONTENU : l'annexe des zones d'écopage, trouvée à l'en-tête de son tableau (`Zone Département Nom Latitude Longitude`), jamais par un numéro de page ni
    par le nom ; le lecteur (tools/regen/scoop.py) cherche la même chose. Posé sous le nom `ONO.pdf` (data/local/upload/ : le motif que `scoop/import` lit) ; le document officiel à en-tête reste au poste. None sinon."""
    from regen import scoop
    if any(scoop.HEADER.match(scoop.fold(ln)) for t in texts for ln in str(t).split('\n')):
        return {'source': 'scoop', 'zone': '', 'name': 'ONO.pdf', 'cycle': None}
    return None


def form_not_taken(target, path):
    """SOG-0861 : la liste des formes que le profil `target` prend (`takes`, tirée de la liste fermée FORMS) quand le fichier `path` est un PDF ou un zip que son `intake` ne prend pas ; None sinon (pas d'en-tête, forme illisible, source inconnue, autre type de fichier, forme prise). Les 5 premiers octets du FICHIER reçu seulement : ni le flux ni le contenu ne sont lus ; l'en-tête ne choisit rien d'autre que ce refus."""
    if not isinstance(target, str) or not TARGET.fullmatch(target):
        return None
    from aip import sources
    profile = sources.load().get(target)
    if not profile:
        return None
    with open(path, 'rb') as f:
        head = f.read(5)
    form = next((name for name, magic, _ in FORMS if magic and head.startswith(magic)), None)
    if form is None:
        return None
    takes = [name for name, _, way in FORMS if way in profile.get('intake', [])]
    return None if form in takes else takes


def _bhansa_ad(path, data, today, texts):
    """SOG-0917: an AD 4 sheet of Bosnia and Herzegovina (the PDF of BHANSA), recognised by the TITLE printed in it (never by its name), read by the bounded child of pdf_guard. Rends
    { source: 'bhansa', zone: 'ba', name, cycle: None, bhansa: { icao, circuit, sheet, deposited } } ; None when the first page does not open an AD 4 sheet of that AIP; Refused otherwise.
    Only the FACTS are kept (tools/bhansa_facts.py): the PDF is not."""
    import bhansa_ad
    import bhansa_facts
    lines = [' '.join(l.split()) for l in (texts[0].splitlines()[:6] if texts and isinstance(texts[0], str) else [])]
    if not any(bhansa_ad._HEAD.fullmatch(l) for l in lines):
        return None
    try:
        circuit = bhansa_ad.circuit(texts)
        sheet = bhansa_ad.identify(texts)['latest']
    except bhansa_ad.Refusal as r:
        raise Refused('unrecognised', r.message, EXPECTED, code=r.reason) from None
    day = (today or datetime.date.today()).isoformat()
    name = bhansa_facts.file_name(circuit['icao'], sheet['date'], day)
    if name is None:
        raise Refused('unrecognised', 'AD 4 sheet: a value read is not valid', EXPECTED, code='bad-values')
    return {'source': 'bhansa', 'zone': 'ba', 'name': name, 'cycle': None, 'bhansa': {'icao': circuit['icao'], 'circuit': circuit, 'sheet': sheet, 'deposited': day}}


def recognise(path, hint='', today=None, data=None):
    """Ce que le CONTENU du fichier dit : { source, zone, name (le nom canonique que base/pickup retrouve), cycle } ; lève Refused (type, unrecognised). Un zip : la liste de ses membres seulement."""
    with open(path, 'rb') as f:
        head = f.read(8)
    if head[:4] == b'PK\x03\x04':
        dirinfo = _directory(path)
        if dirinfo and (dirinfo[0] > MAX_MEMBERS or dirinfo[1] > CD_MAX):
            raise Refused('unrecognised', 'trop de membres', EXPECTED)        # avant de construire l'annuaire : ZipFile le lit entier en mémoire
        try:
            z = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError):
            raise Refused('type', 'zip illisible') from None
        with z:
            infos = z.namelist()
            if len(infos) > MAX_MEMBERS:
                raise Refused('unrecognised', 'trop de membres', EXPECTED)
            names = set(infos)
            if len(infos) == 3 and len(names) == 3 and {'manifest.json', ROUTE_CORE_LICENCES} <= names and len(names & set(ROUTE_CORE_MODULES)) == 1:      # le complément du moteur de route (la Ferme) : l'annuaire EXACTEMENT (manifeste, licences, un module de la liste fermée), les tailles déclarées bornées, le contenu jamais lu
                limits = {'manifest.json': ROUTE_CORE_MANIFEST_MAX, ROUTE_CORE_LICENCES: ROUTE_CORE_LICENCES_MAX}
                limits.update({n: ROUTE_CORE_MODULE_MAX for n in names & set(ROUTE_CORE_MODULES)})
                if any(i.file_size > limits[i.filename] for i in z.infolist()):
                    raise Refused('unrecognised', 'complément du moteur de route : fichier plus gros que prévu', EXPECTED)
                return {'source': 'route_core', 'zone': '', 'name': 'route-core.zip', 'cycle': ''}
            pkg = _eaip_package(path, [i for i in infos], 'zip')
            if pkg:
                return pkg
            try:
                import lfv_eaip
                if lfv_eaip.COVER in names and lfv_eaip.ENR44 in names:
                    return {'source': 'lfv', 'zone': 'se', 'name': 'AIP_OFFLINE.zip', 'cycle': None}
            except ImportError:
                pass
            rec = _profiled_package(path, today, names)      # SOG-0743 : le paquet complet d'un eAIP que le PROFIL d'un État reconnaît à ses membres
            if rec:
                return rec
            sub = SUB_NAME.fullmatch(hint or '')                  # SOG-0273 : l'abonnement NASR COMPLET (un seul fichier, ses jeux CSV dans CSV_Data/) : le nom dit le cycle, le contenu dit que c'en est un
            if sub and any(INNER_MEMBER.fullmatch(n) for n in names) and 'FIX.txt' in names:
                iso = _date_ok(sub.group(1))
                if iso:
                    return {'source': 'faa', 'zone': 'us', 'name': f'28DaySubscription_Effective_{iso}.zip', 'cycle': iso}
            nasr = NASR_NAME.match(hint or '')                    # le NASR de la FAA (SOG-0219 : la page de l'abonnement refuse le lanceur, le fichier se dépose à la main) : le contenu dit le jeu, le nom dit le cycle
            if nasr and NASR_MEMBER[nasr.group(4)] in names:
                months = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
                if nasr.group(2) in months:
                    iso = _date_ok(f'{nasr.group(3)}-{months.index(nasr.group(2)) + 1:02d}-{nasr.group(1)}')
                    if iso:
                        return {'source': 'faa', 'zone': 'us', 'name': f'{nasr.group(1)}_{nasr.group(2)}_{nasr.group(3)}_{nasr.group(4)}_CSV.zip', 'cycle': iso}
            book = 'rad' if RAD_NAME.match(hint or '') else 'fra' if FRA_NAME.match(hint or '') else ''
            if book and '[Content_Types].xml' in names and 'xl/workbook.xml' in names:          # SOG-0237 : un classeur d'EUROCONTROL (RAD, points FRA) : posé sous son nom d'origine, que route/import-rad lit comme Téléchargements
                return {'source': 'eurocontrol_rad', 'kind': book, 'zone': '', 'name': re.sub(r' \(\d+\)(?=\.xlsx$)', '', hint, flags=re.I), 'cycle': None}
            fra = [(n, m.group(1), m.group(2)) for n in names if (m := FRA_MEMBER.match(n))]
            if len(fra) >= 2 and '[Content_Types].xml' not in names:       # une archive de classeurs FRA : ceux du cycle en vigueur et du suivant, reconnus par leur nom de membre
                ids = _airac_ids(today)
                take = [(n, base) for n, base, cid in fra if cid in ids]
                if len(take) > FRA_TAKE_MAX:          # Sécurisation (12/11) : une vraie archive en porte UN par cycle ; plus de deux = refusé, en le disant
                    raise Refused('unrecognised', f'trop de classeurs FRA du cycle dans cette archive ({len(take)} : une archive en contient un par cycle : le cycle en vigueur et le suivant, deux au plus)', EXPECTED)
                if not take:
                    raise Refused('unrecognised', f'aucun classeur FRA du cycle en vigueur ({ids[0]}) ni du suivant ({ids[1]}) dans cette archive', EXPECTED)
                return {'source': 'eurocontrol_rad', 'kind': 'fra', 'zone': '', 'name': take[0][1], 'cycle': None, 'take': take}
            sia = sorted(m.group(1) for n in names if (m := SIA_MEMBER.match(n)))
            if sia:
                return {'source': 'sia', 'zone': 'fr', 'name': f'export_xml_bd_SIA_{sia[-1]}.zip', 'cycle': sia[-1]}
            nats = [(m.group(1).upper(), _date_ok(m.group(2))) for n in names if (m := NATS_MEMBER.match(n)) and not re.search(r'DIFF|DELTA', n, re.I)]
            nats = [x for x in nats if x[1]]
            if nats:
                kind, date = sorted(nats, key=lambda x: x[1])[-1]
                return {'source': 'nats', 'zone': 'gb', 'name': f'EG_{kind}_DS_{date.replace("-", "")}_XML.zip', 'cycle': date}
        raise Refused('unrecognised', 'le contenu de ce zip ne ressemble à aucune source attendue', EXPECTED)
    if os.path.getsize(path) > 0x8006:          # une image ISO seule (SOG-0244) : « CD001 » au secteur 16, ce que ni le zip ni le JSON ni le PDF ne disent
        with open(path, 'rb') as f:
            f.seek(0x8000)
            vd = f.read(8)
        if vd[1:6] == b'CD001':
            return _eaip_package(path, [], 'iso')
    first = head.lstrip()[:1]
    if first in (b'{', b'['):
        m = OPENAIP_NAME.match(hint or '')
        if not m:
            raise Refused('unrecognised', 'un JSON dont le nom n’est pas « <pays>_<asp|apt|nav|rpp>.geojson » : pas un export d’openAIP', EXPECTED)
        return {'source': 'openaip', 'zone': m.group('cc').lower(), 'name': f'{m.group("cc").lower()}_{m.group("layer").lower()}.{m.group("ext").lower()}', 'cycle': None}
    import registry_fr
    if head[:4] not in (b'PK', b'%PDF') and registry_fr.sniff(open(path, 'rb').read(4096)):          # SOG-0270 : l'export du registre français des immatriculations, reconnu par son EN-TÊTE ; le fichier d'origine n'est jamais gardé : seul son dérivé à cinq colonnes l'est (data/local/registry/)
        return {'source': 'registry_fr', 'zone': '', 'name': registry_fr.OUT_NAME, 'cycle': None, 'derive': True}
    if (first == b'<' or head.startswith(b'\xef\xbb\xbf<')) and os.path.getsize(path) <= 4 * 1024 * 1024:      # SOG-0368 : une page de l'eAIP d'Islande enregistrée à la main (l'ENR 4.4 ou une page de route de l'ENR 3.2), reconnue par son CONTENU (le repli quand la prise d'Avians échoue) ; rangée sous un nom canonique, lue par aero_fetch.avians, jamais publiée
        import avians_eaip
        with open(path, 'rb') as f:
            page = f.read(4 * 1024 * 1024 + 1).decode('utf-8', 'replace')
        try:
            rec = avians_eaip.recognise(page)
        except ValueError:
            rec = None
        if rec:
            return {'source': 'avians', 'zone': 'is', 'name': 'avians_is_enr_4.4.html' if rec[0] == 'points' else f'avians_is_enr_3.2_{rec[1]}.html', 'cycle': None}
    if first not in (b'{', b'[', b'<') and head[:4] not in (b'PK\x03\x04', b'%PDF'):      # le YAML des pélicandromes (un texte) : reconnu par son contenu
        rec = _pelicandromes(path)
        if rec:
            return rec
    # SOG-0253 (RETIRÉ le 20 déc. 2026 : plus d'extracteur, le XML `VfrCircuits` n'est plus reconnu ni gardé ; un tel fichier tombe plus bas, « non reconnu »)
    m = BASULM_HINT.fullmatch(hint or '')
    if m and (first == b'<' or head.startswith(b'\xef\xbb\xbf<')) and os.path.getsize(path) <= BASULM_MAX:      # SOG-0846 : l'export BASULM (KML ou GPX) CHOISI sur la ligne des plans d'eau : le nom est l'indice que la page donne (« basulm.kml »), la RACINE doit lui répondre ; gardé tel quel (data/local/upload/basulm.<ext>, un dossier que le verbe basulm/import lit comme Téléchargements) ; ni DOCTYPE ni entité
        with open(path, 'rb') as f:
            body = f.read(4096).upper()
        if (b'<KML' if m.group(1).lower() == 'kml' else b'<GPX') in body and b'<!DOCTYPE' not in body and b'<!ENTITY' not in body:
            return {'source': 'basulm', 'zone': '', 'name': f'basulm.{m.group(1).lower()}', 'cycle': None}
        raise Refused('unrecognised', 'ce fichier ne ressemble pas à un export BASULM (KML ou GPX attendu)', EXPECTED)
    if head[:4] == b'%PDF' and re.fullmatch(r'MIAM_OACI_ENR 5\.7(?: \(\d+\))?\.pdf', hint or '', re.I):      # SOG-0273 : l'ENR 5.7 du MIAM (CD DIRCAM du SIA, sorti du zip par la page) : gardé tel quel ; c'est la PAGE qui le lit (pdf.js → miam-enr-5-7-tracks.xml), le lanceur n'a pas de lecteur de PDF
        return {'source': 'dircam', 'zone': 'fr', 'name': 'MIAM_OACI_ENR 5.7.pdf', 'cycle': None}
    if head[:4] == b'%PDF' and re.fullmatch(r'ENR-5-2(?: \(\d+\))?\.pdf', hint or ''):         # l'ENR 5.2 de l'AIP militaire britannique (SOG-0234 : le serveur coupe la connexion TLS du lanceur)
        return {'source': 'ukmil', 'zone': 'gb', 'name': 'ENR-5-2.pdf', 'cycle': None}
    if head[:4] == b'%PDF' and AVIANS_PDF.fullmatch(hint or ''):      # SOG-0368 : le PDF de l'eAIP d'Islande est refusé (pas de second lecteur pour un repli), en disant QUOI déposer
        raise Refused('unrecognised', 'c’est le PDF ; ici c’est la PAGE de l’eAIP d’Islande qui se dépose : ouvrez-la par le lien de la carte, puis Enregistrer sous…', EXPECTED)
    if head[:4] == b'%PDF' and data:          # SOG-0541 : l'ENR 3.2 de l'AIP de Belgique et du Luxembourg (le PDF de l'EAD), reconnu par son TITRE écrit dedans
        texts, total = _pdf_first(path, data)
        rec = _profiled_pdf(path, data, today, texts, total)
        if rec:
            return rec
        rec = _aim_be(path, data, today, texts)
        if rec:
            return rec
        rec = _bhansa_ad(path, data, today, texts)
        if rec:
            return rec
        if os.path.getsize(path) <= SCOOP_MAX:
            rec = _scoop_ono(texts)
            if rec:
                return rec
    if head[:4] == b'%PDF' or first == b'<':
        raise Refused('unrecognised', 'ce type de fichier (PDF, XML seul) n’est pas pris par cet envoi', EXPECTED)
    raise Refused('type', 'ni zip, ni JSON, ni PDF, ni XML')


def _registry_models(base, publish):
    """SOG-0341 lot 5a : la table « modèle du registre → codes OACI candidats » (tools/registry_models.py) refaite avec le registre ; { lines, published?, why? } — jamais une exception (sans Doc 8643 sur ce poste : { lines: 0, why: 'no-doc' })."""
    import registry_models
    try:
        return registry_models.update(base, publish)
    except OSError:
        return {'lines': 0, 'why': 'write'}


def _publish_registry(base):
    """SOG-0341 : le registre dérivé (cinq colonnes) écrit dans le dépôt des données, registry/fr_immat.json ; { published: True } ou { published: False, why } — 'no-repo' (data/ n'est pas un dépôt git : rien à partager), 'merge-pending' (une fusion attend : rien n'est
    écrit dans data/), ou le code d'un refus de la revalidation. Le fichier n'est envoyé qu'à « Synchroniser » (data_sync.GESTURE_ONLY)."""
    import data_sync
    import registry_fr
    try:
        if not data_sync.is_repo(base):
            return {'published': False, 'why': 'no-repo'}
        if data_sync.merge_pending(base):
            return {'published': False, 'why': 'merge-pending'}
        res = registry_fr.publish(os.path.join(base, 'local', 'registry'), base)
        return {**res, 'models': _registry_models(base, True)}
    except registry_fr.RegistryError as e:
        return {'published': False, 'why': e.code}
    except OSError:
        return {'published': False, 'why': 'write'}


def _write_aimbe(base, info, size, digest):
    return _write_pdf_enr(base, info, size, digest, 'aimbe')


def _write_bhansa(base, info, size, digest):
    """SOG-0917: the facts of the sheet, in data/sia/zones/ba/ (tools/bhansa_facts.py: the name, the validated document, one set kept per aerodrome); the PDF is not kept."""
    import bhansa_facts
    a = info['bhansa']
    try:
        res = bhansa_facts.write(base, a['icao'], a['circuit'], a['sheet'], a['deposited'])
    except ValueError:
        raise Refused('unrecognised', 'AD 4 sheet: a value read is not valid', EXPECTED, code='bad-values') from None
    c = a['circuit']
    return {'ok': True, 'source': 'bhansa', 'zone': 'ba', 'name': res['name'], 'size': size, 'replaced': True, 'sha256': digest, 'icao': a['icao'], 'circuit': c['state'], 'amdt': a['sheet']['amdt'],
            'date': a['sheet']['date'], 'kept': res['state'] == 'new'}


def _write_pdf_enr(base, info, size, digest, source):
    """SOG-0766 : l'écrivain commun, avec le dernier refus de la source noté quand il refuse (un code de la table close `aip.common.REFUSAL_FAMILY`) et effacé, avec le jeu candidat, quand le dépôt aboutit."""
    from aip.common import REFUSAL_FAMILY
    try:
        result = _write_pdf_enr_set(base, info, size, digest, source)
    except Refused as r:
        edition = ((info.get(source) or {}).get('effective') if isinstance(info.get(source), dict) else None)
        if r.code in REFUSAL_FAMILY:
            refusals.note(base, source, r.code, edition if isinstance(edition, str) else None)
        raise
    refusals.clear(base, source)
    return result


def _write_pdf_enr_set(base, info, size, digest, source):
    """Atomic private-source writer and existing two-set retention for ENR PDFs. A profile (contract v1) says the name of the file, the dates and the state of its sets (aip/sets.py); the Belgian reader, of the old contract, says them itself. A profile that declares a direction layout is NEVER installed with a leg whose direction is unread (`unread-direction`: the candidate stays under data/local/directions/), whether or not the reading attached an audit."""
    import aim_be_enr
    from aip import common, readers, sets, sources
    profile = sources.load().get(source)
    rule = None
    if profile is not None and readers.contract_of(profile['reader']) in ('v1', 'v1-package'):
        rule, zone = sets.Rule(profile), profile['zone']
        if rule.dates_of(info.get('name', '')) is None:
            raise Refused('unrecognised', 'nom de dérivé ENR refusé', EXPECTED, code='bad-values')
    elif source == 'aimbe' and aim_be_enr.FILE.fullmatch(info.get('name', '')):
        zone = 'be'
    else:
        raise Refused('unrecognised', 'nom de dérivé ENR refusé', EXPECTED, code='bad-values')
    a = info[source]
    required = a['geojson'].get('directionAudit', {}).get('required') or bool(profile and (profile.get('layout') or {}).get('directionMode'))
    if required:
        from route_engine.directions import valid_metadata
        airways=[f['properties'] for f in a['geojson'].get('features',[]) if f.get('properties',{}).get('sog')=='airway']
        unknown=sum(p.get('dir') not in ('F','B','FB') or not valid_metadata(p) for p in airways)
        if unknown:
            raise Refused('unrecognised',f'ENR direction incomplete: {unknown}/{len(airways)} segment(s) unread; source not installed',EXPECTED,code='unread-direction')
    folder = os.path.join(base, 'sia', 'zones', zone)
    os.makedirs(folder, exist_ok=True)
    if os.path.commonpath([os.path.realpath(folder), base]) != base:
        raise OSError('dossier hors de data/')
    try:
        body = json.dumps(a['geojson'], ensure_ascii=False, allow_nan=False).encode('utf-8')      # jamais « Infinity » ou « NaN » : safe_json refuserait le fichier et la zone ne se lirait plus (revue de Sécurisation)
    except ValueError:
        raise Refused('unrecognised', 'une valeur lue n’est pas un nombre fini : le jeu n’est pas pris', EXPECTED, code='bad-values') from None
    part = os.path.join(folder, f'.recv-{secrets.token_hex(6)}.part')
    try:
        with open(part, 'wb') as out:
            out.write(body)
        os.replace(part, os.path.join(folder, info['name']))
    finally:
        _drop(part)
    sets_found = {}
    for n in os.listdir(folder):
        p = os.path.join(folder, n)
        if not (os.path.isfile(p) and not os.path.islink(p)):
            continue
        if rule is not None:
            d = rule.dates_of(n)
            key, second = (d[rule.start].isoformat(), d.get('deposit', d[rule.start]).isoformat()) if d else (None, None)
        else:
            m = aim_be_enr.FILE.fullmatch(n)
            key, second = (m.group(1), m.group(2)) if m else (None, None)
        if key:
            sets_found.setdefault(key, []).append((second, n))
    keep = set()
    for eff in sorted(sets_found, reverse=True)[:common.KEEP_SETS]:
        keep.add(max(sets_found[eff])[1])
    for names in sets_found.values():
        for _, n in names:
            if n not in keep:
                _drop(os.path.join(folder, n))
    if rule is not None:
        st = rule.status({rule.start: a['effective'], **({'deposit': a['deposited']} if 'deposit' in rule.names else {})}, a['today'])
    else:
        st = aim_be_enr.status(a['effective'], a['deposited'], a['today'])
    return {'ok': True, 'source': source, 'zone': zone, 'name': info['name'], 'size': size, 'replaced': True, 'sha256': digest, 'cycle': st['cycle'], 'effective': st['effective'], 'deposited': st['deposited'], 'state': st['state'], 'expires': st['expires'],
            'amendment': a['geojson']['amendment'], 'routes': a['geojson']['routes'], 'points': a['points'], 'segments': a['segments'], 'unjoined': a['geojson']['skipped']['unjoined'], 'kept': sorted(keep)}


COLLECTION_FOLDER = ('local', 'collections')
COLLECT_PIECES = 120               # pieces of one collection (Finland: 28)
COLLECT_PIECE = 32 * 1024 * 1024      # one piece in reserve: what the positioned reading takes
COLLECT_SOURCE = 512 * 1024 * 1024      # the reserve of one source
COLLECT_ALL = 2 * 1024 * 1024 * 1024      # all the reserves
COLLECT_FREE = 1024 * 1024 * 1024      # free space that must stay on the disk after a piece
COLLECT_AGE = 7 * 86400                # a piece waits at most seven days
COLLECT_TIME = 20 * 60                 # the assembly: at most twenty minutes
PIECE_NAME = re.compile(r'[0-9a-f]{64}\.pdf\Z')
SIDE_NAME = re.compile(r'[0-9a-f]{64}\.json\Z')
SOURCE_ID = re.compile(r'[a-z][a-z0-9_]{1,23}\Z')
COLLECT_LOCK = threading.Lock()


def _reserve(data, source, create=False):
    """The folder of the reserve of a source: data/local/collections/<source>, a real folder inside data/ (never a link, never outside)."""
    base = os.path.realpath(data)
    if not isinstance(source, str) or not SOURCE_ID.match(source):
        raise Refused('unrecognised', 'source inconnue', EXPECTED, code='bad-values')
    folder = os.path.join(base, *COLLECTION_FOLDER, source)
    if create:
        os.makedirs(folder, exist_ok=True)
    try:
        outside = os.path.lexists(folder) and (os.path.islink(folder) or os.path.commonpath([os.path.realpath(folder), base]) != base)
    except ValueError:      # another drive (a junction): outside
        outside = True
    if outside:
        raise OSError('réserve hors de data/ ou lien')
    return folder


def _files(folder):
    """[(name, path, size, mtime)] of the regular files of the reserve that have a name of the reserve (a piece, its note, a part in writing)."""
    out = []
    try:
        for entry in os.scandir(folder):
            if entry.is_file(follow_symlinks=False) and (PIECE_NAME.match(entry.name) or SIDE_NAME.match(entry.name) or entry.name.startswith('.recv-') and entry.name.endswith('.part')):
                st = entry.stat(follow_symlinks=False)
                out.append((entry.name, entry.path, st.st_size, st.st_mtime))
    except OSError:
        pass
    return out


def _tidy(folder):
    """Out of THIS folder only: the pieces and notes older than seven days, the parts older than an hour."""
    now = time.time()
    for name, path, _size, mtime in _files(folder):
        if now - mtime > (3600 if name.endswith('.part') else COLLECT_AGE):
            _drop(path)


def _all_size(base):
    total = 0
    root = os.path.join(base, *COLLECTION_FOLDER)
    try:
        for entry in os.scandir(root):
            if entry.is_dir(follow_symlinks=False):
                total += sum(f[2] for f in _files(entry.path) if PIECE_NAME.match(f[0]))
    except OSError:
        pass
    return total


def stage_piece(data, source, zone, tmp, digest, size, meta):
    """Puts a piece of a collection in RESERVE (data/local/collections/<source>/<sha256>.pdf, the name is the hash and nothing else) and notes what the identification read (route, date, amendment, pages): nothing is converted, nothing is installed. The bounds are checked at the RECEPTION, under one lock: a piece of at most 32 MB, 120 pieces, 512 MB for the source, 2 GB for all the reserves, free space on the disk. The same hash is the same file."""
    import shutil
    with COLLECT_LOCK:
        folder = _reserve(data, source, True)
        _tidy(folder)
        if size > COLLECT_PIECE:
            raise Refused('too-large', f'une pièce de plus de {COLLECT_PIECE // (1024 * 1024)} Mo', EXPECTED)
        dest = os.path.join(folder, digest + '.pdf')
        known = os.path.isfile(dest) and not os.path.islink(dest)
        if not known:
            base = os.path.realpath(data)
            pieces = [f for f in _files(folder) if PIECE_NAME.match(f[0])]
            if len(pieces) >= COLLECT_PIECES:
                raise Refused('too-large', f'plus de {COLLECT_PIECES} pièces dans cette collection', EXPECTED)
            if sum(f[2] for f in pieces) + size > COLLECT_SOURCE or _all_size(base) + size > COLLECT_ALL:
                raise Refused('too-large', 'la réserve des collections est pleine', EXPECTED)
            if shutil.disk_usage(folder).free < COLLECT_FREE + size:
                raise Refused('disk', 'pas assez de place sur le disque pour garder cette pièce', EXPECTED)
            part = os.path.join(folder, f'.recv-{secrets.token_hex(6)}.part')
            try:
                with open(tmp, 'rb') as src, open(part, 'xb') as out:
                    shutil.copyfileobj(src, out, CHUNK)
                os.replace(part, dest)
            finally:
                _drop(part)
        side = os.path.join(folder, digest + '.json')
        part = os.path.join(folder, f'.recv-{secrets.token_hex(6)}.part')
        try:
            with open(part, 'xb') as out:
                out.write(json.dumps({'route': meta['route'], 'date': meta['date'], 'amdt': meta['amdt'], 'pages': meta['pages']}).encode('utf-8'))
            os.replace(part, side)
        finally:
            _drop(part)
        status = collection_status(data, source)
    return {'ok': True, 'staged': True, 'known': known, 'source': source, 'zone': zone, 'sha256': digest, 'size': size, 'route': meta['route'], 'date': meta['date'], 'amendment': meta['amdt'],
            'pieces': status['pieces'], 'routes': status['routes']}


def collection_status(data, source):
    """What the reserve of a source holds, for the screen: { pieces, bytes, routes: the NAMES of the routes read (sorted), items: [{ sha256, route, date }] }."""
    import safe_json
    folder = _reserve(data, source)
    pieces = [f for f in _files(folder) if PIECE_NAME.match(f[0])]
    items = []
    for name, _path, size, _m in sorted(pieces):
        note, why = safe_json.read(os.path.join(folder, name[:-4] + '.json'), 4096, encoding='utf-8')
        if not why and isinstance(note, dict) and isinstance(note.get('route'), str) and isinstance(note.get('date'), str):
            items.append({'sha256': name[:-4], 'route': note['route'][:12], 'date': note['date'][:10]})
    return {'pieces': len(pieces), 'bytes': sum(f[2] for f in pieces), 'routes': sorted({i['route'] for i in items}), 'items': items}


def collection_drop(data, source):
    """Empties the reserve of ONE source (the pieces, their notes and the parts: nothing else)."""
    with COLLECT_LOCK:
        folder = _reserve(data, source)
        files = _files(folder)
        for _name, path, _size, _m in files:
            _drop(path)
    return {'ok': True, 'source': source, 'dropped': len(files)}


def _known_routes(base, zone):
    """The names of the routes that the workstation holds today for a zone (the last cycle of its base), or []: bounded, a name is kept only if it is short text."""
    import safe_json
    folder = os.path.join(base, 'sia', 'base', zone)
    try:
        cycles = sorted(n for n in os.listdir(folder) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', n) and os.path.isdir(os.path.join(folder, n)))
    except OSError:
        return []
    if not cycles:
        return []
    doc, why = safe_json.read(os.path.join(folder, cycles[-1], 'airways.json'), 80 * 1024 * 1024, encoding='utf-8')
    rows = doc.get('data') if not why and isinstance(doc, dict) else None
    return sorted({r['route'] for r in rows if isinstance(r, dict) and isinstance(r.get('route'), str) and len(r['route']) <= 12}) if isinstance(rows, list) else []


def _collection_staged(base, source, digest):
    """One hash-checked reserve original, owned staging in pdf_guard's roots."""
    from contextlib import contextmanager
    from aip_capture import staged_pdf

    @contextmanager
    def owned():
        if not isinstance(digest, str) or not re.fullmatch(r'[a-f0-9]{64}', digest):
            raise Refused('unrecognised', 'empreinte de pièce invalide', EXPECTED, code='bad-values')
        folder = _reserve(base, source)
        path = os.path.join(folder, digest + '.pdf')
        if os.path.islink(path) or not os.path.realpath(path).startswith(os.path.realpath(folder) + os.sep):
            raise Refused('unrecognised', 'pièce liée hors de sa réserve', EXPECTED, code='pdf-path')
        with open(path, 'rb') as stream:
            body = stream.read(COLLECT_PIECE + 1)
        if len(body) > COLLECT_PIECE or not body.startswith(b'%PDF-'):
            raise Refused('unrecognised', 'pièce PDF hors limite', EXPECTED, code='bad-values')
        if hashlib.sha256(body).hexdigest() != digest:
            raise Refused('unrecognised', 'la pièce a changé depuis sa mise en réserve', EXPECTED, code='bad-values')
        with staged_pdf(body, base) as (_root, staged):
            yield str(staged)
    return owned()


def assemble(data, source, today=None, cancelled=None, evidence=None):
    """The ASSEMBLY of a collection (a job of the launcher: `base/collect`): reads each piece of the reserve (its hash recomputed: a piece that changed is left out), chooses the pieces by route (`aip.collection.select`), reads them through the bounded child with their native evidence, merges them (`aip.collection.merge`) and installs ONE set by the ordinary writer (`unread-direction` and the atomic write included); the reserve is emptied AFTER, of the pieces of the snapshot taken at the start only (a piece dated after the day stays). Returns the result of the writer with the notes of the assembly: the pieces replaced, the pieces not installed (future), the routes left out, the points in conflict, the pieces left out and why, and the routes known to the workstation that the collection lacks (a warning, never a refusal)."""
    from aip import collection as C, common, readers, sets, sources
    p = sources.load().get(source)
    if p is None or readers.contract_of(p['reader']) != 'v1' or not (p.get('layout') or {}).get('atomicCollection'):
        raise Refused('unrecognised', 'cette source n’est pas une collection', EXPECTED, code='not-a-collection')
    base = os.path.realpath(data)
    day = today or datetime.date.today()
    rule, reader = sets.Rule(p), readers.load(p['reader'])
    with COLLECT_LOCK:
        folder = _reserve(base, source)
        _tidy(folder)
        snapshot = sorted(f[0] for f in _files(folder) if PIECE_NAME.match(f[0]))
    if not snapshot:
        raise Refused('unrecognised', 'aucune pièce en réserve', EXPECTED, code='empty-collection')
    import shutil
    from aip_pdf_directions import forget
    try:
        deadline = time.monotonic() + COLLECT_TIME
        discarded, items = [], []

        def stop():
            if time.monotonic() > deadline:
                raise Refused('unrecognised', 'délai de l’assemblage dépassé', EXPECTED, code='pdf-timeout')
            return bool(cancelled and cancelled())

        def pages_of(path):
            texts, total = _pdf_first(path, base)
            if not isinstance(total, int) or not 1 <= total <= reader.MAX_PAGES or len(texts) != total:
                raise Refused('unrecognised', 'pages hors limite', EXPECTED, code='too-many-pages')
            return texts, total
        for name in snapshot:
            if stop():
                return {'ok': False, 'cancelled': True}
            path, digest = os.path.join(folder, name), name[:-4]
            try:
                if _sha(path) != digest:
                    discarded.append({'sha256': digest, 'why': 'changed'})
                    continue
                with _collection_staged(base, source, digest) as staged:
                    info = reader.identify(pages_of(staged)[0], p)
                if info.get('part') not in (p.get('layout') or {}).get('parts', ['3.2']):
                    discarded.append({'sha256': digest, 'why': 'not-routes'})
                    continue
                items.append({'sha': digest, 'route': info['amendments'][0]['route'], 'date': common.day_of(info['latest']['date'])})
            except Refused as r:
                discarded.append({'sha256': digest, 'why': r.code or r.reason})
            except common.Refusal as r:
                discarded.append({'sha256': digest, 'why': r.reason})
            except OSError:
                discarded.append({'sha256': digest, 'why': 'gone'})      # a concurrent upload cleaned the folder, or the piece is seven days old, or it was emptied
        plan = C.select(items, day)
        converted, pages = {}, {}
        for route, group in plan['chosen'].items():
            for item in group:
                if stop():
                    return {'ok': False, 'cancelled': True}
                path = os.path.join(folder, item['sha'] + '.pdf')
                try:
                    if shutil.disk_usage(base).free < COLLECT_FREE:
                        raise Refused('disk', 'pas assez de place sur le disque', EXPECTED, code='disk')
                    with _collection_staged(base, source, item['sha']) as staged:
                        texts, total = pages_of(staged)
                        native = _direction_native(staged, base, keep=len(snapshot) + 2)
                        converted[item['sha']] = common.convert(reader, p, rule, texts, day, native=native)[0]
                        pages[item['sha']] = total
                except Refused as r:
                    if r.code == 'disk':
                        raise
                    discarded.append({'sha256': item['sha'], 'route': route, 'why': r.code or r.reason})
                except common.Refusal as r:
                    discarded.append({'sha256': item['sha'], 'route': route, 'why': r.reason})
                except OSError:
                    discarded.append({'sha256': item['sha'], 'route': route, 'why': 'gone'})
        merged = C.merge(plan['chosen'], converted, day, pages)
        g = merged['geojson']
        if g is None:
            raise Refused('unrecognised', 'aucune voie lue dans cette collection', EXPECTED, code='no-routes')
        g.setdefault('editionVerified', False)
        g['skipped'].setdefault('unjoined', 0)
        if evidence:      # what the PUBLISHER announced (the capture from its site): the routes of its index and the edition of the link; the set says whether the collection is complete against it (a deposit declares it complete, nothing proves it)
            announced = sorted({r for r in evidence.get('routes') or [] if isinstance(r, str) and re.fullmatch(r'[A-Z]{1,2}[0-9]{1,4}[A-Z]?', r)})[:COLLECT_PIECES]
            got = set(merged['routes'])
            g['collection']['edition'] = evidence.get('edition') if isinstance(evidence.get('edition'), str) else None
            g['collection']['index'] = {'announced': len(announced), 'read': len(got & set(announced)), 'missing': sorted(set(announced) - got), 'unknown': sorted(got - set(announced)), 'verified': bool(announced) and set(announced) == got}
        points = sum(1 for f in g['features'] if f['properties'].get('sog') == 'point')
        legs = sum(1 for f in g['features'] if f['properties'].get('sog') == 'airway')
        dates = {rule.start: merged['amendment'], **({'deposit': day} if 'deposit' in rule.names else {})}
        info = {'name': rule.file_name(**dates), source: {'geojson': g, 'points': points, 'segments': legs, 'effective': merged['amendment'], 'deposited': day, 'today': day}}
        result = _write_pdf_enr(base, info, sum(os.path.getsize(os.path.join(folder, n)) for n in snapshot if os.path.isfile(os.path.join(folder, n))), g['collection']['sha256'], source)
        kept = set(merged['pieces'])
        waiting = {x['sha'] for x in plan['future']}
        raw = os.path.join(base, *FOLDER)
        os.makedirs(raw, exist_ok=True)
        with COLLECT_LOCK:
            for name in snapshot:
                path = os.path.join(folder, name)
                if name[:-4] in kept and os.path.isfile(path):
                    target = os.path.join(raw, f'{source}-{p["zone"]}-{name[:-4]}.pdf')
                    if os.path.lexists(target):
                        _drop(path)
                    else:
                        os.replace(path, target)      # the original stays for the replay, as for every deposit
                elif name[:-4] not in waiting:
                    _drop(path)
                if name[:-4] not in waiting:
                    _drop(os.path.join(folder, name[:-4] + '.json'))
        held = set(_known_routes(base, p['zone']))
        return {**result, 'collection': True, 'pieces': len(kept), 'routes': merged['routes'], 'replaced': plan['replaced'], 'future': plan['future'], 'left_out': merged['left_out'], 'discarded': discarded,
                'points_in_conflict': len(merged['points_in_conflict']), 'legs_removed': merged['legs_removed'], 'known_missing': sorted(held - set(merged['routes']))}
    finally:      # whatever the end (installed, refused, cancelled): the native caches of the pieces of THIS job are removed, so that the disk stays within the bounds of the reserve
        for name in snapshot:
            forget(name[:-4], base)


def ead_plan(source, data=None):
    """SOG-0745 (D): what the gesture « read through my EAD access » will do, KNOWN before it and without asking the EAD anything: { source, zone, n, documents } ; Refused (`not-ead`) for a source whose profile does not take the EAD. With `data` (the verb gives it): `personal` (the profile has the personal licence) and `undeclared` (and the box « personal use » of the launcher is not ticked: the gesture would be refused with `personal-undeclared`, nothing asked of the EAD)."""
    from aip import ead_take, sources
    p = sources.load().get(source if isinstance(source, str) else '')
    if not p or 'ead' not in p['intake']:
        raise Refused('unrecognised', 'cette source ne se prend pas par l’EAD', [], code='not-ead')
    extra = {}
    if data is not None:
        import personal_use
        extra = {'personal': p.get('licence') == 'personal', 'undeclared': p.get('licence') == 'personal' and not personal_use.certified(data)}
    try:
        return {'source': source, 'zone': p['zone'], **ead_take.plan(p), **extra}
    except ead_take.EadError as e:
        raise Refused('unrecognised', e.message, [], code=e.state) from None


def ead_install(data, source, secrets_dir, today=None, library_factory=None, say=None, session=None, *, cancelled=None):
    """The capture of a source through the EAD, installed (`_ead_install`: SOG-0745, SOG-0772, SOG-0825). SOG-0824: without a `session` (the gesture of the card) the end of the attempt that the door noted is said here (`ead_run.note_end`: cleared once the set is installed, else why not); with the session of an update, the sub-phase writes the end itself."""
    if session is not None:
        return _ead_install(data, source, secrets_dir, today, library_factory, say, session, cancelled=cancelled)
    from aip import ead_run
    end = 'failed'
    try:
        result = _ead_install(data, source, secrets_dir, today, library_factory, say, None, cancelled=cancelled)
        end = None
        return result
    except Refused as r:
        end = str(r.code or r.reason)[:60]
        raise
    finally:
        ead_run.note_end(os.path.realpath(data), source, end)


def _ead_install(data, source, secrets_dir, today, library_factory, say, session, *, cancelled):
    """SOG-0745 (D): the capture of a profile through the EAD (`aip.ead_take`), installed by the ordinary writer (`_write_pdf_enr`: the atomic write, the two sets kept). A WRITE: the caller (the launcher verb `base/ead`) has tested that no merge waits in data/. The secret is read by ONE function (`regen_jobs._ead_credentials`, called by `ead_take`) and goes into nothing that is returned or written; every message is already cleaned. The originals kept under local/upload are the ones of THIS capture only: those of an older capture of the same source are removed once the set is installed. Returns the result of the writer with `via: 'ead'` and `documents`; Refused (`code`: the refusal of the reader, or the state of the capture: no-credentials, connection-refused-recently (with `until`), credentials-refused, library-unavailable, host-refused, cancelled, missing-or-ambiguous-documents…). SOG-0825: without a `session` the gesture opens its own behind the same door; `cancelled()` is the « Stop » of the job: nothing is installed after it; the attempt of the cycle is noted as soon as a session has been tried."""
    from aip import common, ead_take, sets, sources
    base = os.path.realpath(data)
    p = sources.load().get(source if isinstance(source, str) else '')
    if not p or 'ead' not in p['intake']:
        raise Refused('unrecognised', 'cette source ne se prend pas par l’EAD', [], code='not-ead')
    import personal_use
    if p.get('licence') == 'personal' and not personal_use.certified(base):      # the rule of the box « personal use » (1 Dec 2026): a source under the personal licence is neither read nor ASKED of the EAD without the declaration of the launcher; refused BEFORE any session, any secret, any request
        raise Refused('unrecognised', 'la licence d’usage personnel n’est pas déclarée : rien n’est demandé à l’EAD', [], code='personal-undeclared')
    from aip import readers
    if readers.contract_of(p['reader']) in ('v1', 'legacy'):      # SOG-0772 : un lecteur qui lit le PDF lui-même (le contrat v1, et le lecteur belge, ancien contrat, que `recognise` reconnaît par son titre) : l'EAD donne les OCTETS du PDF, l'écrivain du dépôt fait le reste
        return _ead_install_pdf(base, p, source, secrets_dir, library_factory, say, session, today, cancelled)
    day = today or datetime.date.today()
    try:
        g, n_points, n_legs, info, (eff, dep), proof = ead_take.take(p, base, secrets_dir, library_factory, day, say, session, cancelled=cancelled)
        ead_take.unstopped(session.cancelled if session is not None else cancelled)
    except ead_take.EadError as e:
        raise _ead_refusal(e, base) from None
    except common.Refusal as r:
        raise Refused('unrecognised', r.message, [], code=r.reason) from None
    rule = sets.Rule(p)
    dates = {rule.start: eff, **({'deposit': dep} if 'deposit' in rule.names else {})}
    size = sum(f['bytes'] for f in proof['files'])
    result = _write_pdf_enr(base, {'name': rule.file_name(**dates), source: {'geojson': g, 'points': n_points, 'segments': n_legs, 'info': info, 'effective': eff, 'deposited': dep, 'today': day}}, size, proof['signature'], source)
    keep = {f['sha256'] for f in proof['files']}
    folder = os.path.join(base, *FOLDER)
    mine = re.compile(re.escape(f'{source}-{p["zone"]}-') + r'([0-9a-f]{64})\.pdf\Z')
    try:
        for name in os.listdir(folder):
            m = mine.match(name)
            if m and m.group(1) not in keep and os.path.isfile(os.path.join(folder, name)) and not os.path.islink(os.path.join(folder, name)):
                _drop(os.path.join(folder, name))
    except OSError:
        pass
    return {**result, 'via': 'ead', 'documents': len(proof['files'])}


# What of an EadError of tools/aip/ead_take.py reaches a screen (ALPHA 7): its FIXED sentences (a document name validated by the profile, a status code of the host) stay; any other text (`clean(e)`: an exception, an address, the answer of the host, a path) is replaced by ONE constant sentence per state, the detail goes to the console
EAD_OWN = re.compile(r'no access to the EAD is declared|the EAD did not accept these credentials|the EAD library does not open|the bound of requests is reached|the authority or the section is not offered by the EAD|the list of documents of the EAD is incomplete|the EAD refused a connection less than 24 hours ago: nothing is asked of it|stopped by the user: nothing more is asked of the EAD, nothing is installed|the 5 minutes of a session are over: nothing more is asked of the EAD|the profile does not name ONE document, its ENR 3\.2|the documents of the profile are not those of one authority of the EAD|no data folder: the EAD is not opened|the session is closed|the retained original is a link|the EAD refused the request \((?:\d{3}|protection)\)|[A-Z]{2}_[A-Za-z0-9_]+\.pdf: (?:exactly one document is expected in the EAD|the EAD does not give a PDF within the bound|more pages than the bound)|a document is not read: [a-z]+')
EAD_WORDS = {'outside-ead': 'The EAD answered from an address outside its site: refused.', 'host-refused': 'The EAD refused the request.', 'credentials-refused': 'The EAD did not accept these credentials.', 'library-unavailable': 'The EAD library does not open.', 'document-unavailable-or-invalid': 'The EAD did not give a document that can be read.', 'failed': 'The capture through the EAD failed.'}


def _ead_refusal(error, data=''):
    """The Refused of an EadError: its code is its state, its message a fixed sentence of the suite (EAD_OWN) or the constant of the state (EAD_WORDS, `failed` otherwise); the text it carried, cleaned of the secrets and tokens (proc_ead.sanitize) and of the paths, goes to the console. The secret itself is removed at the source (`EadSession.clean`)."""
    text = str(getattr(error, 'message', '') or '')
    if EAD_OWN.fullmatch(text):
        return _stopping(Refused('unrecognised', _own(text, data) or EAD_WORDS['failed'], [], code=error.state), error)
    try:
        import proc_ead
        text = proc_ead.sanitize(text)
    except Exception:
        text = ''
    _said(f'ead {error.state}', RuntimeError(text), data)
    return _stopping(Refused('unrecognised', EAD_WORDS.get(error.state, EAD_WORDS['failed']), [], code=error.state), error)


def _stopping(refused, error):
    """SOG-0772: the refusal says that the WHOLE sub-phase of an update stops (a refusal of the host, a SystemExit of the library, a bound); SOG-0825: and until when the EAD is suspended."""
    refused.stop = bool(getattr(error, 'stop', False))
    refused.until = getattr(error, 'until', None)
    return refused


def _ead_install_pdf(base, p, source, secrets_dir, library_factory, say, session=None, today=None, cancelled=None):
    """SOG-0772: the ENR 3.2 PDF of a profile of the contract v1 taken through the EAD (`ead_take.take_pdf`: ONE document by its exact name, the secret read by the ONE function) and given, as BYTES, to the writer of the deposit by hand (`receive`: the same recognition by the content, the same bounds, the same writer, the same last refusal); a document that another source owns is refused (`wrong-source`). A WRITE, called by the verb `base/ead`, which has already refused while a merge waits."""
    from aip import ead_take
    try:
        body, name = ead_take.take_pdf(p, secrets_dir, library_factory, say, session, data=base, today=today, cancelled=cancelled)
        ead_take.unstopped(session.cancelled if session is not None else cancelled)
    except ead_take.EadError as e:
        raise _ead_refusal(e, base) from None
    import io
    status, out = receive(io.BytesIO(body), len(body), name, base, expect_source=source)
    if not out.get('ok'):
        raise Refused(str(out.get('reason') or 'unrecognised'), str(out.get('message') or ''), out.get('expected') or [], code=out.get('code'))
    return {**out, 'via': 'ead', 'documents': 1}


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def _drop(path):
    try:
        os.unlink(path)
    except OSError:
        pass


# ALPHA 7 (BUGS, 23 Dec 2026): « le lanceur donne le CODE, l'écran a les MOTS » : `disk` and `type` say ONE constant sentence each, never the text of the exception (a path of the workstation, a system message); the detail goes to the console of the launcher, cleaned
WORDS = {'disk': 'The file could not be written on this computer.', 'type': 'The file could not be read.', 'eaip': 'This is not the eAIP package that this source takes.', 'bad-values': 'The positioned text of the ENR was refused.'}


def _said(where, error, data=''):
    """The detail of a failure, on the console of the launcher only: the kind of exception and its text, the data folder written « data » and any user folder « ~ » (data_sync.clean_text, the one function of the launcher). Never a way to lose the answer: whatever fails here (an import, the console), the caller answers its constant sentence."""
    try:
        import console_log
        import data_sync
        console_log.emit(data_sync.clean_text(f'upload ({where}) : {type(error).__name__} : {error}', data))
    except Exception:
        pass


def _own(error, data=''):
    """The sentence of a refusal written by the suite (a PdfError of pdf_guard: every one is a fixed sentence), cleaned of any path; '' when it cannot be cleaned (the answer then says the reason alone)."""
    try:
        import data_sync
        return data_sync.clean_text(str(error)[:200], data)
    except Exception:
        return ''


def _refusal_codes():
    from aip.common import REFUSAL_FAMILY
    return REFUSAL_FAMILY


def receive(rfile, length, hint, data, busy=None, merge_pending=None, expect_source=None, target=None):
    """Reçoit `length` octets de rfile, les reconnaît, les pose sous data/local/upload/. Rend (statut HTTP, corps JSON) ; `close` dans le corps (clé « _close ») : le lanceur coupe la connexion (un refus avant lecture du corps).
    busy() : un travail du lanceur tourne ; merge_pending() : une fusion interrompue attend dans data/ ; target : l'en-tête `X-SOG-Source` (SOG-0861, voir form_not_taken)."""
    def no(reason, message='', expected=None, close=False, running=None, code=None, takes=None):
        return STATUS[reason], {'ok': False, 'reason': reason, 'message': message or reason, **({'code': code} if code else {}), **({'takes': takes} if takes is not None else {}), **({'expected': list(expected)} if expected else {}), **({'running': running} if running else {}), **({'_close': True} if close else {})}
    def fail(reason, error, where, close=False):      # the answer of a failure of the disk or of the reading: the constant sentence of the reason, the detail to the console
        _said(where, error, data)
        return no(reason, WORDS[reason], close=close)
    if not isinstance(length, int) or length <= 0:
        return no('empty', 'fichier vide', close=True)
    if length > MAX_BYTES:
        return no('too-large', f'plus de {MAX_BYTES // (1024 * 1024)} Mo', close=True)
    if target == 'route_core' and length > ROUTE_CORE_BODY_MAX:      # le module compilé du moteur de route : un plafond avant toute lecture (l'en-tête ne sert qu'à choisir ce refus)
        return no('too-large', f'plus de {ROUTE_CORE_BODY_MAX // (1024 * 1024)} Mo', close=True)
    running = busy() if busy else None
    if running:
        return no('busy', 'un travail du poste tourne : réessayez à sa fin', close=True, running=running if isinstance(running, dict) else None)      # SOG-0245 : quel travail (nom, départ, étape, signes de vie), que l'écran dit et sait arrêter
    if merge_pending and merge_pending():
        return no('merge-pending', 'une fusion interrompue attend dans data/ : « Synchroniser » la règle', close=True)
    folder = os.path.join(data, *FOLDER)
    base = os.path.realpath(data)
    try:
        os.makedirs(folder, exist_ok=True)
        real = os.path.realpath(folder)
        if os.path.commonpath([real, base]) != base:
            return no('disk', 'dossier hors de data/', close=True)
        for n in os.listdir(folder):                       # les restes d'un envoi coupé, vieux d'une heure
            p = os.path.join(folder, n)
            if (n.startswith('.recv-') and n.endswith('.part') or re.fullmatch(r'recv-[0-9a-f]{12}\.pdf', n)) and time.time() - os.path.getmtime(p) > 3600:
                _drop(p)
    except OSError as e:
        return fail('disk', e, 'folder', close=True)
    tmp = os.path.join(folder, f'.recv-{secrets.token_hex(6)}.part')
    h, got = hashlib.sha256(), 0
    try:
        with open(tmp, 'wb') as out:
            while got < length:
                chunk = rfile.read(min(CHUNK, length - got))
                if not chunk:
                    break                                  # l'envoi s'est arrêté avant la fin (annulé par la page)
                out.write(chunk)
                h.update(chunk)
                got += len(chunk)
        if got != length:
            _drop(tmp)
            return no('empty', 'envoi interrompu', close=True)
        with open(tmp, 'rb') as f:
            is_pdf = f.read(5) == b'%PDF-'
        if is_pdf:          # SOG-0541 : un PDF prend un nom que pdf_guard admet (le sous-processus borné ne lit que des noms de motif sous data/local/upload/) : un nom de travail, jamais celui du fichier choisi (renommé fichier fermé : Windows)
            pdf = os.path.join(folder, f'recv-{secrets.token_hex(6)}.pdf')
            os.replace(tmp, pdf)
            tmp = pdf
        takes = form_not_taken(target, tmp)      # SOG-0861 : la ligne du pays dit la cible ; la forme du fichier que son profil ne prend pas est refusée avant toute lecture du contenu
        if takes is not None:
            _drop(tmp)
            return no('unrecognised', 'forme de fichier non prise pour cette source', EXPECTED, code='form-not-taken', takes=takes)
        try:
            info = recognise(tmp, clean_hint(hint), data=data)
            if expect_source and info.get('source') != expect_source:      # SOG-0772 : le document pris par l'EAD pour UNE source doit être celui de CETTE source (jamais posé sous une autre)
                raise Refused('unrecognised', 'ce document n’est pas celui de cette source', EXPECTED, code='wrong-source')
        except Refused as r:
            _drop(tmp)
            if r.source and r.code in _refusal_codes():      # SOG-0766 : un paquet qu'un profil a reconnu et que son lecteur refuse : le dernier refus de la source est noté
                refusals.note(base, r.source, r.code)
            return no(r.reason, r.message, r.expected, close=False, code=r.code)
        except (OSError, ValueError, zipfile.BadZipFile) as e:
            _drop(tmp)
            return fail('type', e, 'read')
        if info.get('take'):                               # une archive dont on ne prend que des membres (SOG-0273) : ils sont posés sous leur nom, l'archive n'est pas gardée
            try:
                with zipfile.ZipFile(tmp) as z:
                    done = []
                    for member, base in info['take']:
                        zi = z.getinfo(member)
                        if zi.file_size > TAKE_MAX:
                            raise Refused('unrecognised', f'{base} : trop gros pour un classeur', EXPECTED)
                        body = z.read(member)
                        part = os.path.join(folder, f'.recv-{secrets.token_hex(6)}.part')
                        with open(part, 'wb') as out:
                            out.write(body)
                        os.replace(part, os.path.join(folder, base))
                        done.append(base)
            except Refused as r:
                _drop(tmp)
                return no(r.reason, r.message, r.expected, close=False)
            except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
                _drop(tmp)
                return fail('type', e, 'archive')
            _drop(tmp)
            return 200, {'ok': True, 'source': info['source'], 'zone': info['zone'], 'name': done[0], 'names': done, 'kind': info.get('kind', ''), 'size': got, 'replaced': True, 'sha256': h.hexdigest()}
        if info.get('stage'):                               # a piece of a collection: kept in reserve until the assembly (`assemble`), never installed alone
            try:
                return 200, stage_piece(base, info['source'], info['zone'], tmp, h.hexdigest(), got, info['stage'])
            except Refused as r:
                return no(r.reason, r.message, r.expected, code=r.code)
            except OSError as e:
                return fail('disk', e, 'write')
            finally:
                _drop(tmp)
        if info.get('pdf_enr'):
            source, zone = info['source'], info['zone']
            raw, fresh = None, False      # SOG-0766 : ce que rien ne relit n'est pas gardé : la copie que CE dépôt vient de poser et que l'écrivain refuse est effacée (une copie qui existait déjà — un dépôt accepté avant — n'est jamais touchée)
            try:
                # Retain the raw PDF (or the package: `raw_ext`) locally for replay; it never enters data/sia.
                raw = os.path.join(folder, f'{source}-{zone}-{h.hexdigest()}.{info.get("raw_ext", "pdf")}')
                if os.path.lexists(raw):
                    if os.path.islink(raw) or _sha(raw) != h.hexdigest():
                        raise OSError('copie locale ENR existante différente ou lien')
                else:
                    os.replace(tmp, raw)
                    fresh = True
                info[source]['geojson']['packageSha256' if info.get('raw_ext') == 'zip' else 'pdfSha256'] = h.hexdigest()
                result = _write_pdf_enr(base, info, got, h.hexdigest(), source)
                result['raw'] = os.path.basename(raw)
                if info.get('raw_ext') == 'zip':      # a package weighs up to 1.5 GB: only the LAST one of the source is kept (the set is written; the others of THIS source and zone, by their name `<source>-<zone>-<sha256>.zip`, are removed; nothing is removed when the writing failed)
                    mine = re.compile(re.escape(f'{source}-{zone}-') + r'[0-9a-f]{64}\.zip\Z')
                    for name in os.listdir(folder):
                        if name != result['raw'] and mine.fullmatch(name) and not os.path.islink(os.path.join(folder, name)):
                            _drop(os.path.join(folder, name))
                return 200, result
            except Refused as r:
                if fresh and raw:
                    _drop(raw)
                return no(r.reason, r.message, r.expected, code=r.code)
            except OSError as e:
                return fail('disk', e, 'write')
            finally:
                _drop(tmp)
        if info.get('aimbe'):                               # SOG-0541 : l'ENR 3.2 de Belgique : le PDF n'est pas gardé, seul son dérivé (zones/be/) l'est
            try:
                return 200, _write_aimbe(base, info, got, h.hexdigest())
            except Refused as r:
                return no(r.reason, r.message, r.expected, code=r.code)
            except OSError as e:
                return fail('disk', e, 'write')
            finally:
                _drop(tmp)
        if info.get('bhansa'):                              # SOG-0917 : une fiche AD 4 de Bosnie-Herzégovine : seuls les FAITS sont gardés (zones/ba/), jamais le PDF
            try:
                return 200, _write_bhansa(base, info, got, h.hexdigest())
            except Refused as r:
                return no(r.reason, r.message, r.expected, code=r.code)
            except OSError as e:
                return fail('disk', e, 'write')
            finally:
                _drop(tmp)
        if info.get('derive'):                              # le registre : dérivé à cinq colonnes, l'original (tiers : propriétaires, adresses) est supprimé aussitôt, jamais gardé, jamais dit
            import registry_fr
            try:
                res = registry_fr.derive(tmp, os.path.join(base, 'local', 'registry'))
            except registry_fr.RegistryError as e:
                _drop(tmp)
                return no('too-large' if e.code == 'size' else 'unrecognised', f'registre non lu ({e.code})', EXPECTED)
            finally:
                _drop(tmp)
            pub = _publish_registry(base)      # SOG-0341 : le dérivé à cinq colonnes aussi dans le dépôt privé du groupe (le téléphone l'a ; Q-0060 : oui)
            pub.setdefault('models', _registry_models(base, False))      # lot 5a : la table des modèles suit le registre ; sans dépôt ou sans publication, gardée sur ce poste seulement
            return 200, {'ok': True, 'source': 'registry_fr', 'zone': '', 'name': registry_fr.OUT_NAME, 'rows': res['rows'], 'skipped': res['skipped'], 'date': res['date'], 'size': got, 'replaced': True, 'sha256': h.hexdigest(), 'published': pub['published'], **({'notPublished': pub['why']} if not pub['published'] else {}), 'models': pub['models']}
        dest = os.path.join(folder, info['name'])
        digest = h.hexdigest()
        replaced = True
        if os.path.isfile(dest) and not os.path.islink(dest) and os.path.getsize(dest) == got and _sha(dest) == digest:
            _drop(tmp)
            replaced = False
        else:
            os.replace(tmp, dest)
        extra = {'kind': info['kind']} if info.get('kind') else {}           # eurocontrol_rad : 'rad' ou 'fra' (le classeur)
        if info['source'] == 'faa':                      # le NASR arrive en trois jeux : ce qui est déjà posé pour ce cycle et ce qui manque (SOG-0219), pour que l'écran n'ait pas à compter
            if SUB_NAME.fullmatch(info['name']):             # l'abonnement complet vaut les trois jeux
                have = sorted(NASR_MEMBER)
            else:
                have = sorted(k for k in NASR_MEMBER if os.path.isfile(os.path.join(folder, NASR_NAME.sub(lambda m: f'{m.group(1)}_{m.group(2)}_{m.group(3)}_{k}_CSV.zip', info['name']))))
            extra = {'deposited': have, 'missing': [k for k in NASR_MEMBER if k not in have]}
        return 200, {'ok': True, 'source': info['source'], 'zone': info['zone'], 'name': info['name'], 'size': got, **({'cycle': info['cycle']} if info['cycle'] else {}), **extra, 'replaced': replaced, 'sha256': digest}
    except OSError as e:
        _drop(tmp)
        return fail('disk', e, 'file')


def main(argv=None):
    """CLI replay of the same intake as Choose the file; no separate importer."""
    import argparse
    parser = argparse.ArgumentParser(description='Déposer un fichier par le même lecteur que Données / Choisir le fichier.')
    parser.add_argument('--file', required=True, help='fichier source déjà téléchargé')
    parser.add_argument('--data', required=True, help='dossier de données cible ; utiliser un dossier isolé pour un rejeu')
    args = parser.parse_args(argv)
    try:
        with open(args.file, 'rb') as raw:
            code, result = receive(raw, os.fstat(raw.fileno()).st_size, os.path.basename(args.file), os.path.abspath(args.data))
    except OSError as error:
        print(json.dumps({'ok': False, 'reason': 'disk', 'message': str(error)[:120]}, ensure_ascii=False))
        return 1
    print(json.dumps({'http': code, **result}, ensure_ascii=False))
    return 0 if code == 200 and result.get('ok') else 1


if __name__ == '__main__':
    raise SystemExit(main())
