"""« REFAIRE LE VERROU » du paquet Windows « tout en un » (data.11, lot 3b) : le mode RÉSERVÉ à celui qui prépare la release (Sécurisation P3, P4).

Il écrit un verrou CANDIDAT et un DIFF lisible ; il ne touche NI tools/python_package.lock, NI git, NI le réseau en dehors de ce qui est dit à l'écran et accepté. Il n'est lancé QUE par la personne qui prépare la
release, à son geste, dans un terminal : AUCUN agent ne le lance, même pour voir (entrée non interactive = refus avant le premier octet, aucun drapeau ni variable ne le contourne).

  · DEUX questions o/N, NON par défaut, chacune AVANT le réseau qu'elle autorise : (1) AVANT toute requête, même de métadonnées (P4) : la liste exacte des petites requêtes (une lecture JSON par paquet sur pypi.org,
    la taille annoncée du Python sur python.org) ; (2) APRÈS ces lectures et AVANT le moindre fichier : le PLAN, chaque fichier avec son adresse exacte, sa version, sa taille annoncée, sa date de publication et le sha256
    annoncé par PyPI, le total ;
  · la liste voulue est un fichier de CELUI QUI PRÉPARE (versions exactes, planchers, ce que chaque roue embarque), jamais une « dernière version » résolue par un outil ;
  · pour chaque roue : le fichier est téléchargé, son sha256 est calculé ICI et comparé au digest du JSON de PyPI (deux sources) ; une version retirée (yanked) est refusée ; une version publiée depuis moins de 7 jours
    est refusée ; la roue est jugée comme au démarrage (pkg_wheel) ; ce qu'elle DÉCLARE (dépendances, licence) devient la ligne du verrou, puis le verrou est relu par l'analyseur strict et refait la preuve roue par roue ;
  · pour Python : sha256 calculé ici (python.org n'en annonce pas), Authenticode de python.exe, pythonw.exe et python3NN.dll, signataire Python Software Foundation (PowerShell, Windows seulement) ; la signature
    sigstore / GPG de python.org n'est PAS vérifiée par cette version, et l'écran le dit ;
  · chaque refus dit sa CAUSE et ce que peut faire celui qui prépare la release : jamais un « refusé » seul.

Bibliothèque standard seulement. Aucun cas ne touche le réseau : l'ouvreur, l'horloge et le vérificateur de signature sont des paramètres."""
import argparse
import datetime
import difflib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pkg_fetch  # noqa: E402
import pkg_lock  # noqa: E402
import pkg_plan  # noqa: E402
import pkg_wheel  # noqa: E402

HOSTS = ('pypi.org', 'files.pythonhosted.org', 'www.python.org')
MIN_AGE_DAYS = 7
SEVEN_DAYS = ('7 jours : convention de Sécurisation, pas une mesure — une version piégée d’un paquet de PyPI est en règle générale repérée et retirée en quelques heures à quelques jours, '
              'donc attendre 7 jours avant de figer une version laisse une marge large sans retarder un correctif de plus d’une semaine ; cela ne couvre pas un piège resté inaperçu plus longtemps, '
              'et ne remplace ni le refus d’une version retirée (« yanked ») ni la double source de sha256.')      # le texte de Sécurisation, COPIÉ TEL QUEL à côté du nombre
MAX_JSON = 4 * 1024 ** 2
MAX_WISH = 8192
OUT = os.path.join(pkg_plan.DIR, 'relock')       # <suite>/.launcher/relock/ : jamais le dépôt
LANGS = pkg_plan.LANGS
SIGNED = ('python.exe', 'pythonw.exe')       # + python3NN.dll
REASONS = ('wish', 'noninteractive', 'declined', 'json', 'status', 'yanked', 'fresh', 'tag', 'digest', 'size', 'wheel', 'lock', 'python', 'signature', 'fetch', 'io')
_VERSION_OF_NAME = re.compile(r'[0-9]+(?:\.[0-9]+)*')
_TIME = re.compile(r'(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.\d{1,6})?(?:Z|\+00:00)')
_SHA = re.compile(r'[0-9a-f]{64}')
_FILE = re.compile(r'[A-Za-z0-9_.+-]{1,200}')
M = {      # [fr, en, de, es]
    'title': ('Refaire le verrou du paquet Windows : réservé à celui qui prépare la release. RIEN n’a encore été demandé au réseau.',
              'Remaking the lock of the Windows package: reserved to whoever prepares the release. NOTHING has been asked of the network yet.',
              'Sperrdatei des Windows-Pakets neu erstellen: nur für die Person, die das Release vorbereitet. Dem Netz wurde NOCH NICHTS angefragt.',
              'Rehacer el bloqueo del paquete de Windows: reservado a quien prepara la versión. TODAVÍA no se ha pedido NADA a la red.'),
    'wish': ('Liste voulue ({file}) : Python {py}, {n} paquets, versions exactes de votre choix (rien n’est résolu « à la dernière version »).',
             'Wanted list ({file}): Python {py}, {n} packages, exact versions of your choice (nothing is resolved to a « latest » version).',
             'Gewünschte Liste ({file}): Python {py}, {n} Pakete, genaue Versionen Ihrer Wahl (nichts wird auf eine »neueste« Version aufgelöst).',
             'Lista deseada ({file}): Python {py}, {n} paquetes, versiones exactas de su elección (nada se resuelve a una « última » versión).'),
    'req1': ('Première étape, des lectures PETITES et aucun fichier : une lecture JSON par paquet, la taille annoncée du Python.',
             'First step, SMALL reads and no file: one JSON read per package, the announced size of Python.',
             'Erster Schritt, KLEINE Abfragen und keine Datei: eine JSON-Abfrage je Paket, die angekündigte Größe von Python.',
             'Primer paso, lecturas PEQUEÑAS y ningún archivo: una lectura JSON por paquete, el tamaño anunciado de Python.'),
    'req': ('  requête : {url}', '  request: {url}', '  Anfrage: {url}', '  petición: {url}'),
    'hosts': ('Sites contactés : {hosts}. Aucun proxy lu, aucune redirection suivie.', 'Sites contacted: {hosts}. No proxy read, no redirect followed.',
              'Kontaktierte Seiten: {hosts}. Kein Proxy gelesen, keine Weiterleitung befolgt.', 'Sitios contactados: {hosts}. Ningún proxy leído, ninguna redirección seguida.'),
    'rules': ('Refusés : une version retirée par son éditeur (yanked) ; une version publiée depuis moins de {days} jours.',
              'Refused: a version withdrawn by its publisher (yanked); a version published less than {days} days ago.',
              'Abgelehnt: eine vom Herausgeber zurückgezogene Version (yanked); eine vor weniger als {days} Tagen veröffentlichte Version.',
              'Rechazadas: una versión retirada por su editor (yanked); una versión publicada hace menos de {days} días.'),
    'why7': ('Raison de ce seuil (texte de Sécurisation, en français) :', 'Reason for this threshold (Sécurisation’s text, in French):',
             'Grund für diese Schwelle (Text von Sécurisation, auf Französisch):', 'Motivo de este umbral (texto de Sécurisation, en francés):'),
    'ask1': ('Faire ces lectures ? [o/N] ', 'Make these reads? [y/N] ', 'Diese Abfragen durchführen? [j/N] ', '¿Hacer estas lecturas? [s/N] '),
    'plan': ('PLAN : {n} fichiers, {total}. Rien n’est encore téléchargé.', 'PLAN: {n} files, {total}. Nothing is downloaded yet.',
             'PLAN: {n} Dateien, {total}. Noch nichts heruntergeladen.', 'PLAN: {n} archivos, {total}. Todavía no se ha descargado nada.'),
    'row': ('  {file} — version {version} — {size} — publié le {uploaded} ({age} j) — sha256 annoncé par PyPI {sha}',
            '  {file} — version {version} — {size} — published {uploaded} ({age} d) — sha256 announced by PyPI {sha}',
            '  {file} — Version {version} — {size} — veröffentlicht am {uploaded} ({age} T) — von PyPI angekündigtes sha256 {sha}',
            '  {file} — versión {version} — {size} — publicado el {uploaded} ({age} d) — sha256 anunciado por PyPI {sha}'),
    'rowpy': ('  {file} — {size} — sha256 : calculé ICI seulement (python.org n’en annonce pas)', '  {file} — {size} — sha256: computed HERE only (python.org announces none)',
              '  {file} — {size} — sha256: nur HIER berechnet (python.org kündigt keines an)', '  {file} — {size} — sha256: calculado SOLO AQUÍ (python.org no anuncia ninguno)'),
    'url': ('    adresse : {url}', '    address: {url}', '    Adresse: {url}', '    dirección: {url}'),
    'ask2': ('Télécharger ces fichiers et écrire le verrou candidat ? [o/N] ', 'Download these files and write the candidate lock? [y/N] ',
             'Diese Dateien herunterladen und die Kandidaten-Sperrdatei schreiben? [j/N] ', '¿Descargar estos archivos y escribir el bloqueo candidato? [s/N] '),
    'declined': ('Refusé : rien n’est téléchargé, rien n’est écrit.', 'Declined: nothing is downloaded, nothing is written.', 'Abgelehnt: nichts wird heruntergeladen, nichts geschrieben.',
                 'Rechazado: no se descarga nada, no se escribe nada.'),
    'noninteractive': ('Pas de réponse possible (entrée non interactive) : ce mode ne se lance qu’à votre geste, dans un terminal. Rien n’est demandé au réseau.',
                       'No answer is possible (non-interactive input): this mode is only started by you, in a terminal. Nothing is asked of the network.',
                       'Keine Antwort möglich (nicht interaktive Eingabe): dieser Modus wird nur von Ihnen im Terminal gestartet. Dem Netz wird nichts angefragt.',
                       'No es posible responder (entrada no interactiva): este modo solo lo inicia usted, en un terminal. No se pide nada a la red.'),
    'sigs': ('Signature sigstore / GPG de python.org : NON vérifiée (aucun vérificateur dans cette version). Authenticode : {status}.',
             'python.org sigstore / GPG signature: NOT verified (no verifier in this version). Authenticode: {status}.',
             'sigstore- / GPG-Signatur von python.org: NICHT geprüft (kein Prüfer in dieser Version). Authenticode: {status}.',
             'Firma sigstore / GPG de python.org: NO verificada (ningún verificador en esta versión). Authenticode: {status}.'),
    'done': ('Terminé. Verrou CANDIDAT : {lock}\nDiff à lire : {diff}\nIl n’est pas dans le dépôt : lisez le diff, faites-le relire par Sécurisation, puis copiez le verrou vous-même dans tools/python_package.lock.',
             'Done. CANDIDATE lock: {lock}\nDiff to read: {diff}\nIt is not in the repository: read the diff, have Sécurisation read it, then copy the lock yourself to tools/python_package.lock.',
             'Fertig. KANDIDATEN-Sperrdatei: {lock}\nZu lesende Diff: {diff}\nSie liegt nicht im Repository: Diff lesen, von Sécurisation lesen lassen, dann die Sperrdatei selbst nach tools/python_package.lock kopieren.',
             'Terminado. Bloqueo CANDIDATO: {lock}\nDiff para leer: {diff}\nNo está en el repositorio: lea el diff, pídale a Sécurisation que lo lea y copie usted mismo el bloqueo a tools/python_package.lock.'),
}
FAIL = {      # code → [fr, en, de, es] : la CAUSE puis ce que peut faire celui qui prépare la release ; {name} {version} {detail} : valeurs fermées, jamais un texte du serveur
    'wish': ('La liste voulue est refusée ({detail}). Corrigez le fichier : format, noms de la liste fermée, versions exactes, planchers.',
             'The wanted list is refused ({detail}). Fix the file: format, names of the closed list, exact versions, floors.',
             'Die gewünschte Liste wird abgelehnt ({detail}). Datei korrigieren: Format, Namen der geschlossenen Liste, genaue Versionen, Untergrenzen.',
             'La lista deseada se rechaza ({detail}). Corrija el archivo: formato, nombres de la lista cerrada, versiones exactas, mínimos.'),
    'noninteractive': M['noninteractive'], 'declined': M['declined'],
    'json': ('La réponse de PyPI pour {name} {version} est illisible ou ne correspond pas. Réessayez plus tard ; si cela dure, ne publiez pas ce verrou.',
             'PyPI’s answer for {name} {version} is unreadable or does not match. Try again later; if it persists, do not publish this lock.',
             'Die Antwort von PyPI für {name} {version} ist unlesbar oder passt nicht. Später erneut versuchen; bleibt es so, dieses Lock nicht veröffentlichen.',
             'La respuesta de PyPI para {name} {version} es ilegible o no coincide. Reintente más tarde; si persiste, no publique este bloqueo.'),
    'status': ('Le serveur n’a pas répondu par un fichier pour {name} {version} (indisponible, ou réseau à proxy obligatoire : aucun proxy n’est lu). Réessayez depuis un réseau sans proxy obligatoire.',
               'The server did not answer with a file for {name} {version} (down, or a network that requires a proxy: no proxy is read). Try again from a network with no mandatory proxy.',
               'Der Server antwortete nicht mit einer Datei für {name} {version} (nicht erreichbar oder Netz mit Pflicht-Proxy: es wird kein Proxy gelesen). Aus einem Netz ohne Pflicht-Proxy erneut versuchen.',
               'El servidor no respondió con un archivo para {name} {version} (caído, o red con proxy obligatorio: no se lee ningún proxy). Reintente desde una red sin proxy obligatorio.'),
    'yanked': ('{name} {version} a été retirée par son éditeur (yanked). Choisissez une autre version dans la liste voulue.',
               '{name} {version} was withdrawn by its publisher (yanked). Choose another version in the wanted list.',
               '{name} {version} wurde vom Herausgeber zurückgezogen (yanked). Wählen Sie eine andere Version in der gewünschten Liste.',
               '{name} {version} fue retirada por su editor (yanked). Elija otra versión en la lista deseada.'),
    'fresh': ('{name} {version} est publiée depuis moins de {days} jours. Attendez, ou choisissez la version précédente.',
              '{name} {version} was published less than {days} days ago. Wait, or choose the previous version.',
              '{name} {version} wurde vor weniger als {days} Tagen veröffentlicht. Warten oder die vorherige Version wählen.',
              '{name} {version} se publicó hace menos de {days} días. Espere, o elija la versión anterior.'),
    'tag': ('Aucune roue de {name} {version} n’a une étiquette admise (cp312 win_amd64, abi3, py3-none-win_amd64 ou py3-none-any ; jamais une sdist). Choisissez une autre version, ou faites relire l’ajout d’une étiquette.',
            'No wheel of {name} {version} has an allowed tag (cp312 win_amd64, abi3, py3-none-win_amd64 or py3-none-any; never an sdist). Choose another version, or have the addition of a tag reviewed.',
            'Kein Wheel von {name} {version} hat ein erlaubtes Tag (cp312 win_amd64, abi3, py3-none-win_amd64 oder py3-none-any; nie ein sdist). Andere Version wählen oder das Hinzufügen eines Tags prüfen lassen.',
            'Ninguna rueda de {name} {version} tiene una etiqueta admitida (cp312 win_amd64, abi3, py3-none-win_amd64 o py3-none-any; nunca un sdist). Elija otra versión, o haga revisar la adición de una etiqueta.'),
    'digest': ('Le sha256 calculé ici pour {name} {version} diffère de celui de PyPI. N’utilisez pas ce fichier : refaites plus tard, depuis un autre réseau.',
               'The sha256 computed here for {name} {version} differs from PyPI’s. Do not use this file: try again later, from another network.',
               'Das hier berechnete sha256 für {name} {version} weicht von dem von PyPI ab. Diese Datei nicht verwenden: später aus einem anderen Netz erneut versuchen.',
               'El sha256 calculado aquí para {name} {version} difiere del de PyPI. No use este archivo: reintente más tarde, desde otra red.'),
    'size': ('La taille de {name} {version} est hors bornes ou n’est pas celle annoncée. Choisissez une autre version ou faites relire les bornes.',
             'The size of {name} {version} is out of bounds or is not the announced one. Choose another version or have the bounds reviewed.',
             'Die Größe von {name} {version} liegt außerhalb der Grenzen oder entspricht nicht der angekündigten. Andere Version wählen oder die Grenzen prüfen lassen.',
             'El tamaño de {name} {version} está fuera de los límites o no es el anunciado. Elija otra versión o haga revisar los límites.'),
    'wheel': ('La roue {name} {version} est refusée ({detail}) : elle n’est pas conforme aux règles du paquet. Choisissez une autre version, ou faites relire la règle.',
              'The wheel {name} {version} is refused ({detail}): it does not follow the rules of the package. Choose another version, or have the rule reviewed.',
              'Das Wheel {name} {version} wird abgelehnt ({detail}): es entspricht nicht den Regeln des Pakets. Andere Version wählen oder die Regel prüfen lassen.',
              'La rueda {name} {version} se rechaza ({detail}): no cumple las reglas del paquete. Elija otra versión, o haga revisar la regla.'),
    'lock': ('Le verrou candidat est refusé par l’analyseur ({detail}). Causes usuelles : une dépendance absente de la liste voulue (ajoutez-la, puis à la liste fermée après relecture de Sécurisation), '
             'une licence hors de la liste fermée, un plancher au-dessus de la version, un total au-dessus du plafond.',
             'The candidate lock is refused by the analyser ({detail}). Usual causes: a dependency missing from the wanted list (add it, then to the closed list after Sécurisation’s reading), '
             'a licence outside the closed list, a floor above the version, a total over the ceiling.',
             'Die Kandidaten-Sperrdatei wird vom Analysator abgelehnt ({detail}). Übliche Ursachen: eine in der gewünschten Liste fehlende Abhängigkeit (hinzufügen, dann nach Prüfung durch Sécurisation in die geschlossene Liste), '
             'eine Lizenz außerhalb der geschlossenen Liste, eine Untergrenze über der Version, eine Summe über der Obergrenze.',
             'El bloqueo candidato lo rechaza el analizador ({detail}). Causas habituales: una dependencia ausente de la lista deseada (añádala, y luego a la lista cerrada tras la lectura de Sécurisation), '
             'una licencia fuera de la lista cerrada, un mínimo por encima de la versión, un total por encima del tope.'),
    'python': ('Le fichier de Python {version} est illisible ou hors bornes ({detail}). Vérifiez la version voulue et réessayez.',
               'The file of Python {version} is unreadable or out of bounds ({detail}). Check the wanted version and try again.',
               'Die Datei von Python {version} ist unlesbar oder außerhalb der Grenzen ({detail}). Gewünschte Version prüfen und erneut versuchen.',
               'El archivo de Python {version} es ilegible o está fuera de los límites ({detail}). Compruebe la versión deseada y reintente.'),
    'signature': ('python.exe, pythonw.exe ou la DLL de Python sans signature valide de la Python Software Foundation ({detail}). Ne publiez pas : vérifiez le téléchargement, sur une machine Windows.',
                  'python.exe, pythonw.exe or the Python DLL without a valid signature of the Python Software Foundation ({detail}). Do not publish: check the download, on a Windows machine.',
                  'python.exe, pythonw.exe oder die Python-DLL ohne gültige Signatur der Python Software Foundation ({detail}). Nicht veröffentlichen: Download auf einem Windows-Rechner prüfen.',
                  'python.exe, pythonw.exe o la DLL de Python sin firma válida de la Python Software Foundation ({detail}). No publique: compruebe la descarga, en una máquina Windows.'),
    'fetch': ('Téléchargement refusé ({detail}). Réessayez ; si cela se répète pour la même version, choisissez-en une autre.',
              'Download refused ({detail}). Try again; if it repeats for the same version, choose another one.',
              'Download abgelehnt ({detail}). Erneut versuchen; wiederholt es sich bei derselben Version, eine andere wählen.',
              'Descarga rechazada ({detail}). Reintente; si se repite con la misma versión, elija otra.'),
    'io': ('Lecture ou écriture impossible. Vérifiez la place disque et les droits du dossier .launcher.', 'Reading or writing is impossible. Check the disk space and the rights of the .launcher folder.',
           'Lesen oder Schreiben nicht möglich. Speicherplatz und Rechte des Ordners .launcher prüfen.', 'No se puede leer o escribir. Compruebe el espacio en disco y los permisos de la carpeta .launcher.'),
}


class RelockRefused(RuntimeError):
    """Un refus : un code FERMÉ (REASONS), le nom et la version (valeurs de la liste voulue) et un détail qui est lui-même un code fermé d'un autre module ; jamais un texte venu du réseau."""

    def __init__(self, code, name='', version='', detail=''):
        self.code = code if code in REASONS else 'io'
        self.name, self.version, self.detail = name, version, detail
        RuntimeError.__init__(self, f'refaire le verrou refuse : {self.code}')

    def text(self, lang='fr'):
        return FAIL[self.code][LANGS.index(lang)].format(name=self.name, version=self.version, detail=self.detail, days=MIN_AGE_DAYS)


def _fields(line, keys):
    parts = line.split(' ')
    if len(parts) != len(keys) + 1:
        return None
    out = {}
    for part, key in zip(parts[1:], keys):
        if not part.startswith(key + '=') or len(part) == len(key) + 1:
            return None
        out[key] = part[len(key) + 1:]
    return out


def read_wish(path):
    """La liste voulue de celui qui prépare : un petit fichier ASCII STRICT ; { python: { version, licence }, packages: { nom: { version, floor, embeds } } } ou RelockRefused('wish', detail=code fermé).
        wish format=1
        python version=3.12.N licence=A+B
        pkg name=… version=… floor=… embeds=…          (triés par nom, les cinq que l'utilisateur lit y sont tous ; embeds=- si rien)"""
    def refuse(code):
        raise RelockRefused('wish', detail=code)
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400 or not stat.S_ISREG(st.st_mode) or st.st_size > MAX_WISH:
            refuse('file')
        with open(path, 'rb') as f:
            raw = f.read(MAX_WISH + 1)
        text = raw.decode('ascii')
    except (OSError, UnicodeDecodeError):
        refuse('file')
    if len(raw) > MAX_WISH or not text.endswith('\n') or text.endswith('\n\n') or '\r' in text or '\t' in text:
        refuse('format')
    lines = text[:-1].split('\n')
    if len(lines) < 3 or lines[0] != 'wish format=1':
        refuse('format')
    py = _fields(lines[1], ('version', 'licence')) if lines[1].startswith('python ') else None
    if not py or not pkg_lock._PYVER.fullmatch(py['version']):
        refuse('python')
    try:
        licence = pkg_lock._licences(py['licence'], 0)
    except pkg_lock.LockRefused:
        refuse('licence')
    if not licence:
        refuse('licence')
    packages, last = {}, ''
    for line in lines[2:]:
        f = _fields(line, ('name', 'version', 'floor', 'embeds')) if line.startswith('pkg ') else None
        if not f:
            refuse('format')
        if f['name'] not in pkg_lock.NAMES or f['name'] <= last:
            refuse('name')
        if not pkg_lock._VERSION.fullmatch(f['version']) or not pkg_lock._VERSION.fullmatch(f['floor']):
            refuse('version')
        try:
            embeds = pkg_lock._licences(f['embeds'], 0)
        except pkg_lock.LockRefused:
            refuse('licence')
        last = f['name']
        packages[f['name']] = {'version': f['version'], 'floor': f['floor'], 'embeds': embeds}
    if any(r not in packages for r in pkg_lock.ROOTS):
        refuse('roots')
    return {'python': {'version': py['version'], 'licence': licence}, 'packages': packages}


def json_url(name, version):
    """La requête de métadonnées d'un paquet, CONSTRUITE de valeurs déjà validées (nom de la liste fermée, version en chiffres et points)."""
    return f'https://pypi.org/pypi/{name}/{version}/json'


def python_url(version):
    return f'https://www.python.org/ftp/python/{version}/python-{version}-embed-amd64.zip'


def _read_small(url, opener, deadline, clock, limit):
    """Une réponse petite, lue bornée (read1, l'horloge à chaque lecture), statut 200, sans redirection : les octets, ou RelockRefused('status'/'json')."""
    try:
        resp = opener(url, pkg_fetch.READ_TIMEOUT)
    except Exception:
        raise RelockRefused('status') from None
    try:
        if pkg_fetch._status(resp) != 200:
            raise RelockRefused('status')
        reader = getattr(resp, 'read1', None) or resp.read
        data = b''
        while True:
            if clock() > deadline:
                raise RelockRefused('status')
            chunk = reader(min(pkg_fetch.CHUNK, limit - len(data) + 1))
            if not chunk:
                break
            data += chunk
            if len(data) > limit:
                raise RelockRefused('json')
        try:
            length = resp.headers.get('Content-Length') if getattr(resp, 'headers', None) is not None else None
        except Exception:
            length = None
        return data, length
    finally:
        try:
            resp.close()
        except Exception:
            pass


def announced_size(url, opener):
    """La taille annoncée d'un fichier (Content-Length) SANS lire son corps : la connexion est fermée aussitôt ; entier, ou RelockRefused('python')."""
    try:
        resp = opener(url, pkg_fetch.READ_TIMEOUT)
    except Exception:
        raise RelockRefused('status') from None
    try:
        if pkg_fetch._status(resp) != 200:
            raise RelockRefused('status')
        length = resp.headers.get('Content-Length') if getattr(resp, 'headers', None) is not None else None
        if length is None or not re.fullmatch(r'[0-9]{1,12}', str(length).strip()):
            raise RelockRefused('python', detail='size')
        return int(str(length).strip())
    finally:
        try:
            resp.close()
        except Exception:
            pass


def _rank(tag):
    if tag == 'cp312-cp312-win_amd64':
        return 0
    if tag == 'py3-none-win_amd64':
        return 1
    m = re.fullmatch(r'cp3([0-9]{1,2})-abi3-win_amd64', tag)
    if m:
        return 2 + 12 - int(m.group(1))
    return 30 if tag == 'py3-none-any' else 99


def pick(meta, name, version, now):
    """La roue à figer parmi `urls` du JSON de PyPI : seules les roues d'étiquette ADMISE, la mieux classée ; refus si elle est retirée (yanked) ou publiée depuis moins de 7 jours ; { file, url, size, sha256 (celui de
    PyPI), uploaded, age } ou RelockRefused. Rien du JSON n'est repris que validé : l'adresse passe le motif strict du verrou, le sha256 est 64 chiffres hexadécimaux, la taille un entier borné."""
    if not isinstance(meta, dict) or not isinstance(meta.get('info'), dict) or not isinstance(meta.get('urls'), list):
        raise RelockRefused('json', name, version)
    info = meta['info']
    if pkg_lock.normalize(str(info.get('name', ''))) != name or info.get('version') != version:
        raise RelockRefused('json', name, version)
    best = None
    for f in meta['urls']:
        if not isinstance(f, dict) or f.get('packagetype') != 'bdist_wheel' or not isinstance(f.get('url'), str):
            continue
        try:
            pkg_lock._wheel_url(f['url'], name, version, 0)
        except pkg_lock.LockRefused:
            continue
        tag = '-'.join(f['url'].rsplit('/', 1)[1][:-4].split('-')[2:])
        if best is None or _rank(tag) < best[0]:
            best = (_rank(tag), f)
    if best is None:
        raise RelockRefused('tag', name, version)
    f = best[1]
    if f.get('yanked') is not False or info.get('yanked') is True:
        raise RelockRefused('yanked', name, version)
    digests = f.get('digests')
    sha = digests.get('sha256') if isinstance(digests, dict) else None
    size = f.get('size')
    if not isinstance(sha, str) or not _SHA.fullmatch(sha) or not isinstance(size, int) or isinstance(size, bool) or not 1 <= size <= pkg_lock.MAX_WHEEL:
        raise RelockRefused('size' if isinstance(sha, str) and _SHA.fullmatch(sha) else 'json', name, version)
    m = _TIME.fullmatch(str(f.get('upload_time_iso_8601', '')))
    if not m:
        raise RelockRefused('json', name, version)
    try:
        uploaded = datetime.datetime(*map(int, m.groups()), tzinfo=datetime.timezone.utc)
    except ValueError:
        raise RelockRefused('json', name, version) from None
    age = now - uploaded
    if age < datetime.timedelta(days=MIN_AGE_DAYS):
        raise RelockRefused('fresh', name, version)
    return {'name': name, 'version': version, 'file': f['url'].rsplit('/', 1)[1], 'url': f['url'], 'size': size, 'sha256': sha, 'uploaded': uploaded.strftime('%Y-%m-%d'), 'age': age.days}


def powershell_signer(path):
    """(état, sujet du signataire) d'un fichier : Get-AuthenticodeSignature de PowerShell (Windows seulement) ; le chemin est celui d'un fichier de CE module, jamais un nom venu d'une archive."""
    if os.name != 'nt':
        return ('NotSupported', '')
    script = '$s = Get-AuthenticodeSignature -LiteralPath $args[0]; [Console]::Out.Write($s.Status.ToString() + "|" + $(if ($s.SignerCertificate) { $s.SignerCertificate.Subject } else { "" }))'
    try:
        r = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script, path], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ('Error', '')
    status, _, subject = r.stdout.strip().partition('|')
    return (status[:40], subject[:400])


def check_signatures(zip_path, version, workdir, signer):
    """Authenticode de python.exe, pythonw.exe et python3NN.dll de l'archive : chacun « Valid » et signé par la Python Software Foundation ; { fichier: état } ou RelockRefused('signature')."""
    names = list(SIGNED) + [f"python{version.split('.')[0]}{version.split('.')[1]}.dll"]
    states = {}
    try:
        with zipfile.ZipFile(zip_path) as z:
            infos, _ = pkg_wheel.check_entries(z)
            by_name = {i.orig_filename: i for i in infos}
            for n, tmp in zip(names, ('a.exe', 'b.exe', 'c.dll')):
                info = by_name.get(n)
                if info is None or info.file_size > 20 * 1024 ** 2:
                    raise RelockRefused('signature', detail='missing')
                target = os.path.join(workdir, tmp)
                with z.open(info) as src, open(target, 'xb') as dst:
                    data = src.read(info.file_size + 1)
                    if len(data) != info.file_size:
                        raise RelockRefused('signature', detail='size')
                    dst.write(data)
                status, subject = signer(target)
                if status != 'Valid' or 'O=Python Software Foundation' not in [p.strip() for p in subject.split(',')]:
                    raise RelockRefused('signature', detail=status if re.fullmatch(r'[A-Za-z]{1,40}', status or '') else 'unknown')
                states[n] = status
    except pkg_wheel.WheelRefused:
        raise RelockRefused('python', detail='archive') from None
    except (zipfile.BadZipFile, OSError):
        raise RelockRefused('python', detail='archive') from None
    return states


def lock_text(date, wish, python_item, wheels):
    """Le verrou candidat, dans sa forme CANONIQUE (pkg_lock.canonical) : de ce que les roues DÉCLARENT et de la liste voulue ; { texte, verrou analysé } ou RelockRefused('lock')."""
    lock = {'date': date, 'python_version': wish['python']['version'],
            'python': {'version': wish['python']['version'], 'url': python_item['url'], 'size': python_item['size'], 'sha256': python_item['sha256'], 'licence': tuple(wish['python']['licence'])},
            'packages': {}, 'floors': {}}
    for name, w in wheels.items():
        lock['packages'][name] = {'version': w['version'], 'url': w['url'], 'size': w['size'], 'sha256': w['sha256'], 'licence': tuple(w['licence']),
                                  'embeds': tuple(wish['packages'][name]['embeds']), 'requires': tuple(w['requires'])}
        lock['floors'][name] = wish['packages'][name]['floor']
    text = pkg_lock.canonical(lock)
    try:
        return text, pkg_lock.parse(text)
    except pkg_lock.LockRefused as exc:
        raise RelockRefused('lock', detail=f'{exc.code}:{exc.line}') from None


def diff_lines(old_text, new_text, report, lang='fr'):
    """Le rapport lisible : ce qui a été vérifié pour chaque fichier, puis le diff du verrou du dépôt (ou du vide) au candidat."""
    out = list(report)
    out.append('')
    old = old_text.splitlines() if old_text else []
    out.extend(difflib.unified_diff(old, new_text.splitlines(), 'tools/python_package.lock' if old_text else '/dev/null', 'candidate', lineterm=''))
    return out


def relock(wish_path, *, ask=input, out=print, interactive=None, opener=None, clock=None, now=None, signer=powershell_signer, lang='fr', outdir=None, repo_lock=None, today=None):
    """Tout le mode : { lock, diff, fingerprint } ; RelockRefused sinon. Rien n'est écrit tant que les deux oui et toutes les vérifications ne sont pas là ; seul le dossier `outdir` (par défaut .launcher/relock) reçoit
    le verrou candidat et le diff. `ask`, `interactive`, `opener`, `clock`, `now`, `signer` sont des paramètres : un cas ne touche jamais le réseau."""
    import time
    opener = opener or pkg_fetch.default_opener
    clock = clock or time.monotonic
    now = now or (lambda: datetime.datetime.now(datetime.timezone.utc))
    L = LANGS.index(lang)
    if interactive is None:
        interactive = bool(getattr(sys.stdin, 'isatty', lambda: False)())
    if not interactive:
        out(M['noninteractive'][L])
        raise RelockRefused('noninteractive')
    wish = read_wish(wish_path)
    names = sorted(wish['packages'])
    py_version = wish['python']['version']
    out(M['title'][L])
    out(M['wish'][L].format(file=os.path.basename(wish_path), py=py_version, n=len(names)))
    out(M['req1'][L])
    for n in names:
        out(M['req'][L].format(url=json_url(n, wish['packages'][n]['version'])))
    out(M['req'][L].format(url=python_url(py_version)))
    out(M['hosts'][L].format(hosts=', '.join(HOSTS)))
    out(M['rules'][L].format(days=MIN_AGE_DAYS))
    out(M['why7'][L])
    out(SEVEN_DAYS)

    def yes(prompt):
        try:
            answer = str(ask(prompt)).strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = ''
        return answer in pkg_plan.YES[lang]
    if not yes(M['ask1'][L]):
        out(M['declined'][L])
        raise RelockRefused('declined')
    deadline = clock() + pkg_fetch.MAX_SECONDS
    items = []
    for n in names:
        try:
            raw, _length = _read_small(json_url(n, wish['packages'][n]['version']), opener, deadline, clock, MAX_JSON)
        except RelockRefused as exc:
            raise RelockRefused(exc.code, n, wish['packages'][n]['version'], exc.detail) from None
        try:
            meta = json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError, ValueError, RecursionError):
            raise RelockRefused('json', n, wish['packages'][n]['version']) from None
        items.append(pick(meta, n, wish['packages'][n]['version'], now()))
    py_url = python_url(py_version)
    try:
        py_size = announced_size(py_url, opener)
    except RelockRefused as exc:
        raise RelockRefused(exc.code, 'python', py_version, exc.detail) from None
    py_item = {'name': 'python', 'version': py_version, 'file': py_url.rsplit('/', 1)[1], 'url': py_url, 'size': py_size, 'sha256': None}
    if not 1 <= py_item['size'] <= pkg_lock.MAX_PYTHON:
        raise RelockRefused('python', detail='size')
    total = py_item['size'] + sum(i['size'] for i in items)
    out(M['plan'][L].format(n=len(items) + 1, total=pkg_plan.size_text(total, lang)))
    out(M['rowpy'][L].format(file=py_item['file'], size=pkg_plan.size_text(py_item['size'], lang)))
    out(M['url'][L].format(url=py_item['url']))
    for i in items:
        out(M['row'][L].format(file=i['file'], version=i['version'], size=pkg_plan.size_text(i['size'], lang), uploaded=i['uploaded'], age=i['age'], sha=i['sha256']))
        out(M['url'][L].format(url=i['url']))
    if not yes(M['ask2'][L]):
        out(M['declined'][L])
        raise RelockRefused('declined')
    work = tempfile.mkdtemp(prefix='suite-relock-')
    try:
        report = []
        got = {}
        step = 0
        for it in [py_item] + items:
            step += 1
            sub = os.path.join(work, str(step))
            os.makedirs(sub)
            try:
                r = pkg_fetch.fetch_one(it, sub, opener=opener, deadline=deadline, clock=clock)
            except pkg_fetch.FetchRefused as exc:
                if exc.code == 'sha256':
                    raise RelockRefused('digest', it['name'], it['version']) from None
                if exc.code == 'size':
                    raise RelockRefused('size', it['name'], it['version']) from None
                raise RelockRefused('fetch', it['name'], it['version'], exc.code) from None
            got[it['name']] = dict(it, path=r['path'], sha256=r['sha256'])
        signed = check_signatures(got['python']['path'], py_version, work, signer)
        report.append(f"python {py_version}: sha256 {got['python']['sha256']} (computed here)")
        report.append('Authenticode (Python Software Foundation): ' + ', '.join(f'{k} {v}' for k, v in sorted(signed.items())))
        report.append(M['sigs'][L].format(status='Valid'))
        wheels = {}
        for n in names:
            w = got[n]
            try:
                r = pkg_wheel.inspect(w['path'], n, {'url': w['url'], 'version': w['version'], 'size': w['size']}, py_version, learn=True)
            except pkg_wheel.WheelRefused as exc:
                raise RelockRefused('wheel', n, w['version'], exc.code) from None
            wheels[n] = dict(w, requires=r['requires'], licence=r['licence'])
            report.append(f"{w['file']}: uploaded {w['uploaded']} ({w['age']} d), not yanked, sha256 PyPI == computed here, requires {','.join(r['requires']) or '-'}, licence {'+'.join(r['licence'])}")
        text, lock = lock_text((today() if today else datetime.date.today().isoformat()), wish, got['python'], wheels)
        results = {}
        for n in names:      # la preuve refaite avec le verrou ANALYSÉ : chaque roue contre sa ligne, puis la fermeture
            try:
                results[n] = pkg_wheel.inspect(got[n]['path'], n, lock['packages'][n], py_version)
            except pkg_wheel.WheelRefused as exc:
                raise RelockRefused('wheel', n, got[n]['version'], exc.code) from None
        try:
            pkg_wheel.check_closure(lock, results)
        except pkg_wheel.WheelRefused as exc:
            raise RelockRefused('lock', detail='closure') from None
        old = ''
        try:
            old = (repo_lock if repo_lock is not None else open(os.path.join(os.path.dirname(HERE), 'tools', 'python_package.lock'), 'rb').read(pkg_lock.MAX_BYTES + 1).decode('ascii')) or ''
        except (OSError, UnicodeDecodeError):
            old = ''
        target = outdir or OUT
        try:
            shutil.rmtree(target, ignore_errors=True)
            os.makedirs(target)
            lock_path, diff_path = os.path.join(target, 'python_package.lock'), os.path.join(target, 'python_package.diff')
            with open(lock_path, 'wb') as f:
                f.write(text.encode('ascii'))
            with open(diff_path, 'w', encoding='utf-8', newline='\n') as f:
                f.write('\n'.join(diff_lines(old, text, report, lang)) + '\n')
        except OSError:
            raise RelockRefused('io') from None
        out(M['sigs'][L].format(status='Valid'))
        out(M['done'][L].format(lock=lock_path, diff=diff_path))
        return {'lock': lock_path, 'diff': diff_path, 'fingerprint': lock['fingerprint']}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None, *, ask=input, out=print, interactive=None, opener=None):
    """python tools/pkg_relock.py [--wish FICHIER] [--lang fr|en|de|es] : code 0 (écrit), 3 (non ou entrée non interactive), 1 (refusé, avec sa cause). Aucune autre option : jamais de --yes."""
    ap = argparse.ArgumentParser(description='Remake the lock of the all-in-one Windows package (reserved to the release maker; asks twice before any network).')
    ap.add_argument('--wish', default=os.path.join(HERE, 'python_package.wish'))
    ap.add_argument('--lang', choices=LANGS)
    args = ap.parse_args(argv)
    if out is print and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    lang = pkg_plan._language(args.lang)
    try:
        relock(args.wish, ask=ask, out=out, interactive=interactive, opener=opener, lang=lang)
    except RelockRefused as exc:
        if exc.code in ('noninteractive', 'declined'):
            return 3
        out(exc.text(lang))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
