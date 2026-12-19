"""Le TÉLÉCHARGEMENT borné du paquet Windows « tout en un » (data.11, lot 3) : les fichiers du verrou, après le oui, vérifiés AVANT d'être posés.

C'est le seul module de la chaîne qui ouvre le réseau, et il ne le fait que sur le oui GARDÉ pour l'empreinte du verrou (pkg_plan.kept) : relu ici, jamais passé en booléen par l'appelant. Il n'est appelé par rien au
démarrage (lot 3 : du travail non branché) et AUCUN cas ne touche le réseau : l'ouvreur est un paramètre (`opener`), les cas lui donnent de faux fichiers et rendent socket impossible. Conditions de Sécurisation
(19/12/2026) : P4 (pas d'octet avant le oui), P5 (le téléchargement).

  · https seulement, vers l'hôte EXACT de l'adresse du verrou, JAMAIS de redirection (même vers le même hôte : un fichier qui bouge n'est pas le fichier du verrou) ; aucun proxy lu de l'environnement ;
  · un délai TOTAL (MAX_SECONDS) et un délai par lecture ; la taille lue ne dépasse jamais celle du verrou : arrêt DÈS le dépassement ; un Content-Length qui dit autre chose est refusé ;
  · le sha256 est calculé en lisant, et vérifié AVANT que le fichier soit posé à son emplacement : il va d'abord dans un dossier temporaire créé pour l'occasion (mkdtemp), vidé même sur erreur, puis renommé ;
  · la place disque est vérifiée avant le premier octet (le double du total du verrou, plus une marge) ; le plafond global est celui du verrou (pkg_lock.MAX_TOTAL), déjà vérifié à l'analyse ;
  · un refus est un code FERMÉ (REASONS) ; rien de ce que dit le serveur n'est repris dans un message."""
import hashlib
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pkg_lock  # noqa: E402
import pkg_plan  # noqa: E402

MAX_SECONDS = 1800          # un délai TOTAL pour toute la fabrication des téléchargements
READ_TIMEOUT = 30           # un délai par lecture, en secondes
CHUNK = 64 * 1024
MARGIN = 100 * 1024 ** 2    # la marge de place disque en plus du double du total
REASONS = {
    'consent': 'pas de accord garde pour l\u2019empreinte de ce verrou',
    'url': 'adresse hors du motif du verrou',
    'disk': 'place disque insuffisante',
    'status': 'le serveur ne repond pas par un fichier',
    'redirect': 'redirection refusee',
    'size': 'taille differente de celle du verrou',
    'sha256': 'empreinte differente de celle du verrou',
    'timeout': 'delai depasse',
    'io': 'ecriture ou lecture impossible',
}
_URL = re.compile(r'https://(www\.python\.org|files\.pythonhosted\.org)/[A-Za-z0-9_./+-]{1,400}')


class FetchRefused(RuntimeError):
    """Un téléchargement refusé : un code FERMÉ (REASONS), jamais un texte du serveur."""

    def __init__(self, code):
        self.code = code if code in REASONS else 'io'
        RuntimeError.__init__(self, f'telechargement refuse : {self.code}')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Aucune redirection, vers aucun hôte, même le même : un fichier qui bouge n'est pas le fichier du verrou (urllib lève alors une erreur de code 3xx)."""

    def redirect_request(self, *a, **k):
        return None


def default_opener(url, timeout=READ_TIMEOUT):
    """L'ouvreur de production : https, SANS proxy lu de l'environnement (ProxyHandler({})), et qui REFUSE toute redirection. Jamais appelé par un cas."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(), NoRedirect())
    return opener.open(urllib.request.Request(url, headers={'User-Agent': 'xplane-web-suite-package'}), timeout=timeout)


def _status(resp):
    return getattr(resp, 'status', None) or (resp.getcode() if hasattr(resp, 'getcode') else None)


def fetch_one(item, temp, *, opener, deadline, clock):
    """Un fichier du plan, dans le dossier temporaire `temp` : { path, size, sha256 } ou FetchRefused. Rien n'est posé ailleurs."""
    if not _URL.fullmatch(item['url']):
        raise FetchRefused('url')
    part = os.path.join(temp, 'download.part')
    digest, count = hashlib.sha256(), 0
    try:
        resp = opener(item['url'], READ_TIMEOUT)
    except FetchRefused:
        raise
    except Exception as exc:
        raise FetchRefused('redirect' if getattr(exc, 'code', None) in (301, 302, 303, 307, 308) else 'status') from None
    try:
        code = _status(resp)
        if code in (301, 302, 303, 307, 308):
            raise FetchRefused('redirect')
        if code != 200:
            raise FetchRefused('status')
        declared = None
        try:
            declared = resp.headers.get('Content-Length') if getattr(resp, 'headers', None) is not None else None
        except Exception:
            declared = None
        if declared is not None and str(declared).strip() != str(item['size']):
            raise FetchRefused('size')
        reader = getattr(resp, 'read1', None) or resp.read
        try:
            with open(part, 'wb') as out:
                while True:
                    if clock() > deadline:
                        raise FetchRefused('timeout')
                    chunk = reader(min(CHUNK, item['size'] - count + 1))      # N2 : read1 rend après UN recv, l'horloge est donc regardée à chaque lecture du réseau (read(n) boucle jusqu'à n octets)
                    if not chunk:
                        break
                    count += len(chunk)
                    if count > item['size']:
                        raise FetchRefused('size')      # arrêt DÈS le dépassement : le reste n'est jamais lu
                    digest.update(chunk)
                    out.write(chunk)
        except OSError:
            raise FetchRefused('io') from None
    finally:
        try:
            resp.close()
        except Exception:
            pass
    if count != item['size']:
        raise FetchRefused('size')
    if item['sha256'] is not None and digest.hexdigest() != item['sha256']:      # None : « Refaire le verrou » (Python : aucune autre source) calcule l'empreinte ICI et la rend
        raise FetchRefused('sha256')
    return {'path': part, 'size': count, 'sha256': digest.hexdigest()}


def fetch_all(lock, workdir, consent_dir=None, *, opener=default_opener, clock=time.monotonic, out=None):
    """Télécharge les fichiers du plan dans `workdir` (un dossier du pilote, voisin du paquet en fabrication) ; { nom: chemin } des fichiers VÉRIFIÉS, posés dans workdir/files/ ; FetchRefused au premier écart, et ALORS
    rien n'est posé. Le oui est RELU : l'empreinte gardée doit être celle de CE verrou."""
    if pkg_plan.kept(consent_dir) != lock['fingerprint']:
        raise FetchRefused('consent')
    plan = pkg_plan.plan(lock)
    os.makedirs(workdir, exist_ok=True)
    try:
        free = shutil.disk_usage(workdir).free
    except OSError:
        raise FetchRefused('io') from None
    if free < 2 * plan['total'] + MARGIN:
        raise FetchRefused('disk')
    deadline = clock() + MAX_SECONDS
    final = os.path.join(workdir, 'files')
    temp = tempfile.mkdtemp(prefix='suite-pkg-', dir=workdir)      # créé pour l'occasion, vidé même sur erreur
    done = {}
    try:
        for item in plan['items']:
            if out:
                out(item['file'])
            done[item['name']] = (item, fetch_one(item, temp, opener=opener, deadline=deadline, clock=clock))
            stage = os.path.join(temp, 'ok-' + item['file'])
            os.replace(done[item['name']][1]['path'], stage)
            done[item['name']][1]['path'] = stage
        stage_dir = final + '.tmp'      # tout est posé D'UN COUP : un dossier voisin renommé, jamais des fichiers un à un dans files/
        shutil.rmtree(stage_dir, ignore_errors=True)
        os.makedirs(stage_dir)
        result = {}
        for name, (item, got) in done.items():
            os.replace(got['path'], os.path.join(stage_dir, item['file']))
            result[name] = os.path.join(final, item['file'])
        shutil.rmtree(final, ignore_errors=True)
        os.replace(stage_dir, final)
        return result
    except OSError:
        raise FetchRefused('io') from None
    finally:
        shutil.rmtree(temp, ignore_errors=True)
        shutil.rmtree(final + '.tmp', ignore_errors=True)
