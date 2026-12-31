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
`label` : les deux derniers noms du chemin, jamais le chemin entier.

`stats/monitor` { action: 'status' } | { action: 'install', replace?: booléen } (ce poste seulement, décision de l'ergonome du 21 déc. 2026, relu par Sécurisation) : pose le script FlyWithLua de l'enregistreur de consommation
(`simulators/xplane/flywithlua/FuelPhaseMonitor.lua`, `FPM` plus bas) dans `<X-Plane>/Resources/plugins/FlyWithLua/Scripts/`. Le chemin vient de `data/local/xplane.json` SEUL, revalidé à chaque appel ; la cible est composée
ICI ; chaque niveau sous la racine est testé non-lien et non-jonction (la racine elle-même peut être une jonction : on travaille sur son chemin réel et le résultat porte `rootLink`) ; AUCUN dossier n'est créé ; la source est
lue une fois et comparée à l'empreinte SHA-256 épinglée en code ET à celle de la provenance (`source-changed` au moindre désaccord) ; un temporaire exclusif (nom `.part`, suffixe aléatoire) est relu et comparé avant `os.replace` ; un
fichier différent n'est écrasé qu'avec `replace: true`, l'ancien est gardé sous `FuelPhaseMonitor-<8 hex>.lua.old`. `status` : { ok, version, script ('absent' | 'same' | 'different' | 'unreadable'), folder ('unset' | 'set'),
xplane ('ok' | 'missing' | 'not-xplane' | 'unreadable'), flywithlua, scripts ('present' | 'absent' | 'link'), rootLink? } ; `install` : { ok: true, state: 'installed' | 'already' | 'replaced' } ou { ok: false, reason: 'no-folder' |
'missing' | 'not-xplane' | 'unreadable' | 'link' | 'no-flywithlua' | 'no-scripts' | 'different' | 'source-changed' | 'write-failed' } (+ rootLink). Codes fermés : jamais un chemin, jamais le texte d'une exception ; le journal ne garde que les codes."""
import gzip
import hashlib
import json
import os
import re
import secrets
import stat
import sys
import time

import xplane_deduce   # le dossier d'X-Plane déduit du dossier Output donné, au geste `set` seulement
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
FPM_PROVENANCE = 'FuelPhaseMonitor.provenance.json'
FPM_TARGET = ('Resources', 'plugins', 'FlyWithLua', 'Scripts')      # sous la racine d'X-Plane ; la cible = ce dossier + FPM['name'], COMPOSÉE ICI, jamais lue d'ailleurs
FPM_MAX = 1 << 20                                                   # un script plus gros que 1 Mio n'est pas lu (ni la cible ni la source)
REPARSE = 0x400                                                     # FILE_ATTRIBUTE_REPARSE_POINT : une jonction Windows n'est pas un lien pour S_ISLNK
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
    if bad:
        return bad
    return {**_status(data), **({'xplaneFrom': 'output'} if xplane_deduce.deduce(data, args['folder']) else {})}      # le dossier d'X-Plane se DÉDUIT ici, au geste (tools/xplane_deduce.py), jamais à une lecture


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


# ----------------------------------------------------------------------------------------------------------------------- stats/monitor : poser le script de l'enregistreur de consommation
def check_monitor(a):
    """Contrôle d'arguments de `stats/monitor` (→ 400 si None) : { action: 'status' } ou { action: 'install', replace?: booléen } et rien d'autre."""
    if not isinstance(a, dict) or a.get('action') not in ('status', 'install'):
        return None
    if set(a) - ({'action'} | ({'replace'} if a['action'] == 'install' else set())) or not isinstance(a.get('replace', False), bool):
        return None
    return dict(a)


def _level(path):
    """'real' (un vrai dossier), 'absent' (rien là) ou 'link' (autre chose : lien, jonction ou point d'analyse Windows, fichier) : lstat, JAMAIS suivi (comme aero_charts._real_dir)."""
    try:
        st = os.lstat(path)
    except OSError:
        return 'absent'
    return 'real' if stat.S_ISDIR(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & REPARSE else 'link'


def _bounded(path):
    """Les octets d'un fichier RÉGULIER (ni lien, ni point d'analyse) d'au plus FPM_MAX, lus UNE fois ; None sinon."""
    try:
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode) or getattr(st, 'st_file_attributes', 0) & REPARSE or st.st_size > FPM_MAX:
            return None
        with open(path, 'rb') as f:
            raw = f.read(FPM_MAX + 1)
    except OSError:
        return None
    return raw if len(raw) <= FPM_MAX else None


def _source(root_dir=None):
    """Les octets du script livré, SEULEMENT s'ils sont ceux qu'épingle le code ET que dit la provenance ; None sinon (« source-changed »)."""
    base = os.path.join(root_dir or os.path.dirname(TOOLS), *FPM_DIR)
    raw = _bounded(os.path.join(base, FPM['name']))
    meta = _bounded(os.path.join(base, FPM_PROVENANCE))
    try:
        said = json.loads(meta.decode('utf-8')) if meta is not None else None
    except (ValueError, UnicodeDecodeError):
        said = None
    ok = raw is not None and len(raw) == FPM['bytes'] and hashlib.sha256(raw).hexdigest() == FPM['sha256'] and isinstance(said, dict) and said.get('sha256') == FPM['sha256']
    return raw if ok else None


def _scene(data):
    """Où en est le dossier d'X-Plane : { folder ('unset' | 'set'), xplane ('ok' | 'missing' | 'not-xplane' | 'unreadable'), flywithlua, scripts ('present' | 'absent' | 'link'), rootLink? (la racine est une
    jonction : on travaille sur son chemin réel), _dir (le dossier Scripts, jamais rendu) }. Le chemin vient de data/local/xplane.json SEUL, revalidé à CHAQUE appel."""
    path = xplane_net.config_read(data)
    out = {'folder': 'set' if path else 'unset', 'xplane': 'missing', 'flywithlua': 'absent', 'scripts': 'absent'}
    if not path:
        return out
    why = xplane_net.path_problem(path)
    if why == 'missing':
        return out
    if why not in ('', 'link'):
        return {**out, 'xplane': 'unreadable'}
    root = os.path.realpath(path) if why == 'link' else path
    if why == 'link':
        out['rootLink'] = True
    if not xplane_net.looks_like_xplane(root) or not xplane_net._outside_suite(root, data):
        return {**out, 'xplane': 'not-xplane'}
    out['xplane'] = 'ok'
    cur = root
    for i, name in enumerate(FPM_TARGET):
        cur = os.path.join(cur, name)
        kind = _level(cur)
        if kind != 'real':
            out['flywithlua' if i < 3 else 'scripts'] = 'link' if kind == 'link' else 'absent'
            return out
        if i == 2:
            out['flywithlua'] = 'present'
    out['scripts'] = 'present'
    out['_dir'] = cur
    return out


def _script_state(scene):
    """'absent' | 'same' | 'different' | 'unreadable' : la cible, lue par lstat puis pour son empreinte seulement (des octets bornés)."""
    target = os.path.join(scene['_dir'], FPM['name'])
    try:
        os.lstat(target)
    except OSError:
        return 'absent'
    raw = _bounded(target)
    return 'unreadable' if raw is None else 'same' if hashlib.sha256(raw).hexdigest() == FPM['sha256'] else 'different'


def _monitor_status(data):
    scene = _scene(data)
    state = _script_state(scene) if scene.get('_dir') else 'absent'
    return {'ok': True, 'version': FPM['version'], 'script': state, **{k: v for k, v in scene.items() if k != '_dir'}}


def _refusal(scene, state, replace):
    """Le code fermé qui empêche de poser le script, ou '' s'il n'y en a pas."""
    if scene['folder'] == 'unset':
        return 'no-folder'
    if scene['xplane'] != 'ok':
        return {'missing': 'missing', 'not-xplane': 'not-xplane'}.get(scene['xplane'], 'unreadable')
    if 'link' in (scene['flywithlua'], scene['scripts']):
        return 'link'
    if scene['flywithlua'] != 'present':
        return 'no-flywithlua'
    if scene['scripts'] != 'present':
        return 'no-scripts'
    if state == 'unreadable':
        return 'unreadable'
    return 'different' if state == 'different' and not replace else ''


def _put(scene, raw, replace_old):
    """Écrit `raw` (les octets épinglés) à la cible : un temporaire EXCLUSIF (nom non .lua, suffixe aléatoire) dans le dossier Scripts, relu et comparé à l'empreinte, puis os.replace ; `replace_old` : les
    octets de l'ancien fichier, mis de côté sous `FuelPhaseMonitor-<8 hex>.lua.old` avant (jamais écrasé : un .old de même contenu est gardé tel quel, un .old autre refuse). Rend '' ou un code ; ne supprime QUE son temporaire."""
    folder = scene['_dir']
    target = os.path.join(folder, FPM['name'])
    tmp = os.path.join(folder, f"{FPM['name'][:-4]}.{secrets.token_hex(4)}.part")
    made, moved = False, ''
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o644)
        made = True
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        back = _bounded(tmp)
        if back is None or hashlib.sha256(back).hexdigest() != FPM['sha256']:
            return 'write-failed'
        if replace_old is not None:
            old = os.path.join(folder, f"{FPM['name'][:-4]}-{hashlib.sha256(replace_old).hexdigest()[:8]}.lua.old")
            if os.path.lexists(old):
                kept = _bounded(old)
                if kept != replace_old:
                    return 'different'
            else:
                os.rename(target, old)
                moved = old
        os.replace(tmp, target)
        made, moved = False, ''
        final = _bounded(target)
        return '' if final is not None and hashlib.sha256(final).hexdigest() == FPM['sha256'] else 'write-failed'
    except OSError:
        return 'write-failed'
    finally:
        if moved:      # le remplacement a échoué après la mise de côté : l'ancien fichier revient à sa place
            try:
                os.rename(moved, target)
            except OSError:
                pass
        if made:
            try:
                os.remove(tmp)
            except OSError:
                pass


def monitor(job, args, ctx):
    """`stats/monitor` : voir l'en-tête du fichier. Réponses en CODES FERMÉS, sans chemin ni texte d'exception ; le journal ne garde que les codes."""
    data = ctx['data']
    if args['action'] == 'status':
        return _monitor_status(data)
    replace = args.get('replace', False)
    scene = _scene(data)
    state = _script_state(scene) if scene.get('_dir') else 'absent'
    why = _refusal(scene, state, replace)
    root = {'rootLink': True} if scene.get('rootLink') else {}
    if why:
        job.log(f'monitor: {why}')
        return {'ok': False, 'reason': why, **root}
    if state == 'same':
        job.log('monitor: already')
        return {'ok': True, 'state': 'already', **root}
    raw = _source()
    if raw is None:
        job.log('monitor: source-changed')
        return {'ok': False, 'reason': 'source-changed', **root}
    again = _scene(data)      # le dossier est relu juste avant d'écrire : une jonction posée entre-temps arrête tout
    if again.get('_dir') != scene['_dir'] or _script_state(again) != state:
        job.log('monitor: link')
        return {'ok': False, 'reason': 'link', **root}
    old = _bounded(os.path.join(scene['_dir'], FPM['name'])) if state == 'different' else None
    why = _put(scene, raw, old)
    job.log(f"monitor: {why or ('replaced' if old is not None else 'installed')}")
    return {'ok': False, 'reason': why, **root} if why else {'ok': True, 'state': 'replaced' if old is not None else 'installed', **root}


VERBS = {('stats', 'output'): (output, check), ('stats', 'landings'): (landings, check_landings), ('stats', 'monitor'): (monitor, check_monitor)}
