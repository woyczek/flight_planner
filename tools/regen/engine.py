"""Verbes du moteur de route livré (31 déc. 2026, le contrat amendé de l'ergonome, OUI de Sécurisation) : `engine/plan` et `engine/take`.

Le module compilé du moteur de route d'une suite en forme ARCHIVE n'est pas dans l'archive : c'est un complément par système (`route-core-<version>-<système>.zip`, de la page de
la version), que le pilote prend par un geste de Données (le pli « Moteur de route »). Dans la forme INSTALLÉE le module est posé par le build de l'installeur dans le même dossier :
aucun geste, et le verbe `take` y est REFUSÉ ici (sous Windows le dossier de l'installation s'écrit : c'est ce refus qui tient, pas le système).

  engine/plan  lecture seule (ni écriture, ni chargement du module) : { ok, draw, file, state } ; `draw` faux : le pli n'est pas dessiné (forme installée, système hors de la table, module
               compilé sur ce poste, version de la suite sans module pour ce système) ; `file` : le nom attendu, construit ICI (version.json et le système), jamais reçu de la page ; `state` :
               absent (pas de module posé), unrecognised (posé, pas reconnu : autre version, copie abîmée), placed (posé et reconnu, pas encore chargé : au prochain démarrage), loaded.
  engine/take  { from: 'downloads' | 'upload' } : le zip nommé (Téléchargements) ou le fichier CHOISI (data/local/upload/route-core.zip, posé par le dépôt de base_upload, reconnu par son
               annuaire seul) est ouvert borné (annuaire exact, aucun chemin ni lien, tailles bornées), décompressé dans un dossier d'essai à côté du dossier final, JUGÉ par
               rust_core.shipped_verdict (le même jugement que le chargeur : système, commit, empreinte, octets du module) AVANT d'être posé ; puis posé fichier par fichier (temporaire sur place,
               remplacement) : le module, le manifeste, les licences. Le chargement reste au prochain démarrage du lanceur (active() une fois par processus). Réponse : { ok, state } ou
               { ok: false, reason } d'une liste FERMÉE (installed, unavailable, refused, no-file, other-system, other-version, invalid, write-failed) ; jamais un chemin ; le détail du
               refus va au journal. Un fichier CHOISI (le nôtre) est effacé après le jugement, quel qu'il soit ; celui de Téléchargements (au pilote) ne l'est jamais.
Bibliothèque standard seulement ; aucun réseau.
"""
import os
import re
import secrets
import shutil
import stat
import time
import zipfile

import safe_json
import state_roots
from route_engine import rust_core

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
LICENCES = 'THIRD_PARTY_LICENSES.txt'      # les licences des bibliothèques liées au module (contrat du 31/12, point 3 : du même run que le module et le manifeste) ; exigées : le zip porte les trois fichiers
SIZES = {rust_core.MANIFEST: 4 * 1024, rust_core.FILE: rust_core.MODULE_MAX, LICENCES: 1024 * 1024}      # la taille DÉCLARÉE puis LUE de chaque membre, au plus
ZIP_MAX = 4 * 1024 * 1024      # le zip lui-même, refusé AVANT d'être ouvert au-delà : le plafond de la Ferme (le dépôt de base_upload porte le même, avec l'en-tête X-SOG-Source: route_core)
UPLOAD_NAME = 'route-core.zip'      # le nom FIXE que le dépôt de base_upload donne au fichier choisi (la forme `route_core` de recognise)
VERSION_NAME = re.compile(r'[A-Za-z0-9._+-]{1,60}\Z')
STAGE = '.stage-'      # le dossier d'essai, à côté du dossier final (même disque : le remplacement est atomique) ; ceux qu'une coupure a laissés sont balayés après une heure
REASONS = ('installed', 'unavailable', 'refused', 'no-file', 'other-system', 'other-version', 'invalid', 'write-failed')
VERDICT_REASON = {'target': 'other-system', 'version': 'other-version', 'commit': 'other-version'}      # les autres codes du jugement (system, manifest, table, bytes, module) : « invalid »


def _installed():
    """La forme installée (repère `installed.txt` lisible) ; un repère abîmé compte comme installée : refus, jamais un repli."""
    try:
        return state_roots.form(ROOT) is not None
    except state_roots.StateRefused:
        return True


def _version():
    """Le champ `version` de version.json de la suite (lu borné, strict), ou None."""
    path = rust_core.VERSION if rust_core.VERSION is not None else os.path.join(str(rust_core.SUITE), 'version.json')
    try:
        f = rust_core.open_regular(path, rust_core.RECORD_MAX)
        if f is None:
            return None
        with f:
            raw = f.read(rust_core.RECORD_MAX + 1)
    except OSError:
        return None
    doc, why = safe_json.loads_strict(raw, rust_core.RECORD_MAX)
    v = doc.get('version') if not why and isinstance(doc, dict) else None
    return v if isinstance(v, str) and VERSION_NAME.fullmatch(v) else None


def _facts():
    """(le nom de système, le nom attendu du complément) quand un complément a un sens pour ce poste, sinon (None, raison) : installed, unavailable."""
    if _installed():
        return None, 'installed'
    row = rust_core.system()
    version = _version()
    commit, table = rust_core.version_commit_and_table()
    if row is None or version is None or commit is None or not table or row[0] not in table or os.path.isfile(rust_core.CHEMIN):      # le module compilé sur ce poste (un poste de développeur) : aucun complément
        return None, 'unavailable'
    return row[0], f'route-core-{version}-{row[0]}.zip'


def check_plan(a):
    return {} if not a else None


def plan(job, args, ctx):
    """Verbe engine/plan : la lecture de l'état du pli « Moteur de route » (voir l'en-tête)."""
    system, name = _facts()
    if system is None:
        return {'ok': True, 'draw': False}
    try:
        folder = rust_core.shipped_folder()
    except Exception:
        folder = None
    if folder is None:
        return {'ok': True, 'draw': False}
    if not os.path.lexists(folder / rust_core.MANIFEST):
        return {'ok': True, 'draw': True, 'file': name, 'state': 'absent'}
    _rec, code, _why = rust_core.shipped_verdict(folder, module=True)
    if code:
        return {'ok': True, 'draw': True, 'file': name, 'state': 'unrecognised'}
    module = rust_core._state.get('module')      # lu sans rien charger : False (pas cherché) ou None (écarté) ou le module ; active() n'est pas appelé ici
    return {'ok': True, 'draw': True, 'file': name, 'state': 'loaded' if module not in (False, None) else 'placed'}


def check_take(a):
    return {'from': a['from']} if isinstance(a, dict) and set(a) == {'from'} and a['from'] in ('downloads', 'upload') else None


def _found(source, data, ctx, system, name):
    """Le fichier à prendre : le choisi (nom fixe) ou le plus récent de Téléchargements qui porte le nom attendu (la copie « (1) » du navigateur comprise, la version lue du nom large) ; None sinon."""
    if source == 'upload':
        path = os.path.join(data, 'local', 'upload', UPLOAD_NAME)
        return path if rust_core.regular(path, ZIP_MAX) is not None else None
    pat = re.compile(r'route-core-[A-Za-z0-9._+-]{1,60}-' + re.escape(system) + r'(?: \(\d+\))?\.zip\Z')
    best = None
    for d in list((ctx.get('downloads') or (lambda: []))()):
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for n in names:
            if not pat.fullmatch(n):
                continue
            p = os.path.join(d, n)
            if rust_core.regular(p, ZIP_MAX) is None:
                continue
            try:
                when = os.path.getmtime(p)
            except OSError:
                continue
            if best is None or when > best[0]:
                best = (when, p)
    return best[1] if best else None


def _unpack(path, stage):
    """Décompresse le zip dans `stage` : annuaire EXACT (le manifeste, le module et les licences : les trois), aucun dossier, chemin ni lien, tailles déclarées puis LUES bornées. Vrai si tout est posé."""
    allowed = set(SIZES)
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            names = [i.filename for i in infos]
            if len(names) != len(set(names)) or set(names) != allowed:      # les TROIS, ni plus ni moins (le contrat les veut tous)
                return False
            for i in infos:
                kind = (i.external_attr >> 16) & 0o170000
                if i.is_dir() or kind not in (0, stat.S_IFREG) or i.file_size > SIZES[i.filename] or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    return False
            for i in infos:
                with z.open(i) as src:
                    body = src.read(SIZES[i.filename] + 1)
                if len(body) > SIZES[i.filename]:
                    return False
                with open(os.path.join(stage, i.filename), 'xb') as out:
                    out.write(body)
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, EOFError, ValueError):
        return False
    return True


def _sweep(parent):
    """Les dossiers d'essai qu'une coupure a laissés, vieux d'une heure."""
    try:
        for n in os.listdir(parent):
            p = os.path.join(parent, n)
            if n.startswith(STAGE) and os.path.isdir(p) and not os.path.islink(p) and time.time() - os.path.getmtime(p) > 3600:
                shutil.rmtree(p, ignore_errors=True)
    except OSError:
        pass


def take(job, args, ctx):
    """Verbe engine/take (voir l'en-tête)."""
    system, name = _facts()
    if system is None:
        return {'ok': False, 'reason': name}
    try:
        target = rust_core.shipped_folder()
    except Exception:
        target = None
    if target is None:
        return {'ok': False, 'reason': 'refused'}
    data = ctx['data']
    source = args['from']
    path = _found(source, data, ctx, system, name)
    if path is None:
        return {'ok': False, 'reason': 'no-file', 'file': name}
    parent = os.path.dirname(str(target))
    stage = os.path.join(parent, STAGE + secrets.token_hex(6))
    reason, why = None, ''
    try:
        try:
            os.makedirs(parent, exist_ok=True)
            _sweep(parent)
            os.mkdir(stage)
        except OSError:
            return {'ok': False, 'reason': 'write-failed'}
        if not _unpack(path, stage):
            reason, why = 'invalid', 'zip illisible, annuaire ou tailles hors de la forme du complément'
        else:
            _rec, code, why = rust_core.shipped_verdict(stage, module=True)
            if code:
                reason = VERDICT_REASON.get(code, 'invalid')
                why = f'{code} : {why}'
        if reason:
            rust_core._journal(f'complément refusé ({why}) : rien n’a été changé')
            return {'ok': False, 'reason': reason}
        try:
            os.makedirs(target, exist_ok=True)
            for member in (rust_core.FILE, rust_core.MANIFEST, LICENCES):      # le module d'abord : un coupure entre les deux laisse un manifeste d'avant, que le jugement refuse (octets du module)
                os.replace(os.path.join(stage, member), os.path.join(target, member))
        except OSError as e:
            rust_core._journal(f'complément non écrit ({e.__class__.__name__})')
            return {'ok': False, 'reason': 'write-failed'}
        return {'ok': True, 'state': 'placed'}
    finally:
        shutil.rmtree(stage, ignore_errors=True)
        if source == 'upload':      # le fichier choisi est le nôtre : effacé, jugé ou non
            try:
                os.remove(path)
            except OSError:
                pass


VERBS = {
    ('engine', 'plan'): (plan, check_plan),
    ('engine', 'take'): (take, check_take),
}
