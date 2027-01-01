"""Le cœur Rust du moteur de route (tools/route_core) : deux moteurs, Python reste la référence.

La boucle d'essais des routes de rechange (`Nav.alternate_routes` : des recherches A* répétées sur le même graphe) et le graphe de route
libre (`fra.Fra.graph`, fra_graph) passent par le module compilé `route_core_native` quand trois choses sont vraies : son fichier est là où la compilation locale le pose (CHEMIN, jamais un
chemin venu d'une requête ni d'une variable), il a été construit depuis les sources du dépôt (son empreinte = celle des fichiers de
SOURCES), et l'appel aboutit. Sinon le moteur Python fait le calcul, comme avant : sans compilation locale, rien ne change.

La bascule est UNE, ici : `active()` (pour revenir au seul Python : supprimer tools/route_core/py/target). Toute panne du module
(exception, panique Rust) est écrite au journal du lanceur, le calcul est refait en Python et le module n'est plus appelé jusqu'au
redémarrage : le pilote ne voit jamais d'erreur venue du module. `status()` dit quel moteur a servi au dernier calcul et la cause du
dernier repli, un code fermé de CAUSES (le diagnostic de Maintenance ; le détail d'une erreur va au journal seulement).

Une recherche seule (`Nav._search`) reste en Python : convertir le graphe coûte plus que la recherche, qui n'en parcourt qu'une partie.
Les réponses sont les mêmes au bit près, types compris (banc : tools/route_core/bench ; un cas sur des données inventées) ; les
chemins rendus portent les arêtes du graphe Python elles-mêmes (le module rend des rangs d'arcs, jamais des copies).
Maintenir les deux : une règle de la recherche ou des routes de rechange changée dans engine.py l'est aussi dans
tools/route_core/src/core.rs, une règle du graphe de route libre changée dans fra.py l'est dans tools/route_core/src/fra.rs, dans le même commit (tools/route_engine/README.md, « Deux moteurs »).

Le premier chargement (une fois par processus, dans active()) passe par une vérification d'intégrité, dans cet ordre :
  · l'empreinte attendue : pour un module livré (dans le dossier de state_roots.route_core, `<suite>/tools/route_core/shipped` : pour la suite en
    archive, le complément d'un système pris par un geste dans Données ; pour la suite installée, posé par l'installeur de son système et rien
    d'autre, le geste refusé : contrat amendé du 31/12, l'ergonome et Sécurisation), son manifeste
    (manifest.json, lu par package_expected() seule) accordé à la table SYSTEMS (le système qui tourne) et à version.json de la suite (le commit de
    la version, l'empreinte du module de ce système : la même confiance que l'archive) ; pour tout autre module, compilé sur ce poste (compiler_coeur,
    une commodité de développement qui ne sert que CE poste, ou un cargo lancé à la main), le relevé local
    `<dossier des données>/local/route_core/expected.json` (data_root, jamais `<suite>/data` composé ici), écrit par compiler_coeur après une
    compilation réussie et un premier chargement accepté. Les deux chemins ne se croisent jamais : un module livré n'est jamais jugé sur le relevé
    local, un module de ce poste jamais sur le manifeste. Un refus a sa cause selon la provenance : « hash » (un module de ce poste non reconnu :
    relevé illisible ou autres octets), « unrecorded » (un module de ce poste sans relevé), « shipped » (un module livré non reconnu) ;
  · l'empreinte des sources : pour un module de ce poste, le SHA-256 des SOURCES, celui du relevé ; pour un module livré, aucun fichier source n'est
    lu (l'archive n'en porte pas) : l'empreinte FNV-1a du manifeste, que le module doit porter (son attribut SOURCES), dans l'enfant et ici ;
  · une COPIE du module dans un dossier temporaire créé pour lui seul (mkdtemp, puis 'xb') : les octets lus UNE fois sont hachés (SHA-256) et
    écrits tels quels, comparés AVANT tout chargement ; seule la copie est chargée, par son chemin absolu. Les dossiers de copie laissés par les
    démarrages d'avant (Windows garde une copie chargée jusqu'à la fin du processus : atexit ne peut pas l'effacer) sont balayés au premier
    chargement, s'ils ont plus de dix minutes (l'essai en cours d'un autre lanceur n'est jamais balayé) ; celui d'un lanceur encore en marche résiste (son module est chargé), ce qui ne gêne rien ;
  · un premier chargement dans un sous-processus borné (rust_core_child.py, par pdf_guard : python -I, environnement nettoyé, délai et mémoire
    bornés, tout l'arbre arrêté) : il charge la copie et compare UN calcul fixe de routes de rechange à celui de Python ; une panique, un abandon
    ou une erreur de segmentation arrêtent ce sous-processus, jamais le lanceur. Le module n'est chargé ici que si l'enfant est sorti avec 0 et
    des réponses égales, et que la copie, hachée de nouveau juste avant le chargement, a toujours l'empreinte attendue.
Pendant ce premier chargement (jusqu'à CHILD_TIMEOUT secondes), un autre fil n'attend pas : active() lui rend None et Python sert son calcul,
sans cause ni repli noté ; le résultat du premier chargement sert les appels suivants.
C'est une détection de corruption (fichier tronqué, remplacé par accident, module d'une autre compilation), pas une authentification : pour un
module de ce poste, c'est une confiance au premier usage, pas une preuve ; elle n'arrête pas qui peut écrire à la fois le module et le relevé.
"""
import array
import atexit
import hashlib
import importlib.machinery
import importlib.util
import math
import os
import platform
import re
import shutil
import stat
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import clock      # l'horloge du calcul : la fenêtre du résultat (route_engine/clock.py)

ROOT = Path(__file__).resolve().parent.parent / 'route_core'
SOURCES = (ROOT / 'src' / 'core.rs', ROOT / 'src' / 'fra.rs', ROOT / 'py' / 'src' / 'lib.rs')      # dans l'ordre de py/build.rs
FILE = {'win32': 'route_core_native.dll', 'darwin': 'libroute_core_native.dylib'}.get(sys.platform, 'libroute_core_native.so')
CHEMIN = ROOT / 'py' / 'target' / 'release' / FILE      # là où `cargo build --release` (dans tools/route_core/py) pose le module
ALGORITHM = 'A* / labels altitude non dominés'
CHOICE = ROOT / 'py' / 'target' / 'engine-choice'      # le choix du moteur sur ce poste (tools/route_core/choisir_moteur) : « python », ou absent ; ignoré par git comme tout target/
CAUSES = ('absent', 'sources', 'error', 'timeout', 'chosen', 'hash', 'unrecorded', 'shipped')      # l'ergonome (18/12) : module absent de ce poste ; compilé sur
# d'autres sources (recompiler) ; erreur du module ; délai dépassé ; (19/12) Python choisi sur ce poste alors qu'un module est compilé (le module n'est pas
# chargé) ; (23/12, Sécurisation et l'ergonome) la vérification d'intégrité refuse le module, la cause selon sa provenance : « hash », un module de ce poste
# non reconnu (relevé illisible ou mal formé, octets différents, autre chose qu'un fichier ordinaire, trop gros : le recompiler) ; « unrecorded », un module
# de ce poste sans relevé (compilé à la main : l'enregistrer par compiler_coeur) ; « shipped », un module livré non reconnu (réinstaller la suite).
# L'écran ne reçoit que ce code : ni chemin, ni nom de fichier.
SUITE = ROOT.parent.parent      # le dossier de la suite (tools/..)
DATA = None      # le dossier des données, quand le lanceur en donne un autre que celui par défaut (data_root.default) ; jamais une valeur venue d'une requête
MODULE_MAX = 32 * 1024 ** 2      # le module lu au plus 32 Mio (le module compilé en fait moins de 1) : au-delà, refusé sans être lu
RECORD_MAX = 4096      # le relevé local lu au plus 4 Kio : une entrée non fiable
RECORD_KEYS = ('source', 'provenance', 'sha256', 'sources_sha256', 'rustc', 'cargo', 'date')      # le relevé local : ces clés, toutes des chaînes, ni plus ni moins
PACKAGE_KEYS = RECORD_KEYS + ('sources_fnv1a64', 'commit', 'target')      # le manifeste d'un module livré (la Ferme, 25/12) : ces dix clés, ni plus ni moins
HEX64 = re.compile(r'[0-9a-f]{64}')
HEX16 = re.compile(r'[0-9a-f]{16}')
HEX40 = re.compile(r'[0-9a-f]{40}')
SYSTEMS = {      # la table fermée (l'ergonome et Sécurisation, 25/12) : (sys.platform, processeur) → (nom de système : la clé de version.json[route_core] et le nom
    ('win32', 'x86_64'): ('windows-x86_64', 'x86_64-pc-windows-msvc'),      # du complément ; le « target » du manifeste). Tout autre poste, Windows ARM et
    ('linux', 'x86_64'): ('linux-x86_64', 'x86_64-unknown-linux-gnu'),      # Linux aarch64 compris : pas de module livré, le moteur Python sert
    ('darwin', 'x86_64'): ('macos-universal2', 'universal2-apple-darwin'),      # macOS : un seul fichier pour les deux processeurs (lipo)
    ('darwin', 'arm64'): ('macos-universal2', 'universal2-apple-darwin'),
}
PROVENANCE = 'ferme'      # la seule provenance d'un module livré (Sécurisation, 25/12 : la clé n'est pas une garde, une seule valeur)
MANIFEST = 'manifest.json'      # le manifeste, à côté du module livré
VERDICTS = ('system', 'manifest', 'target', 'version', 'commit', 'table', 'bytes', 'module')      # shipped_verdict, un code fermé : poste hors de SYSTEMS ;
# manifeste illisible ou mal formé ; manifeste d'un autre système ; version.json sans commit lisible ; manifeste d'une autre version de la suite ;
# version.json sans l'empreinte de ce système ; version.json et manifeste en désaccord sur l'empreinte ; module absent, pas un fichier ordinaire,
# trop gros ou d'autres octets que le manifeste (seulement quand le module est demandé : le geste de Données, avant de poser un complément)
SHIPPED = None      # le dossier du module livré, quand un cas en donne un ; sinon state_roots.route_core(SUITE)
VERSION = None      # version.json de la suite, quand un cas en donne un ; sinon <suite>/version.json (l'archive le porte, un dépôt non)
CHILD = Path(__file__).resolve().with_name('rust_core_child.py')      # le premier chargement, dans un sous-processus borné
CHILD_TIMEOUT = 60      # secondes : l'enfant démarre Python, charge la copie, fait un petit calcul en Python et en Rust
CHILD_MEMORY = 1024 ** 3
PREFIX = 'sog-route-core-'      # le préfixe des dossiers temporaires des copies (trial), balayés au premier chargement (_sweep)
SWEEP_AGE = 600      # secondes : seul un dossier de copie plus vieux est balayé (l'essai d'un autre lanceur dure CHILD_TIMEOUT au plus, jamais balayé)
SCRIPTS = {'win32': 'tools\\route_core\\compiler_coeur.cmd'}      # le script de compilation que la console nomme, par système, relatif au dossier de la suite
SCRIPT_OTHER = 'tools/route_core/compiler_coeur.sh'      # Linux, macOS et les autres : jamais un .cmd à barres inverses

_lock = threading.Lock()
_state = {'module': False, 'engine': 'python', 'cause': None, 'when': None, 'source': None, 'provenance': None}      # module : False pas encore cherché, None écarté, sinon le module ;
# source : 'local' (compilé sur ce poste), 'package' (livré) ou None ; provenance : celle du relevé ('poste' pour un module de ce poste)


def _journal(text):
    """Une ligne au journal du lanceur (sa console) ; sur la sortie d'erreur hors du lanceur. Ne lève jamais."""
    try:
        import console_log
        console_log.emit('Moteur de route : ' + text)
    except Exception:
        try:
            print('Moteur de route : ' + text, file=sys.stderr)
        except Exception:
            pass


def _texts():
    """Les octets des SOURCES, dans leur ordre, chaque paire CR LF ramenée à LF (un CR seul reste) : git les garde en LF, une extraction Windows
    (core.autocrlf) les écrit en CRLF ; les deux empreintes sont celles du texte, pas de la façon dont il est extrait. None si une source manque."""
    try:
        return [path.read_bytes().replace(b'\r\n', b'\n') for path in SOURCES]
    except OSError:
        return None


def fingerprint(texts=None):
    """L'empreinte des sources du module (FNV-1a 64 bits sur le texte aux fins de ligne LF, comme py/build.rs) ; None si une source manque. Une
    empreinte de correspondance, comparée à celle que le module porte (son attribut SOURCES). `texts` : les octets déjà ramenés à LF."""
    texts = _texts() if texts is None else texts
    if texts is None:
        return None
    h = 0xcbf29ce484222325
    for text in texts:
        for b in text:
            h = ((h ^ b) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return f'{h:016x}'


def sources_digest(texts=None):
    """L'empreinte SHA-256 des sources du module (celle du relevé local, `sources_sha256` ; le champ sources.sha256 de la provenance d'un module
    livré) : le SHA-256 du texte des trois SOURCES mis bout à bout dans l'ordre de py/build.rs, chaque paire CR LF ramenée à LF. `texts` : les
    octets déjà ramenés à LF, sinon les fichiers. None si une source manque."""
    texts = _texts() if texts is None else texts
    if texts is None:
        return None
    h = hashlib.sha256()
    for text in texts:
        h.update(text)
    return h.hexdigest()


def local_record():
    """Le chemin du relevé local : `<dossier des données>/local/route_core/expected.json` (data_root, ou DATA quand le lanceur en donne un autre)."""
    import data_root      # tools/ : la seule fonction qui dit où sont les données (B7)
    return Path(DATA or data_root.default(str(SUITE))) / 'local' / 'route_core' / 'expected.json'


def system(sys_platform=None, machine=None):
    """La ligne de SYSTEMS du poste qui tourne, (nom de système, triplet du manifeste), ou None (pas de module livré pour ce poste). Le processeur est
    celui de platform.machine(), « AMD64 » de Windows lu « x86_64 » ; un Python 32 bits n'a pas de ligne."""
    sys_platform = sys.platform if sys_platform is None else sys_platform
    machine = (platform.machine() if machine is None else machine or '').lower()
    if sys.maxsize <= 2 ** 32:
        return None
    return SYSTEMS.get((sys_platform, 'x86_64' if machine == 'amd64' else machine))


def shipped_folder():
    """Le dossier du module livré : SHIPPED (un cas), sinon state_roots.route_core de la suite, `<suite>/tools/route_core/shipped` dans les deux
    formes (contrat amendé du 31/12 : archive, le complément pris par le geste de Données ; suite installée, le module posé par l'installeur, le
    dossier par utilisateur n'est plus lu, ni second lieu ni repli). Installée ne veut pas dire de confiance : le module y est jugé comme ailleurs
    (package_expected, trial). Un repère d'installation illisible (StateRefused) : None, aucun module livré (le lanceur s'est déjà arrêté sur ce
    repère, state_roots.gate)."""
    if SHIPPED is not None:
        return Path(SHIPPED)
    import state_roots      # tools/ : la seule fonction qui dit où vivent les états (SOG-0978)
    try:
        return Path(state_roots.route_core(str(SUITE)))
    except state_roots.StateRefused:
        return None


def version_commit_and_table(path=None):
    """De version.json de la suite (une entrée lue bornée, comme le relevé) : (le commit court de la version, la table route_core) ; (None, None) si
    le fichier manque ou est mal formé. Le commit est la partie hexadécimale après « -g » de `version` (au moins 7 signes, pas forcément 10 :
    --short=10 en donne plus quand le préfixe est ambigu) ; la table, { nom de système : sha256 }, ou None si la clé manque."""
    import safe_json      # tools/ : la lecture stricte du relevé (read_record), la même ici
    path = Path(VERSION) if path is None and VERSION is not None else (SUITE / 'version.json' if path is None else Path(path))
    try:
        f = open_regular(path, RECORD_MAX)
        if f is None:
            return None, None
        with f:
            raw = f.read(RECORD_MAX + 1)
    except OSError:
        return None, None
    doc, why = safe_json.loads_strict(raw, RECORD_MAX)
    if why or not isinstance(doc, dict) or not isinstance(doc.get('version'), str):
        return None, None
    m = re.fullmatch(r'.+-g([0-9a-f]{7,40})', doc['version'])
    table = doc.get('route_core')
    if table is not None and not (isinstance(table, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in table.items())):
        return None, None
    return (m.group(1) if m else None), table


def shipped_verdict(folder, module=False):
    """Le jugement d'un dossier de module livré, AVANT toute lecture du module, le même pour le chargeur (package_expected) et pour le geste de
    Données (le complément décompressé dans un dossier à part, jugé avant d'être posé) : (le manifeste, None, None) s'il est accordé à tout, sinon
    (None, un code de VERDICTS, le détail en français pour le journal). Accordé : bien formé (read_record, source 'package', les dix clés de
    PACKAGE_KEYS), provenance PROVENANCE, son « target » celui de la ligne de SYSTEMS du poste qui tourne, son commit celui de version.json de la
    suite, son sha256 celui que version.json[route_core] donne pour ce système ; avec `module`, le fichier FILE du dossier a aussi ces octets (un
    fichier ordinaire d'au plus MODULE_MAX octets, lu sans le charger). Aucun fichier source n'est lu. Jamais une erreur."""
    folder = Path(folder)
    row = system()
    rec = read_record(folder / MANIFEST, source='package')
    commit, table = version_commit_and_table()
    code, why = (('system', 'le poste n’a pas de module livré (système hors de la table)') if row is None else
                 ('manifest', 'manifeste illisible ou mal formé') if rec is None else
                 ('target', 'manifeste d’un autre système') if rec['target'] != row[1] else
                 ('version', 'version de la suite sans commit lisible (version.json)') if commit is None else
                 ('commit', 'manifeste d’une autre version de la suite') if not rec['commit'].startswith(commit) else
                 ('table', 'version de la suite sans empreinte du module de ce système (version.json)') if not table or row[0] not in table else
                 ('bytes', 'manifeste et version de la suite en désaccord sur l’empreinte du module') if table[row[0]] != rec['sha256'] else (None, None))
    if code is None and module:
        data = module_bytes(folder / FILE)
        if data is None or hashlib.sha256(data).hexdigest() != rec['sha256']:
            code, why = 'module', 'module absent, pas un fichier ordinaire, trop gros, ou d’autres octets que le manifeste'
    return (None, code, why) if code else (rec, None, None)


def package_expected():
    """Le module livré, jugé AVANT d'être lu : None s'il n'y a pas de manifeste (le module, s'il y en a un, est de ce poste : le relevé local) ;
    sinon le manifeste s'il est accordé à tout (shipped_verdict), ou {} (un module livré non reconnu : « shipped », le détail au journal).
    Un poste hors de SYSTEMS (Windows ARM sous le .msi x86_64, Linux aarch64) n'a pas de module livré : None, comme sans manifeste, jamais
    « shipped » (Sécurisation, 31/12 : « Réinstallez la suite » n'y ferait rien). Jamais une erreur."""
    folder = shipped_folder()
    if folder is None or system() is None or not os.path.lexists(folder / MANIFEST):
        return None
    rec, code, why = shipped_verdict(folder)
    if code:
        _journal('module livré écarté, calcul en Python (' + why + ')')
        return {}
    return rec


def regular(path, limit):
    """La taille de `path` s'il est un fichier ordinaire (ni lien, ni tube, ni dossier) d'au plus `limit` octets ; None sinon."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    return st.st_size if stat.S_ISREG(st.st_mode) and st.st_size <= limit else None


def open_regular(path, limit):
    """`path` ouvert en lecture binaire s'il est un fichier ordinaire d'au plus `limit` octets, None sinon (OSError passe à l'appelant). POSIX : ouvert
    sans suivre un lien et sans bloquer (O_NOFOLLOW, O_NONBLOCK : un tube nommé posé là ne bloque pas), puis jugé sur le fichier ouvert (fstat) ;
    Windows : regular() puis l'ouverture, jugée de même sur le fichier ouvert."""
    if os.name == 'nt':
        if regular(path, limit) is None:
            return None
        f = open(path, 'rb')
    else:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            f = os.fdopen(fd, 'rb')
        except BaseException:
            os.close(fd)
            raise
    try:
        st = os.fstat(f.fileno())
    except BaseException:
        f.close()
        raise
    if not stat.S_ISREG(st.st_mode) or st.st_size > limit:
        f.close()
        return None
    return f


def read_record(path, source='local'):
    """Le relevé `path` (une entrée non fiable) : le dictionnaire des clés RECORD_KEYS (source 'local') ou PACKAGE_KEYS (source 'package', le
    manifeste d'un module livré) s'il est lisible et bien formé (source attendue, empreintes de 64 chiffres hexadécimaux, des chaînes courtes,
    provenance « poste » pour un module de ce poste, PROVENANCE pour un module livré, avec son empreinte FNV-1a de 16 et son commit de 40 chiffres
    hexadécimaux), None sinon. Jamais une erreur."""
    keys = PACKAGE_KEYS if source == 'package' else RECORD_KEYS
    import safe_json      # tools/ : l'UNE lecture stricte d'un JSON non fiable (K469) : trop gros, mal formé, clé répétée, trop profond : refusé
    try:
        f = open_regular(path, RECORD_MAX)
        if f is None:
            return None
        with f:
            raw = f.read(RECORD_MAX + 1)
    except OSError:
        return None
    rec, why = safe_json.loads_strict(raw, RECORD_MAX)
    if why or not isinstance(rec, dict) or sorted(rec) != sorted(keys):
        return None
    if not all(isinstance(rec[k], str) and 0 < len(rec[k]) <= 200 for k in keys):
        return None
    if rec['source'] != source or not (HEX64.fullmatch(rec['sha256']) and HEX64.fullmatch(rec['sources_sha256'])):
        return None
    if source == 'local' and rec['provenance'] != 'poste':
        return None
    if source == 'package' and not (rec['provenance'] == PROVENANCE and HEX16.fullmatch(rec['sources_fnv1a64']) and HEX40.fullmatch(rec['commit'])):
        return None
    return rec


def module_bytes(path):
    """Les octets du module `path`, lus UNE fois (un fichier ordinaire, au plus MODULE_MAX octets), ou None."""
    try:
        f = open_regular(path, MODULE_MAX)
        if f is None:
            return None
        with f:
            data = f.read(MODULE_MAX + 1)
    except OSError:
        return None
    return data if len(data) <= MODULE_MAX else None


def _forget(folder):
    """Le dossier temporaire d'une copie, effacé sans erreur (une copie chargée reste tenue par Windows jusqu'à la fin du processus)."""
    shutil.rmtree(folder, ignore_errors=True)


def _sweep():
    """Les dossiers de copie de CE préfixe (PREFIX) laissés dans le dossier temporaire par les démarrages d'avant, effacés sans erreur : sous Windows,
    la copie chargée tient son dossier jusqu'à la fin du processus, atexit n'y peut rien. Celui d'un lanceur encore en marche résiste (sa copie
    est chargée) : sans danger. Seul un dossier modifié il y a plus de SWEEP_AGE secondes : l'essai en cours d'un autre lanceur (CHILD_TIMEOUT au
    plus) n'est jamais balayé. Un lien n'est jamais suivi."""
    try:
        names = os.listdir(tempfile.gettempdir())
    except OSError:
        return
    old = time.time() - SWEEP_AGE
    for name in names:
        path = os.path.join(tempfile.gettempdir(), name)
        if not name.startswith(PREFIX) or not os.path.isdir(path) or os.path.islink(path) or getattr(os.path, 'isjunction', lambda p: False)(path):
            continue
        try:
            if os.lstat(path).st_mtime < old:
                _forget(path)
        except OSError:
            pass


def trial(path, expected, sources=None):
    """La copie du module `path` et son premier chargement dans un sous-processus : (chemin absolu de la copie, None) si ses octets ont l'empreinte
    SHA-256 `expected`, que l'enfant l'a chargée, qu'elle porte l'empreinte des sources `sources` (celle du manifeste pour un module livré ; par
    défaut fingerprint(), celle des fichiers de ce poste) et qu'elle a rendu les réponses de Python ; sinon (None, (cause, détail)). La copie est
    faite dans un dossier créé pour elle seule ; ses octets sont ceux qui ont été hachés. Le dossier reste tant que le processus vit (la copie y est
    chargée)."""
    sources = fingerprint() if sources is None else sources
    if not (isinstance(sources, str) and HEX16.fullmatch(sources)):
        return None, ('sources', 'empreinte des sources illisible (un fichier source manque)')
    data = module_bytes(path)
    if data is None:
        return None, ('hash', 'le module n’est pas un fichier ordinaire, ou dépasse la taille admise')
    if hashlib.sha256(data).hexdigest() != expected:
        return None, ('hash', 'le module n’a pas l’empreinte attendue (vérification d’intégrité)')
    import pdf_guard      # tools/ : le sous-processus borné, le même que celui des lectures de PDF
    folder = tempfile.mkdtemp(prefix=PREFIX)
    copy = os.path.join(folder, FILE)
    try:      # la copie écrite puis essayée : un échec de l'une ou de l'autre efface le dossier
        with open(copy, 'xb') as f:
            f.write(data)
        res = pdf_guard._run_child(lambda out: [copy, out, sources], CHILD_TIMEOUT, CHILD_MEMORY, child=str(CHILD))
    except pdf_guard.PdfError as x:      # arrêt, abandon, délai, réponse illisible : le sous-processus seul s'est arrêté
        _forget(folder)
        return None, ('error', f'premier chargement refusé ({x.reason})')
    except BaseException:      # la copie impossible à écrire, ou le lancement en panne : le dossier ne reste pas
        _forget(folder)
        raise
    verdict = res.get('verdict') if isinstance(res, dict) and list(res) == ['verdict'] else None
    if verdict != 'ok':
        _forget(folder)
        return None, ('sources', 'module construit depuis d’autres sources') if verdict == 'sources' else ('error', 'premier chargement : réponses différentes de Python')
    atexit.register(_forget, folder)
    return copy, None


def load(copy):
    """Le module chargé depuis la copie `copy` (un chemin absolu)."""
    loader = importlib.machinery.ExtensionFileLoader('route_core_native', copy)
    spec = importlib.util.spec_from_file_location('route_core_native', copy, loader=loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def _first_load():
    """Le module si la vérification d'intégrité et le premier chargement l'acceptent, sinon None (la cause notée, une ligne au journal)."""
    _sweep()      # les dossiers de copie des démarrages d'avant (Windows les garde tant que leur copie est chargée)
    expected = package_expected()
    if expected is not None:
        source, path = 'package', shipped_folder() / FILE      # un module livré : son manifeste seul, jamais le relevé local ni un fichier source
        sources = expected.get('sources_fnv1a64') if expected else None
        remedy = ''      # le remède d'un module livré n'est pas de ce poste (réinstaller la suite) : le journal ne dit jamais « recompiler »
    else:
        source, path = 'local', CHEMIN      # sans manifeste, le module est de ce poste (compiler_coeur, ou un cargo lancé à la main) : son relevé seul
        remedy = ' : le recompiler (tools/route_core/compiler_coeur)'
        record = local_record()
        if not os.path.lexists(record):
            _state.update(source=source, provenance=None)
            _drop('unrecorded', 'module compilé sans relevé de ce poste : l’enregistrer (tools/route_core/compiler_coeur)')
            return None
        expected = read_record(record)
        sources = fingerprint()
    _state.update(source=source, provenance=expected['provenance'] if expected else None)

    def refuse(cause, detail):      # un module livré non reconnu a sa cause, « shipped » (le remède n'est pas de ce poste : réinstaller la suite)
        _drop('shipped' if source == 'package' and cause in ('hash', 'sources') else cause, detail)
    if not expected or (source == 'package' and not sources):      # un relevé illisible, un manifeste qui n'est pas accordé à la suite (package_expected l'a dit au journal)
        refuse('hash', ('relevé de ce poste illisible ou mal formé' + remedy) if source == 'local' else 'manifeste du module livré non reconnu')
        return None
    if source == 'local' and expected['sources_sha256'] != sources_digest():
        refuse('sources', 'module construit depuis d’autres sources' + remedy)
        return None
    copy, refused = trial(path, expected['sha256'], sources) if source == 'package' else trial(path, expected['sha256'])
    if refused:
        refuse(*refused)
        return None
    again = module_bytes(copy)      # la copie hachée de nouveau juste avant le chargement : rien ne l'a changée depuis l'essai de l'enfant
    if again is None or hashlib.sha256(again).hexdigest() != expected['sha256']:
        if os.path.basename(os.path.dirname(copy)).startswith(PREFIX):      # le dossier de la copie seulement, jamais un autre
            _forget(os.path.dirname(copy))
        refuse('hash', 'la copie du module a changé entre son premier chargement et son chargement (vérification d’intégrité)')
        return None
    try:
        module = load(copy)
    except BaseException as x:      # un module illisible ou d'une autre plateforme : le repli, jamais une erreur
        if isinstance(x, (KeyboardInterrupt, SystemExit)):
            raise
        refuse('error', f'module illisible : {type(x).__name__}')
        return None
    if getattr(module, 'SOURCES', None) != sources:
        refuse('sources', 'module construit depuis d’autres sources' + remedy)
        return None
    return module


def _note(cause, detail):
    """Un repli : le code de CAUSES et son heure (époque en ms) gardés pour le diagnostic, le détail au journal seulement."""
    _state.update(cause=cause, when=int(time.time() * 1000))
    _journal(detail)


def _drop(cause, detail):
    """Le module est écarté jusqu'au redémarrage."""
    _state['module'] = None
    _note(cause, 'module compilé écarté, calcul en Python (' + detail + ')')


def python_chosen():
    """Vrai si ce poste a choisi le moteur Python (CHOICE ne contient que le mot « python ») ; absent, illisible, trop long ou autre chose : faux,
    le chemin d'avant (le module s'il est compilé). Lu au plus 64 octets, jamais une erreur."""
    try:
        if not CHOICE.is_file():      # un fichier ordinaire seulement : un tube nommé posé là bloquerait l'ouverture (Sécurisation)
            return False
        with CHOICE.open('rb') as f:
            head = f.read(65)      # un octet de plus que la borne : au-delà de 64 octets, ce n'est pas un choix
        return len(head) <= 64 and head.strip() == b'python'
    except OSError:
        return False


def present():
    """Vrai si un module est posé : compilé sur ce poste (CHEMIN), ou livré (son manifeste ou son fichier dans shipped_folder()). Jamais une erreur."""
    try:
        if os.path.lexists(CHEMIN):
            return True
        folder = shipped_folder()      # un poste hors de SYSTEMS n'a pas de module livré (package_expected) : celui du dossier ne compte pas
        return folder is not None and system() is not None and (os.path.lexists(folder / MANIFEST) or os.path.lexists(folder / FILE))
    except OSError:
        return False


def active():
    """LA bascule : le module si les deux moteurs peuvent servir, sinon None (le moteur Python fait tout). Cherché une fois par processus. Pendant le
    premier chargement (jusqu'à CHILD_TIMEOUT secondes d'enfant), un autre fil n'attend pas : None tout de suite, Python sert cet appel, sans cause ni
    repli noté ; le résultat du premier chargement sert ensuite chaque appel."""
    module = _state['module']
    if module is not False:      # déjà cherché (ou en train de l'être : None pendant le premier chargement)
        return module
    if not _lock.acquire(blocking=False):      # un autre fil fait le premier chargement : Python sert
        return None
    try:
        if _state['module'] is False:
            _state['module'] = None
            if not present():
                _state['cause'] = 'absent'      # le cas ordinaire, sans heure ni ligne au journal
            elif python_chosen():
                _state['cause'] = 'chosen'      # un module compilé que ce poste n'utilise pas : jamais chargé, pas de ligne au journal (ce n'est pas un repli)
            else:
                try:
                    _state['module'] = _first_load()
                except BaseException as x:      # le relevé, la copie ou le sous-processus en panne : le repli, jamais une erreur
                    if isinstance(x, (KeyboardInterrupt, SystemExit)):
                        raise
                    _drop('error', f'premier chargement impossible : {type(x).__name__}')
        return _state['module']
    finally:
        _lock.release()


def status():
    """Le diagnostic (GET /__setup/workstation, champ routeEngine) : { engine : 'rust' ou 'python', le moteur du dernier calcul de routes de rechange ('python' avant le
    premier) ; ready : le module sert (cherché une fois, par active()) ; cause : un code de CAUSES (le dernier repli, ou pourquoi le module ne sert
    pas) ou None ; when : l'heure de ce repli (époque en ms) ou None ; built : un module est posé, compilé ici ou livré (present() ; jamais son chemin : il porte
    le nom du compte et la place de la suite, et la réponse peut atteindre un appareil appairé) ; source : 'local' (compilé sur ce poste), 'package' (livré) ou None (pas essayé) ; provenance : celle du relevé lu
    ('poste'), ou None }. Pendant le premier chargement d'un autre fil, il n'attend pas : l'état tel qu'il est (ready faux)."""
    try:      # la ligne du diagnostic ne casse jamais le reste de la réponse de /__setup/workstation (Sécurisation)
        ready = active() is not None
        held = _lock.acquire(blocking=False)      # un autre fil fait le premier chargement : une copie de l'état, sans l'attendre
        try:
            s = dict(_state)
        finally:
            if held:
                _lock.release()
        return dict(engine=s['engine'], ready=ready, cause=s['cause'], when=s['when'], built=present(),
                    source=s['source'], provenance=s['provenance'])
    except Exception:
        return dict(engine=_state.get('engine', 'python'), ready=False, cause='error', when=None, built=False, source=None, provenance=None)


# La ligne du moteur de route à la console du lanceur, une fois au démarrage (tools/launch.py) : les mots de l'ergonome (23/12), ICI seulement. Chacune
# est « Moteur de route : » suivi de la phrase du diagnostic de la même cause (frame/settings/diagnostic.js), puis du remède (case K2656). {script} : le
# script de compilation de ce système (script_for : SCRIPTS, relatif au dossier de la suite, jamais un chemin absolu), posé par line(). (31/12, l'ergonome)
# la cause et sa phrase ne changent pas, seul le REMÈDE suit la forme de la suite et ce que sa version offre (console_line, where) : « shipped » pour une
# suite installée dont la version offre un module à ce système, refusé ou manquant ; « absent-none » pour une suite installée sans module offert (aucun
# remède) ; « shipped-archive » et « absent-offered » pour l'archive dont la version en offre un (le geste de Données) ; « absent » et son script sinon.
LINES = {
    'rust': 'Moteur de route : module compilé (Rust).',
    'absent': 'Moteur de route : Python (pas de module compilé sur ce poste). Les calculs de route sont plus lents. Pour le module compilé : '
              '{script}, lanceur arrêté, Rust installé.',
    'chosen': 'Moteur de route : Python, choisi sur ce poste (le module compilé n’est pas utilisé).',
    'hash': 'Moteur de route : Python. Le module compilé de ce poste n’est pas reconnu : il n’est pas chargé. Pour le refaire, lanceur arrêté : {script}.',
    'unrecorded': 'Moteur de route : Python. Un module compilé est présent sans relevé de ce poste : il n’est pas chargé. Pour l’enregistrer, lanceur '
                  'arrêté : {script}.',
    'shipped': 'Moteur de route : Python. Le module compilé livré n’est pas reconnu : il n’est pas chargé. Réinstallez la suite pour le retrouver.',
    'shipped-archive': 'Moteur de route : Python. Le module compilé livré n’est pas reconnu : il n’est pas chargé. Pour le reprendre : Données, '
                       '« Moteur de route ».',
    'absent-offered': 'Moteur de route : Python (pas de module compilé sur ce poste). Les calculs de route sont plus lents. Pour l’avoir : Données, '
                      '« Moteur de route ».',
    'absent-none': 'Moteur de route : Python (pas de module compilé sur ce poste). Les calculs de route sont plus lents.',
    'sources': 'Moteur de route : Python (module compilé plus ancien que la suite, non chargé). Pour le refaire : {script}, lanceur arrêté.',
    'error': 'Moteur de route : Python (module compilé écarté jusqu’au redémarrage). Le détail : Réglages › À propos, Diagnostic.',
    'unread': 'Moteur de route : état non lu, les calculs se font quand même. Voir Réglages › À propos, Diagnostic.',
}


def script_for(system=None):
    """Le script de compilation que la console nomme pour le système `system` (sys.platform par défaut), relatif au dossier de la suite : SCRIPTS,
    sinon SCRIPT_OTHER (jamais un .cmd à barres inverses hors de Windows)."""
    return SCRIPTS.get(system or sys.platform, SCRIPT_OTHER)


def line(key, system=None):
    """La phrase `key` de LINES, son {script} posé pour le système `system` (sys.platform par défaut)."""
    return LINES[key].replace('{script}', script_for(system))


def where():
    """(installée, offert) : la suite est installée (installed.txt, state_home.form) ; sa version offre un module livré au système qui tourne (la
    clé de SYSTEMS de ce poste dans version.json[route_core], pas la table seule). Un repère illisible lève StateRefused (le lanceur s'est déjà
    arrêté dessus) : console_line dit alors « unread »."""
    import state_home      # tools/ : la forme de la suite, le seul endroit qui la lit
    row = system()
    table = version_commit_and_table()[1]
    return state_home.form(str(SUITE)) is not None, bool(row and table and row[0] in table)


def console_line(read=None, system=None, place=None):
    """La ligne de la console pour l'état `read()` (status par défaut) : une phrase de LINES pour le système `system` (sys.platform par défaut),
    le remède selon `place` (where() par défaut : la forme de la suite, ce que sa version offre), jamais une erreur (un état illisible :
    « unread »). Une suite installée ne nomme jamais un script : elle ne compile rien dans son arbre."""
    try:
        s = (read or status)()
        cause = s['cause']
        if s['ready'] or s['engine'] == 'rust':
            return line('rust', system)
        if cause == 'chosen':
            return line(cause, system)
        installed, offered = place or where()
        refused = cause == 'shipped' or (s.get('source') == 'package' and cause in ('hash', 'unrecorded', 'sources', 'error'))
        if installed and (refused or cause in ('absent', 'hash', 'unrecorded', 'sources')):
            return line('shipped' if offered else 'absent-none', system)
        if refused:
            return line('shipped-archive', system)
        if cause == 'absent':
            return line('absent-offered' if offered else 'absent', system)
        if cause in ('hash', 'unrecorded', 'sources'):
            return line(cause, system)
        if cause in ('error', 'timeout'):
            return line('error', system)
        return line('unread', system)
    except Exception:
        return LINES['unread']


def _band(b, ty):
    """La bande rendue par le module, avec le type que Python lui aurait donné (le module suit int et float : bit 1 le bas, bit 2 le haut) :
    la réponse JSON écrit 5000 ou 5000.0 comme le moteur Python."""
    return (int(b[0]) if ty & 1 else b[0], int(b[1]) if ty & 2 else b[1])


def convert(module, nav, g):
    """Le graphe `g` converti par le module, qui le lit lui-même, sans le niveau d'atteinte des portes ni l'aire de route libre exigée (le graphe de
    travail des routes de rechange, refait à chaque essai par Python, ne les porte pas). Rien n'est gardé (Sécurisation, M1) : la conversion sert
    à UNE boucle de routes de rechange et disparaît avec elle."""
    return module.RGraph.from_graph(g, nav.nodes, nav.__dict__.setdefault('_rc_intern', {}), list(nav.TURN_FREE_KINDS), getattr(g, 'flight', None),
                                    None, None, float(nav.TURN_MAX_DEG or 0))


def alternates(nav, g, start, end, mandatory, count, require_fra):
    """La boucle de Nav.alternate_routes par le module : les chemins retenus (avec, pour une arête dont le lien avait déjà servi, la copie au coût
    majoré que Python aurait faite), ou NotImplemented : le moteur Python fait alors le calcul (module écarté, nœud absent du graphe, panne).
    Les réponses du moteur lui-même (budget atteint, garde-fou de temps) sont levées comme Python les lève."""
    module = active()
    if module is None:
        _state['engine'] = 'python'
        return NotImplemented
    engine = sys.modules.get(__package__ + '.engine')      # ses budgets et garde-fous, lus à l'appel ; absent quand engine.py est lancé seul (python -m) :
    if engine is None:                                       # une seconde copie n'aurait pas les budgets du calcul en cours (Sécurisation) : Python calcule
        _state['engine'] = 'python'
        return NotImplemented
    states_before, last_before = getattr(nav, 'states_total', 0), getattr(nav, 'last_search', None)
    try:
        rg, names, index = convert(module, nav, g)
        if any(k not in index for k in [start, end, *mandatory]):
            _state['engine'] = 'python'
            return NotImplemented
        begun = time.perf_counter()
        stop_at = begun + engine.SEARCH_CAP_S if engine.DEADLINE is None else min(begun + engine.SEARCH_CAP_S, engine.DEADLINE)
        rejected = [nav._rc_intern[t] for t in (nav.nat_rejected or ()) if t in nav._rc_intern]
        status_, paths, states, last = rg.alternates(index[start], index[end], [index[k] for k in mandatory], count, bool(require_fra), engine.STATE_CEIL,
                                                     states_before, rejected, stop_at - begun)
        out = []
        for p in paths:
            row = []
            for u, v, k, n in p:
                e = g[names[u]][k][1]
                if n or '_cost' not in e:
                    e = dict(e, _cost=e.get('_cost', e['nm']) * (1 + .4 * n))
                row.append((names[u], names[v], e))
            out.append(row)
    except BaseException as x:      # une panne du module (exception, panique Rust) : le repli, le Nav tel qu'avant l'appel
        if isinstance(x, (KeyboardInterrupt, SystemExit)):
            raise
        nav.states_total, nav.last_search = states_before, last_before
        _drop('error', f'panne pendant les routes de rechange : {type(x).__name__}: {x}'[:300])
        _state['engine'] = 'python'
        return NotImplemented
    _state['engine'] = 'rust'
    nav.states_total = states
    seconds = round(time.perf_counter() - begun, 4)
    if last is not None:
        kind, expanded, work, truncated, fra_reachable, band, cost, band_ty = last
        if kind == 'path':
            nav.last_search = dict(algorithm=ALGORITHM, expanded=expanded, work=work, seconds=seconds, found=True, fra_reachable=fra_reachable, band=_band(band, band_ty), cost=cost)
        elif kind == 'none':
            nav.last_search = dict(algorithm=ALGORITHM, expanded=expanded, work=work, seconds=seconds, found=False, fra_reachable=fra_reachable)
        else:
            nav.last_search = dict(algorithm=ALGORITHM, expanded=expanded, work=work, seconds=seconds, found=False, truncated='time' if kind == 'interrupted' else True, fra_reachable=fra_reachable)
    if status_ == 'interrupted':      # le garde-fou de temps : la réponse du moteur (Python, plus lent, n'aurait pas fini non plus) ; le module reste
        _note('timeout', 'routes de rechange interrompues par le garde-fou de temps (cœur Rust)')
        raise engine.interrupted(round(stop_at - begun))
    if status_ == 'raise':
        before = states - (last[1] if last else 0)      # le total d'états AVANT la recherche qui a levé : son plafond, comme Python l'a calculé
        cap = max(1, min(100000, engine.STATE_CEIL - before)) if engine.STATE_CEIL is not None else 100000
        raise ValueError(f'Budget de recherche atteint ({cap:,} états). Ce résultat ne prouve pas l’absence de route ; réduire les contraintes ou examiner la couverture des bases.'.replace(',', ' '))
    return out


def _fra_rows(module, fra):
    """Les lignes de la liste de route libre converties pour le module, gardées sur l'objet Fra tant que c'est la même liste (même objet, même
    longueur) : (FraRecs, états des lignes) ; None si une ligne sort de ce que le module reproduit au bit près (bornes ou numéro non entiers,
    heures hors ASCII) ou de ce qu'il trie sans panique (une position non finie : Sécurisation, R1) : Python fait alors le graphe, sans repli noté."""
    records, nav = fra.records, fra.nav
    kept = fra.__dict__.get('_rs_recs')
    if kept is not None and kept[0] is records and kept[1] == len(records):
        return kept[2]
    out = pos = None
    whole = lambda x: x is None or type(x) is int
    if all(whole(r['lower']) and whole(r['upper']) and type(r['row']) is int and isinstance(r['time'], str) and r['time'].isascii()
           and all(isinstance(r[k], str) for k in ('key', 'id', 'area', 'enroute', 'terminal', 'arr', 'dep', 'flos')) for r in records):
        pos = [nav.nodes[r['key']] for r in records]
    if pos is not None and all(math.isfinite(p['lat']) and math.isfinite(p['lon']) for p in pos):
        recs = module.FraRecs([(r['key'], r['id'], r['area'], r['enroute'], r['terminal'], r['arr'], r['dep'], r['flos'], r['time']) for r in records],
                              [r['lower'] for r in records], [r['upper'] for r in records], [bool(r['remarks']) for r in records], [r['row'] for r in records],
                              [float(p['lat']) for p in pos], [float(p['lon']) for p in pos])
        out = (recs, [r['key'] + '|FRA|' + r['area'] + '|' + str(r['row']) for r in records])
    fra._rs_recs = (records, len(records), out)
    return out


def _season(when):
    """La saison de l'instant du vol pour le juge des heures du module (fra.rs, time_ok) : rad_flight.summer_time, la même que celle du lecteur de Python
    (rad_flight.window_active) ; None (à moins de 24 h d'un changement d'heure) : une ligne « hiver (été) » dont les fenêtres diffèrent reste fermée."""
    from . import rad_flight
    return rad_flight.summer_time(when)


def fra_graph(fra, g, dep, arr, fl, when, via, steps, density):
    """fra.Fra.graph par le module : les mêmes arêtes, dans le même ordre, aux mêmes nœuds, faites ici depuis les lignes de Python (types et
    objets de Python : une porte d'entrée et de sortie partagent leur dictionnaire comme en Python), les mêmes écartés et le même travail des
    voisins ; ou NotImplemented : Python fait le graphe (module écarté, données hors de ce que le module reproduit, panne)."""
    module = active()
    if module is None:
        return NotImplemented
    F = sys.modules[type(fra).__module__]      # LEVEL_HINT, CORRIDOR_EXCESS_NM, orientation : lus au module de Fra, à l'appel (plan.levels pose LEVEL_HINT)
    via = tuple(via)
    if type(fl) is not int or not all(isinstance(v, str) for v in via) or not (isinstance(dep, str) and isinstance(arr, str)):
        return NotImplemented
    lvls = F.KEEP_LEVELS if F.LEVEL_HINT and fl in F.LEVEL_HINT and fl in F.KEEP_LEVELS else frozenset((fl,))      # comme Python (fra.graph) : tous les niveaux
    if not all(type(x) is int for x in lvls):
        return NotImplemented
    try:
        rows = _fra_rows(module, fra)
    except BaseException as x:
        if isinstance(x, (KeyboardInterrupt, SystemExit)):
            raise
        _drop('error', f'panne à la conversion de la route libre : {type(x).__name__}: {x}'[:300])
        return NotImplemented
    if rows is None:
        return NotImplemented
    recs, states = rows
    nav = fra.nav
    fra.discards = []
    resolved = nav.resolve_sequence(via, nav.resolve(dep), nav.resolve(arr))      # comme Python, dans le même ordre (ses erreurs sont celles de Python)
    dp, ap, rp = nav.ads[dep], nav.ads[arr], [(k, nav.nodes[k]) for k in resolved]
    if not all(math.isfinite(p['lat']) and math.isfinite(p['lon']) for p in [dp, ap] + [p for k, p in rp]):
        return NotImplemented      # une ancre sans position finie : Python (le module trierait des distances NaN)
    ckey = (dep, arr, via, when.isoformat(timespec='minutes'), bool(steps), density, lvls)
    kept = fra._neigh      # LE contexte des voisins du clic (SOG-0587 : un seul gardé), de l'un ou l'autre moteur : chacun ne reprend que le sien
    ctx = kept[1] if kept and kept[0] == ckey and isinstance(kept[1], module.FraCtx) else None
    if ctx is None and len(lvls) > 1:
        ctx = module.FraCtx()
        fra._neigh = (ckey, ctx)
        fra.neigh_from = fra.near_pairs      # le travail depuis ce contexte borne ce qu'il garde (Fra.trim)
    try:
        kinds, rows_a, rows_b, dists, admitted, disc, pairs = recs.graph(float(F.CORRIDOR_EXCESS_NM), dep, arr, (float(dp['lat']), float(dp['lon'])), (float(ap['lat']), float(ap['lon'])), fl,
                                                when.hour, when.minute, _season(when), list(via), bool(steps), density == 'wide', sorted(lvls),
                                                [(k, float(p['lat']), float(p['lon'])) for k, p in rp], ctx)
    except BaseException as x:      # une panne du module : le repli, rien n'a été ajouté au graphe
        if isinstance(x, (KeyboardInterrupt, SystemExit)):
            raise
        fra._neigh = None
        _drop('error', f'panne pendant le graphe de route libre : {type(x).__name__}: {x}'[:300])
        return NotImplemented
    # le module juge les heures des lignes sans le dire : la fenêtre du résultat est inconnue (étape 1 de la fenêtre ; l'étape 2 la fera dire)
    clock.unknown('route libre jugée par le cœur Rust')
    records, nodes = fra.records, nav.nodes
    for i in admitted:
        nodes[states[i]] = nodes[records[i]['key']]
    for code, i in disc:
        r = records[i]
        role = 'E' if code == 0 else 'X'
        fra.discards.append(dict(code='fra_entry_orientation' if code == 0 else 'fra_exit_orientation', area=r['area'], point=r['id'], fl=fl, parity=F.orientation(r['flos'], role)))
    rows_a, rows_b, dists = array.array('I', rows_a), array.array('I', rows_b), array.array('d', dists)      # les colonnes du module (u32, u32, f64), ordre de la machine
    gates, last, edges = {}, None, None      # last, edges : le nœud de l'arête précédente et sa liste (les directs d'un point se suivent)
    for kind, a, b, d in zip(kinds, rows_a, rows_b, dists):
        r = records[a]
        if kind == 3:      # un direct : le dictionnaire de Python, clés dans le même ordre ; max et min rendent le premier à égalité, comme ici
            u = states[a]
            if u is not last:
                last, edges = u, g.setdefault(u, [])
            o = records[b]
            rl, ol, ru, ou = r['lower'], o['lower'], r['upper'], o['upper']
            edges.append((states[b], {'route': 'DCT', 'kind': 'FRA', 'fra_area': r['area'], 'nm': d, 'lower': rl if rl >= ol else ol, 'upper': ru if ru <= ou else ou,
                                      'from_role': r['enroute'] or r['terminal'], 'to_role': o['enroute'] or o['terminal'], 'fra_rows': [r['row'], o['row']],
                                      'source_cycle': r['cycle']}))
            continue
        last = None
        if kind < 2:      # une porte : un seul dictionnaire par ligne, partagé par son entrée et sa sortie, comme en Python
            gate = gates.get(a)
            if gate is None:
                gate = gates[a] = {'route': 'DCT', 'nm': 0, 'kind': 'FRA_GATE', 'fra_area': r['area'], 'lower': r['lower'], 'upper': r['upper']}
            if kind == 0:
                g.setdefault(r['key'], []).append((states[a], gate))
            else:
                g.setdefault(states[a], []).append((r['key'], gate))
        else:
            o = records[b]
            g.setdefault(states[a], []).append((states[b], {'route': 'DCT', 'nm': 0, 'kind': 'FRA_GATE', 'fra_area': o['area'], 'lower': max(r['lower'], o['lower']),
                                                            'upper': min(r['upper'], o['upper']), 'chained': True}))
    fra.near_pairs += pairs
    return g
