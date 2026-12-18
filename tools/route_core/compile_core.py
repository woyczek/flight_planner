"""Compile le cœur Rust du moteur de route (le module route_core_native) sur CE poste, pour les développeurs.

À lancer à la main (tools/route_core/compiler_coeur.sh ou .cmd), jamais par le lanceur ni par une page. Le module se pose à sa place
fixe (tools/route_core/py/target/release/) ; au prochain démarrage du lanceur, le moteur s'en sert pour les routes de rechange
(tools/route_engine/rust_core.py, la seule bascule). Sans lui, Python fait tout : rien n'est obligatoire.

Bornes, toutes avant de compiler :
  · Rust n'est pas installé par ce script : s'il manque, il dit comment l'installer, puis s'arrête ;
  · un lanceur en marche (une réponse sur 127.0.0.1:8000 ou 8001, ou le module en service) : refus, « arrêtez le lanceur, puis relancez ce
    script » ; aucun lanceur n'est jamais arrêté ici ;
  · les bibliothèques que cargo va télécharger (py/Cargo.lock) sont listées, et la compilation attend le « oui » de l'utilisateur ; ce oui est
    gardé pour CE fichier de verrou (target/deps-accepted : son empreinte), une liste changée est redemandée. `--oui` le donne d'avance ;
  · cargo compile les versions du verrou exactement (--locked).
Bibliothèque standard seulement.
"""
import hashlib
import os
import shutil
import socket
import subprocess
import sys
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


def main(argv):
    exe = cargo()
    if exe is None:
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
    env = dict(os.environ, PYO3_PYTHON=sys.executable)      # le Python qui lance ce script : celui du lanceur (même recherche)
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
    if rust_core.active() is None:
        say('Le module est compilé mais ne sert pas : ' + str(rust_core.status()['cause']))
        return 1
    say('Le cœur Rust est prêt : le moteur s’en servira pour les routes de rechange au prochain démarrage du lanceur.')
    say('Pour revenir au moteur Python seul : tools/route_core/choisir_moteur python (puis « rust » pour y revenir, sans recompiler).')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
