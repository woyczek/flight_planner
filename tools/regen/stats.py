"""Le jeu « stats » du lanceur : la lecture des journaux du Fuel Phase Monitor dans le dossier Output de X-Plane (V3 § 10.37 C, SOG-0052 étape 2) — chargé par regen_jobs.load_verbs().

Un verbe, `stats/output` { action, folder?, name? } (ce poste seulement, comme tous les travaux), cinq actions :
  · `status` : { ok, set, exists, label, files: [{ name, size, mtime }], from ('xplane' : le `Output` du dossier d'X-Plane réglé dans Données | 'own' : un réglage propre, ailleurs | ''), rootOutput (le dossier d'X-Plane a un `Output` utilisable) } — le dossier
    Output du poste et les journaux qu'il contient (`FuelPhaseMonitor*.csv`, `.csv.gz`) ; SOG-0521 (1) : UN réglage, le dossier d'X-Plane (xplane_net.config_read) dont `Output` se déduit, SANS la coche d'usage personnel (ce sont les journaux du pilote ;
    jamais Custom Data ni Resources ici) ; un réglage propre existant, qui pointe ailleurs, est gardé comme exception DITE (`from: 'own'`) ;
  · `set` { folder } : règle le dossier propre (un chemin absolu, qui existe, hors du dossier des données et de la suite) ; écrit data/local/xp_output.json (local/ : jamais versionné, jamais publié) ; plus offert par les pages (le réglage est celui du dossier d'X-Plane) ;
  · `use-root` : efface le réglage propre pour revenir au `Output` du dossier d'X-Plane ; refusé (`no-output`) si ce dossier n'en a pas : l'ancien réglage ne se perd jamais pour rien ;
  · `clear` : efface le réglage propre ;
  · `read` { name } : { ok, name, size, _text } — le texte du journal, lu par le lanceur (64 Mo au plus ; un .gz décompressé, sous le même plafond), que la page donne à modules/stats/phases.js.
Règles : X-Plane reste LOCAL (§ 10.37 A) : le dossier n'est jamais publié, jamais écrit dans data/ hors local/, et **son chemin n'est jamais rendu entier** (`label` : les deux derniers noms, « X-Plane 12/Output ») ; les
échantillons ne sont jamais écrits : le texte est dans la clé `_text` du résultat, que le socle ne garde pas dans le fichier du dernier travail (regen_jobs.Jobs._save : une clé qui commence par « _ » n'est pas
conservée). Un nom de fichier est un nom seul qui répond au motif des journaux : ni séparateur, ni « .. », ni lien qui sorte du dossier.

SOG-0894 : `stats/landings` { action, folder?, name? } (quatre actions : `status`, `set`, `clear`, `read`) — les fichiers d'ATTERRISSAGE du pilote (l'export CSV du greffon, format riche ou ancien : modules/stats/landings.js) dans un dossier FIXE de ce poste que le lanceur lit seul. Même forme que `stats/output` : un réglage à part (data/local/landings_folder.json,
jamais versionné, jamais publié) ; sans réglage propre, le `Output` du dossier d'X-Plane déjà réglé (from: 'xplane') ; 200 noms au plus, un nom seul `[A-Za-z0-9_. -]{1,116}.csv` (jamais « .. », jamais un point en tête, jamais un journal FuelPhaseMonitor*), pas de lien ; `read` : le texte (64 Mo au plus) dans `_text`, jamais gardé ;
`label` : les deux derniers noms du chemin, jamais le chemin entier."""
import gzip
import json
import os
import re
import sys
import time

import xplane_net      # le dossier d'X-Plane réglé une fois (SOG-0521 (1)) : `Output` s'en déduit

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_BYTES = 64 * 1024 * 1024      # comme modules/stats/phases.js (le texte, après décompression)
MAX_FILES = 500
NAME = re.compile(r'^FuelPhaseMonitor[A-Za-z0-9_.-]{0,100}\.csv(\.gz)?$')
SETTING = ('local', 'xp_output.json')
# SOG-0052 / décision de l'ergonome du 21 déc. 2026 : le script FlyWithLua que la suite livre (simulators/xplane/flywithlua/), posé chez le pilote par le verbe `stats/monitor`. Son empreinte est
# ÉPINGLÉE ICI, en code : le fichier de provenance (FuelPhaseMonitor.provenance.json) doit lui être égal ; une retouche du script change cette constante dans le même commit (K2352).
FPM = {'name': 'FuelPhaseMonitor.lua', 'version': '0.4.0', 'bytes': 23050, 'sha256': '86d8da5910f637800e0f8c21af099d4155b69136c8c17e29d917eb10c7ef9607'}
FPM_DIR = ('simulators', 'xplane', 'flywithlua')
MAX_LANDINGS = 200
LANDING_NAME = re.compile(r'^(?!\.)(?!FuelPhaseMonitor)[A-Za-z0-9_. -]{1,116}\.csv$')      # SOG-0894 : un nom seul ; « .. » refusé à part (voir _landing_name)
LANDINGS_SETTING = ('local', 'landings_folder.json')


def _landing_name(name):
    return isinstance(name, str) and LANDING_NAME.fullmatch(name) is not None and '..' not in name and not name.endswith(' .csv')


def check_landings(a):
    """Contrôle d'arguments de `stats/landings` (→ 400 si None) : { action: status | set | clear | read, folder? (set), name? (read) } et rien d'autre."""
    return check(a, ('status', 'set', 'clear', 'read'), _landing_name)


def check(a, actions=('status', 'set', 'clear', 'read', 'use-root'), name_ok=lambda n: isinstance(n, str) and NAME.fullmatch(n) is not None):
    """Contrôle d'arguments (→ 400 si None) : { action: status | set | clear | read, folder? (set), name? (read) } et rien d'autre."""
    if not isinstance(a, dict) or a.get('action') not in actions:
        return None
    act = a['action']
    allowed = {'action'} | ({'folder'} if act == 'set' else {'name'} if act == 'read' else set())
    if set(a) != allowed:
        return None
    if act == 'set' and not (isinstance(a['folder'], str) and 0 < len(a['folder']) <= 500 and '\x00' not in a['folder']):
        return None
    if act == 'read' and not name_ok(a['name']):
        return None
    return dict(a)


def _setting_path(data):
    return os.path.join(data, *SETTING)


def _folder(data):
    """Le dossier Output à lire : le réglage propre s'il existe encore (l'exception gardée), sinon le `Output` du dossier d'X-Plane réglé ; '' sans l'un ni l'autre."""
    return xplane_net.own_output(data) or xplane_net.root_output(data)


def label(path):
    """Les deux derniers noms du chemin (« X-Plane 12/Output »), jamais le chemin entier."""
    parts = [x for x in re.split(r'[\\/]+', str(path)) if x]
    return '/'.join(parts[-2:])


def _inside(child, parent):
    c, p = os.path.normcase(os.path.realpath(child)), os.path.normcase(os.path.realpath(parent))
    return c == p or c.startswith(p.rstrip(os.sep) + os.sep)


def _files(folder, ok=NAME.fullmatch, limit=MAX_FILES):
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for n in names:
        p = os.path.join(folder, n)
        if ok(n) and os.path.isfile(p) and not os.path.islink(p):
            try:
                st = os.stat(p)
            except OSError:
                continue
            out.append({'name': n, 'size': st.st_size, 'mtime': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(st.st_mtime))})
        if len(out) >= limit:
            break
    return out


def _status(data):
    own, ro = xplane_net.own_output(data), xplane_net.root_output(data)
    folder = own or ro
    kind = '' if not folder else 'own' if own and not (ro and xplane_net._same(own, ro)) else 'xplane'
    return {'ok': True, 'set': bool(folder), 'exists': bool(folder), 'label': label(folder) if folder else '', 'files': _files(folder) if folder else [], 'from': kind, 'rootOutput': bool(ro)}


def _read(data, name):
    return _read_in(_folder(data), name, 'journal', 'Output')


def _read_in(folder, name, what, where):
    """Le texte d'un fichier NOMMÉ du dossier (déjà validé par `check`) : jamais un lien, jamais hors du dossier, 64 Mo au plus (un .gz décompressé sous le même plafond)."""
    if not folder:
        return {'ok': False, 'reason': 'no-folder', 'message': f'the {where} folder is not set on this workstation'}
    path = os.path.join(folder, name)
    if not os.path.isfile(path) or os.path.islink(path) or not _inside(path, folder):
        return {'ok': False, 'reason': 'no-file', 'message': f'no such {what} in the {where} folder'}
    size = os.path.getsize(path)
    try:
        if name.endswith('.gz'):
            with gzip.open(path, 'rb') as f:
                raw = f.read(MAX_BYTES + 1)
        else:
            if size > MAX_BYTES:
                return {'ok': False, 'reason': 'too-large', 'message': f'the {what} is over {MAX_BYTES // 1048576} MB'}
            with open(path, 'rb') as f:
                raw = f.read(MAX_BYTES + 1)
    except (OSError, EOFError, gzip.BadGzipFile):
        return {'ok': False, 'reason': 'unreadable', 'message': f'the {what} cannot be read'}
    if len(raw) > MAX_BYTES:
        return {'ok': False, 'reason': 'too-large', 'message': f'the {what} is over {MAX_BYTES // 1048576} MB'}
    return {'ok': True, 'name': name, 'size': len(raw), '_text': raw.decode('utf-8', 'replace')}


def output(job, args, ctx):
    data, act = ctx['data'], args['action']
    if act == 'status':
        return _status(data)
    if act == 'clear':
        try:
            os.remove(_setting_path(data))
        except OSError:
            pass
        return _status(data)
    if act == 'read':
        return _read(data, args['name'])
    if act == 'use-root':      # SOG-0521 (1) : « Utiliser celui du dossier d'X-Plane » : le réglage propre s'efface seulement si le dossier d'X-Plane a un `Output` à la place
        if not xplane_net.root_output(data):
            return {'ok': False, 'reason': 'no-output', 'message': 'the X-Plane folder has no Output folder to use'}
        try:
            os.remove(_setting_path(data))
        except OSError:
            pass
        return _status(data)
    bad = _set_folder(data, args['folder'], SETTING)      # set
    return bad or _status(data)


def _set_folder(data, raw, setting):
    """Garde le dossier choisi dans data/local/ (un chemin absolu qui existe, hors du dossier des données et de la suite) ; None si gardé, sinon la réponse de refus."""
    raw = os.path.expanduser(raw)
    if xplane_net.path_shape(raw):      # la forme d'abord, AVANT tout test sur le disque : un chemin UNC ou à préfixe de périphérique ouvrirait une session SMB sortante
        return {'ok': False, 'reason': 'refused', 'message': 'that folder path is not accepted'}
    folder = os.path.abspath(raw)
    if not os.path.isdir(folder):
        return {'ok': False, 'reason': 'no-folder', 'message': 'that folder does not exist'}
    root = os.path.dirname(TOOLS)
    if _inside(folder, data) or _inside(folder, root) or _inside(data, folder) or _inside(root, folder):
        return {'ok': False, 'reason': 'refused', 'message': 'the data folder and the suite folder cannot be chosen'}
    path = os.path.join(data, *setting)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'folder': folder}, f, ensure_ascii=False)
    os.replace(tmp, path)
    return None


def _landings_own(data):
    """Le réglage propre des fichiers d'atterrissage (data/local/landings_folder.json) : le dossier gardé s'il existe encore, '' sinon."""
    import safe_json
    v, why = safe_json.read(os.path.join(data, *LANDINGS_SETTING), 4096, encoding='utf-8')
    p = v.get('folder') if not why and isinstance(v, dict) else ''
    return p if isinstance(p, str) and p and not xplane_net.path_shape(p) and os.path.isdir(p) else ''


def _landings_status(data):
    own, ro = _landings_own(data), xplane_net.root_output(data)
    folder = own or ro
    kind = '' if not folder else 'own' if own and not (ro and xplane_net._same(own, ro)) else 'xplane'
    return {'ok': True, 'set': bool(folder), 'exists': bool(folder), 'label': label(folder) if folder else '', 'files': _files(folder, _landing_name, MAX_LANDINGS) if folder else [], 'from': kind}


def landings(job, args, ctx):
    """`stats/landings` (SOG-0894) : voir l'en-tête du fichier."""
    data, act = ctx['data'], args['action']
    if act == 'clear':
        try:
            os.remove(os.path.join(data, *LANDINGS_SETTING))
        except OSError:
            pass
    elif act == 'read':
        return _read_in(_landings_own(data) or xplane_net.root_output(data), args['name'], 'landing file', 'landings')
    elif act == 'set':
        bad = _set_folder(data, args['folder'], LANDINGS_SETTING)
        if bad:
            return bad
    return _landings_status(data)


VERBS = {('stats', 'output'): (output, check), ('stats', 'landings'): (landings, check_landings)}
