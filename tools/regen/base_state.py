"""L'état de la base par zone et la mise à jour incrémentale (jeu « base » du lanceur ; V3 § 10.44, SOG-0071) — chargé par regen_jobs.load_verbs(). Bibliothèque standard seulement.

  · `base/status` { zones?: [identifiants], personal?: [sources] } : UN appel, l'état de chaque zone demandée (par défaut, celles que la base publie et celles que le poste a construites), avec la ou les RAISONS en code et paramètres
    (la page les dit dans les quatre langues : frame/aerodb/INTEGRATION.md « The state per zone »). Rend { ok, current, parserVersion, scopeSorts: [sortes de base/scope], zones: { <zone>: { state, reason, reasons, buildable, builtCycle, expectedCycle, parserVersion } }, counts }.
    state : 'up-to-date' | 'stale' | 'never-built' | 'failed' ('building' est celui de la page : un travail en cours occupe le lanceur, ce verbe est alors refusé (409) et la page lit les zones du travail).
    personalUnread (SOG-0773) : [source] les sources sous licence personnelle dont le fichier est sur le poste pour la zone et que la construction en place n'a pas lues faute de coche (identifiants seulement ; toujours présent, [] par défaut) ;
    awaitsTick (SOG-0834) : [source] les sources sous licence personnelle dont les fichiers sont, sur le poste, LES SEULS de la zone, quand la coche du lanceur ne les déclare pas ([] sinon) : rien que la construction puisse lire ; `buildable` est alors faux, quel que soit le dernier état (jamais construite, en échec) ; base/build n'envoie pas la zone à la page.
    la raison `inputs-changed` porte `modified` (les vraies modifications) et `firstRead` ([source] : premier fichier lu d'une source que la coche vient de déclarer).
    reasons : [{ code, ... }] dans l'ordre d'importance : never-built, failed, pickup-waiting, source-newer, inputs-changed, parser-old, files-missing, source-old ; reason = le premier ; buildable : une construction changerait quelque chose
    (faux pour pickup-waiting et source-old : il faut d'abord un fichier plus récent, que la reprise ou le téléchargement apporte). Rien n'est écrit.
  · `base/update` { zones, personal?, fetch?: vrai } : « Mettre à jour » — télécharge (base/fetch : seulement ce qui a changé), lit l'état, construit SEULES les zones que l'état dit à reconstruire (jamais construites, en échec, source plus récente,
    entrées changées, parseur ancien, fichiers manquants), rend l'état d'après. Idempotent : rien n'a bougé → rien n'est construit. La reprise de Téléchargements n'est PAS faite ici (elle se montre puis se prend : base/pickup) : une zone qui
    l'attend est dite (`waiting`).
Ce que la construction a lu est gardé à part : data/local/build/<zone>.json (local au poste, jamais publié) : { zone, cycle, builtAt, parserVersion, personal, inputs: { nom: { size, mtime, sha256 } }, failed? } — de quoi dire « entrées changées »
sans rien deviner ; une zone construite avant ce fichier est jugée sur ses cycles, son parseur et ses fichiers seulement."""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import types
import zipfile
import zip_guard

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import aero_cycles  # noqa: E402
import base_gains  # noqa: E402  (SOG-0568 : ce qu'une relecture ou une mise à jour apporte à un pays)
import safe_json  # noqa: E402
import newer_asked  # noqa: E402  (le délai de 24 h d'un pays dont la source n'a pas publié le cycle en vigueur)
import scope_rows  # noqa: E402  (SOG-0782 : la liste fermée des sortes mesurées, dite par base/status ; aucune entrée-sortie)
import regen_jobs  # noqa: E402
from regen import slices as SL  # noqa: E402  (la liste fermée des tranches de prise ; aucune entrée-sortie)
import zone_publish  # noqa: E402  (l'état de publication de chaque zone, SOG-0258)

RECORD_DIR = ('local', 'build')
ORDER = ('index-orphan', 'never-built', 'failed', 'pickup-waiting', 'source-newer', 'personal-undeclared', 'inputs-changed', 'source-unbuilt', 'parser-old', 'files-missing', 'source-unread', 'source-missing', 'source-old')
BUILDABLE = {'index-orphan', 'never-built', 'failed', 'source-newer', 'inputs-changed', 'source-unbuilt', 'parser-old', 'files-missing'}
POINT_SOURCES = (*dict.fromkeys(('sia', 'nats', 'enaire', 'airnav', 'dfs', 'lfv', 'faa', 'navpt', 'avians',
                                    *(i for i, p in aero_cycles.PROFILES.items() if {'points', 'airways'} & set(p['contents'])))),)      # SOG-0743 : the States that are only a profile are read from their profile, no name written for them      # les sources dont la suite lit les points ou les voies aériennes (openAIP n'en porte pas)
MAX_ZONES = 60


def _ns(verb):
    """Les noms d'un autre jeu du lanceur (base.py, base_sources.py) : chargés par load_verbs, pas importables par leur nom."""
    entry = regen_jobs.REGISTRY.get(verb)
    return types.SimpleNamespace(**entry[0].__globals__) if entry else None


def compat_version():
    """La plus ancienne version du lecteur dont la page lit encore une base telle quelle (shared/sia_base.js › COMPAT) ; 0 si elle ne se lit pas. Sous elle, une zone est à reconstruire (`parser-old`) ;
    au-dessus, ses données SERVENT : le pays est « à jour », la table des gains (tools/base_gains.py) dit ce qu'une relecture lui apporterait (SOG-0568)."""
    try:
        with open(os.path.join(ROOT, 'shared', 'sia_base.js'), encoding='utf-8') as f:
            m = re.search(r'const COMPAT =\s*(\d{1,4})', f.read())
        return int(m.group(1)) if m else 0
    except (OSError, ValueError):
        return 0


def piece_present(data, g):
    """La pièce d'un gain (un fichier que le code attend, hors de data/sia : route/levels_fr.json) est-elle là et lisible ? Lue par safe_json (bornée, jamais d'exception).
    SOG-0777 : `piece: {key}` : un fichier de la SOURCE du gain (ceux que file_source lui attribue) est un objet JSON qui porte cette clé de premier niveau (`directionAudit` : le fichier a été lu avec le sens)."""
    piece = g['piece']
    if isinstance(piece, dict):
        return source_piece_present(data, g.get('source'), piece.get('key'))
    held, why = safe_json.read(os.path.join(data, *piece), 65536)
    return not why and isinstance(held, dict)


def source_piece_present(data, source, key):
    """SOG-0777 : un fichier de `source` porte-t-il la clé `key` ? Lu par safe_json (borné à 8 Mio, jamais d'exception : un fichier illisible n'a pas la clé)."""
    if not isinstance(source, str) or not isinstance(key, str):
        return False
    B, S = _ns(('base', 'build')), _ns(('base', 'fetch'))
    for rel, path in B.list_inputs(data).items():
        fs = S.file_source(rel)
        if fs and fs['source'] == source:
            held, why = safe_json.read(path, 8 * 1024 * 1024)
            if not why and isinstance(held, dict) and key in held:
                return True
    return False


def parser_version():
    """La version du parseur que la page construit avec (frame/aerodb/catalogue.js › PARSER_VERSION) ; 0 si elle ne se lit pas."""
    try:
        with open(os.path.join(ROOT, 'frame', 'aerodb', 'catalogue.js'), encoding='utf-8') as f:
            m = re.search(r'const PARSER_VERSION = (\d+)', f.read())
        return int(m.group(1)) if m else 0
    except OSError:
        return 0


# ----------------------------------------------------------------------------------------------------------------------- ce que la construction a lu
def inputs_of(data, zone, personal):
    """Les fichiers de data/sia/ qui nourrissent une zone : { chemin relatif: chemin réel } — ceux que base.list_inputs voit et que la règle d'attribution (base_sources.file_source) donne à la zone ou à toutes (mora.csv) ; une source sous
    licence d'usage personnel (NATS, ENAIRE, AirNav) seulement si la case « personnel » la déclare."""
    B, S = _ns(('base', 'build')), _ns(('base', 'fetch'))
    out = {}
    for rel, path in B.list_inputs(data).items():
        z = S.attributed_zone(rel)
        fs = S.file_source(rel)
        if z not in (zone, '*') or (fs and fs['source'] in aero_cycles.PERSONAL_CYCLED and fs['source'] not in personal):
            continue
        out[rel] = path
    return out


def awaiting_tick(data, zone, personal, inputs=None):
    """SOG-0834 : les sources sous licence personnelle (identifiants, triés) dont les fichiers sont, sur le poste, LES SEULS de cette zone et que la coche du lanceur ne déclare pas ; [] sinon. Une zone dans ce cas n'a rien que
    la construction puisse lire : la page de construction n'aurait aucun fichier pour elle (« Aucun fichier pour les zones actives »). Elle ATTEND la coche : jamais construite, jamais « en échec », quel que soit son dernier état. Un fichier
    d'une autre source (openAIP, la source du SIA…) rend la zone constructible sans les sources personnelles : elle n'attend rien (elles sont dites non lues, `personalUnread`). mora.csv ('*', à aucune zone) ne nourrit aucune zone ici."""
    B, S = _ns(('base', 'build')), _ns(('base', 'fetch'))
    declared = set(personal or ())
    unread, read = set(), 0
    for rel in (inputs if inputs is not None else B.list_inputs(data)):
        if S.attributed_zone(rel) != zone:
            continue
        fs = S.file_source(rel)
        if fs and fs['source'] in aero_cycles.PERSONAL_CYCLED and fs['source'] not in declared:
            unread.add(fs['source'])
        else:
            read += 1
    return [] if read else sorted(unread)


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def signature(paths, before=None):
    """{ nom: { size, mtime, sha256 } } des fichiers : l'empreinte n'est recalculée que si la taille ou la date a changé depuis `before` (la même empreinte sinon)."""
    out = {}
    for rel, path in sorted(paths.items()):
        try:
            st = os.stat(path)
        except OSError:
            continue
        old = (before or {}).get(rel)
        if old and old.get('size') == st.st_size and old.get('mtime') == st.st_mtime_ns and old.get('sha256'):
            out[rel] = old
            continue
        try:
            out[rel] = {'size': st.st_size, 'mtime': st.st_mtime_ns, 'sha256': _sha(path)}
        except OSError:
            continue
    return out


def _record_path(data, zone):
    return os.path.join(data, *RECORD_DIR, f'{zone}.json')


def read_record(data, zone):
    try:
        with open(_record_path(data, zone), encoding='utf-8') as f:
            rec = json.load(f)
        return rec if isinstance(rec, dict) and rec.get('zone') == zone else None
    except (OSError, ValueError):
        return None


def licensed_feed(zone, personal):
    """Les sources sous licence d'usage personnel que cette construction a LUES pour la zone (A1d) : déclarées dans `personal` ET qui nourrissent la zone (`sources_of`), triées. Ce que la garde de
    publication (tools/publish_guard.py) lit dans l'enregistrement, champ `licensed`. La garde ÉCHOUE FERMÉE : sans le catalogue (jeu non chargé), toutes les sources déclarées comptent."""
    S = _ns(('base', 'fetch'))
    if not S:
        return sorted(set(personal or ()))
    feeding = set(S.sources_of(zone))
    return sorted({x for x in personal or () if x in feeding and S.SOURCES.get(x, {}).get('personal') and S.SOURCES[x].get('kind') != 'local'})


def unlicense(data, zone):
    """Retire le champ `licensed` de l'enregistrement de la zone AVANT qu'une construction installe ses fichiers (A1d, Sécurisation) : tant que les nouveaux fichiers ne sont pas tous là, la garde de publication ne
    lit plus l'ancien dit (peut-être « libre ») et présume la zone sous licence (elle échoue fermée) ; la construction réécrit l'enregistrement complet quand elle a fini. Rend vrai si rien n'est à retirer ou si c'est fait,
    faux si l'écriture échoue (la construction s'arrête alors : jamais des fichiers installés sous un dit périmé)."""
    rec = read_record(data, zone)
    if not isinstance(rec, dict) or 'licensed' not in rec:
        return True
    return write_record(data, zone, **{k: v for k, v in rec.items() if k not in ('zone', 'licensed')})


def write_record(data, zone, **fields):
    """Garde ce que la construction de la zone a lu (ou son échec). Écrit d'un coup ; une erreur d'écriture n'arrête rien (l'état se jugera sans)."""
    path = _record_path(data, zone)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'zone': zone, **fields}, ensure_ascii=False, indent=1) + '\n')
        os.replace(path + '.tmp', path)
        return True
    except OSError:
        return False


def mark_failed(data, zone, error, at=None, message=''):
    """Garde l'échec de la dernière construction avec ce que la dernière réussie avait lu : la zone est dite « en échec » jusqu'à la prochaine réussie."""
    rec = {k: v for k, v in (read_record(data, zone) or {}).items() if k != 'zone'}
    return write_record(data, zone, **{**rec, 'failed': {'error': error, 'at': at or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **({'message': str(message)[:300]} if message else {})}})


# ----------------------------------------------------------------------------------------------------------------------- l'état
def built_folders(data, zone):
    """Les cycles construits d'une zone (dossiers de data/sia/base/<zone>/ qui portent un meta.json), triés."""
    base = os.path.join(data, 'sia', 'base', zone)
    try:
        return sorted(n for n in os.listdir(base) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', n) and os.path.isfile(os.path.join(base, n, 'meta.json')))
    except OSError:
        return []


def _meta_version(path):
    try:
        with open(path, encoding='utf-8') as f:
            v = json.load(f).get('parserVersion')
        return v if isinstance(v, int) and not isinstance(v, bool) else None
    except (OSError, ValueError, AttributeError):
        return None


def waiting_pickups(data, zones, ctx, held):
    """Ce qui attend dans Téléchargements sans avoir été pris : { zone: [{ code: 'pickup-waiting', source, set?, cycle?, zip }] } (NATS : un jeu à la fois, comme base/pickup ; SIA : le zip dont le cycle dépasse celui que le poste détient)."""
    S = _ns(('base', 'fetch'))
    dirs = list((ctx.get('downloads') or (lambda: []))())
    out = {}
    if not dirs or S is None:
        return out
    gz = [z for z in zones if 'nats' in S.sources_of(z)]
    if gz:
        plan = S.pickup(S._Quiet(), {'zones': gz, 'dry': True, '_sets_only': True}, ctx)
        for z, v in (plan.get('zones') or {}).items():
            for s in v['sets']:
                if s['state'] == 'waiting':
                    out.setdefault(z, []).append({'code': 'pickup-waiting', 'source': 'nats', 'set': s['set'], 'cycle': s.get('cycle'), 'zip': s['zip']})
    if 'pt' in zones and 'navpt' in S.sources_of('pt'):      # SOG-0244 : un eAIP du Portugal (zip qui porte une ISO, ISO, dossier) plus récent que la couche prise ; les NOMS seulement, rien n'est lu
        try:
            import eaip_annexe15 as core
            cands = S.aero_fetch.eaip_candidates(core.PROFILES['pt'], ctx.get('downloads'))
            layers = [os.path.getmtime(os.path.join(data, 'sia', 'zones', 'pt', n)) for n in os.listdir(os.path.join(data, 'sia', 'zones', 'pt')) if core.out_re(core.PROFILES['pt']).fullmatch(n)] if os.path.isdir(os.path.join(data, 'sia', 'zones', 'pt')) else []
            newest = max(cands, key=lambda c: c[2]) if cands else None
            if newest and (not layers or newest[2] > max(layers)):
                out.setdefault('pt', []).append({'code': 'pickup-waiting', 'source': 'navpt', 'zip': newest[1]})
        except (OSError, ValueError, AttributeError):
            pass
    if 'fr' in zones:
        zp = S._latest(dirs, S.PICKUP['sia']['zip'])
        if zp:
            try:
                with zip_guard.open_zip(zp) as zf:
                    cycles = [c[1] for i in regen_jobs.zip_check(zf) if not i.is_dir() and (c := aero_cycles.cycled(i.filename.replace('\\', '/').rsplit('/', 1)[-1]))]
            except (zipfile.BadZipFile, OSError, ValueError, regen_jobs.TooLarge):
                cycles = []
            if cycles and max(cycles) > ((held.get('sia') or {}).get('cycle') or ''):
                out.setdefault('fr', []).append({'code': 'pickup-waiting', 'source': 'sia', 'cycle': max(cycles), 'zip': os.path.basename(zp)})
    return out


def _declared(data, zone):
    """Le cycle que l'index de la base (sia/base/index.json) déclare pour la zone, ou None."""
    try:
        with open(os.path.join(data, 'sia', 'base', 'index.json'), encoding='utf-8') as f:
            e = ((json.load(f) or {}).get('zones') or {}).get(zone)
        c = e.get('cycle') if isinstance(e, dict) else None
        return c if isinstance(c, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', c) else None
    except (OSError, ValueError, AttributeError):
        return None


def _data_len(path):
    try:
        with open(path, encoding='utf-8') as f:
            d = (json.load(f) or {}).get('data')
        return len(d) if isinstance(d, (list, dict)) else None
    except (OSError, ValueError, AttributeError):
        return None


def download_times(data, inputs, S):
    """{ (zone, source): date (epoch) du plus récent fichier que le poste détient pour cette source de cette zone } : les fichiers de data/sia/ rangés par file_source ; lecture seule, sans réseau."""
    latest = {}
    for rel in inputs:
        fs = S.file_source(rel)
        if not fs:
            continue
        try:
            t = os.stat(os.path.join(data, 'sia', *str(rel).split('/'))).st_mtime
        except OSError:
            continue
        k = (fs['zone'], fs['source'])
        latest[k] = max(latest.get(k, 0), t)
    return latest


def download_state(zone, current, personal, latest, S, absent=frozenset()):
    """Les sources de la zone TÉLÉCHARGEABLES déjà présentes sur le poste (SOG-0180) : { done, cycle (le cycle AIRAC en vigueur), at (ISO UTC de la plus ancienne des dernières dates, None sans fichier), sources: { <id>: { present, at } } }. `done` : chaque source
    téléchargeable de la zone (ni déposée à la main, ni lue sur ce poste seulement ; ENAIRE seulement avec sa coche « personnel ») a un fichier écrit depuis le début du cycle en vigueur. Une zone sans source téléchargeable : done faux, sources vides."""
    names = [x for x in S.sources_of(zone) if S.SOURCES[x]['kind'] == 'download' and (x != 'enaire' or 'enaire' in personal)]
    if 'openaip' in names and ((zone, 'openaip') not in latest and (len(zone) != 2 or all(f'{zone}_{layer}' in absent for layer in ('asp', 'apt', 'nav', 'rpp')))):
        names.remove('openaip')                      # openAIP n'a aucun export de ce pays (ou la zone n'a pas de code de pays) : rien à attendre de lui, la zone n'en est pas « en retard »
    start = datetime.datetime.combine(datetime.date.fromisoformat(current), datetime.time(0, 0), datetime.timezone.utc).timestamp()
    iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    sources = {x: {'present': (zone, x) in latest, 'at': iso(latest[(zone, x)]) if (zone, x) in latest else None} for x in names}
    ats = [latest[(zone, x)] for x in names if (zone, x) in latest]
    return {'done': bool(names) and all((zone, x) in latest and latest[(zone, x)] >= start for x in names), 'cycle': current, 'at': iso(min(ats)) if ats else None, 'sources': sources}


def hand_deposit(zone, rec, inputs, rx):
    """AAAA-MM-JJ du dépôt à la main (nom `avians_<pays>_enr_dep_AAAAMMJJ.geojson`, tools/regen/base_cycle.DEPOSIT_FILE) sur lequel une zone est construite — la date la plus récente —, ou '' : SOG-0368. Ce que la construction a LU (le relevé de la zone,
    `rec['inputs']`) fait foi ; sans relevé, les fichiers présents. La date est celle du DÉPÔT, jamais d'une édition (un dépôt à la main n'en a pas)."""
    if rx is None:
        return ''
    keys = rec['inputs'] if rec and isinstance(rec.get('inputs'), dict) else inputs
    best = ''
    for rel in keys:
        m = rx.match(rel) if isinstance(rel, str) else None
        if m and rel.split('/')[1] == zone:
            best = max(best, f'{m.group(2)}-{m.group(3)}-{m.group(4)}')
    return best


def zone_states(data, zones, personal, ctx):
    """L'état des zones (voir l'en-tête) : { zone: { state, reason, reasons, buildable, builtCycle, expectedCycle, parserVersion, datedBy?, deposited? } } ; `datedBy: 'file'` et `deposited` (AAAA-MM-JJ du dépôt) : la zone est construite sur un dépôt à la main, sans édition (SOG-0368)."""
    B, S = _ns(('base', 'build')), _ns(('base', 'fetch'))
    today = ctx.get('today')
    current = aero_cycles.airac_start(today)
    inputs = B.list_inputs(data)
    sources = aero_cycles.report(inputs, today, root=os.path.join(data, 'sia'))
    used = aero_cycles.used_sources(sources, personal)
    parser = parser_version()
    compat = compat_version() or parser      # SOG-0568 : lu UNE fois ; illisible, on retombe sur la version courante (échoue FERMÉ : une zone d'un autre lecteur est « à reconstruire », jamais « à jour » sans preuve)
    wait = waiting_pickups(data, zones, ctx, sources)
    latest = download_times(data, inputs, S) if S else {}
    absent = S.absent_load(ctx, current) if S else frozenset()
    out = {}
    deposit_rx = getattr(_ns(('base', 'cycle')), 'DEPOSIT_FILE', None)
    for z in zones:
        reasons, notices = [], []
        folders = built_folders(data, z)
        own = aero_cycles.zone_cycle(z, used)
        declared = _declared(data, z)
        if declared:
            gone = [k for k in ('meta', *B.KINDS) if not os.path.isfile(os.path.join(data, 'sia', 'base', z, declared, f'{k}.json'))]
            if gone:        # l'index annonce un cycle dont des fichiers manquent : l'appli dirait « aucune base installée » (SOG-0143)
                reasons.append({'code': 'index-orphan', 'cycle': declared, 'count': len(gone)})
        rec = read_record(data, z)
        limit = max(own, current) if own else current           # Maintenance du Royaume-Uni (12/11) : un dossier d'un cycle POSTÉRIEUR à celui que les sources portent (construit trop tôt, à l'arrivée anticipée d'un fichier du cycle suivant) n'est pas « le cycle construit » : un nouveau passage sur le cycle courant ne le touche jamais ; il compte quand son cycle vient
        built = ([f for f in folders if f <= limit] or folders)[-1] if folders else None
        if not folders:
            if not reasons:
                reasons.append({'code': 'never-built'})
        else:
            if rec and rec.get('failed') and rec['failed'].get('at', '') >= (rec.get('builtAt') or ''):
                reasons.append({'code': 'failed', 'error': rec['failed'].get('error'), **({'message': rec['failed']['message']} if rec['failed'].get('message') else {})})
            if own and built < own:
                reasons.append({'code': 'source-newer', 'source': aero_cycles.ZONE_SOURCE[z], 'cycle': own, 'built': built})
            elif own and own < current:
                reasons.append({'code': 'source-old', 'source': aero_cycles.ZONE_SOURCE[z], 'cycle': own, 'current': current})
            feeding = set(S.sources_of(z)) if S else set(aero_cycles.PERSONAL_CYCLED)      # SOG-0260 : l'enregistrement garde les sources déclarées à la construction (liste globale) : seules celles qui NOURRISSENT la zone comptent
            undeclared = [x for x in aero_cycles.PERSONAL_CYCLED if rec and x in (rec.get('personal') or []) and x not in personal and x in feeding]
            for x in undeclared:                # SOG-0226 : construite avec une source sous licence personnelle que la case « personnel » ne déclare plus : le dit en code, pas par le nom d'un de ses fichiers
                reasons.append({'code': 'personal-undeclared', 'source': x})
            if rec and isinstance(rec.get('inputs'), dict) and not rec.get('failed'):
                now = signature(inputs_of(data, z, personal), rec['inputs'])
                changed = sorted({k for k in now if k not in rec['inputs'] or rec['inputs'][k].get('sha256') != now[k]['sha256']} | {k for k in rec['inputs'] if k not in now})
                changed = [k for k in changed if not ((fs := S.file_source(k)) and fs['source'] in undeclared)]        # les fichiers de la source non déclarée ne sont pas des « entrées changées » : c'est la raison ci-dessus
                if changed:
                    # SOG-0773 : le fichier d'une source sous licence personnelle que la construction en place n'avait PAS lue (la case ne la déclarait pas ; l'enregistrement le sait : `personal`) et que la coche vient de poser parmi les entrées n'est pas une
                    # « modification » : c'est sa PREMIÈRE lecture. Une vraie modification est un fichier que l'enregistrement connaît (même clé, autre empreinte) ou un fichier d'une source qu'il avait déjà lue.
                    was = {x for x in rec['personal'] if isinstance(x, str)} if isinstance(rec.get('personal'), list) else None      # le fichier est local au poste mais lu comme NON FIABLE : seules les chaînes comptent (jamais un TypeError sur un élément non hachable)
                    source_of = lambda k: ((S.file_source(k) or {}).get('source') if S else None)
                    first_read = lambda k: was is not None and k in now and k not in rec['inputs'] and source_of(k) in aero_cycles.PERSONAL_CYCLED and source_of(k) not in was
                    first = sorted({source_of(k) for k in changed if first_read(k)})
                    reasons.append({'code': 'inputs-changed', 'count': len(changed), 'names': changed[:3], 'modified': sum(1 for k in changed if not first_read(k)), **({'firstRead': first} if first else {})})
            version = _meta_version(os.path.join(data, 'sia', 'base', z, built, 'meta.json'))
            if parser and (version is None or version < max(compat, 1)):      # SOG-0568 : SOUS le format que la page lit encore seulement ; au-dessus, les données servent (les gains, plus bas)
                reasons.append({'code': 'parser-old', 'built': version, 'current': parser})
            missing = [k for k in B.KINDS if not os.path.isfile(os.path.join(data, 'sia', 'base', z, built, f'{k}.json'))]
            if missing:
                reasons.append({'code': 'files-missing', 'count': len(missing)})
            elif _data_len(os.path.join(data, 'sia', 'base', z, built, 'points.json')) == 0 and _data_len(os.path.join(data, 'sia', 'base', z, built, 'airways.json')) == 0:
                # construite sans point ni voie : la zone a une source qui en porte (le fichier manque : à fournir) ou n'en a aucune (openAIP : la source ne les porte pas)
                giving = [s for s in S.sources_of(z) if s in POINT_SOURCES]
                if giving:
                    g = giving[0]
                    there = any((fs := S.file_source(rel)) and fs['source'] == g for rel in inputs)
                    if not there:
                        reasons.append({'code': 'source-missing', 'source': g})                    # le fichier de la source n'est pas sur le poste : à fournir
                    elif g in aero_cycles.PERSONAL_CYCLED and g not in personal:
                        reasons.append({'code': 'source-unread', 'source': g, 'why': 'personal'})   # le fichier est là, la case « personnel » ne le déclare pas : construit sans
                    else:
                        reasons.append({'code': 'source-unbuilt', 'source': g})                    # le fichier est là et lisible : la zone a été construite avant lui
                else:
                    notices.append({'code': 'no-points', 'source': 'openaip'})
        reasons += wait.get(z, [])
        reasons.sort(key=lambda r: ORDER.index(r['code']))
        gains = {'redo': [], 'update': [], 'waitsTick': []}
        if not reasons and folders:      # SOG-0568 : un pays à jour dit ce qu'une relecture (sans téléchargement) ou une mise à jour (une page) lui apporterait ; un pays à refaire n'a pas de relecture à proposer
            mine = [rel for rel in inputs if S and S.attributed_zone(rel) in (z, '*')]
            srcs = {fs['source'] for rel in mine if S and (fs := S.file_source(rel))}
            version = _meta_version(os.path.join(data, 'sia', 'base', z, built, 'meta.json'))
            # la coche (SOG-0772, l'ergonome) : un gain se juge sur ce que la CONSTRUCTION lirait (inputs_of : une source sous licence personnelle que la case ne déclare pas n'est pas lue) ;
            # celui qui ne tient QU'À de telles sources n'est pas une relecture possible : il attend la coche (`waitsTick`, le même libellé), sans geste de relecture
            unread = lambda rel: bool(S and (fs := S.file_source(rel)) and fs['source'] in aero_cycles.PERSONAL_CYCLED and fs['source'] not in personal)
            kept = [rel for rel in mine if not unread(rel)]
            gains = {**base_gains.pending(z, version, {x for x in srcs if x not in aero_cycles.PERSONAL_CYCLED or x in personal}, lambda g: piece_present(data, g), has_inputs=bool(kept), files=kept), 'waitsTick': []}
            held = base_gains.pending(z, version, srcs, lambda g: piece_present(data, g), has_inputs=bool(mine), files=mine)['redo']
            waits = [g for g in held if g['id'] not in {x['id'] for x in gains['redo']}]
            gains['update'] = [g for g in gains['update'] if 'source' in g or g['id'] not in {x['id'] for x in waits}]      # sans fichier lisible, un gain de relecture ne devient pas une « mise à jour » : il attend la coche
            gains['waitsTick'] = waits
            # SOG-0777 : un gain de PIÈCE dont la source est sous licence personnelle que la case ne déclare pas : la mise à jour ne la lirait pas (base/fetch la saute) : il attend la coche, comme un gain de relecture
            moved = [g for g in gains['update'] if g.get('source') in aero_cycles.PERSONAL_CYCLED and g['source'] not in personal]
            if moved:
                gains['update'] = [g for g in gains['update'] if g not in moved]
                gains['waitsTick'] = waits + moved
        # SOG-0773 : les sources sous licence personnelle dont le fichier est sur le poste pour cette zone et que la construction en place n'a pas lues faute de coche (ni déclarées maintenant, ni lues par la construction : son enregistrement) ;
        # des identifiants de source seulement, jamais un chemin ni un nom de fichier ; la liste est fermée (PERSONAL_CYCLED) et triée
        read_before = {x for x in rec['personal'] if isinstance(x, str)} if rec and isinstance(rec.get('personal'), list) else set()      # idem : seules les chaînes comptent
        present = {fs['source'] for rel in inputs if S and S.attributed_zone(rel) in (z, '*') and (fs := S.file_source(rel)) and fs['source'] in aero_cycles.PERSONAL_CYCLED}
        personal_unread = sorted(x for x in present if x not in personal and x not in read_before)
        awaits = awaiting_tick(data, z, personal, inputs) if reasons else []      # SOG-0834 : rien que la construction puisse lire sans la coche du lanceur
        first = reasons[0]['code'] if reasons else None
        state = 'up-to-date' if not reasons else 'never-built' if first == 'never-built' else 'failed' if first == 'failed' else 'stale'
        out[z] = {'state': state, 'reason': reasons[0] if reasons else None, 'reasons': reasons, 'notices': notices, 'buildable': not awaits and any(r['code'] in BUILDABLE for r in reasons), 'awaitsTick': awaits, 'builtCycle': built, 'builtAt': (rec or {}).get('builtAt'),
                  'expectedCycle': own or built, 'parserVersion': _meta_version(os.path.join(data, 'sia', 'base', z, built, 'meta.json')) if built else None,
                  'download': download_state(z, current, personal, latest, S, absent) if S else None, 'gains': gains, 'personalUnread': personal_unread}
        dep = hand_deposit(z, rec, inputs, deposit_rx) if folders else ''
        if dep:          # SOG-0368 : la zone est construite sur un dépôt à la main (aucune édition) : la liste des pays le sait sans ouvrir la fiche
            out[z].update(datedBy='file', deposited=dep)
    try:
        pub = zone_publish.states(data, list(out))      # SOG-0258 : publiée = le commit de construction est un ancêtre de la branche distante connue (quatre appels de git en tout, aucun réseau)
    except Exception:       # un état de publication qui échoue ne fait pas échouer l'état des zones
        pub = {}
    for z in out:
        out[z]['publish'] = pub.get(z)
    return out


def _zones_default(data):
    names = set()
    try:
        names |= {n for n in os.listdir(os.path.join(data, 'sia', 'base')) if os.path.isdir(os.path.join(data, 'sia', 'base', n))}
    except OSError:
        pass
    ids = set(_ids())
    return sorted(z for z in names if z in ids)


def _ids():
    B = _ns(('base', 'build'))
    return B.zone_ids() if B else []


def check_status(a):
    """Contrôle d'arguments (→ 400 si None) : { zones?: [identifiants connus, 1 à 60], personal?: [sources] } et rien d'autre."""
    if not isinstance(a, dict) or not set(a) <= {'zones', 'personal'}:
        return None
    out = {}
    if 'zones' in a:
        B = _ns(('base', 'build'))
        c = B.check({'zones': a['zones']}) if B else None
        if c is None:
            return None
        out['zones'] = c['zones']
    personal = a.get('personal', [])
    if not isinstance(personal, list) or len(personal) > aero_cycles.MAX_PERSONAL or any(not isinstance(p, str) or not re.fullmatch(aero_cycles.SOURCE_ID, p) for p in personal):
        return None
    out['personal'] = sorted(set(personal))
    return out


def status(job, args, ctx):
    data = ctx['data']
    zones = args.get('zones') or _zones_default(data)
    states = zone_states(data, zones, args.get('personal', []), ctx)
    counts = {}
    for v in states.values():
        counts[v['state']] = counts.get(v['state'], 0) + 1
    return {'ok': True, 'current': aero_cycles.airac_start(ctx.get('today')), 'parserVersion': parser_version(), 'zones': states, 'counts': counts, 'scopeSorts': list(scope_rows.SORTS),      # SOG-0782 : les sortes mesurées, le MÊME tableau que `scope.sorts` de base/scope, une constante (aucune lecture de plus) : la page écrit son compte dès l'ouverture
            'excluded': [{'source': p, 'why': 'local-only', 'message': f'{p} : lu sur ce poste seulement'} for p in dict.fromkeys(args.get('personal') or []) if p in _ns(('base', 'build')).LOCAL_ONLY]}


# ----------------------------------------------------------------------------------------------------------------------- base/update
def check_update(a):
    """Contrôle d'arguments (→ 400 si None) : { zones: [identifiants connus, 1 à 60], personal?: [sources], fetch?: booléen (vrai par défaut), ead?: booléen (vrai par défaut), slices?: [tranches de la liste fermée] } et rien d'autre.
    `slices` : la prise ne couvre que ces tranches (regen/slices.py) ; la construction reste celle de la zone entière, à partir des fichiers présents.
    `ead: false` : la sous-phase EAD n'est PAS appelée (aucun hôte à compte contacté, identifiants posés ou non) : le téléchargement des sources SANS compte, la construction, rien d'autre."""
    if not isinstance(a, dict) or not set(a) <= {'zones', 'personal', 'fetch', 'ead', 'slices', 'gesture'} or not isinstance(a.get('fetch', True), bool) or not isinstance(a.get('ead', True), bool) or not isinstance(a.get('gesture', True), bool) or 'zones' not in a:
        return None
    c = check_status({k: a[k] for k in ('zones', 'personal') if k in a})
    slc = SL.normalize(a['slices']) if 'slices' in a else None
    if c is None or 'slices' in a and slc is None:
        return None
    return {**c, 'fetch': a.get('fetch', True), **({} if a.get('ead', True) else {'ead': False}), **({'slices': slc} if slc else {}), **({'gesture': True} if a.get('gesture') is True else {})}      # `gesture` (le geste du pilote, un booléen fermé, gardé s'il est vrai) va à base/fetch : seul lui prend la liste des hélistations ; `ead` n'est gardé que s'il est FAUX : l'absence vaut vrai (la forme d'avant le lot, que les cas des appelants lisent)


def update(job, args, ctx):
    """`base/update`, then the delay of a country whose source has not published the cycle in force (tools/newer_asked.py: 24 h, kept on the station; a gesture of the pilot is never refused and starts the delay again)."""
    if args.get('gesture') is True:
        newer_asked.clear(ctx['data'], args['zones'], ctx.get('now'))
    res = _update(job, args, ctx)
    newer_asked.after_update(ctx, args, res)
    return res


def _update(job, args, ctx):
    data, personal, zones = ctx['data'], args['personal'], args['zones']
    S = _ns(('base', 'fetch'))
    res = {'ok': True, 'fetched': None, 'before': {}, 'built': [], 'failed': [], 'waiting': [], 'notBuildable': [], 'upToDate': [], 'after': {}, 'nothing': False}
    if args['fetch'] and S is not None and not job.cancelled():
        job.data['phase'] = 'fetch'
        fa = regen_jobs.REGISTRY[('base', 'fetch')][1]({'zones': zones, 'personal': personal, **({'slices': args['slices']} if args.get('slices') else {}), **({'gesture': True} if args.get('gesture') is True else {})})
        if fa is not None:
            f = regen_jobs.REGISTRY[('base', 'fetch')][0](job, fa, ctx)
            res['fetched'] = {'ok': f.get('ok'), 'fetched': f.get('fetched', []), 'unchanged': f.get('unchanged', []), 'failed': f.get('failed', []), 'manual': f.get('manual', [])}
            if 'procedures' in f:      # DFS lot 3 : le travail des procédures de la zone de (base/fetch) : dit aussi dans le résultat de la mise à jour
                res['fetched']['procedures'] = f['procedures']
            if 'routes' in f:      # les voies de France lues dans les pages du SIA : deux ENTIERS par zone (`read`, `unjoined`), dits à l'écran
                res['fetched']['routes'] = f['routes']
    if args['fetch'] and args.get('ead', True) and not job.cancelled():      # SOG-0772 : l'EAD dans « Mettre à jour » (le plan, les gardes et le résultat par pays : tools/aip/ead_run.py ; la sous-phase vit dans tools/regen/base_ead.py)
        E = _ns(('base', 'ead'))
        if E is not None and hasattr(E, 'phase'):
            job.data['phase'] = 'ead'
            res['ead'] = E.phase(job, args, ctx)
    if job.cancelled():
        return {**res, 'ok': False, 'reason': 'cancelled'}
    job.data['phase'] = 'status'
    before = zone_states(data, zones, personal, ctx)
    res['before'] = before
    todo = [z for z in zones if before[z]['state'] != 'up-to-date' and before[z]['buildable']]
    res['upToDate'] = [z for z in zones if before[z]['state'] == 'up-to-date']
    res['waiting'] = [{'zone': z, 'reasons': [r for r in before[z]['reasons'] if r['code'] == 'pickup-waiting']} for z in zones if any(r['code'] == 'pickup-waiting' for r in before[z]['reasons'])]
    res['notBuildable'] = [z for z in zones if before[z]['state'] != 'up-to-date' and not before[z]['buildable']]
    if todo:
        job.data['phase'] = 'build'
        job.log(f'{len(todo)} zone(s) à construire sur {len(zones)} : {" ".join(todo)}')
        build, check = regen_jobs.REGISTRY[('base', 'build')]
        build = ctx.get('build') or build           # crochet des essais (jamais posé par le lanceur) : une construction sans navigateur
        b = build(job, check({'zones': todo, 'personal': personal}), ctx)
        res['built'] = b.get('built', [])
        res['failed'] = b.get('failed', [])
        res['build'] = {k: b[k] for k in ('ok', 'reason', 'cycle', 'cycles', 'folders', 'commits', 'seconds', 'message') if k in b}
        res['excluded'] = b.get('excluded') or []
        res['ok'] = bool(b.get('ok'))
        if b.get('reason'):
            res['reason'] = b['reason']
        if isinstance(b.get('stopped'), dict):      # SOG-0837 : ce qui a arrêté TOUTE la construction (why) et les zones non atteintes : la page ne dit « arrêtée » et ne tait « rien de nouveau » que par là
            res['stopped'] = b['stopped']
    else:
        res['nothing'] = True
        job.log('rien à construire : ' + (f'{len(res["upToDate"])} zone(s) à jour' if res['upToDate'] else 'aucune zone à jour') + (f', {len(res["waiting"])} attendent un fichier de Téléchargements' if res['waiting'] else ''))
    if getattr(job, 'auto', False) and args.get('gesture') is not True and not job.cancelled():      # 29 déc. 2026 (l'ergonome) : le besoin d'un vol (sans geste) donne aussi le réseau de repli X-Plane de SES zones sans réseau officiel, dans le MÊME travail (la même attente et la même borne que la prise officielle) ; le geste du pilote garde « Enregistrer » et « Mettre à jour » de Données
        try:      # la base vient d'être construite : une lecture facultative ne la rend jamais rouge (BUGS, condition 1)
            X = _ns(('xplane', 'build'))
            got = X.chain(job, data, ctx, zones) if X is not None and hasattr(X, 'chain') else None
        except Exception:  # noqa: BLE001
            got = None
        if got:
            res['xplane'] = got
    job.data['phase'] = 'done'
    res['after'] = zone_states(data, zones, personal, ctx)
    return res



# ----------------------------------------------------------------------------------------------------------------------- base/hosts
def check_hosts(a):
    """Contrôle d'arguments (→ 400 si None) : { zones: [identifiants connus, 1 à 60], personal?: [sources], ead?: booléen (vrai par défaut) } et rien d'autre : les mêmes que « base/update » (sans `fetch`)."""
    if not isinstance(a, dict) or not set(a) <= {'zones', 'personal', 'ead'} or not isinstance(a.get('ead', True), bool) or 'zones' not in a:
        return None
    c = check_status({k: a[k] for k in ('zones', 'personal') if k in a})
    return None if c is None else {**c, 'ead': a.get('ead', True)}


def _source_hosts(source, tables):
    """Les sites d'une source qui se télécharge : sa ligne de `net_hosts.BASE_SOURCES` et, quand c'est un éditeur (un profil), le site (`host`, `hosts`) de son profil ; rien d'écrit ici."""
    p = aero_cycles.PROFILES.get(source) or {}
    return {*tables.get(source, ()), *[h for h in (p.get('host'), *p.get('hosts', [])) if h]}


def hosts(job, args, ctx):
    """Verbe base/hosts (LECTURE : aucun accès réseau, rien n'est écrit) : pour chaque zone, les sites que « Mettre à jour » contacterait, d'après les MÊMES règles que `base/fetch` (`sources_of`,
    une source à licence seulement si elle est dans `personal`) et la sous-phase EAD (seulement avec `ead` vrai, un accès EAD déclaré et une source de la zone qui prend l'EAD en premier) —
    `{ ok, zones: { <zone>: { hosts: [triés], ead: booléen } }, hosts: [union triée] }`. Les tables viennent de `net_hosts` (jamais recopiées ici)."""
    import urllib.parse
    import net_hosts
    import proc_ead
    from aip import ead_run, sources
    S = _ns(('base', 'fetch'))
    configured = bool(args.get('ead', True)) and bool(ctx.get('secrets')) and regen_jobs.ead_configured(ctx['secrets'])
    profiles = sources.load() if configured else {}
    ead_host = urllib.parse.urlsplit(proc_ead.HOST).hostname
    personal = set(args.get('personal', []))
    out = {}
    for z in args['zones']:
        found = set()
        for s in S.sources_of(z):
            if S.SOURCES[s]['kind'] == 'download' and (not S.SOURCES[s]['personal'] or s in personal):
                found |= _source_hosts(s, net_hosts.BASE_SOURCES)
        take = bool(ead_run.candidates(profiles, {z}))
        if take:
            found.add(ead_host)
        out[z] = {'hosts': sorted(found), 'ead': take}
    return {'ok': True, 'zones': out, 'hosts': sorted({h for v in out.values() for h in v['hosts']})}


# ----------------------------------------------------------------------------------------------------------------------- la raison d'un refus d'arguments (400), dans ses mots (SOG-0144)
ALLOWED = {'build': {'zones', 'personal'}, 'status': {'zones', 'personal'}, 'update': {'zones', 'personal', 'fetch', 'ead', 'slices'}, 'hosts': {'zones', 'personal', 'ead'}, 'fetch': {'zones', 'personal', 'slices'}, 'purge': {'zones', 'what', 'dry'}, 'pickup': {'zones', 'dry', 'zips', 'personal', 'build'}}


def explain(verb):
    """La fonction qui dit pourquoi les arguments d'un verbe du jeu « base » sont refusés : { reason (un code), message (en anglais, que la page traduit d'après le code et ses paramètres), ... paramètres } ; None si elle ne sait pas."""
    def why(a):
        B, S = _ns(('base', 'build')), _ns(('base', 'fetch'))
        if not isinstance(a, dict):
            return {'reason': 'not-an-object', 'message': 'the arguments are an object'}
        extra = sorted(set(a) - ALLOWED[verb])
        if extra:
            return {'reason': 'unknown-field', 'field': str(extra[0])[:40], 'message': f'unknown field: {str(extra[0])[:40]}'}
        if 'zones' in a or verb != 'status':
            zones = a.get('zones')
            if not isinstance(zones, list):
                return {'reason': 'zones-missing', 'message': 'zones: a list of zone identifiers is needed'}
            if not zones:
                return {'reason': 'no-zone', 'message': 'no zone given'}
            if len(zones) > MAX_ZONES:
                return {'reason': 'too-many-zones', 'max': MAX_ZONES, 'count': len(zones), 'message': f'{MAX_ZONES} zones at most per request, {len(zones)} given'}
            ids = set(B.zone_ids()) if B else set()
            seen = set()
            for z in zones:
                z = z.strip().lower() if isinstance(z, str) else z
                if not isinstance(z, str):
                    return {'reason': 'bad-zone', 'message': 'zones: identifiers are texts'}
                if z not in ids:
                    return {'reason': 'unknown-zone', 'zone': z[:12], 'message': f'unknown zone: {z[:12]}'}
                if z in seen:
                    return {'reason': 'duplicate-zone', 'zone': z, 'message': f'zone given twice: {z}'}
                seen.add(z)
        personal = a.get('personal', [])
        if verb in ('build', 'status', 'update', 'fetch', 'pickup', 'hosts'):
            personal = personal or []
            if not isinstance(personal, list) or len(personal) > aero_cycles.MAX_PERSONAL:
                return {'reason': 'bad-source', 'message': f'personal: a list of {aero_cycles.MAX_PERSONAL} sources at most'}
            for p in personal:
                ok = isinstance(p, str) and re.fullmatch(aero_cycles.SOURCE_ID, p.strip().lower()) and (verb != 'fetch' or not S or p.strip().lower() in S.SOURCES)
                if not ok:
                    return {'reason': 'bad-source', 'source': str(p)[:20], 'message': f'source not admitted: {str(p)[:20]}'}
        if verb == 'update' and not isinstance(a.get('fetch', True), bool):
            return {'reason': 'bad-field', 'field': 'fetch', 'message': 'fetch: true or false'}
        if verb in ('update', 'fetch') and 'slices' in a and SL.normalize(a['slices']) is None:
            return {'reason': 'bad-field', 'field': 'slices', 'message': 'slices: one or both of ' + ', '.join(SL.ZONE) + ', or heliports alone'}
        if verb in ('update', 'hosts') and not isinstance(a.get('ead', True), bool):
            return {'reason': 'bad-field', 'field': 'ead', 'message': 'ead: true or false'}
        if verb in ('purge', 'pickup') and not isinstance(a.get('dry', True), bool):
            return {'reason': 'bad-field', 'field': 'dry', 'message': 'dry: true or false'}
        if verb == 'purge' and (not isinstance(a.get('what', ['sources']), list) or any(w not in ('sources', 'caches') for w in a.get('what', []))):
            return {'reason': 'bad-field', 'field': 'what', 'message': 'what: sources and / or caches'}
        return None
    return why


EXPLAIN = {('base', v): explain(v) for v in ALLOWED}
def _country_noted(fn):
    """base/update avec la mémoire des arrêts d'office d'un pays (regen/proc.py country_noting) : chargée à l'appel, jamais à l'import."""
    def run(job, args, ctx):
        import importlib
        return importlib.import_module('regen.proc').country_noting(fn)(job, args, ctx)
    run.__name__ = fn.__name__
    return run


VERBS = {('base', 'status'): (status, check_status), ('base', 'update'): (_country_noted(update), check_update), ('base', 'hosts'): (hosts, check_hosts)}
