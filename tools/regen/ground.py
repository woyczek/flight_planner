"""Le jeu « ground » du lanceur : la couche sol d'un aérodrome, pistes de circulation, postes de stationnement et points d'attente d'OpenStreetMap (V3 § 10.40, SOG-0046 / lot AeroDB) — chargé par regen_jobs.load_verbs().

Un verbe, `ground/fetch` { icao, dry? }, au contrat des travaux de base (frame/INTEGRATION.md § 15) : UN terrain par appel, le geste du pilote depuis Données, jamais une liste, jamais depuis la page (Overpass
met ~30 s et le serveur est public : un appel par terrain, MIN_GAP 30 s entre deux départs).
  · `dry: true` : à blanc, le plan seulement (l'hôte et le fichier), aucun appel, rien d'écrit ;
  · sinon : UNE requête Overpass (overpass-api.de, adresse calculée ici, jamais prise de la page) sur la surface de l'aérodrome (le tag `icao`), les réponses compactées dans
    data/proc/ground/<OACI>.json = { icao, cycle (la date du jour), source: 'osm', attribution: '© OpenStreetMap contributors, ODbL',
    items: [{ id, kind: 'twy' | 'park' | 'hold' | 'apron', name, rwy? (un point d'arrêt : la piste de son repère, « 02/20 »), gate?: vrai (une porte), line: [[lon, lat]…] (twy, apron) | point: [lon, lat] (park, hold, apron : son centre) }] } et le manifeste proc/ground/index.json ({ aerodromes: { <OACI>: { cycle, twy, park, hold, bytes } } }),
    UN commit (regen_jobs.commit_outputs, au nom de l'auteur, sans push). Noms bornés à 16 signes (sans signe de commande), éléments bornés à 5 000, coordonnées arrondies à 1e-6 ; rien n'est écrit
    sans un seul élément (« no-data »). Licence : base dérivée sous ODbL, dépôt privé de la compagnie (décision de l'utilisateur du 6 nov. 2026) ; l'attribution est dans le fichier.
Résultat : { ok, icao, items: { twy, park, hold }, bytes, truncated, commit, warnings, file } ou { ok: False, reason: 'no-data' | 'failed' | 'cancelled', message? } ; ou, à blanc, { ok, dry, plan } ; ou, pour un travail `auto` (sans geste du pilote) que le dépôt tient déjà pour le cycle AIRAC en vigueur, SANS aucune demande : { ok: true, held: true, why: 'file', icao, file, cycle, reached: false } (le fichier est du cycle) ou { ok: false, reason: 'no-data', held: true, why: 'no-data', cycle, reached: false } (l'éditeur n'avait rien ce cycle) ou { ok: false, reason: 'failed', held: true, why: 'host-429', until, message, reached: false } (Overpass a refusé en 429 il y a moins d'une heure : aucune demande d'office, pour aucun terrain) ou { ok: false, reason: 'failed', held: true, why: 'retry-wait', until, message, reached: false } (la lecture de CE terrain a échoué : attente de RETRY_STEPS, voir plus bas) ; un geste du pilote redemande toujours."""
import errno
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
from datetime import date, datetime, timedelta, timezone

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (le socle : commit_outputs, download)
import safe_json  # noqa: E402  (le lecteur borné des fichiers JSON non fiables)
import aero_cycles  # noqa: E402  (le début du cycle AIRAC en vigueur : la même fonction que la page et la base)
import net_hosts  # noqa: E402  (la table fermée des hôtes : l'hôte d'Overpass n'est écrit QUE là)

HOST = next(iter(net_hosts.GROUND_FETCH))      # overpass-api.de : lu de la table fermée net_hosts.GROUND_FETCH, jamais recopié ici
URL = f'https://{HOST}/api/interpreter?data='
ATTRIBUTION = '© OpenStreetMap contributors, ODbL'
MAX_ITEMS = 5000
MAX_POINTS = 2000        # points d'une ligne
MAX_NAME = 16
MAX_BYTES = 40 * 1024 * 1024
KINDS = ('twy', 'park', 'hold', 'apron')      # apron : l'aire de trafic (SOG-0195 : « U, V, G, M »), son nom et son contour
MIN_GAP = {('ground', 'fetch'): 30}
ICAO = re.compile(r'[A-Z0-9]{4}')


def _download(url, timeout=120):
    """(statut, octets) d'une adresse calculée ici ; plafonnée, redirection vers un autre hôte refusée (regen_jobs.download)."""
    return regen_jobs.download(url, timeout, MAX_BYTES)


GET = _download  # remplacé par les essais : aucun appel réel dans la noreg
_REAL_SLEEP = time.sleep
SLEEP = _REAL_SLEEP   # idem : les essais ne dorment pas ; tel quel, le travail attend par job.pause (que l'arrêt d'une cession interrompt)
RETRY_WAITS = (8, 20)   # SOG-0135 : un Overpass INJOIGNABLE (aucune réponse : OSError, URLError) est réessayé deux fois (8 s puis 20 s) avant de dire l'échec ; une RÉPONSE de l'éditeur (429, 502, 503, 504 compris) n'est jamais redemandée (23 déc. 2026, l'ergonome)
HOST_PAUSE = 3600       # après un 429 (le mot de l'HÔTE, pas du terrain), aucune demande d'office (job.auto) à Overpass pendant une heure, pour aucun terrain ; l'heure du refus est dans data/local/ground_state.json, champ de tête `host` : { refused429: epoch }
RETRY_STEPS = ((1, 600), (3, 3600), (6, 21600))   # l'attente avant la prochaine demande d'office pour UN terrain dont la lecture a échoué (rien livré : réponse illisible, 5xx, aucune réponse) : nombre d'échecs DE SUITE → secondes ; le palier le plus haut atteint compte (1-2 échecs : 10 min, 3-5 : 1 h, 6 et plus : 6 h) ; un succès remet le compte à zéro ; un geste du pilote n'attend jamais (un geste qui échoue compte comme un échec de plus)
RETRY_MAX = 50          # terrains dont le compte d'échecs est gardé (data/local/ground_state.json, `failed`, jamais commité) ; le plus ancien part d'abord
RETRY_COUNT_MAX = 99    # le compte lui-même est borné
RETRY_SKEW = 300        # une heure d'échec du futur au-delà de 5 minutes (horloge reculée ou fichier forgé) n'est pas crue
NO_CONTACT = {getattr(errno, n) for n in ('ENETUNREACH', 'EHOSTUNREACH', 'ENETDOWN', 'EADDRNOTAVAIL') if hasattr(errno, n)} | {10050, 10051, 10065, 11001}      # errno / WinError d'une panne SANS aucun paquet parti vers Overpass : réseau coupé ou injoignable, hôte sans route, adresse indisponible, nom inconnu (11001) ; une connexion REFUSÉE (ECONNREFUSED, 10061) est la réponse de la pile distante ou de son pare-feu : elle compte
GUARD_WORDS = 'réseau coupé'      # le début du message de la garde de sortie (net_guard.refused) : sa seule marque quand elle ne lève ni gaierror ni un errno
CLOCK = time.time       # l'horloge du lanceur pour ces attentes ; remplacée par les essais
STATE_FILE = ('local', 'ground_state.json')   # le dernier résultat par terrain (data/local/ : jamais commité) : la page le relit pour dire « Sol non lu : <raison> », même après un rechargement
STATE_MAX = 300
HELD_MAX = 8 * 1024 * 1024    # un fichier de terrain ou l'état du sol lu pour le « tenu » : au-delà, illisible, rien n'est tenu
DAY = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')      # [0-9], jamais \d : des chiffres Unicode (arabo-indiens…) passent \d et se comparent au-dessus de « 9 »
NO_DATA = 'OpenStreetMap has no taxiway, stand or holding point inside the aerodrome area tagged icao={}'


def _call(job, url):
    """(statut, octets) : la requête court dans un fil d'aide, le travail l'attend par pas de 0,1 s en regardant l'arrêt (SOG-0841, lot 2) : une cession le rend en 0,1 s (`Cancelled`) et la réponse tardive n'écrit rien. Au plus un fil par verbe."""
    wait = getattr(job, 'wait_for', None)
    return wait(lambda: GET(url), 'ground/fetch', url) if wait else GET(url)


def _pause(job, seconds):
    if SLEEP is _REAL_SLEEP and hasattr(job, 'pause'):
        job.pause(seconds)
    else:
        SLEEP(seconds)


def _no_contact(e):
    """Vrai si l'exception dit qu'AUCUN paquet n'est parti vers Overpass : nom inconnu (gaierror, la garde de sortie aussi), réseau, hôte ou adresse injoignable, refus de la garde de sortie (GUARD_WORDS). Tout le reste COMPTE, le serveur a pu être touché : une connexion refusée (la réponse de la pile distante), un délai de connexion (des SYN sont partis), un délai de lecture, une coupure, TLS, une réponse illisible, une erreur inconnue. Un travail sans paquet parti rend `reached: False` et ne compte pas."""
    if isinstance(e, urllib.error.URLError) and not isinstance(e, urllib.error.HTTPError):
        r = e.reason
        if isinstance(r, str):
            return GUARD_WORDS in r
        if not isinstance(r, BaseException):
            return False
        return _no_contact(r)
    if type(e).__name__ == 'gaierror':      # socket.gaierror par son nom : ce module n'importe pas socket (la liste fermée de K2414)
        return True
    if isinstance(e, TimeoutError) or not isinstance(e, OSError):
        return False
    return e.errno in NO_CONTACT or getattr(e, 'winerror', None) in NO_CONTACT or (e.errno is None and GUARD_WORDS in str(e))


def _get(job, url, touched=None):
    """(statut, octets) d'Overpass. Réessayé (8 s, puis 20 s) SEULEMENT quand la requête n'a reçu aucune réponse (panne de réseau : OSError, URLError ; l'exception du dernier essai est relevée telle quelle) ; une réponse du serveur, 429, 502, 503 ou 504 compris, est LA réponse : jamais redemandée (le 429 est dit à l'hôte par _note_refusal)."""
    for n in range(len(RETRY_WAITS) + 1):
        try:
            return _call(job, url)
        except (OSError, urllib.error.URLError) as e:
            if touched is not None and not _no_contact(e):
                touched.append(1)      # un essai a pu toucher le serveur : l'échec final compte, même si le dernier essai n'a plus de réseau
            if n >= len(RETRY_WAITS) or job.cancelled():
                raise
            why = type(e).__name__
        job.log(f'Overpass : {why}, nouvel essai dans {RETRY_WAITS[n]} s')
        _pause(job, RETRY_WAITS[n])


def is_current(day):
    """LA règle du « tenu », la seule : `day` (AAAA-MM-JJ, chiffres ASCII) est DANS le cycle AIRAC en cours, du début de ce cycle (inclus) au début du suivant (exclu : aero_cycles.airac_start). Un jour d'un cycle passé OU À VENIR n'est pas tenu : un fichier daté du futur est relu une fois d'office (l'ancien n'est remplacé qu'après une réponse valide, jamais purgé avant)."""
    if not (isinstance(day, str) and DAY.fullmatch(day)):
        return False
    start = aero_cycles.airac_start()
    return start <= day < aero_cycles.airac_start(date.fromisoformat(start) + timedelta(days=28))


def _held(data, icao):
    """Un travail `auto` (sans geste du pilote) ne redemande pas à Overpass ce que le dépôt tient déjà pour le cycle AIRAC en cours (is_current : la règle du lanceur, que la page lit par ground/state, `held`) : ('file', cycle) si proc/ground/<OACI>.json (lu par le lecteur borné : un fichier du dépôt est non fiable) est celui de ce terrain, avec des éléments et un `cycle` (AAAA-MM-JJ) dans le cycle en cours (is_current) ; ('no-data', jour) si le dernier résultat gardé (data/local/ground_state.json) est « l'éditeur n'a rien » de ce cycle ; None sinon (un échec n'est jamais tenu)."""
    doc, why = safe_json.read(os.path.join(data, 'proc', 'ground', f'{icao}.json'), HELD_MAX)
    cycle = doc.get('cycle') if not why and isinstance(doc, dict) else None
    if is_current(cycle) and doc.get('icao') == icao and isinstance(doc.get('items'), list) and doc['items']:
        return 'file', cycle
    st, why = safe_json.read(os.path.join(data, *STATE_FILE), HELD_MAX)
    e = st.get('aerodromes') if not why and isinstance(st, dict) else None
    e = e.get(icao) if isinstance(e, dict) else None
    day = str(e.get('at'))[:10] if isinstance(e, dict) and isinstance(e.get('at'), str) else ''
    if isinstance(e, dict) and e.get('ok') is False and e.get('reason') == 'no-data' and is_current(day):
        return 'no-data', day
    return None


_STATE_LOCK = threading.Lock()      # « lire, modifier, écrire » du fichier d'état d'un bloc (_remember, _note_refusal) : un travail libéré dont le fil court encore et le suivant sont dans le MÊME processus


def _failed_of(v):
    """Le compte d'échecs de suite par terrain, RAMENÉ À SA FORME : { <OACI>: { n: entier de 1 à RETRY_COUNT_MAX, at: epoch entier } }, au plus RETRY_MAX terrains (les plus récents) ; une entrée d'une autre forme est ignorée (aucun échec connu pour ce terrain)."""
    out = {}
    for k, e in (v.items() if isinstance(v, dict) else ()):
        n, at = (e.get('n'), e.get('at')) if isinstance(e, dict) else (None, None)
        if isinstance(k, str) and ICAO.fullmatch(k) and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (n, at)) and n == n // 1 and 1 <= n and 0 <= at < 1e12:
            out[k] = {'n': min(int(n), RETRY_COUNT_MAX), 'at': int(at)}
    return dict(sorted(out.items(), key=lambda kv: kv[1]['at'])[-RETRY_MAX:])


def _load_state(path):
    """Le document de data/local/ground_state.json (lecteur borné), RAMENÉ À SA FORME : { schema: 1, aerodromes: { <OACI>: { at, ok, reason?, message? } }, failed?: { <OACI>: { n, at } } (_failed_of), host?: { refused429: entier } } et rien d'autre (une clé étrangère, grosse ou non, n'est pas reportée d'une écriture à la suivante) ; un fichier absent, illisible ou d'une autre forme : un document neuf."""
    v, why = safe_json.read(path, HELD_MAX)
    out = {'schema': 1, 'aerodromes': {}}
    if why or not isinstance(v, dict) or not isinstance(v.get('aerodromes'), dict):
        return out
    for k, e in v['aerodromes'].items():
        if isinstance(k, str) and ICAO.fullmatch(k) and isinstance(e, dict) and isinstance(e.get('at'), str):
            out['aerodromes'][k] = {'at': e['at'][:20], 'ok': e.get('ok') is True, **({} if e.get('ok') is True else {'reason': str(e.get('reason') or 'failed')[:20], 'message': str(e.get('message') or '')[:300]})}
    failed = _failed_of(v.get('failed'))
    if failed:
        out['failed'] = failed
    host = v.get('host')
    at = host.get('refused429') if isinstance(host, dict) else None
    if isinstance(at, (int, float)) and not isinstance(at, bool) and 0 <= at < 1e12:
        out['host'] = {'refused429': int(at)}
    return out


def _store_state(path, state):
    """Écrit le fichier d'état d'un bloc (`.tmp` puis os.replace). Le « lire, modifier, écrire » de l'appelant tient dans _STATE_LOCK (un travail LIBÉRÉ par Jobs dont le fil court encore et le suivant sont dans le même processus : sans lui, une entrée serait perdue ou un .tmp laissé) ; ground/state ne fait que lire un fichier remplacé d'un bloc."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False)
    os.replace(path + '.tmp', path)


def _note_refusal(data):
    """Un 429 : l'heure du refus d'Overpass (l'hôte) est écrite dans le fichier d'état, `host: { refused429: epoch }` ; elle tient au redémarrage du lanceur ; ne lève jamais."""
    try:
        path = os.path.join(data, *STATE_FILE)
        with _STATE_LOCK:
            state = _load_state(path)
            state['host'] = {'refused429': int(time.time())}
            _store_state(path, state)
    except (OSError, TypeError, ValueError):
        pass


def _blocked(data):
    """L'heure (epoch) du dernier 429 si elle date de moins d'une heure (HOST_PAUSE), None sinon ; une heure du futur au-delà d'une heure, ou qui n'est pas un nombre, est ignorée."""
    st, why = safe_json.read(os.path.join(data, *STATE_FILE), HELD_MAX)
    host = st.get('host') if not why and isinstance(st, dict) else None
    at, now = host.get('refused429') if isinstance(host, dict) else None, time.time()
    return int(at) if isinstance(at, (int, float)) and not isinstance(at, bool) and at <= now + HOST_PAUSE and now < at + HOST_PAUSE else None


def _cooling(data, icao):
    """L'heure (epoch) avant laquelle un travail d'office ne redemande pas CE terrain à Overpass (heure du dernier échec + l'attente du palier de RETRY_STEPS pour son compte d'échecs de suite), None si rien ne l'en empêche : aucun échec connu, attente passée, fichier d'état illisible ou altéré (aucun échec connu : jamais une exception), heure du futur au-delà de RETRY_SKEW."""
    e = _load_state(os.path.join(data, *STATE_FILE)).get('failed', {}).get(icao)      # le même lecteur que l'écriture : un fichier d'une autre forme est un document neuf
    now = CLOCK()
    until = e['at'] + max((s for k, s in RETRY_STEPS if e['n'] >= k), default=0) if e else None
    return until if until and e['at'] <= now + RETRY_SKEW and now < until else None


def _remember(data, icao, result):
    """Garde le résultat d'un terrain dans data/local/ground_state.json : { at, ok, reason?, message? } ; ne lève jamais."""
    path = os.path.join(data, *STATE_FILE)
    try:
        with _STATE_LOCK:
            state = _load_state(path)
            entry = {'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'ok': result.get('ok') is True}
            if not entry['ok']:
                entry['reason'] = str(result.get('reason') or 'failed')[:20]
                entry['message'] = str(result.get('message') or '')[:300]
            state['aerodromes'].pop(icao, None)
            state['aerodromes'][icao] = entry
            if entry['ok'] or result.get('reason') == 'no-data':      # l'éditeur a répondu : le compte d'échecs repart de zéro
                state.get('failed', {}).pop(icao, None)
            elif result.get('reason') == 'failed' and result.get('reached') is not False:      # rien livré ET une demande partie (une fusion en attente n'en est pas une) ; « cancelled » n'est pas un échec de l'éditeur
                n = state.get('failed', {}).pop(icao, {}).get('n', 0)
                state['failed'] = _failed_of({**state.get('failed', {}), icao: {'n': n + 1, 'at': CLOCK()}})
            if not state.get('failed'):
                state.pop('failed', None)
            while len(state['aerodromes']) > STATE_MAX:
                state['aerodromes'].pop(next(iter(state['aerodromes'])))
            _store_state(path, state)
    except (OSError, TypeError, ValueError):
        pass


def state(job, args, ctx):
    """Verbe ground/state (lecture seule) : { ok, aerodromes: { <OACI>: { at, ok, reason?, message? } } } — le dernier résultat de ground/fetch par terrain. Avec `args: { icaos: [<OACI>…] }` (au plus 20) : `held: { <OACI>: booléen }` en plus, pour les terrains demandés : vrai quand
    un travail d'office (auto) n'en demanderait rien parce que le dépôt les tient pour le cycle en cours (_held, la règle is_current) : la page n'a pas à juger avec sa propre règle."""
    out = {'ok': True, 'aerodromes': _load_state(os.path.join(ctx['data'], *STATE_FILE))['aerodromes']}      # le même lecteur que l'écriture : une forme, jamais un champ étranger
    if args and args.get('icaos'):
        out['held'] = {k: _held(ctx['data'], k) is not None for k in args['icaos']}
        retry = {k: _cooling(ctx['data'], k) for k in args['icaos']}      # `retry` : { <OACI>: epoch } des terrains en attente après un échec (un travail d'office n'en demanderait rien avant) ; absent sans attente
        if any(retry.values()):
            out['retry'] = {k: v for k, v in retry.items() if v}
    return out


def check_state(a):
    """Contrôle d'arguments (→ 400 si None) : rien, ou { icaos: [1 à 20 codes OACI de 4 caractères majuscules, sans doublon] } et rien d'autre."""
    if a == {} or a is None:
        return {}
    ok = isinstance(a, dict) and set(a) == {'icaos'} and isinstance(a['icaos'], list) and 1 <= len(a['icaos']) <= 20 and len(set(a['icaos'])) == len(a['icaos']) and all(isinstance(k, str) and ICAO.fullmatch(k) for k in a['icaos'])
    return {'icaos': list(a['icaos'])} if ok else None


def query(icao):
    """La requête Overpass d'un terrain : les ways « taxiway », les postes et portes (ways et nœuds), les points d'attente, dans la surface de l'aérodrome qui porte ce code OACI."""
    return ('[out:json][timeout:90];'
            f'area["aeroway"="aerodrome"]["icao"="{icao}"]->.a;('
            'way["aeroway"="taxiway"](area.a);'
            'way["aeroway"="apron"](area.a);'
            'way["aeroway"~"^(parking_position|gate)$"](area.a);'
            'node["aeroway"~"^(parking_position|gate|holding_position)$"](area.a);'
            'way["aeroway"="holding_position"](area.a););out geom;')


def check(a):
    """Contrôle d'arguments (→ 400 si None) : { icao: 4 caractères [A-Z0-9], dry?: booléen } et rien d'autre."""
    if not isinstance(a, dict) or not set(a) <= {'icao', 'dry'} or not isinstance(a.get('icao'), str):
        return None
    icao = a['icao'].strip().upper()
    if not ICAO.fullmatch(icao) or ('dry' in a and not isinstance(a['dry'], bool)):
        return None
    return {'icao': icao, 'dry': a.get('dry') is True}


# point d'arrêt (SOG-0297) : « NO ENTRY » n'est pas un nom, et le libellé d'un nom OpenStreetMap (« Point d'arrêt A ») s'ôte devant le repère (« A »)
NO_ENTRY = re.compile(r'no[\s_-]*entry', re.I)
HOLD_LABEL = re.compile(r"(?:point\s+d['’]\s*(?:arr[êée]t|attente)|holding\s+(?:point|position)|hold(?:ing)?\s+point)\s*[:\-]?\s*", re.I)


HOLD_RWY = re.compile(r'(.+?)\s*@\s*([0-9]{2}[LRC]?(?:\s*/\s*[0-9]{2}[LRC]?)?)')      # « W28@02/20 » : le repère, puis la piste que le point protège


def _name_rwy(tags, hold=False):
    """(nom, piste) : le nom affiché : `ref` (« A », « 12 ») puis `name`, sans signe de commande, espaces réduits, 16 signes au plus ; '' sans nom. Pour un point d'arrêt (`hold`) : « NO ENTRY »
    n'est pas un nom, le libellé « Point d'arrêt » / « Point d'attente » / « Holding point » / « Holding position » devant le repère est ôté (un libellé seul ne donne aucun nom), et un repère
    suivi de sa piste (« W28@02/20 ») se coupe : le nom est le repère (« W28 », ce qui se lit sur la carte) et la piste (« 02/20 ») va dans son propre champ. Piste : '' sans piste."""
    for k in ('ref', 'name'):
        v = tags.get(k) if isinstance(tags, dict) else None
        if isinstance(v, str):
            v = re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', v)
            v = ' '.join(v.split())
            rwy = ''
            if hold:
                v = '' if NO_ENTRY.fullmatch(v) else HOLD_LABEL.sub('', v, count=1).strip()
                m = HOLD_RWY.fullmatch(v)
                if m:
                    v, rwy = m.group(1), re.sub(r'\s+', '', m.group(2))
            v = v[:MAX_NAME].strip()
            if v:
                return v, rwy
    return '', ''


def _name(tags, hold=False):
    """Le nom affiché seul (voir _name_rwy)."""
    return _name_rwy(tags, hold)[0]


def _pt(lon, lat):
    """[lon, lat] arrondi à 1e-6, ou None hors du globe ou non fini."""
    try:
        lon, lat = float(lon), float(lat)
    except (TypeError, ValueError):
        return None
    if not (-180 <= lon <= 180 and -90 <= lat <= 90) or lon != lon or lat != lat:
        return None
    return [round(lon, 6), round(lat, 6)]


def _line(geometry):
    """Les points d'une géométrie Overpass (`out geom`), sans point invalide ni point répété à la suite ; au plus MAX_POINTS (un sur n au-delà)."""
    pts = []
    for g in geometry if isinstance(geometry, list) else []:
        p = _pt(g.get('lon'), g.get('lat')) if isinstance(g, dict) else None
        if p and (not pts or pts[-1] != p):
            pts.append(p)
    if len(pts) > MAX_POINTS:
        step = -(-len(pts) // MAX_POINTS)
        pts = pts[::step] + ([pts[-1]] if pts[-1] != pts[::step][-1] else [])
    return pts


def build(icao, response, cycle, warnings=None):
    """Le fichier d'un terrain d'après la réponse d'Overpass (`out geom`, JSON déjà lu) : { icao, cycle, source, attribution, items } ; items vide : rien à écrire. Un élément invalide est laissé de côté,
    sans arrêter les autres ; le même identifiant n'est gardé qu'une fois ; au plus MAX_ITEMS, les pistes de circulation d'abord. `warnings` : liste où dire ce qui a été laissé."""
    warnings = warnings if warnings is not None else []
    items, seen, skipped = [], set(), 0
    for el in response.get('elements', []) if isinstance(response, dict) else []:
        if not isinstance(el, dict) or el.get('type') not in ('way', 'node') or not isinstance(el.get('id'), int):
            skipped += 1
            continue
        tags = el.get('tags') if isinstance(el.get('tags'), dict) else {}
        aeroway = tags.get('aeroway')
        kind = 'twy' if aeroway == 'taxiway' else 'hold' if aeroway == 'holding_position' else 'apron' if aeroway == 'apron' else 'park' if aeroway in ('parking_position', 'gate') else None
        ident = ('w' if el['type'] == 'way' else 'n') + str(el['id'])
        if kind is None or ident in seen:
            skipped += 1
            continue
        name, rwy = _name_rwy(tags, kind == 'hold')
        item = {'id': ident, 'kind': kind, 'name': name}
        if rwy:
            item['rwy'] = rwy                              # un point d'arrêt : la piste que son repère protège (« 02/20 »), dite au survol
        if kind == 'park' and aeroway == 'gate':
            item['gate'] = True                            # une porte (pas un poste de stationnement) : le poste 12 d'une aire n'est pas la porte A12
        if el['type'] == 'node':
            p = _pt(el.get('lon'), el.get('lat'))
            if not p:
                skipped += 1
                continue
            item['point'] = p
        else:
            pts = _line(el.get('geometry'))
            if kind == 'twy':
                if len(pts) < 2:
                    skipped += 1
                    continue
                item['line'] = pts
            elif kind == 'apron':                          # une aire de trafic : son contour (au moins 3 sommets) et son centre, où poser son nom
                if len(pts) < 3:
                    skipped += 1
                    continue
                m = pts[:-1] if pts[0] == pts[-1] else pts
                item['line'] = pts
                item['point'] = [round(sum(p[0] for p in m) / len(m), 6), round(sum(p[1] for p in m) / len(m), 6)]
            elif pts:                                      # un poste ou un point d'attente dessiné en ligne ou en surface : un point (le milieu des sommets)
                m = pts[:-1] if len(pts) > 2 and pts[0] == pts[-1] else pts
                item['point'] = [round(sum(p[0] for p in m) / len(m), 6), round(sum(p[1] for p in m) / len(m), 6)]
            else:
                skipped += 1
                continue
        seen.add(ident)
        items.append(item)
    items.sort(key=lambda i: (KINDS.index(i['kind']), i['name'], i['id']))
    if skipped:
        warnings.append(f'{skipped} élément(s) laissé(s) de côté (type, identifiant ou géométrie non valides, doublon)')
    if len(items) > MAX_ITEMS:
        warnings.append(f'{len(items) - MAX_ITEMS} élément(s) au-delà de {MAX_ITEMS} non gardé(s)')
        items = items[:MAX_ITEMS]
    return {'icao': icao, 'cycle': cycle, 'source': 'osm', 'attribution': ATTRIBUTION, 'items': items}


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    os.replace(tmp, path)


def fetch(job, args, ctx):
    """Verbe ground/fetch : voir l'en-tête ; le résultat de chaque lecture (réussie ou non, hors « à blanc ») est gardé dans data/local/ground_state.json."""
    try:
        result = _fetch(job, args, ctx)
    except Exception as e:      # jamais un échec muet : le travail l'aurait dit, et le fichier d'état aussi
        result = {'ok': False, 'reason': 'failed', 'message': regen_jobs.clean_error(f'{type(e).__name__}: {e}', ctx)[:300]}
    # SOG-0841 (lot 2) : un travail cédé à un geste (job.yielded) n'a pas échoué : il n'écrit PAS « cancelled » dans l'état du sol (la page dirait « Sol non lu »), l'entrée d'avant reste
    # un résultat « tenu » (voir _held) n'a rien lu : l'entrée d'avant reste, intacte
    if not args.get('dry') and isinstance(result, dict) and not result.get('held') and not (getattr(job, 'yielded', False) and result.get('reason') == 'cancelled'):
        _remember(ctx['data'], args['icao'], result)
    return result


def _fetch(job, args, ctx):
    icao, data = args['icao'], ctx['data']
    if regen_jobs.merge_pending(ctx):
        return {'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing installed; "Synchronise" settles it', 'reached': False}
    if args.get('dry'):
        return {'ok': True, 'dry': True, 'icao': icao, 'plan': {'host': HOST, 'calls': 1, 'file': f'proc/ground/{icao}.json'}}
    if getattr(job, 'auto', False) is True:      # sans geste du pilote : ce que le dépôt tient pour ce cycle n'est pas redemandé ; un GESTE (« Lire le sol ») redemande toujours
        held = _held(data, icao)
        if held:
            job.log(f'{icao}: ' + ('fichier du cycle déjà là' if held[0] == 'file' else 'rien chez OpenStreetMap, déjà vu ce cycle') + ', aucune demande à Overpass')
            # `reached: False` : aucune demande n'est partie, l'attente minimale (MIN_GAP) n'est pas posée (Jobs._give_back, comme weather/world) ; `ok: True` pour un fichier tenu (la page le lit comme une lecture réussie, sans éléments à compter),
            # `ok: False` / `no-data` pour un terrain sans donnée (la page le dit comme la première fois : jamais « lu »)
            more = {'ok': False, 'reason': 'no-data', 'message': NO_DATA.format(icao)} if held[0] == 'no-data' else {'ok': True, 'icao': icao, 'file': f'proc/ground/{icao}.json'}
            return {**more, 'held': True, 'why': held[0], 'cycle': held[1], 'reached': False}
        until = _blocked(data)
        if until:      # le 429 est le mot de l'HÔTE : aucune demande d'office, pour aucun terrain, pendant une heure (un geste du pilote garde son droit)
            job.log(f'{icao}: Overpass a refusé (429) il y a moins d\'une heure, aucune demande d\'office')
            return {'ok': False, 'reason': 'failed', 'message': 'Overpass refused a request (HTTP 429) less than an hour ago: no automatic read before ' + datetime.fromtimestamp(until + HOST_PAUSE, timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
                    'held': True, 'why': 'host-429', 'until': until + HOST_PAUSE, 'reached': False}
        until = _cooling(data, icao)
        if until:      # la lecture de CE terrain a échoué : pas de nouvelle demande d'office avant l'attente de RETRY_STEPS (un geste du pilote garde son droit, et un autre terrain n'est pas touché)
            job.log(f'{icao}: la dernière lecture a échoué, aucune demande d\'office avant la fin de l\'attente')
            return {'ok': False, 'reason': 'failed', 'message': 'A read of this aerodrome failed lately: no automatic read before ' + datetime.fromtimestamp(until, timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'held': True, 'why': 'retry-wait', 'until': int(until), 'reached': False}
    warnings, touched = [], []
    try:
        job.step(f'{icao}: Overpass ({HOST}), une requête', 0, 1, 'requête')
        status, body = _get(job, URL + urllib.parse.quote(query(icao)), touched)
        if status == 429:      # le mot de l'hôte, pour un geste comme pour un travail d'office : les travaux d'office s'arrêtent une heure (le geste lui-même n'est pas bloqué)
            _note_refusal(data)
        if job.cancelled():
            return {'ok': False, 'reason': 'cancelled'}
        if status != 200:
            return {'ok': False, 'reason': 'failed', 'message': f'Overpass answered HTTP {status}' + (' (busy: try again in a minute)' if status in (429, 504) else '')}
        job.step(f'{icao}: lecture de la réponse', 1, 1, 'requête')
        try:
            response = json.loads(body.decode('utf-8'))
        except ValueError:
            return {'ok': False, 'reason': 'failed', 'message': 'Overpass answer is not JSON'}
        doc = build(icao, response, date.today().isoformat(), warnings)
        if not doc['items']:
            return {'ok': False, 'reason': 'no-data', 'message': NO_DATA.format(icao), 'warnings': warnings}
        text = json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + '\n'
        counts = {k: sum(1 for i in doc['items'] if i['kind'] == k) for k in KINDS}
        with regen_jobs.shielded(job):      # SOG-0841 (lot 2) : les ÉCRITURES (le fichier, l'index, le commit) tiennent dans un bouclier : une cession n'en coupe aucune, ou elle refuse l'entrée et rien n'est écrit
            _write(os.path.join(data, 'proc', 'ground', f'{icao}.json'), text)
            index_path = os.path.join(data, 'proc', 'ground', 'index.json')
            try:
                with open(index_path, encoding='utf-8') as f:
                    index = json.load(f)
                if not isinstance(index, dict) or not isinstance(index.get('aerodromes'), dict):
                    raise ValueError
            except (OSError, ValueError):
                index = {'schema': 1, 'aerodromes': {}}
            index['aerodromes'][icao] = {'cycle': doc['cycle'], **counts, 'bytes': len(text.encode('utf-8'))}
            _write(index_path, json.dumps(index, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
            done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), [f'proc/ground/{icao}.json', 'proc/ground/index.json'], f':world_map: Couche sol de {icao} (OpenStreetMap, ODbL) : {counts["twy"]} voies, {counts["park"]} postes, {counts["hold"]} points d\'attente')
    except regen_jobs.Cancelled:      # cédé pendant la requête ou avant le bouclier : rien n'a été écrit
        return {'ok': False, 'reason': 'cancelled'}
    except (OSError, urllib.error.URLError, regen_jobs.TooLarge) as e:
        return {'ok': False, 'reason': 'failed', 'message': regen_jobs.clean_error(str(e), ctx)[:300], **({'reached': False} if not touched and _no_contact(e) else {})}      # sans paquet parti : aucune demande n'est partie (les rythmes sont rendus, le compte d'échecs ne bouge pas)
    if done.get('warning'):
        warnings.append('git: ' + done['warning'])
    job.log(f'{icao}: {counts["twy"]} voie(s), {counts["park"]} poste(s), {counts["hold"]} point(s) d\'attente, {len(text.encode("utf-8"))} octets')
    return {'ok': True, 'icao': icao, 'items': counts, 'bytes': len(text.encode('utf-8')), 'truncated': any('au-delà' in w for w in warnings), 'commit': done.get('commit'), 'warnings': warnings[:50],
            'file': f'proc/ground/{icao}.json'}


VERBS = {('ground', 'fetch'): (fetch, check), ('ground', 'state'): (state, check_state)}
