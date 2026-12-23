"""Compile le cœur Rust du moteur de route (le module route_core_native) sur CE poste, pour les développeurs : une commodité de développement, le
module ne sert que ce poste (un paquet publié porte celui de la ferme de compilation, jamais celui-ci).

À lancer à la main (tools/route_core/compiler_coeur.sh ou .cmd), jamais par le lanceur ni par une page. Le module se pose à sa place
fixe (tools/route_core/py/target/release/) ; au prochain démarrage du lanceur, le moteur s'en sert pour les routes de rechange
(tools/route_engine/rust_core.py, la seule bascule). Sans lui, Python fait tout : rien n'est obligatoire.

Bornes, toutes avant de compiler :
  · Rust n'est pas installé par ce script : s'il manque, il dit comment l'installer, puis s'arrête ;
  · un lanceur en marche (une réponse sur 127.0.0.1:8000 ou 8001, ou le module en service) : refus, « arrêtez le lanceur, puis relancez ce
    script » ; aucun lanceur n'est jamais arrêté ici ;
  · les bibliothèques que cargo va télécharger (py/Cargo.lock) sont listées, et la compilation attend le « oui » de l'utilisateur ; ce oui est
    gardé pour CE fichier de verrou (target/deps-accepted : son empreinte), une liste changée est redemandée. `--oui` le donne d'avance ;
  · cargo compile les versions du verrou exactement (--locked), les chemins du poste réécrits dans le module (--remap-path-prefix : la suite,
    le dossier de cargo, le dossier de l'utilisateur) et ses symboles retirés (-C strip=symbols).
Avant le relevé, une garde : les octets du module ne doivent contenir ni le dossier de l'utilisateur, ni le nom du compte, ni le chemin de la
suite (leaks : sans casse, en UTF-8 et en UTF-16LE, avec \\ et / ; un nom de compte de moins de 5 signes, entre deux séparateurs seulement ;
les valeurs calculées à ce moment, jamais écrites ni dites). Sinon, pas de
relevé, une phrase qui ne cite aucun chemin, et le moteur reste en Python.
Après une compilation réussie ET un premier chargement accepté (rust_core.trial : la copie hachée, chargée dans un sous-processus borné qui
compare un calcul à celui de Python), le relevé local `<dossier des données>/local/route_core/expected.json` est écrit (un fichier temporaire, puis
os.replace), avec dans son dossier un .gitignore « * » (le dossier s'ignore lui-même) : l'empreinte SHA-256 du module et celle de ses sources, les versions de rustc et de cargo, la date. Le lanceur ne charge le module que
s'il a ces empreintes (une vérification d'intégrité : une confiance au premier usage, pas une preuve ; elle détecte un module remplacé par
accident, tronqué ou d'une autre compilation, pas quelqu'un qui peut écrire à la fois le module et le relevé).
Bibliothèque standard seulement.
"""
import datetime
import getpass
import json
import hashlib
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CRATE = HERE / 'py'
LOCK = CRATE / 'Cargo.lock'
ACCEPTED = CRATE / 'target' / 'deps-accepted'
PORTS = (8000, 8001)      # les ports où le lanceur se met d'abord


def say(text=''):
    print(text, flush=True)


def cargo():
    """Le chemin de cargo, ou None : le PATH, puis le dossier de rustup de l'utilisateur."""
    found = shutil.which('cargo')
    if found:
        return found
    home = Path.home() / '.cargo' / 'bin' / ('cargo.exe' if os.name == 'nt' else 'cargo')
    return str(home) if home.is_file() else None


def launcher_running():
    """Vrai si un lanceur répond sur 127.0.0.1 (8000 ou 8001), ou si le module compilé est en service (Windows le garde ouvert)."""
    for port in PORTS:
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=0.5):
                return True
        except OSError:
            pass
    sys.path.insert(0, str(HERE.parent))
    from route_engine import rust_core
    if os.name == 'nt' and rust_core.CHEMIN.is_file():
        probe = rust_core.CHEMIN.with_name(rust_core.CHEMIN.name + '.essai')
        try:
            os.replace(rust_core.CHEMIN, probe)
            os.replace(probe, rust_core.CHEMIN)
        except OSError:
            return True
    return False


def packages():
    """[(nom, version)] des bibliothèques du verrou téléchargées d'un registre (le module lui-même n'en est pas)."""
    out, cur = [], {}
    for line in LOCK.read_text(encoding='utf-8').splitlines() + ['[[package]]']:
        line = line.strip()
        if line == '[[package]]':
            if cur.get('source', '').startswith('"registry+'):
                out.append((cur['name'].strip('"'), cur['version'].strip('"')))
            cur = {}
        elif ' = ' in line:
            k, v = line.split(' = ', 1)
            cur[k] = v
    return out


def accepted(digest, auto):
    """Vrai si l'utilisateur accepte cette liste de bibliothèques (déjà acceptée pour ce verrou, `--oui`, ou « o » à la question)."""
    if ACCEPTED.is_file() and ACCEPTED.read_text(encoding='utf-8').strip() == digest:
        return True
    say('Cargo va télécharger ces bibliothèques (crates.io), aux versions exactes du fichier py/Cargo.lock :')
    for name, version in packages():
        say(f'  · {name} {version}')
    if auto:
        say('Accepté d’avance (--oui).')
    else:
        try:
            answer = input('Compiler avec ces bibliothèques ? [o/N] ').strip().lower()
        except EOFError:
            answer = ''
        if answer not in ('o', 'oui', 'y', 'yes'):
            say('Rien n’est compilé. Le moteur continue en Python.')
            return False
    ACCEPTED.parent.mkdir(parents=True, exist_ok=True)
    ACCEPTED.write_text(digest + '\n', encoding='utf-8')
    return True


def build_env(exe):
    """L'environnement de cargo : le Python du lanceur pour PyO3, les chemins du poste réécrits dans le module et ses symboles retirés (en plus des
    options que l'utilisateur a déjà posées). Les options passent par CARGO_ENCODED_RUSTFLAGS (séparées par 0x1F) : un chemin avec une espace reste
    une seule option. Poser CARGO_ENCODED_RUSTFLAGS fait ignorer à cargo les rustflags de [build] du config.toml de l'utilisateur (seules les options
    reprises ici de son environnement valent)."""
    env = dict(os.environ, PYO3_PYTHON=sys.executable)      # le Python qui lance ce script : celui du lanceur (même recherche)
    old = env.pop('CARGO_ENCODED_RUSTFLAGS', None)
    flags = old.split('\x1f') if old else env.get('RUSTFLAGS', '').split()
    env.pop('RUSTFLAGS', None)
    home = Path.home()
    cargo_home = Path(env.get('CARGO_HOME') or home / '.cargo')
    # la dernière réécriture qui convient l'emporte : du plus large (le dossier de l'utilisateur) au plus précis (la suite)
    for folder, alias in ((home, 'home'), (cargo_home, 'cargo'), (HERE.parent.parent, 'suite')):
        flags.append(f'--remap-path-prefix={folder}={alias}')
    flags.append('-Cstrip=symbols')      # (sous Windows, le module ne nomme son fichier de symboles que par son nom, sans dossier : rien à ajouter)
    env['CARGO_ENCODED_RUSTFLAGS'] = '\x1f'.join(f for f in flags if f)
    return env


def version_of(exe):
    """La première ligne de `exe -V` (rustc ou cargo), bornée ; « inconnue » si elle ne vient pas."""
    try:
        r = subprocess.run([exe, '-V'], capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        line = r.stdout.decode('utf-8', 'replace').strip().splitlines()[0][:120]
        return line if r.returncode == 0 and line else 'inconnue'
    except (OSError, IndexError, subprocess.SubprocessError):
        return 'inconnue'


def workstation_values():
    """Les valeurs de ce poste que le module ne doit pas porter, calculées à l'appel, jamais écrites ni dites : {'home' : le dossier de
    l'utilisateur, 'account' : le nom du compte, 'suite' : le dossier de la suite} ; une valeur introuvable est omise."""
    out = {}
    try:
        out['home'] = str(Path.home())
    except (RuntimeError, KeyError, OSError):
        pass
    try:
        out['account'] = getpass.getuser()
    except (ImportError, KeyError, OSError):
        pass
    out['suite'] = str(HERE.parent.parent)
    return out


ACCOUNT_BARE = 5      # un nom de compte d'au moins 5 signes est cherché seul ; plus court, seulement entre deux séparateurs (ses lettres sont partout)


def leaks(data, values=None):
    """Les sortes de valeurs de ce poste (clés de workstation_values, ou de `values` donné par un cas) trouvées dans les octets `data` du module, triées :
    chaque valeur cherchée sans casse, en UTF-8 et en UTF-16LE, avec ses séparateurs \\ et / (les deux formes) ; un nom de compte de moins de
    ACCOUNT_BARE signes, seulement entre deux séparateurs de la même sorte (\\nom\\ ou /nom/). [] si aucune. Les valeurs ne sont jamais rendues ni
    écrites."""
    values = workstation_values() if values is None else values
    hay = data.lower()
    found = []
    for kind, value in values.items():
        if not isinstance(value, str) or not value.strip('\\/'):
            continue
        if kind == 'account' and len(value) < ACCOUNT_BARE:
            value = '/' + value.strip('\\/') + '/'      # ses deux formes, /nom/ et \\nom\\, juste en dessous
        forms = {f for v in (value, value.lower(), value.upper()) for f in (v.replace('\\', '/'), v.replace('/', '\\'))}
        if any(f.encode(enc, 'surrogatepass').lower() in hay for f in forms for enc in ('utf-8', 'utf-16-le')):
            found.append(kind)
    return sorted(found)


def write_record(rust_core, exe, digest):
    """Le relevé local du module compilé (rust_core.local_record), écrit par un fichier temporaire puis os.replace : jamais à moitié écrit. `digest` :
    l'empreinte SHA-256 des octets que l'enfant a essayés (calculée avant rust_core.trial), jamais une relecture du module."""
    rustc = str(Path(exe).with_name('rustc' + Path(exe).suffix))
    record = dict(source='local', provenance='poste', sha256=digest, sources_sha256=rust_core.sources_digest(),
                  rustc=version_of(rustc), cargo=version_of(exe), date=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    path = rust_core.local_record()
    path.parent.mkdir(parents=True, exist_ok=True)
    # le dossier s'ignore lui-même, quoi que dise le .gitignore du dépôt des données (un dépôt d'avant tools/data_template, ou qui ne l'ignore pas)
    _write_whole(path.parent / '.gitignore', '*\n')
    _write_whole(path, json.dumps(record, indent=1) + '\n')
    return record


def _write_whole(path, text):
    """`text` écrit dans `path` par un fichier temporaire voisin puis os.replace : jamais à moitié écrit ; le temporaire retiré sur une erreur."""
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix='.' + path.stem.lstrip('.') + '-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main(argv):
    exe = cargo()
    if exe is None:
        say('Rust n’est pas installé sur ce poste : les calculs de route se feront en Python.')
        say('Rust est introuvable : ce script ne l’installe pas.')
        say('Installez-le avec rustup (https://rustup.rs, la chaîne « stable »), puis relancez ce script.')
        if os.name == 'nt':
            say('Sous Windows, rustup demande aussi les outils de compilation C++ de Microsoft (Build Tools for Visual Studio) : il le dit à l’installation.')
        say('Sans compilation, le moteur reste en Python : rien ne manque.')
        return 1
    if launcher_running():
        say('Un lanceur est en marche : arrêtez le lanceur, puis relancez ce script.')
        return 1
    digest = hashlib.sha256(LOCK.read_bytes()).hexdigest()
    if not accepted(digest, '--oui' in argv):
        return 1
    env = build_env(exe)
    say(f'Compilation du cœur Rust (cargo build --release --locked, Python {sys.version.split()[0]})…')
    code = subprocess.call([exe, 'build', '--release', '--locked'], cwd=str(CRATE), env=env)
    if code != 0:
        say('La compilation a échoué (voir ci-dessus). Le moteur continue en Python.')
        return code
    sys.path.insert(0, str(HERE.parent))
    from route_engine import rust_core
    try:      # compiler, c'est choisir le cœur Rust (l'ergonome, 19/12) : un « python » choisi avant est retiré
        rust_core.CHOICE.unlink()
    except OSError:      # absent, ou autre chose qu'un fichier : le module compilé sert quand même tant que ce n'est pas le mot « python »
        pass
    data = rust_core.module_bytes(rust_core.CHEMIN)
    if data is None:
        say('Le module compilé est introuvable ou trop gros : le moteur continue en Python.')
        return 1
    if leaks(data):      # le module porte un chemin ou le nom du compte de ce poste : pas de relevé (les valeurs ne sont jamais dites)
        say('Le module compilé contient un chemin ou le nom du compte de ce poste : aucun relevé n’est écrit, le moteur continue en Python.')
        return 1
    digest = hashlib.sha256(data).hexdigest()      # les octets que l'enfant va essayer : le relevé porte cette empreinte, jamais une relecture
    copy, refused = rust_core.trial(rust_core.CHEMIN, digest)      # le premier chargement, dans un sous-processus borné
    if refused:
        say('Le module est compilé mais son premier chargement est refusé (' + refused[0] + ') : le moteur continue en Python.')
        return 1
    write_record(rust_core, exe, digest)      # SEULEMENT après la compilation réussie et le premier chargement accepté
    rust_core._state.update(module=False, cause=None, source=None, provenance=None)
    if rust_core.active() is None:
        say('Le module est compilé mais ne sert pas : ' + str(rust_core.status()['cause']))
        return 1
    say('Le cœur Rust est prêt : le moteur s’en servira pour les routes de rechange au prochain démarrage du lanceur.')
    say('Pour revenir au moteur Python seul : tools/route_core/choisir_moteur python (puis « rust » pour y revenir, sans recompiler).')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
