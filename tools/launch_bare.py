"""Installation « nue » du lanceur d'essai : un premier démarrage, sans aucune donnée, sans cookie, sans réglage.

    python tools/launch_bare.py                  # un dossier jetable neuf, un lanceur d'essai dessus, un navigateur neuf
    python tools/launch_bare.py --no-browser     # sans le navigateur : seule l'adresse est dite
    python tools/launch_bare.py --port 8120      # un port donné (refusé s'il est pris, jamais 8000 ni 8001)
    python tools/launch_bare.py --clean          # retire les dossiers jetables que cet outil a créés (jamais sans cette option)
    python tools/launch_bare.py --net HÔTE       # ouvre CET hôte exact au lanceur d'essai (répétable) ; l'utilisateur seul, à la main
    python tools/launch_bare.py --net-tables     # ouvre les hôtes des tables fermées du lanceur (liste affichée en entier avant le « oui »)

À chaque appel, UN dossier neuf `defa-nu-AAAAMMJJ-HHMMSS` dans le dossier temporaire, avec trois sous-dossiers :
  data/       les données : VIDES ; servi sous /data/ par le lanceur (`--data`), qui n'y trouve rien : premier démarrage ;
  profil/     le faux profil de l'essai (`--profile`) : Téléchargements, Documents, AppData sont pris SOUS ce dossier ;
  navigateur/ le profil jetable du navigateur (`--user-data-dir`) : ni cookie, ni stockage, ni session.
Le lanceur est celui d'essai (`--no-sim` : réseau coupé comme tout lanceur d'essai, aucun hôte ouvert de plus), sauf `--net` et
`--net-tables`, que L'UTILISATEUR SEUL passe, à la main : l'outil refuse sans vrai terminal (entrée et sortie), dit la liste complète
des hôtes, et attend « oui » tapé ; le lanceur redit lui-même « Réseau OUVERT pour cette étape seulement ». Sous `--data`, le lanceur ne
lance NI le gardien du synoptique monde NI `ensure_data` : l'installation nue ne montre pas le départ automatique du synoptique.

Ce que l'outil ne fait JAMAIS : supprimer, vider ou renommer quoi que ce soit hors de `--clean` ; toucher au data/ de la suite, à
.defa_instance de la racine, au lanceur du poste (ports 8000 et 8001) ; reprendre un lanceur déjà en marche. Port : le premier libre de
8101 à 8199 ; un port pris est refusé net. `--clean` ne retire QUE les dossiers qu'il a créés : nom exact, fichier témoin posé par lui,
dossier directement sous le dossier temporaire, lien ou point de jonction jamais suivi (un dossier qui en contient un est laissé).
Outil d'essai : il n'est dans aucun paquet livré (tools/publish_dist.py n'en nomme que ce que le lanceur appelle). Bibliothèque standard seulement."""
import argparse
import datetime
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PORTS = range(8101, 8200)
REFUSED = (8000, 8001)          # le lanceur du poste et celui d'essai de l'auteur : jamais dessus
NAME = re.compile(r'defa-nu-\d{8}-\d{6}(-\d+)?')
WITNESS = '.defa-nu-temoin'
SIGNATURE = 'defa-launch-bare v1'
PAGE = 'frame/'
# Les tables fermées d'hôtes du lanceur que `--net-tables` ouvre : (module, constante). Une table de plus = une ligne ici ; jamais un hôte écrit à la main.
TABLES = (('launch', 'NET_HOSTS'), ('chart_cache', 'HOSTS'), ('proc_sia', 'SIA_HOSTS'), ('vatspy', 'HOSTS'))


def say(msg=''):
    print(msg, flush=True)


def linked(path):
    """Vrai pour un lien symbolique ou un point de jonction (jamais suivi)."""
    try:
        st = os.lstat(path)
    except OSError:
        return True
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0))


def free(port):
    """Vrai si le port est libre sur 127.0.0.1."""
    with socket.socket() as s:
        try:
            s.bind(('127.0.0.1', port))
            return True
        except OSError:
            return False


def pick_port(asked):
    """Le port de l'essai : celui demandé s'il est libre, sinon le premier libre de PORTS ; None s'il n'y en a pas (jamais 8000 ni 8001)."""
    if asked:
        return asked if asked not in REFUSED and 1024 <= asked < 65536 and free(asked) else None
    return next((p for p in PORTS if free(p)), None)


def own(base):
    """Les dossiers jetables de cet outil sous `base` : nom exact, vrais dossiers (pas des liens), fichier témoin à la signature."""
    out = []
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return out
    for n in names:
        p = os.path.join(base, n)
        if not NAME.fullmatch(n) or linked(p) or not os.path.isdir(p):
            continue
        try:
            with open(os.path.join(p, WITNESS), encoding='utf-8') as f:
                if f.read(200).split('\n')[0] != SIGNATURE:
                    continue
        except OSError:
            continue
        out.append(p)
    return out


def tree(path):
    """(octets, nombre de liens) du dossier, sans suivre aucun lien."""
    size = links = 0
    for d, dirs, files in os.walk(path, followlinks=False):
        for n in list(dirs):
            if linked(os.path.join(d, n)):
                links += 1
                dirs.remove(n)
        for n in files:
            q = os.path.join(d, n)
            if linked(q):
                links += 1
                continue
            try:
                size += os.lstat(q).st_size
            except OSError:
                pass
    return size, links


def tables():
    """Les tables fermées d'hôtes du lanceur (TABLES) : { « module.CONSTANTE » : [hôtes triés] }, lues dans les modules au moment de l'appel."""
    import importlib
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    return {f'{mod}.{name}': sorted(str(h) for h in getattr(importlib.import_module(mod), name)) for mod, name in TABLES}


def table_hosts():
    """Tous les hôtes de ces tables, triés, sans doublon."""
    return sorted({h for hosts in tables().values() for h in hosts})


def groups(manual, from_tables):
    """Les hôtes à ouvrir rangés par origine, pour le « oui » : une ligne de titre par groupe (la table, ou « --net »), les hôtes
    de ce groupe sur au plus sept lignes de 76 caractères ; un hôte déjà dit dans un groupe plus haut n'est pas redit."""
    out, seen = [], set()
    for title, hosts in ([(t, h) for t, h in tables().items()] if from_tables else []) + [('--net (à la main)', sorted(manual))]:
        hosts = [h for h in hosts if h not in seen]
        seen.update(hosts)
        if not hosts:
            continue
        lines, cur = [], ''
        for h in hosts:
            if cur and len(cur) + len(h) + 2 > 76 and len(lines) < 6:
                lines.append(cur)
                cur = ''
            cur = f'{cur}, {h}' if cur else h
        out += [f'  {title} :'] + [f'    {x}' for x in lines + [cur]]
    return out


def human(n):
    return f'{n / 1048576:.0f} Mo' if n >= 1048576 else f'{n / 1024:.0f} ko'


def report(base):
    """Une ligne : combien de dossiers d'essais précédents et leur taille."""
    found = own(base)
    if not found:
        return 'Dossiers d’essais précédents : aucun.'
    return f'Dossiers d’essais précédents : {len(found)}, {human(sum(tree(p)[0] for p in found))} dans {base} (retrait : --clean).'


def clean(base):
    """--clean : retire les dossiers créés par cet outil ; rend le nombre de dossiers laissés (lien dedans, retrait refusé)."""
    left = 0
    for p in own(base):
        if tree(p)[1]:
            say(f'  Laissé (il contient un lien) : {p}')
            left += 1
            continue
        try:
            shutil.rmtree(p)
            say(f'  Retiré : {p}')
        except OSError as e:
            say(f'  Laissé (pas retiré : {str(e)[:80]}) : {p}')
            left += 1
    return left


def make(base):
    """Le dossier jetable neuf (jamais un dossier existant) avec data/, profil/, navigateur/ et son fichier témoin."""
    stamp = datetime.datetime.now().strftime('defa-nu-%Y%m%d-%H%M%S')
    for k in range(100):
        root = os.path.join(base, stamp if not k else f'{stamp}-{k}')
        try:
            os.mkdir(root)
            break
        except FileExistsError:
            continue
    else:
        raise OSError('plus de nom libre')
    for d in ('data', 'profil', 'navigateur'):
        os.mkdir(os.path.join(root, d))
    with open(os.path.join(root, WITNESS), 'w', encoding='utf-8', newline='\n') as f:
        f.write(SIGNATURE + '\n' + os.path.basename(root) + '\n')
    return root


def browser():
    """Chrome ou Edge du poste (chemins connus, puis le PATH) ; '' si aucun."""
    env = os.environ.get
    known = [os.path.join(env(v) or '', *rest) for v, rest in (
        ('PROGRAMFILES', ('Google', 'Chrome', 'Application', 'chrome.exe')), ('PROGRAMFILES(X86)', ('Google', 'Chrome', 'Application', 'chrome.exe')),
        ('LOCALAPPDATA', ('Google', 'Chrome', 'Application', 'chrome.exe')), ('PROGRAMFILES(X86)', ('Microsoft', 'Edge', 'Application', 'msedge.exe')),
        ('PROGRAMFILES', ('Microsoft', 'Edge', 'Application', 'msedge.exe')))]
    known += ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge']
    for p in known:
        if p and os.path.isfile(p):
            return p
    return next((w for w in map(shutil.which, ('google-chrome', 'chrome', 'chromium', 'chromium-browser', 'microsoft-edge', 'msedge')) if w), '')


def wait_served(log, port, child, seconds=60):
    """Attend que CE lanceur dise « Suite servie sur … :port/ » (son journal) et répond ; False s'il s'arrête ou ne vient pas."""
    end = time.time() + seconds
    while time.time() < end and child.poll() is None:
        try:
            with open(log, encoding='utf-8', errors='replace') as f:
                said = f'http://127.0.0.1:{port}/' in f.read()
            if said:
                with socket.create_connection(('127.0.0.1', port), timeout=1):
                    return True
        except OSError:
            pass
        time.sleep(0.3)
    return False


def main():
    ap = argparse.ArgumentParser(description='Installation « nue » du lanceur d’essai : données vides, profil de navigateur jetable.')
    ap.add_argument('--port', type=int, default=0, help='port de l’essai (défaut : le premier libre de 8101 à 8199 ; refusé s’il est pris ; jamais 8000 ni 8001)')
    ap.add_argument('--no-browser', action='store_true', help='ne pas ouvrir le navigateur : l’adresse est dite')
    ap.add_argument('--net', action='append', default=[], metavar='HÔTE', help='ouvre cet hôte exact au lanceur d’essai (répétable) ; l’utilisateur seul, à la main : refusé sans terminal')
    ap.add_argument('--net-tables', action='store_true', help='ouvre les hôtes des tables fermées du lanceur (liste dite en entier avant le « oui ») ; l’utilisateur seul, à la main')
    ap.add_argument('--clean', action='store_true', help='retire les dossiers jetables créés par cet outil, puis s’arrête (jamais sans cette option)')
    a = ap.parse_args()
    base = os.path.realpath(tempfile.gettempdir())
    if a.clean:
        left = clean(base)
        say(report(base))
        return 1 if left else 0
    say(report(base))
    hosts = sorted(set(a.net) | set(table_hosts() if a.net_tables else ()))
    if hosts:
        sys.path.insert(0, HERE)
        import net_guard
        try:
            hosts = sorted(net_guard.hosts_of(hosts))
        except ValueError as e:
            say(f'Hôte refusé : {e}')
            return 2
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            say('Réseau à ouvrir : refusé sans terminal. Cette option est celle de l’utilisateur, passée à la main dans une fenêtre de commande.')
            return 2
        say('Hôtes à ouvrir au lanceur d’essai (et à eux seuls ; ' + str(len(hosts)) + ' hôtes) :')
        for line in groups(a.net, a.net_tables):
            say(line)
        if input('Taper « oui » pour les ouvrir : ').strip().lower() != 'oui':
            say('Non confirmé : rien n’est lancé.')
            return 2
    port = pick_port(a.port)
    if port is None:
        say(f'Port {a.port} refusé (pris, hors limites, ou celui du lanceur du poste).' if a.port else 'Aucun port libre entre 8101 et 8199.')
        return 2
    try:
        root = make(base)
    except OSError as e:
        say(f'Dossier jetable non créé : {str(e)[:100]}')
        return 2
    log = os.path.join(root, 'lanceur.log')
    cmd = [sys.executable, os.path.join(HERE, 'launch.py'), '--port', str(port), '--no-browser', '--no-sim',
           '--data', os.path.join(root, 'data'), '--profile', os.path.join(root, 'profil')]
    for h in hosts:
        cmd += ['--net', h]
    with open(log, 'wb') as out:
        child = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=os.path.dirname(HERE),
                                 env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    try:
        if not wait_served(log, port, child):
            say(f'Le lanceur d’essai n’a pas démarré sur le port {port} (journal : {log}).')
            return 1
        url = f'http://127.0.0.1:{port}/{PAGE}'
        say(f'Installation nue : {url}')
        say(f'Lanceur d’essai : processus {child.pid} (arrêté avec cet outil).')
        say(f'Dossiers jetables (rien n’est supprimé) : {root}  (données, profil, navigateur ; retrait : --clean)')
        if not a.no_browser:
            exe = browser()
            if exe:
                subprocess.Popen([exe, f'--user-data-dir={os.path.join(root, "navigateur")}', '--no-first-run', '--no-default-browser-check', '--new-window', url],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                say('Aucun Chrome ni Edge trouvé : ouvrir l’adresse ci-dessus dans un navigateur à profil neuf.')
        say('Limite : sous --data, le lanceur ne lance ni le gardien du synoptique monde ni la mise à jour des données (jamais sur une copie d’essai).')
        say('Laissez cette fenêtre ouverte pendant l’essai. Pour arrêter le lanceur d’essai : Ctrl+C.')
        child.wait()
    except KeyboardInterrupt:
        say('Arrêt.')
    finally:
        if child.poll() is None:        # le lanceur d'essai que CET appel a lancé, et lui seul
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
    return 0


if __name__ == '__main__':
    sys.exit(main())
