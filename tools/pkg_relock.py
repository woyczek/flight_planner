"""« REFAIRE LE VERROU » du paquet Windows « tout en un » (data.11, lot 3b) : le mode RÉSERVÉ à celui qui prépare la release (conditions P3 et P4 de la relecture de sécurité).

Il écrit un verrou CANDIDAT et un DIFF lisible ; il ne touche NI tools/python_package.lock, NI git, NI le réseau en dehors de ce qui est dit à l'écran et accepté. Il n'est lancé QUE par la personne qui prépare la
release, à son geste, dans un terminal : AUCUN agent ne le lance, même pour voir (entrée non interactive = refus avant le premier octet, aucun drapeau ni variable ne le contourne).

  · DEUX questions o/N, NON par défaut, chacune AVANT le réseau qu'elle autorise : (1) AVANT toute requête, même de métadonnées (P4) : la liste exacte des petites requêtes (une lecture JSON par paquet sur pypi.org,
    la taille annoncée du Python sur python.org) ; (2) APRÈS ces lectures et AVANT le moindre fichier : le PLAN, chaque fichier avec son adresse exacte, sa version, sa taille annoncée, sa date de publication et le sha256
    annoncé par PyPI, le total ;
  · la liste voulue est un fichier de CELUI QUI PRÉPARE : des noms et des versions exactes, jamais une « dernière version » résolue par un outil ; les planchers sont lus dans tools/requirements-optional.txt (jamais
    recopiés) ; ce que chaque roue embarque est LU dans la roue (jeton annoncé par le texte lui-même), et ce qui ne s'y lit pas se dit dans une ligne « embeds » de la liste, qui ne peut jamais contredire la roue ;
  · pour chaque roue : le fichier est téléchargé, son sha256 est calculé ICI et comparé au digest du JSON de PyPI (deux sources) ; une version retirée (yanked) est refusée ; une version publiée depuis moins de 7 jours
    est refusée ; la roue est jugée comme au démarrage (pkg_wheel) ; ce qu'elle DÉCLARE (dépendances, licence) devient la ligne du verrou, puis le verrou est relu par l'analyseur strict et refait la preuve roue par roue ;
  · pour Python : sha256 calculé ici (python.org n'en annonce pas), Authenticode de python.exe, pythonw.exe et python3NN.dll, signataire Python Software Foundation (PowerShell, Windows seulement) ; la signature
    sigstore / GPG de python.org n'est PAS vérifiée par cette version, et l'écran le dit ;
  · chaque refus dit sa CAUSE et ce que peut faire celui qui prépare la release : jamais un « refusé » seul.

Bibliothèque standard seulement. Aucun cas ne touche le réseau : l'ouvreur, l'horloge et le vérificateur de signature sont des paramètres."""
import argparse
import datetime
import difflib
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
import optional_libs  # noqa: E402     # le fichier des bornes (tools/requirements-optional.txt) : le SEUL endroit où la suite tient ses planchers
import pkg_fetch  # noqa: E402
import python_floor  # noqa: E402
import pkg_lock  # noqa: E402
import pkg_plan  # noqa: E402
import pkg_wheel  # noqa: E402
import zip_guard  # noqa: E402     # l'archive du Python téléchargée est une entrée non fiable : annuaire borné (zip_guard) AVANT d'être construit
import safe_json  # noqa: E402

HOSTS = ('pypi.org', 'files.pythonhosted.org', 'www.python.org')
MIN_AGE_DAYS = 7
SEVEN_DAYS = ('7 jours : convention de la relecture de sécurité du projet, pas une mesure — une version piégée d’un paquet de PyPI est en règle générale repérée et retirée en quelques heures à quelques jours, '
              'donc attendre 7 jours avant de figer une version laisse une marge large sans retarder un correctif de plus d’une semaine ; cela ne couvre pas un piège resté inaperçu plus longtemps, '
              'et ne remplace ni le refus d’une version retirée (« yanked ») ni la double source de sha256.')      # le texte de la relecture de sécurité, COPIÉ TEL QUEL à côté du nombre (une seule constante : l'écran et la doc)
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
    'title': ('Refaire le verrou du paquet Windows : réservé à celui qui prépare la release. Rien n’a encore été demandé au réseau.',
              'Remaking the lock of the Windows package: reserved to whoever prepares the release. Nothing has been asked of the network yet.',
              'Sperrdatei des Windows-Pakets neu erstellen: nur für die Person, die das Release vorbereitet. Dem Netz wurde noch nichts angefragt.',
              'Rehacer el bloqueo del paquete de Windows: reservado a quien prepara la versión. Todavía no se ha pedido nada a la red.'),
    'wish': ('Liste voulue ({file}) : Python {py}, {n} paquets, versions exactes de votre choix (rien n’est résolu « à la dernière version »).',
             'Wanted list ({file}): Python {py}, {n} packages, exact versions of your choice (nothing is resolved to a « latest » version).',
             'Gewünschte Liste ({file}): Python {py}, {n} Pakete, genaue Versionen Ihrer Wahl (nichts wird auf eine »neueste« Version aufgelöst).',
             'Lista deseada ({file}): Python {py}, {n} paquetes, versiones exactas de su elección (nada se resuelve a una « última » versión).'),
    'req1': ('Première étape, des lectures petites et aucun fichier : une lecture JSON par paquet, la taille annoncée du zip de Python.',
             'First step, small reads and no file: one JSON read per package, the announced size of the Python zip.',
             'Erster Schritt, kleine Abfragen und keine Datei: eine JSON-Abfrage je Paket, die angekündigte Größe des Python-Zips.',
             'Primer paso, lecturas pequeñas y ningún archivo: una lectura JSON por paquete, el tamaño anunciado del zip de Python.'),
    'req': ('  requête : {url}', '  request: {url}', '  Anfrage: {url}', '  petición: {url}'),
    'reqpy': ('  requête : {url} (sa taille seulement, le fichier n’est pas pris)', '  request: {url} (its size only, the file is not taken)',
              '  Anfrage: {url} (nur seine Größe, die Datei wird nicht geholt)', '  petición: {url} (solo su tamaño, el archivo no se descarga)'),
    'hosts': ('Sites contactés à cette étape : {now}. À l’étape suivante, si vous acceptez le plan : {next}. Aucun proxy lu, aucune redirection suivie.',
              'Sites contacted at this step: {now}. At the next step, if you accept the plan: {next}. No proxy read, no redirect followed.',
              'Kontaktierte Seiten in diesem Schritt: {now}. Im nächsten Schritt, wenn Sie den Plan annehmen: {next}. Kein Proxy gelesen, keine Weiterleitung befolgt.',
              'Sitios contactados en este paso: {now}. En el paso siguiente, si acepta el plan: {next}. Ningún proxy leído, ninguna redirección seguida.'),
    'hosts_now': ('pypi.org (les métadonnées) et www.python.org (la taille du zip de Python)', 'pypi.org (the metadata) and www.python.org (the size of the Python zip)',
                  'pypi.org (die Metadaten) und www.python.org (die Größe des Python-Zips)', 'pypi.org (los metadatos) y www.python.org (el tamaño del zip de Python)'),
    'hosts_next': ('files.pythonhosted.org (les roues) et www.python.org (le zip de Python)', 'files.pythonhosted.org (the wheels) and www.python.org (the Python zip)',
                   'files.pythonhosted.org (die Wheels) und www.python.org (das Python-Zip)', 'files.pythonhosted.org (las ruedas) y www.python.org (el zip de Python)'),
    'rules': ('Refusés : une version retirée par son éditeur (yanked) ; une version publiée depuis moins de {days} jours.',
              'Refused: a version withdrawn by its publisher (yanked); a version published less than {days} days ago.',
              'Abgelehnt: eine vom Herausgeber zurückgezogene Version (yanked); eine vor weniger als {days} Tagen veröffentlichte Version.',
              'Rechazadas: una versión retirada por su editor (yanked); una versión publicada hace menos de {days} días.'),
    'pyrule': ('Le Python du paquet est la version la plus récente qui remplit trois conditions : (a) sa branche reçoit encore des binaires Windows de python.org ; (b) chacune des {n} bibliothèques de la liste voulue a une roue admise pour elle ; (c) les cas de la suite ont tourné verts sous cette branche, passe large comprise. Cette lecture vérifie deux choses : que la version voulue a bien un zip Windows chez python.org, et que chaque bibliothèque a une roue admise pour elle. Elle ne vérifie pas qu’il n’existe pas de version plus récente, ni (c) : c’est à vous de les établir avant de valider le verrou.',
               'The Python of the package is the most recent version that meets three conditions: (a) its branch still receives Windows binaries from python.org; (b) each of the {n} libraries of the wanted list has an allowed wheel for it; (c) the cases of the suite have run green under that branch, wide pass included. This run checks two things: that the wanted version has a Windows zip on python.org, and that each library has an allowed wheel for it. It does not check that no more recent version exists, nor (c): it is yours to establish them before accepting the lock.',
               'Das Python des Pakets ist die neueste Version, die drei Bedingungen erfüllt: (a) ihr Zweig erhält noch Windows-Binärdateien von python.org; (b) jede der {n} Bibliotheken der gewünschten Liste hat ein erlaubtes Wheel dafür; (c) die Fälle der Suite liefen unter diesem Zweig grün, breiter Durchlauf eingeschlossen. Dieser Lauf prüft zwei Dinge: dass die gewünschte Version ein Windows-Zip bei python.org hat und dass jede Bibliothek ein erlaubtes Wheel dafür hat. Er prüft nicht, dass es keine neuere Version gibt, und nicht (c): Das festzustellen ist Ihre Sache, bevor Sie die Sperrdatei übernehmen.',
               'El Python del paquete es la versión más reciente que cumple tres condiciones: (a) su rama aún recibe binarios de Windows de python.org; (b) cada una de las {n} bibliotecas de la lista deseada tiene una rueda admitida para ella; (c) los casos de la suite han pasado en verde con esa rama, pasada amplia incluida. Esta ejecución comprueba dos cosas: que la versión deseada tiene un zip de Windows en python.org, y que cada biblioteca tiene una rueda admitida para ella. No comprueba que no exista una versión más reciente, ni (c): le corresponde establecerlo antes de aceptar el bloqueo.'),
    'why7': ('Raison de ce seuil (texte de la relecture de sécurité, en français) :', 'Reason for this threshold (text of the security review, in French):',
             'Grund für diese Schwelle (Text der Sicherheitsprüfung, auf Französisch):', 'Motivo de este umbral (texto de la revisión de seguridad, en francés):'),
    'ask1': ('Faire ces lectures ? [o/N] ', 'Make these reads? [y/N] ', 'Diese Abfragen durchführen? [j/N] ', '¿Hacer estas lecturas? [s/N] '),
    'plan': ('Plan : {n} fichiers, {total} : le zip de Python et {k} roues (fichiers .whl). Rien n’est encore téléchargé.',
             'Plan: {n} files, {total}: the Python zip and {k} wheels (.whl files). Nothing is downloaded yet.',
             'Plan: {n} Dateien, {total}: das Python-Zip und {k} Wheels (.whl-Dateien). Noch nichts heruntergeladen.',
             'Plan: {n} archivos, {total}: el zip de Python y {k} ruedas (archivos .whl). Todavía no se ha descargado nada.'),
    'row': ('  {file} — version {version} — {size} — publié le {uploaded} (il y a {age} jours) — sha256 annoncé par PyPI {sha}',
            '  {file} — version {version} — {size} — published {uploaded} ({age} days ago) — sha256 announced by PyPI {sha}',
            '  {file} — Version {version} — {size} — veröffentlicht am {uploaded} (vor {age} Tagen) — von PyPI angekündigtes sha256 {sha}',
            '  {file} — versión {version} — {size} — publicado el {uploaded} (hace {age} días) — sha256 anunciado por PyPI {sha}'),
    'rowpy': ('  {file} — {size} — sha256 : calculé ici seulement (python.org n’en annonce pas)', '  {file} — {size} — sha256: computed here only (python.org announces none)',
              '  {file} — {size} — sha256: nur hier berechnet (python.org kündigt keines an)', '  {file} — {size} — sha256: calculado solo aquí (python.org no anuncia ninguno)'),
    'url': ('    adresse : {url}', '    address: {url}', '    Adresse: {url}', '    dirección: {url}'),
    'ask2': ('Télécharger ces fichiers et écrire le verrou candidat ? [o/N] ', 'Download these files and write the candidate lock? [y/N] ',
             'Diese Dateien herunterladen und die Kandidaten-Sperrdatei schreiben? [j/N] ', '¿Descargar estos archivos y escribir el bloqueo candidato? [s/N] '),
    'declined': ('Arrêté à votre demande : rien de plus n’est demandé au réseau, rien n’est écrit.', 'Stopped at your request: nothing more is asked of the network, nothing is written.',
                 'Auf Ihren Wunsch angehalten: dem Netz wird nichts weiter angefragt, nichts geschrieben.', 'Detenido a petición suya: no se pide nada más a la red, no se escribe nada.'),
    'noninteractive': ('Pas de réponse possible (entrée non interactive) : ce mode ne se lance qu’à votre geste, dans un terminal. Rien n’est demandé au réseau.',
                       'No answer is possible (non-interactive input): this mode is only started by you, in a terminal. Nothing is asked of the network.',
                       'Keine Antwort möglich (nicht interaktive Eingabe): dieser Modus wird nur von Ihnen im Terminal gestartet. Dem Netz wird nichts angefragt.',
                       'No es posible responder (entrada no interactiva): este modo solo lo inicia usted, en un terminal. No se pide nada a la red.'),
    'cover': ('Authenticode : signature valide de la Python Software Foundation pour {n} fichiers sur {m} (.exe, .dll, .pyd ; le runtime Visual C++ : signature valide de Microsoft). Non couverts par Authenticode : {rest}.',
              'Authenticode: valid signature of the Python Software Foundation for {n} of {m} files (.exe, .dll, .pyd; the Visual C++ runtime: valid signature of Microsoft). Not covered by Authenticode: {rest}.',
              'Authenticode: gültige Signatur der Python Software Foundation für {n} von {m} Dateien (.exe, .dll, .pyd; die Visual-C++-Laufzeit: gültige Signatur von Microsoft). Nicht von Authenticode abgedeckt: {rest}.',
              'Authenticode: firma válida de la Python Software Foundation para {n} de {m} archivos (.exe, .dll, .pyd; el runtime de Visual C++: firma válida de Microsoft). No cubiertos por Authenticode: {rest}.'),
    'sigs': ('Signature sigstore / GPG de python.org : non vérifiée (aucun vérificateur dans cette version). Vérifiez-la à la main avant de valider le premier verrou, et écrivez-le dans le message du commit.',
             'python.org sigstore / GPG signature: not verified (no verifier in this version). Check it by hand before accepting the first lock, and say so in the commit message.',
             'sigstore- / GPG-Signatur von python.org: nicht geprüft (kein Prüfer in dieser Version). Prüfen Sie sie von Hand, bevor Sie die erste Sperrdatei übernehmen, und vermerken Sie es in der Commit-Nachricht.',
             'Firma sigstore / GPG de python.org: no verificada (ningún verificador en esta versión). Compruébela a mano antes de aceptar el primer bloqueo y anótelo en el mensaje del commit.'),
    'o_read': ('lue dans la roue', 'read from the wheel', 'im Wheel gelesen', 'leída en la rueda'),
    'o_hand': ('écrite par vous', 'written by you', 'von Ihnen geschrieben', 'escrita por usted'),
    'o_none': ('rien', 'nothing', 'nichts', 'nada'),
    'lib': ('  {name} : licence {licence} (lue dans la roue) ; embarque {embeds} ({origin}).', '  {name}: licence {licence} (read from the wheel); bundles {embeds} ({origin}).',
            '  {name}: Lizenz {licence} (im Wheel gelesen); enthält {embeds} ({origin}).', '  {name}: licencia {licence} (leída en la rueda); incluye {embeds} ({origin}).'),
    'texts': ('    textes de licence lus : {n} ({names})', '    licence texts read: {n} ({names})', '    gelesene Lizenztexte: {n} ({names})', '    textos de licencia leídos: {n} ({names})'),
    'texts_note': ('Seuls les textes de licence du dist-info sont lus : un texte rangé ailleurs dans la roue n’est pas vu. La licence qu’un texte annonce est la parole de l’auteur de la roue, jamais vérifiée contre le contenu.',
                   'Only the licence texts of the dist-info are read: a text kept elsewhere in the wheel is not seen. The licence a text announces is the word of the wheel author, never checked against the content.',
                   'Nur die Lizenztexte des dist-info werden gelesen: ein anderswo im Wheel abgelegter Text wird nicht gesehen. Die von einem Text angekündigte Lizenz ist das Wort des Wheel-Autors, nie gegen den Inhalt geprüft.',
                   'Solo se leen los textos de licencia del dist-info: un texto guardado en otro sitio de la rueda no se ve. La licencia que anuncia un texto es la palabra del autor de la rueda, nunca comprobada con el contenido.'),
    'libpy': ('  python {version} : licence {licence} ({origin} : le zip de Python ne l’annonce pas).', '  python {version}: licence {licence} ({origin}: the Python zip does not announce it).',
              '  python {version}: Lizenz {licence} ({origin}: das Python-Zip kündigt sie nicht an).', '  python {version}: licencia {licence} ({origin}: el zip de Python no la anuncia).'),
    'done': ('Terminé. Verrou candidat : {lock}\nDiff à lire : {diff}\nIl n’est pas dans le dépôt : lisez le diff, faites-le relire par la relecture de sécurité, puis copiez vous-même le verrou dans tools\\python_package.lock.',
             'Done. Candidate lock: {lock}\nDiff to read: {diff}\nIt is not in the repository: read the diff, have the security review read it, then copy the lock yourself to tools\\python_package.lock.',
             'Fertig. Kandidaten-Sperrdatei: {lock}\nZu lesende Diff: {diff}\nSie liegt nicht im Repository: Diff lesen, von der Sicherheitsprüfung lesen lassen, dann die Sperrdatei selbst nach tools\\python_package.lock kopieren.',
             'Terminado. Bloqueo candidato: {lock}\nDiff para leer: {diff}\nNo está en el repositorio: lea el diff, pida a la revisión de seguridad que lo lea y copie usted mismo el bloqueo a tools\\python_package.lock.'),
}
FAIL = {      # code → [fr, en, de, es] : la CAUSE puis ce que peut faire celui qui prépare la release ; {name} {version} {detail} {line} {date} : valeurs fermées, jamais un texte du serveur
    'noninteractive': M['noninteractive'], 'declined': M['declined'],
    'json': ('La réponse de PyPI pour {name} {version} est illisible ou ne correspond pas à ce qui était demandé. Réessayez plus tard ; si cela dure, ne publiez pas ce verrou.',
             'PyPI’s answer for {name} {version} is unreadable or does not match what was asked. Try again later; if it persists, do not publish this lock.',
             'Die Antwort von PyPI für {name} {version} ist unlesbar oder passt nicht zur Anfrage. Später erneut versuchen; bleibt es so, dieses Lock nicht veröffentlichen.',
             'La respuesta de PyPI para {name} {version} es ilegible o no coincide con lo pedido. Reintente más tarde; si persiste, no publique este bloqueo.'),
    'status': ('Le serveur n’a pas répondu par un fichier pour {name} {version} (indisponible, ou réseau à proxy obligatoire : aucun proxy n’est lu). Réessayez depuis un réseau sans proxy obligatoire.',
               'The server did not answer with a file for {name} {version} (down, or a network that requires a proxy: no proxy is read). Try again from a network with no mandatory proxy.',
               'Der Server antwortete nicht mit einer Datei für {name} {version} (nicht erreichbar oder Netz mit Pflicht-Proxy: es wird kein Proxy gelesen). Aus einem Netz ohne Pflicht-Proxy erneut versuchen.',
               'El servidor no respondió con un archivo para {name} {version} (caído, o red con proxy obligatorio: no se lee ningún proxy). Reintente desde una red sin proxy obligatorio.'),
    'yanked': ('{name} {version} a été retirée par son éditeur (yanked). Choisissez une autre version dans la liste voulue.',
               '{name} {version} was withdrawn by its publisher (yanked). Choose another version in the wanted list.',
               '{name} {version} wurde vom Herausgeber zurückgezogen (yanked). Wählen Sie eine andere Version in der gewünschten Liste.',
               '{name} {version} fue retirada por su editor (yanked). Elija otra versión en la lista deseada.'),
    'fresh': ('{name} {version} est publiée depuis moins de {days} jours : elle sera acceptable à partir du {date}. Attendez cette date, ou choisissez la version précédente.',
              '{name} {version} was published less than {days} days ago: it will be acceptable from {date}. Wait until then, or choose the previous version.',
              '{name} {version} wurde vor weniger als {days} Tagen veröffentlicht: sie ist ab dem {date} annehmbar. Bis dahin warten oder die vorherige Version wählen.',
              '{name} {version} se publicó hace menos de {days} días: será aceptable a partir del {date}. Espere a esa fecha, o elija la versión anterior.'),
    'tag': ('Aucune roue (fichier .whl) de {name} {version} n’a une étiquette admise (celle de la branche de Python voulue, cp3X win_amd64, ou abi3, py3-none-win_amd64, py3-none-any ; jamais une sdist, jamais la roue d’une autre branche). Choisissez une autre version, ou faites relire l’ajout d’une étiquette par la relecture de sécurité.',
            'No wheel (.whl file) of {name} {version} has an allowed tag (that of the wanted Python branch, cp3X win_amd64, or abi3, py3-none-win_amd64, py3-none-any; never an sdist, never the wheel of another branch). Choose another version, or have the security review read the addition of a tag.',
            'Kein Wheel (.whl-Datei) von {name} {version} hat ein erlaubtes Tag (die des gewünschten Python-Zweigs, cp3X win_amd64, oder abi3, py3-none-win_amd64, py3-none-any; nie ein sdist, nie das Wheel eines anderen Zweigs). Andere Version wählen oder das Hinzufügen eines Tags von der Sicherheitsprüfung lesen lassen.',
            'Ninguna rueda (archivo .whl) de {name} {version} tiene una etiqueta admitida (la de la rama de Python deseada, cp3X win_amd64, o abi3, py3-none-win_amd64, py3-none-any; nunca un sdist, nunca la rueda de otra rama). Elija otra versión, o pida a la revisión de seguridad que lea la adición de una etiqueta.'),
    'digest': ('Le sha256 calculé ici pour {name} {version} diffère de celui de PyPI. N’utilisez pas ce fichier : refaites plus tard, depuis un autre réseau, et signalez-le à la relecture de sécurité.',
               'The sha256 computed here for {name} {version} differs from PyPI’s. Do not use this file: try again later, from another network, and report it to the security review.',
               'Das hier berechnete sha256 für {name} {version} weicht von dem von PyPI ab. Diese Datei nicht verwenden: später aus einem anderen Netz erneut versuchen und es der Sicherheitsprüfung melden.',
               'El sha256 calculado aquí para {name} {version} difiere del de PyPI. No use este archivo: reintente más tarde, desde otra red, y comuníquelo a la revisión de seguridad.'),
    'size': ('La taille de {name} {version} est hors bornes ou n’est pas celle annoncée. Choisissez une autre version ou faites relire les bornes par la relecture de sécurité.',
             'The size of {name} {version} is out of bounds or is not the announced one. Choose another version or have the security review read the bounds.',
             'Die Größe von {name} {version} liegt außerhalb der Grenzen oder entspricht nicht der angekündigten. Andere Version wählen oder die Grenzen von der Sicherheitsprüfung lesen lassen.',
             'El tamaño de {name} {version} está fuera de los límites o no es el anunciado. Elija otra versión o pida a la revisión de seguridad que lea los límites.'),
    'python': ('Le fichier de Python {version} est illisible ou hors bornes ({detail}). Vérifiez la version voulue et réessayez.',
               'The file of Python {version} is unreadable or out of bounds ({detail}). Check the wanted version and try again.',
               'Die Datei von Python {version} ist unlesbar oder außerhalb der Grenzen ({detail}). Gewünschte Version prüfen und erneut versuchen.',
               'El archivo de Python {version} es ilegible o está fuera de los límites ({detail}). Compruebe la versión deseada y reintente.'),
    'signature': ('Un fichier du Python voulu n’a pas la signature valide qu’il doit avoir ({detail}) : python.exe, pythonw.exe, la DLL de Python et chaque .exe, .dll ou .pyd doivent porter une signature valide de la Python Software Foundation (le runtime Visual C++ : de Microsoft). Ne publiez pas : vérifiez le téléchargement, sur une machine Windows.',
                  'A file of the wanted Python does not have the valid signature it must have ({detail}): python.exe, pythonw.exe, the Python DLL and every .exe, .dll or .pyd must carry a valid signature of the Python Software Foundation (the Visual C++ runtime: of Microsoft). Do not publish: check the download, on a Windows machine.',
                  'Eine Datei des gewünschten Python hat nicht die gültige Signatur, die sie haben muss ({detail}): python.exe, pythonw.exe, die Python-DLL und jede .exe, .dll oder .pyd müssen eine gültige Signatur der Python Software Foundation tragen (die Visual-C++-Laufzeit: von Microsoft). Nicht veröffentlichen: Download auf einem Windows-Rechner prüfen.',
                  'Un archivo del Python deseado no tiene la firma válida que debe tener ({detail}): python.exe, pythonw.exe, la DLL de Python y cada .exe, .dll o .pyd deben llevar una firma válida de la Python Software Foundation (el runtime de Visual C++: de Microsoft). No publique: compruebe la descarga, en una máquina Windows.'),
    'fetch': ('Téléchargement refusé ({detail}). Réessayez ; si cela se répète pour la même version, choisissez-en une autre.',
              'Download refused ({detail}). Try again; if it repeats for the same version, choose another one.',
              'Download abgelehnt ({detail}). Erneut versuchen; wiederholt es sich bei derselben Version, eine andere wählen.',
              'Descarga rechazada ({detail}). Reintente; si se repite con la misma versión, elija otra.'),
    'io': ('Lecture ou écriture impossible. Vérifiez la place disque et les droits du dossier .launcher.', 'Reading or writing is impossible. Check the disk space and the rights of the .launcher folder.',
           'Lesen oder Schreiben nicht möglich. Speicherplatz und Rechte des Ordners .launcher prüfen.', 'No se puede leer o escribir. Compruebe el espacio en disco y los permisos de la carpeta .launcher.'),
    'wish': ('La liste voulue est refusée, ligne {line} ({detail}). Corrigez le fichier.', 'The wanted list is refused, line {line} ({detail}). Fix the file.',
             'Die gewünschte Liste wird abgelehnt, Zeile {line} ({detail}). Datei korrigieren.', 'La lista deseada se rechaza, línea {line} ({detail}). Corrija el archivo.'),
    'lock': ('Le verrou candidat est refusé par l’analyseur (code {detail}). Ne le publiez pas : montrez ce code à la relecture de sécurité.',
             'The candidate lock is refused by the analyser (code {detail}). Do not publish it: show this code to the security review.',
             'Die Kandidaten-Sperrdatei wird vom Analysator abgelehnt (Code {detail}). Nicht veröffentlichen: diesen Code der Sicherheitsprüfung zeigen.',
             'El bloqueo candidato lo rechaza el analizador (código {detail}). No lo publique: muestre este código a la revisión de seguridad.'),
    'wheel': ('La roue {name} {version} est refusée ({detail}) : elle ne suit pas les règles du paquet. Choisissez une autre version, ou faites relire la règle par la relecture de sécurité.',
              'The wheel {name} {version} is refused ({detail}): it does not follow the rules of the package. Choose another version, or have the security review read the rule.',
              'Das Wheel {name} {version} wird abgelehnt ({detail}): es entspricht nicht den Regeln des Pakets. Andere Version wählen oder die Regel von der Sicherheitsprüfung lesen lassen.',
              'La rueda {name} {version} se rechaza ({detail}): no cumple las reglas del paquete. Elija otra versión, o pida a la revisión de seguridad que lea la regla.'),
}
SUB = {      # (code, sous-code) → [fr, en, de, es] : la VRAIE cause de ces trois refus, et SA sortie ; le sous-code (code fermé d'un autre module) reste entre parenthèses pour le compte rendu
    ('wish', 'file'): ('La liste voulue est illisible : ce n’est pas un vrai fichier ASCII de moins de 8 Ko ({detail}). Recréez-la dans un éditeur de texte simple, sans accents.',
                       'The wanted list is unreadable: it is not a real ASCII file under 8 KB ({detail}). Recreate it in a plain text editor, without accents.',
                       'Die gewünschte Liste ist unlesbar: keine echte ASCII-Datei unter 8 KB ({detail}). In einem einfachen Texteditor ohne Umlaute neu erstellen.',
                       'La lista deseada es ilegible: no es un archivo ASCII real de menos de 8 KB ({detail}). Vuelva a crearla en un editor de texto simple, sin acentos.'),
    ('wish', 'format'): ('La liste voulue n’a pas la forme exacte attendue, ligne {line} ({detail}) : première ligne « wish format=1 », puis « python … », puis une ligne « pkg … » par paquet, un seul retour à la ligne à la fin, ni espace en trop, ni tabulation, ni ligne vide. Recopiez la forme du manuel.',
                         'The wanted list does not have the exact expected form, line {line} ({detail}): first line « wish format=1 », then « python … », then one « pkg … » line per package, a single line break at the end, no extra space, no tab, no blank line. Copy the form from the manual.',
                         'Die gewünschte Liste hat nicht die erwartete genaue Form, Zeile {line} ({detail}): erste Zeile »wish format=1«, dann »python …«, dann eine Zeile »pkg …« je Paket, nur ein Zeilenumbruch am Ende, kein überzähliges Leerzeichen, kein Tabulator, keine Leerzeile. Form aus dem Handbuch übernehmen.',
                         'La lista deseada no tiene la forma exacta esperada, línea {line} ({detail}): primera línea « wish format=1 », luego « python … », luego una línea « pkg … » por paquete, un solo salto de línea al final, ni espacio de más, ni tabulación, ni línea vacía. Copie la forma del manual.'),
    ('wish', 'python'): ('La ligne « python » de la liste voulue est refusée, ligne {line} ({detail}) : la version doit être 3.X.N exacte, X au moins {floor} (le plancher de tools/python_floor.py). Corrigez-la.',
                         'The « python » line of the wanted list is refused, line {line} ({detail}): the version must be exactly 3.X.N, X at least {floor} (the floor of tools/python_floor.py). Fix it.',
                         'Die Zeile »python« der gewünschten Liste wird abgelehnt, Zeile {line} ({detail}): die Version muss genau 3.X.N sein, X mindestens {floor} (die Untergrenze von tools/python_floor.py). Korrigieren.',
                         'La línea « python » de la lista deseada se rechaza, línea {line} ({detail}): la versión debe ser exactamente 3.X.N, X como mínimo {floor} (el mínimo de tools/python_floor.py). Corríjala.'),
    ('wish', 'licence'): ('Une licence de la liste voulue n’est pas dans la liste fermée, ligne {line} ({detail}) (ni GPL, ni AGPL, ni « non commercial »). Corrigez le mot, ou faites relire l’ajout d’une licence par la relecture de sécurité.',
                          'A licence of the wanted list is not in the closed list, line {line} ({detail}) (no GPL, no AGPL, no « non-commercial »). Fix the word, or have the security review read the addition of a licence.',
                          'Eine Lizenz der gewünschten Liste steht nicht in der geschlossenen Liste, Zeile {line} ({detail}) (weder GPL noch AGPL noch »nicht kommerziell«). Wort korrigieren oder das Hinzufügen einer Lizenz von der Sicherheitsprüfung lesen lassen.',
                          'Una licencia de la lista deseada no está en la lista cerrada, línea {line} ({detail}) (ni GPL, ni AGPL, ni « no comercial »). Corrija la palabra, o pida a la revisión de seguridad que lea la adición de una licencia.'),
    ('wish', 'name'): ('Le nom de la ligne {line} de la liste voulue n’est pas dans la liste fermée, est en double, ou n’est pas dans l’ordre alphabétique ({detail}). Corrigez la ligne ; pour un nouveau paquet, faites relire son ajout à la liste fermée par la relecture de sécurité.',
                       'The name on line {line} of the wanted list is not in the closed list, is duplicated, or is not in alphabetical order ({detail}). Fix the line; for a new package, have its addition to the closed list read by the security review.',
                       'Der Name in Zeile {line} der gewünschten Liste steht nicht in der geschlossenen Liste, ist doppelt oder nicht alphabetisch geordnet ({detail}). Zeile korrigieren; für ein neues Paket das Hinzufügen zur geschlossenen Liste von der Sicherheitsprüfung lesen lassen.',
                       'El nombre de la línea {line} de la lista deseada no está en la lista cerrada, está duplicado o no está en orden alfabético ({detail}). Corrija la línea; para un paquete nuevo, pida a la revisión de seguridad que lea su adición a la lista cerrada.'),
    ('wish', 'version'): ('Une version de la ligne {line} de la liste voulue n’est pas exacte ({detail}) : chiffres et points seulement (6.21.4), jamais « >= », « * » ni « rc1 ». Corrigez-la.',
                          'A version on line {line} of the wanted list is not exact ({detail}): digits and dots only (6.21.4), never « >= », « * » or « rc1 ». Fix it.',
                          'Eine Version in Zeile {line} der gewünschten Liste ist nicht genau ({detail}): nur Ziffern und Punkte (6.21.4), nie »>=«, »*« oder »rc1«. Korrigieren.',
                          'Una versión de la línea {line} de la lista deseada no es exacta ({detail}): solo cifras y puntos (6.21.4), nunca « >= », « * » ni « rc1 ». Corríjala.'),
    ('wish', 'roots'): ('Un des cinq paquets que l’utilisateur lit manque dans la liste voulue ({detail}) : pdfminer-six, pdfplumber, pillow, pypdf et pypdfium2 doivent tous y être. Ajoutez la ligne qui manque.',
                        'One of the five packages the user reads is missing from the wanted list ({detail}): pdfminer-six, pdfplumber, pillow, pypdf and pypdfium2 must all be there. Add the missing line.',
                        'Eines der fünf Pakete, die der Benutzer liest, fehlt in der gewünschten Liste ({detail}): pdfminer-six, pdfplumber, pillow, pypdf und pypdfium2 müssen alle enthalten sein. Fehlende Zeile ergänzen.',
                        'Falta en la lista deseada uno de los cinco paquetes que el usuario lee ({detail}): pdfminer-six, pdfplumber, pillow, pypdf y pypdfium2 deben estar todos. Añada la línea que falta.'),
    ('lock', 'licence'): ('Une licence n’est pas dans la liste fermée, ligne {line} du verrou candidat ({detail}) : la roue déclare une licence que le paquet n’accepte pas (ni GPL, ni AGPL, ni « non commercial »). Choisissez une autre version, ou faites relire l’ajout de cette licence par la relecture de sécurité.',
                          'A licence is not in the closed list, line {line} of the candidate lock ({detail}): the wheel declares a licence the package does not accept (no GPL, no AGPL, no « non-commercial »). Choose another version, or have the security review read the addition of this licence.',
                          'Eine Lizenz steht nicht in der geschlossenen Liste, Zeile {line} der Kandidaten-Sperrdatei ({detail}): das Wheel deklariert eine Lizenz, die das Paket nicht akzeptiert (weder GPL noch AGPL noch »nicht kommerziell«). Andere Version wählen oder das Hinzufügen dieser Lizenz von der Sicherheitsprüfung lesen lassen.',
                          'Una licencia no está en la lista cerrada, línea {line} del bloqueo candidato ({detail}): la rueda declara una licencia que el paquete no acepta (ni GPL, ni AGPL, ni « no comercial »). Elija otra versión, o pida a la revisión de seguridad que lea la adición de esta licencia.'),
    ('lock', 'closure'): ('La roue {by} dépend de {name} (borne demandée : {bound}), qui n’est pas dans la liste voulue ({detail}) : le verrou doit être clos. L’outil ne choisit rien à votre place : ajoutez la ligne « pkg name={name} version=… » avec une version exacte qui satisfait cette borne (publiée depuis plus de 7 jours, non retirée) ; si le nom n’est pas dans la liste fermée, faites relire son ajout par la relecture de sécurité.',
                          'The wheel {by} depends on {name} (bound asked: {bound}), which is not in the wanted list ({detail}): the lock must be closed. The tool chooses nothing for you: add the line “pkg name={name} version=…” with an exact version that satisfies this bound (published more than 7 days ago, not withdrawn); if the name is not in the closed list, have its addition read by the security review.',
                          'Das Wheel {by} hängt von {name} ab (verlangte Grenze: {bound}), das nicht in der gewünschten Liste steht ({detail}): die Sperrdatei muss geschlossen sein. Das Werkzeug wählt nichts für Sie: die Zeile „pkg name={name} version=…“ mit einer genauen Version ergänzen, die diese Grenze erfüllt (vor mehr als 7 Tagen veröffentlicht, nicht zurückgezogen); steht der Name nicht in der geschlossenen Liste, das Hinzufügen von der Sicherheitsprüfung lesen lassen.',
                          'La rueda {by} depende de {name} (límite pedido: {bound}), que no está en la lista deseada ({detail}): el bloqueo debe estar cerrado. La herramienta no elige nada por usted: añada la línea « pkg name={name} version=… » con una versión exacta que cumpla ese límite (publicada hace más de 7 días, no retirada); si el nombre no está en la lista cerrada, pida a la revisión de seguridad que lea su adición.'),
    ('lock', 'outofbounds'): ('La version voulue de {name} ({version}) est hors des bornes de tools/requirements-optional.txt ({bound}) : le lanceur la refuserait ensuite. Choisissez une version dans ces bornes, ou faites relire les bornes par la relecture de sécurité. Rien n’a été demandé au réseau.',
                              'The wanted version of {name} ({version}) is outside the bounds of tools/requirements-optional.txt ({bound}): the launcher would refuse it afterwards. Choose a version within these bounds, or have the bounds read by the security review. Nothing has been asked of the network.',
                              'Die gewünschte Version von {name} ({version}) liegt außerhalb der Grenzen von tools/requirements-optional.txt ({bound}): der Starter würde sie danach ablehnen. Eine Version innerhalb dieser Grenzen wählen oder die Grenzen von der Sicherheitsprüfung lesen lassen. Dem Netz wurde nichts angefragt.',
                              'La versión deseada de {name} ({version}) está fuera de los límites de tools/requirements-optional.txt ({bound}): el lanzador la rechazaría después. Elija una versión dentro de esos límites, o pida a la revisión de seguridad que lea los límites. No se ha pedido nada a la red.'),
    ('lock', 'requires'): ('Les dépendances déclarées par une roue sont mal écrites ou hors de la liste fermée, ligne {line} du verrou candidat ({detail}). Choisissez une autre version, ou faites relire la liste fermée par la relecture de sécurité.',
                           'The dependencies declared by a wheel are badly written or outside the closed list, line {line} of the candidate lock ({detail}). Choose another version, or have the closed list read by the security review.',
                           'Die von einem Wheel deklarierten Abhängigkeiten sind falsch geschrieben oder außerhalb der geschlossenen Liste, Zeile {line} der Kandidaten-Sperrdatei ({detail}). Andere Version wählen oder die geschlossene Liste von der Sicherheitsprüfung lesen lassen.',
                           'Las dependencias declaradas por una rueda están mal escritas o fuera de la lista cerrada, línea {line} del bloqueo candidato ({detail}). Elija otra versión, o pida a la revisión de seguridad que lea la lista cerrada.'),
    ('lock', 'floor'): ('Le plancher de tools/requirements-optional.txt est au-dessus de la version voulue ({detail}). Choisissez une version plus récente, ou faites relire ce plancher par la relecture de sécurité.',
                        'The floor in tools/requirements-optional.txt is above the wanted version ({detail}). Choose a newer version, or have that floor read by the security review.',
                        'Die Untergrenze in tools/requirements-optional.txt liegt über der gewünschten Version ({detail}). Eine neuere Version wählen oder diese Untergrenze von der Sicherheitsprüfung lesen lassen.',
                        'El mínimo de tools/requirements-optional.txt está por encima de la versión deseada ({detail}). Elija una versión más reciente, o pida a la revisión de seguridad que lea ese mínimo.'),
    ('lock', 'nofloor'): ('Le paquet {name} n’a pas de plancher dans tools/requirements-optional.txt, le seul endroit où la suite les tient. Ajoutez-y sa ligne (avec la relecture de sécurité), puis relancez. Rien n’a été demandé au réseau.',
                          'The package {name} has no floor in tools/requirements-optional.txt, the only place where the suite keeps them. Add its line there (with the security review), then run again. Nothing has been asked of the network.',
                          'Das Paket {name} hat keine Untergrenze in tools/requirements-optional.txt, dem einzigen Ort, an dem die Suite sie hält. Dort seine Zeile ergänzen (mit der Sicherheitsprüfung) und neu starten. Dem Netz wurde nichts angefragt.',
                          'El paquete {name} no tiene mínimo en tools/requirements-optional.txt, el único lugar donde la suite los guarda. Añada allí su línea (con la revisión de seguridad) y vuelva a ejecutar. No se ha pedido nada a la red.'),
    ('lock', 'floorsfile'): ('Le fichier des bornes tools/requirements-optional.txt est illisible ou refusé ({detail}) : son en-tête dit la forme exacte. Corrigez-le puis relancez. Rien n’a été demandé au réseau.',
                             'The bounds file tools/requirements-optional.txt is unreadable or refused ({detail}): its header gives the exact form. Fix it, then run again. Nothing has been asked of the network.',
                             'Die Grenzdatei tools/requirements-optional.txt ist unlesbar oder abgelehnt ({detail}): ihr Kopf nennt die genaue Form. Korrigieren und neu starten. Dem Netz wurde nichts angefragt.',
                             'El archivo de límites tools/requirements-optional.txt es ilegible o rechazado ({detail}): su encabezado da la forma exacta. Corríjalo y vuelva a ejecutar. No se ha pedido nada a la red.'),
    ('lock', 'total'): ('Le total des fichiers dépasse le plafond de 200 Mo du paquet ({detail}). Choisissez des versions plus petites, ou faites relire le plafond par la relecture de sécurité.',
                        'The total of the files is over the 200 MB ceiling of the package ({detail}). Choose smaller versions, or have the ceiling read by the security review.',
                        'Die Summe der Dateien übersteigt die Obergrenze von 200 MB des Pakets ({detail}). Kleinere Versionen wählen oder die Obergrenze von der Sicherheitsprüfung lesen lassen.',
                        'El total de los archivos supera el tope de 200 MB del paquete ({detail}). Elija versiones más pequeñas, o pida a la revisión de seguridad que lea el tope.'),
    ('lock', 'bytes'): ('La taille d’un fichier est hors bornes ({detail}) : une roue au plus 120 Mo, le Python au plus 40 Mo. Choisissez une autre version, ou faites relire la borne par la relecture de sécurité.',
                        'The size of a file is out of bounds ({detail}): a wheel at most 120 MB, Python at most 40 MB. Choose another version, or have the bound read by the security review.',
                        'Die Größe einer Datei liegt außerhalb der Grenzen ({detail}): ein Wheel höchstens 120 MB, Python höchstens 40 MB. Andere Version wählen oder die Grenze von der Sicherheitsprüfung lesen lassen.',
                        'El tamaño de un archivo está fuera de los límites ({detail}): una rueda como máximo 120 MB, Python como máximo 40 MB. Elija otra versión, o pida a la revisión de seguridad que lea el límite.'),
    ('wheel', 'forbidden'): ('La roue {name} {version} contient un fichier qui s’exécuterait au démarrage de Python ({detail}) : un fichier .pth, sitecustomize, usercustomize, ou un dossier .data à la racine. Le paquet n’en accepte jamais. Ne l’utilisez pas ; choisissez une autre version et signalez-le à la relecture de sécurité.',
                             'The wheel {name} {version} contains a file that would run when Python starts ({detail}): a .pth file, sitecustomize, usercustomize, or a .data folder at the root. The package never accepts any. Do not use it; choose another version and report it to the security review.',
                             'Das Wheel {name} {version} enthält eine Datei, die beim Start von Python ausgeführt würde ({detail}): eine .pth-Datei, sitecustomize, usercustomize oder einen .data-Ordner an der Wurzel. Das Paket akzeptiert so etwas nie. Nicht verwenden; andere Version wählen und es der Sicherheitsprüfung melden.',
                             'La rueda {name} {version} contiene un archivo que se ejecutaría al arrancar Python ({detail}): un archivo .pth, sitecustomize, usercustomize o una carpeta .data en la raíz. El paquete nunca los acepta. No la use; elija otra versión y comuníquelo a la revisión de seguridad.'),
    ('wheel', 'entry'): ('La roue {name} {version} contient un nom de fichier refusé ({detail}) : un chemin qui sort du dossier, un nom que Windows ramène à autre chose (point ou espace final, CON, NUL…), un doublon de casse ou un lien. Choisissez une autre version et signalez-le à la relecture de sécurité.',
                         'The wheel {name} {version} contains a refused file name ({detail}): a path that leaves the folder, a name Windows turns into another (trailing dot or space, CON, NUL…), a case duplicate or a link. Choose another version and report it to the security review.',
                         'Das Wheel {name} {version} enthält einen abgelehnten Dateinamen ({detail}): einen Pfad, der den Ordner verlässt, einen Namen, den Windows in einen anderen verwandelt (Punkt oder Leerzeichen am Ende, CON, NUL…), ein Groß-/Kleinschreibungs-Duplikat oder einen Link. Andere Version wählen und es der Sicherheitsprüfung melden.',
                         'La rueda {name} {version} contiene un nombre de archivo rechazado ({detail}): una ruta que sale de la carpeta, un nombre que Windows convierte en otro (punto o espacio final, CON, NUL…), un duplicado de mayúsculas o un enlace. Elija otra versión y comuníquelo a la revisión de seguridad.'),
    ('wheel', 'bounds'): ('La roue {name} {version} dépasse les bornes du paquet ({detail}) : trop de fichiers, un fichier trop gros ou une compression suspecte. Choisissez une autre version.',
                          'The wheel {name} {version} exceeds the bounds of the package ({detail}): too many files, a file that is too big or a suspicious compression. Choose another version.',
                          'Das Wheel {name} {version} überschreitet die Grenzen des Pakets ({detail}): zu viele Dateien, eine zu große Datei oder eine verdächtige Kompression. Andere Version wählen.',
                          'La rueda {name} {version} supera los límites del paquete ({detail}): demasiados archivos, un archivo demasiado grande o una compresión sospechosa. Elija otra versión.'),
    ('wheel', 'file'): ('Le fichier de la roue {name} {version} est illisible ou n’est pas une archive valide ({detail}). Réessayez le téléchargement ; si cela se répète, choisissez une autre version.',
                        'The file of the wheel {name} {version} is unreadable or not a valid archive ({detail}). Try the download again; if it repeats, choose another version.',
                        'Die Datei des Wheels {name} {version} ist unlesbar oder kein gültiges Archiv ({detail}). Download erneut versuchen; wiederholt es sich, andere Version wählen.',
                        'El archivo de la rueda {name} {version} es ilegible o no es un archivo válido ({detail}). Repita la descarga; si se repite, elija otra versión.'),
    ('wheel', 'metadata'): ('La roue {name} {version} n’a pas les fiches de description attendues, ou elles ne correspondent pas à son nom ou à sa version ({detail}). Choisissez une autre version.',
                            'The wheel {name} {version} does not have the expected description files, or they do not match its name or version ({detail}). Choose another version.',
                            'Das Wheel {name} {version} hat nicht die erwarteten Beschreibungsdateien, oder sie passen nicht zu seinem Namen oder seiner Version ({detail}). Andere Version wählen.',
                            'La rueda {name} {version} no tiene los archivos de descripción esperados, o no coinciden con su nombre o versión ({detail}). Elija otra versión.'),
    ('wheel', 'tag'): ('L’étiquette de la roue {name} {version} ne correspond pas à son nom de fichier ou n’est pas admise ({detail}). Choisissez une autre version.',
                       'The tag of the wheel {name} {version} does not match its file name or is not allowed ({detail}). Choose another version.',
                       'Das Tag des Wheels {name} {version} passt nicht zu seinem Dateinamen oder ist nicht erlaubt ({detail}). Andere Version wählen.',
                       'La etiqueta de la rueda {name} {version} no coincide con su nombre de archivo o no está admitida ({detail}). Elija otra versión.'),
    ('wheel', 'requires'): ('Les dépendances que la roue {name} {version} déclare ne se lisent pas, ou ne tiennent pas dans le verrou ({detail}). Choisissez une autre version, ou ajoutez ce qui manque à la liste voulue.',
                            'The dependencies the wheel {name} {version} declares cannot be read, or do not fit in the lock ({detail}). Choose another version, or add what is missing to the wanted list.',
                            'Die vom Wheel {name} {version} deklarierten Abhängigkeiten sind nicht lesbar oder passen nicht in die Sperrdatei ({detail}). Andere Version wählen oder das Fehlende in die gewünschte Liste aufnehmen.',
                            'Las dependencias que declara la rueda {name} {version} no se pueden leer, o no caben en el bloqueo ({detail}). Elija otra versión, o añada lo que falta a la lista deseada.'),
    ('wheel', 'embeds-unread'): ('La roue {name} {version} porte plusieurs textes de licence, dont certains ne disent pas laquelle : {files}. Jetons déjà annoncés par la roue elle-même : {read}. Lisez ces textes, puis ajoutez à la liste voulue la ligne « embeds name={name} licence=A+B » (jetons de la liste fermée : {allowed} ; joints par « + », au moins ceux déjà annoncés). Rien n’a été écrit.',
                                 'The wheel {name} {version} carries several licence texts, some of which do not say which one: {files}. Tokens the wheel already announces itself: {read}. Read these texts, then add to the wanted list the line “embeds name={name} licence=A+B” (tokens of the closed list: {allowed}; joined by “+”, at least those already announced). Nothing was written.',
                                 'Das Wheel {name} {version} enthält mehrere Lizenztexte, von denen einige nicht sagen, welche: {files}. Vom Wheel selbst bereits angekündigte Kürzel: {read}. Lesen Sie diese Texte und fügen Sie der gewünschten Liste die Zeile „embeds name={name} licence=A+B“ hinzu (Kürzel der geschlossenen Liste: {allowed}; mit „+“ verbunden, mindestens die bereits angekündigten). Nichts wurde geschrieben.',
                                 'La rueda {name} {version} lleva varios textos de licencia, algunos de los cuales no dicen cuál: {files}. Códigos que la propia rueda ya anuncia: {read}. Lea esos textos y añada a la lista deseada la línea « embeds name={name} licence=A+B » (códigos de la lista cerrada: {allowed}; unidos por « + », al menos los ya anunciados). No se ha escrito nada.'),
    ('wheel', 'embeds-contradicts'): ('La liste voulue dit « embeds={hand} » pour {name} {version}, mais la roue annonce : {read} (textes : {files}). Corrigez ou retirez la ligne « embeds » de cette bibliothèque : une valeur écrite à la main ne contredit jamais ce que la roue annonce. Rien n’a été écrit.',
                                     'The wanted list says “embeds={hand}” for {name} {version}, but the wheel announces: {read} (texts: {files}). Fix or remove the “embeds” line of this library: a value written by hand never contradicts what the wheel announces. Nothing was written.',
                                     'Die gewünschte Liste sagt „embeds={hand}“ für {name} {version}, das Wheel kündigt aber an: {read} (Texte: {files}). Zeile „embeds“ dieser Bibliothek korrigieren oder entfernen: ein von Hand geschriebener Wert widerspricht nie dem, was das Wheel ankündigt. Nichts wurde geschrieben.',
                                     'La lista deseada dice « embeds={hand} » para {name} {version}, pero la rueda anuncia: {read} (textos: {files}). Corrija o quite la línea « embeds » de esta biblioteca: un valor escrito a mano nunca contradice lo que anuncia la rueda. No se ha escrito nada.'),
    ('wheel', 'licence'): ('La licence de la roue {name} {version} manque ou n’est pas acceptée ({detail}) : une déclaration de licence de la liste fermée et le texte de la licence dans la roue sont exigés (deux textes pour une roue qui embarque d’autres composants). Choisissez une autre version, ou faites relire la règle par la relecture de sécurité.',
                           'The licence of the wheel {name} {version} is missing or not accepted ({detail}): a licence declaration from the closed list and the licence text inside the wheel are required (two texts for a wheel that bundles other components). Choose another version, or have the rule read by the security review.',
                           'Die Lizenz des Wheels {name} {version} fehlt oder wird nicht akzeptiert ({detail}): eine Lizenzangabe aus der geschlossenen Liste und der Lizenztext im Wheel sind erforderlich (zwei Texte bei einem Wheel, das weitere Komponenten enthält). Andere Version wählen oder die Regel von der Sicherheitsprüfung lesen lassen.',
                           'La licencia de la rueda {name} {version} falta o no se acepta ({detail}): se exigen una declaración de licencia de la lista cerrada y el texto de la licencia dentro de la rueda (dos textos para una rueda que incluye otros componentes). Elija otra versión, o pida a la revisión de seguridad que lea la regla.'),
}


class RelockRefused(RuntimeError):
    """Un refus : un code FERMÉ (REASONS), le nom et la version (valeurs de la liste voulue) et un détail qui est lui-même un code fermé d'un autre module ; jamais un texte venu du réseau."""

    def __init__(self, code, name='', version='', detail='', line=0, date='', info=None):
        self.code = code if code in REASONS else 'io'
        self.name, self.version, self.detail, self.line, self.date = name, version, detail, line, date
        self.info = info or {}      # des valeurs DÉJÀ sûres (jetons de la liste fermée, noms de fichiers de forme simple) que la phrase montre
        RuntimeError.__init__(self, f'refaire le verrou refuse : {self.code}')

    def text(self, lang='fr'):
        """La phrase de l'écran : pour `wish`, `lock` et `wheel`, celle du SOUS-CODE (sa vraie cause et sa sortie), le sous-code restant entre parenthèses pour le compte rendu ; sinon celle du code."""
        sub = (self.detail or '').split(':')[0]
        row = SUB.get((self.code, sub)) or FAIL[self.code]
        line = self.line or (int(self.detail.split(':')[1]) if ':' in (self.detail or '') and self.detail.split(':')[1].isdigit() else 0)
        return row[LANGS.index(lang)].format(name=self.name, version=self.version, detail=self.detail, line=line, days=MIN_AGE_DAYS, date=self.date, floor=python_floor.MIN_PYTHON[1], **{'files': '-', 'read': '-', 'hand': '-', 'allowed': ', '.join(pkg_lock.LICENCES), 'by': '-', 'bound': '-', **self.info})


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
    """La liste voulue de celui qui prépare : un petit fichier ASCII STRICT ; { python: { version, licence }, packages: { nom: { version, embeds } } } ou RelockRefused('wish', detail=code fermé).
        wish format=1
        python version=3.X.N licence=A+B
        pkg name=… version=…                           (triés par nom, les cinq que l'utilisateur lit y sont tous)
        embeds name=… licence=A+B                      (FACULTATIF, après les lignes pkg, triées par nom : ce qu'une roue embarque quand ses textes de licence ne le disent pas ; jamais « - »)
    Le plancher n'y est pas : il est lu dans tools/requirements-optional.txt (read_floors)."""
    def refuse(code, line=0):
        raise RelockRefused('wish', detail=code, line=line)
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
        refuse('format', 1 + text.count('\n') if text.endswith('\n\n') else 0)
    lines = text[:-1].split('\n')
    if len(lines) < 3 or lines[0] != 'wish format=1':
        refuse('format', 1)
    py = _fields(lines[1], ('version', 'licence')) if lines[1].startswith('python ') else None
    if not py or pkg_lock.python_minor(py['version']) is None:
        refuse('python', 2)
    try:
        licence = pkg_lock._licences(py['licence'], 0)
    except pkg_lock.LockRefused:
        refuse('licence', 2)
    if not licence:
        refuse('licence', 2)
    packages, last, hand, last_hand = {}, '', {}, ''
    for number, line in enumerate(lines[2:], 3):
        if line.startswith('embeds '):
            f = _fields(line, ('name', 'licence'))
            if not f:
                refuse('format', number)
            if f['name'] not in packages or f['name'] <= last_hand:
                refuse('name', number)
            try:
                tokens = pkg_lock._licences(f['licence'], 0)
            except pkg_lock.LockRefused:
                refuse('licence', number)
            if not tokens:
                refuse('licence', number)
            last_hand = f['name']
            hand[f['name']] = tokens
            continue
        f = _fields(line, ('name', 'version')) if line.startswith('pkg ') and not hand else None
        if not f:
            refuse('format', number)
        if f['name'] not in pkg_lock.NAMES or f['name'] <= last:
            refuse('name', number)
        if not pkg_lock._VERSION.fullmatch(f['version']):
            refuse('version', number)
        last = f['name']
        packages[f['name']] = {'version': f['version'], 'embeds': ()}
    for name, tokens in hand.items():
        packages[name]['embeds'] = tokens
    missing = [r for r in pkg_lock.ROOTS if r not in packages]
    if missing:
        raise RelockRefused('wish', detail='roots:' + missing[0], line=0)
    return {'python': {'version': py['version'], 'licence': licence}, 'packages': packages}


def read_floors(wish, path=None):
    """Le plancher de chaque paquet du verrou : pour les cinq que l'utilisateur lit, le minimum de tools/requirements-optional.txt (le SEUL endroit où la suite tient ses planchers : pdf_guard et le script d'installation le lisent aussi) ;
    pour les autres (la fermeture), leur version voulue. RelockRefused('lock') AVANT tout réseau : fichier des bornes refusé, un des cinq qui n'y est pas, ou une version voulue hors des bornes du fichier (minimum inclus, maximum exclu) : le refus nomme le paquet."""
    try:
        minima = {pkg_lock.normalize(n): (lo, hi) for n, lo, hi in optional_libs.minima(optional_libs.load(path))}
    except ValueError:
        raise RelockRefused('lock', detail='floorsfile') from None
    floors = {}
    for name, p in wish['packages'].items():
        if name in pkg_lock.ROOTS and name not in minima:
            raise RelockRefused('lock', name, p['version'], 'nofloor')
        if name in pkg_lock.ROOTS:
            lo, hi = minima[name]
            bound = f'>={lo}' + (f',<{hi}' if hi else '')
            if not pkg_wheel.satisfied(p['version'], bound):      # une version que le lanceur refuserait ensuite (« trop ancienne » ou « trop récente ») : attrapée ICI, avant toute question
                raise RelockRefused('lock', name, p['version'], 'outofbounds', info={'bound': bound})
        floors[name] = minima[name][0] if name in pkg_lock.ROOTS else p['version']
    return floors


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


def _rank(tag, minor):
    if tag == f'cp3{minor}-cp3{minor}-win_amd64':
        return 0
    if tag == 'py3-none-win_amd64':
        return 1
    m = re.fullmatch(r'cp3([0-9]{1,2})-abi3-win_amd64', tag)
    if m:
        return 2 + minor - int(m.group(1))
    return 30 if tag == 'py3-none-any' else 99


def pick(meta, name, version, now, minor):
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
            pkg_lock._wheel_url(f['url'], name, version, 0, minor)
        except pkg_lock.LockRefused:
            continue
        tag = '-'.join(f['url'].rsplit('/', 1)[1][:-4].split('-')[2:])
        if best is None or _rank(tag, minor) < best[0]:
            best = (_rank(tag, minor), f)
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
        raise RelockRefused('fresh', name, version, date=(uploaded + datetime.timedelta(days=MIN_AGE_DAYS)).strftime('%Y-%m-%d'))
    return {'name': name, 'version': version, 'file': f['url'].rsplit('/', 1)[1], 'url': f['url'], 'size': size, 'sha256': sha, 'uploaded': uploaded.strftime('%Y-%m-%d'), 'age': age.days}


def _powershell_path():
    """Le chemin ABSOLU de powershell.exe (le dossier système de Windows, pas son nom : CreateProcess chercherait d'abord dans le dossier courant, où celui qui prépare lance l'outil) ; None hors de Windows."""
    if os.name != 'nt':
        return None
    import ctypes
    buf = ctypes.create_unicode_buffer(260)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(buf, 260):
        return None
    return os.path.join(buf.value, 'WindowsPowerShell', 'v1.0', 'powershell.exe')


def powershell_signer(path):
    """(état, sujet du signataire) d'un fichier : Get-AuthenticodeSignature de PowerShell (Windows seulement) ; le chemin est celui d'un fichier de CE module, jamais un nom venu d'une archive.
    Avec -Command, ce qui suit est COLLÉ au texte de la commande : le chemin y est donc écrit entre apostrophes (les siennes doublées), jamais passé comme un argument."""
    exe = _powershell_path()
    if exe is None or not os.path.isfile(exe):
        return ('NotSupported', '')
    script = ("& { param($p) $s = Get-AuthenticodeSignature -LiteralPath $p; [Console]::Out.Write($s.Status.ToString() + '|' + $(if ($s.SignerCertificate) { $s.SignerCertificate.Subject } else { '' })) } '"
              + path.replace("'", "''") + "'")
    try:
        r = subprocess.run([exe, '-NoProfile', '-NonInteractive', '-Command', script], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ('Error', '')
    status, _, subject = r.stdout.strip().partition('|')
    return (status[:40], subject[:400])


def subject_elements(subject):
    """Les éléments d'un sujet de certificat (« CN=…, O=…, C=US ») coupés sur les virgules HORS guillemets et non échappées : un champ entre guillemets qui contiendrait « , O=Python Software Foundation » reste UN élément (celui du CN)."""
    out, cur, quoted, escaped = [], '', False, False
    for ch in subject:
        if escaped:
            cur += ch
            escaped = False
        elif ch == '\\':
            cur += ch
            escaped = True
        elif ch == '"':
            cur += ch
            quoted = not quoted
        elif ch == ',' and not quoted:
            out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    out.append(cur.strip())
    return out


MAX_SIGNED = 200      # au plus 200 binaires dans l'archive du Python
SIGNED_EXT = ('.exe', '.dll', '.pyd')
MICROSOFT = ('vcruntime140.dll', 'vcruntime140_1.dll', 'msvcp140.dll', 'ucrtbase.dll')      # le runtime Visual C++ : signé Microsoft Corporation, listé PAR NOM (à relire par la relecture de sécurité), tout le reste doit l'être par la PSF
_SAFE = re.compile(r'[A-Za-z0-9_.-]{1,60}')


def check_signatures(zip_path, version, workdir, signer):
    """Authenticode de TOUS les .exe, .dll et .pyd de l'archive du Python : chacun « Valid », signé par la Python Software Foundation (sauf les DLL du runtime Visual C++, par nom : Microsoft Corporation) ;
    python.exe, pythonw.exe et python3NN.dll doivent y être. Rend { signés: n, binaires: m, fichiers: { nom: état }, hors: [noms non couverts, jusqu'à 12] } ou RelockRefused('signature' / 'python')."""
    must = list(SIGNED) + [f"python{version.split('.')[0]}{version.split('.')[1]}.dll"]
    states, outside = {}, []
    try:
        with zip_guard.open_zip(zip_path) as z:
            infos, _ = pkg_wheel.check_entries(z)
            files = [i for i in infos if not i.orig_filename.endswith('/')]
            binaries = [i for i in files if i.orig_filename.lower().endswith(SIGNED_EXT)]
            if len(binaries) > MAX_SIGNED or any(m not in {i.orig_filename for i in binaries} for m in must):
                raise RelockRefused('signature', detail='missing')
            outside = [i.orig_filename for i in files if not i.orig_filename.lower().endswith(SIGNED_EXT) and _SAFE.fullmatch(i.orig_filename)][:12]
            for k, info in enumerate(binaries):
                name = info.orig_filename
                if info.file_size > 20 * 1024 ** 2:
                    raise RelockRefused('signature', detail='size')
                target = os.path.join(workdir, f'{k}{os.path.splitext(name)[1].lower()}')
                with z.open(info) as src, open(target, 'xb') as dst:
                    data = src.read(info.file_size + 1)
                    if len(data) != info.file_size:
                        raise RelockRefused('signature', detail='size')
                    dst.write(data)
                status, subject = signer(target)
                org = 'O=Microsoft Corporation' if name.lower() in MICROSOFT else 'O=Python Software Foundation'
                shown = (status if re.fullmatch(r'[A-Za-z]{1,40}', status or '') else 'unknown') + (':' + name if _SAFE.fullmatch(name) else '')
                if status != 'Valid' or org not in subject_elements(subject):
                    raise RelockRefused('signature', detail=shown)
                states[name] = status
    except pkg_wheel.WheelRefused:
        raise RelockRefused('python', detail='archive') from None
    except (zipfile.BadZipFile, OSError):
        raise RelockRefused('python', detail='archive') from None
    return {'signed': len(states), 'binaries': len(binaries), 'files': states, 'outside': outside}


def _shown(path, target):
    """Un chemin dit RELATIF à la suite (.launcher\\relock\\…), jamais un chemin absolu du poste."""
    try:
        rel = os.path.relpath(path, os.path.dirname(HERE))
    except ValueError:      # un autre disque : jamais de chemin absolu
        rel = '..'
    return rel if not rel.startswith('..') and not os.path.isabs(rel) else os.path.join(os.path.basename(target), os.path.basename(path))


def lock_text(date, wish, python_item, wheels, floors):
    """Le verrou candidat, dans sa forme CANONIQUE (pkg_lock.canonical) : de ce que les roues DÉCLARENT et de la liste voulue ; { texte, verrou analysé } ou RelockRefused('lock')."""
    lock = {'date': date, 'python_version': wish['python']['version'],
            'python': {'version': wish['python']['version'], 'url': python_item['url'], 'size': python_item['size'], 'sha256': python_item['sha256'], 'licence': tuple(wish['python']['licence'])},
            'packages': {}, 'floors': {}}
    for name, w in wheels.items():
        lock['packages'][name] = {'version': w['version'], 'url': w['url'], 'size': w['size'], 'sha256': w['sha256'], 'licence': tuple(w['licence']),
                                  'embeds': tuple(w['embeds']), 'requires': tuple(w['requires'])}
        lock['floors'][name] = floors[name]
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


def relock(wish_path, *, ask=input, out=print, interactive=None, opener=None, clock=None, now=None, signer=powershell_signer, lang='fr', outdir=None, repo_lock=None, today=None, floors_path=None):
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
    floors = read_floors(wish, floors_path)      # avant tout réseau : un plancher qui manque se dit tout de suite
    names = sorted(wish['packages'])
    py_version = wish['python']['version']
    out(M['title'][L])
    out(M['wish'][L].format(file=os.path.basename(wish_path), py=py_version, n=len(names)))
    out(M['req1'][L])
    for n in names:
        out(M['req'][L].format(url=json_url(n, wish['packages'][n]['version'])))
    out(M['reqpy'][L].format(url=python_url(py_version)))
    out(M['hosts'][L].format(now=M['hosts_now'][L], next=M['hosts_next'][L]))
    out(M['rules'][L].format(days=MIN_AGE_DAYS))
    out(M['pyrule'][L].format(n=len(names)))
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
        meta, why = safe_json.loads_strict(raw, MAX_JSON)      # la réponse de PyPI est un JSON NON FIABLE : la garde est celle du dépôt (K469), jamais une garde de plus ici
        if why:
            raise RelockRefused('json', n, wish['packages'][n]['version'])
        items.append(pick(meta, n, wish['packages'][n]['version'], now(), pkg_lock.python_minor(py_version)))
    py_url = python_url(py_version)
    try:
        py_size = announced_size(py_url, opener)
    except RelockRefused as exc:
        raise RelockRefused(exc.code, 'python', py_version, exc.detail) from None
    py_item = {'name': 'python', 'version': py_version, 'file': py_url.rsplit('/', 1)[1], 'url': py_url, 'size': py_size, 'sha256': None}
    if not 1 <= py_item['size'] <= pkg_lock.MAX_PYTHON:
        raise RelockRefused('python', detail='size')
    total = py_item['size'] + sum(i['size'] for i in items)
    out(M['plan'][L].format(n=len(items) + 1, k=len(items), total=pkg_plan.size_text(total, lang)))
    out(M['rowpy'][L].format(file=py_item['file'], size=pkg_plan.size_text(py_item['size'], lang)))
    out(M['url'][L].format(url=py_item['url']))
    for i in items:
        out(M['row'][L].format(file=i['file'], version=i['version'], size=pkg_plan.size_text(i['size'], lang), uploaded=i['uploaded'], age=i['age'], sha=i['sha256']))
        out(M['url'][L].format(url=i['url']))
    if not yes(M['ask2'][L]):
        out(M['declined'][L])
        raise RelockRefused('declined')
    deadline = clock() + pkg_fetch.MAX_SECONDS      # l'échéance recommence APRÈS le second oui : lire le plan demi-heure ne fait pas perdre le téléchargement
    try:
        free = shutil.disk_usage(tempfile.gettempdir()).free
    except OSError:
        raise RelockRefused('io') from None
    if free < 2 * total + pkg_fetch.MARGIN:
        raise RelockRefused('fetch', detail='disk')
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
        cover = M['cover'][L].format(n=signed['signed'], m=signed['binaries'], rest=', '.join(signed['outside']) or '-')
        report.append(cover)
        report.append(M['sigs'][L])
        wheels = {}
        for n in names:
            w = got[n]
            try:
                r = pkg_wheel.inspect(w['path'], n, {'url': w['url'], 'version': w['version'], 'size': w['size']}, py_version, learn=True)
            except pkg_wheel.WheelRefused as exc:
                raise RelockRefused('wheel', n, w['version'], exc.code) from None
            try:      # ce que la roue embarque : LU dans ses textes de licence ; une valeur de la liste ne peut que compléter ce qui ne s'y lit pas, jamais le contredire
                embeds, how = pkg_wheel.judge_embeds(r['licence'], r['text_tokens'], tuple(wish['packages'][n]['embeds']))
            except pkg_wheel.EmbedsRefused as exc:
                raise RelockRefused('wheel', n, w['version'], 'embeds-' + exc.code, info={'files': ', '.join(exc.files) or '-', 'read': '+'.join(exc.read) or '-', 'hand': '+'.join(exc.hand) or '-',
                                                                                         'allowed': ', '.join(pkg_lock.LICENCES)}) from None
            wheels[n] = dict(w, requires=r['requires'], licence=r['licence'], embeds=embeds, how=how, specs=r['specs'])
            texts_read = ', '.join(pkg_wheel.shown(t) for t in sorted(r['text_tokens']))
            wheels[n]['texts'] = (len(r['text_tokens']), texts_read)
            report.append(f"{w['file']}: uploaded {w['uploaded']} ({w['age']} d), not yanked, sha256 PyPI == computed here, requires {','.join(r['requires']) or '-'}, licence {'+'.join(r['licence'])} (read from the wheel), "
                          f"embeds {'+'.join(embeds) or '-'} ({'read from the wheel' if how == 'read' else 'written by you in the wanted list'}), floor {floors[n]}, licence texts read {len(r['text_tokens'])}: {texts_read}")
        for n in names:      # une roue dépend d'un paquet que la liste ne porte pas : on dit LEQUEL et la borne que la roue demande (la liste ne résout rien à la place de celui qui prépare)
            for dep, spec in sorted(wheels[n]['specs'].items()):
                if dep not in wish['packages']:
                    raise RelockRefused('lock', dep, detail='closure', info={'by': n, 'bound': spec or '-'})
        report.append('only the licence texts of the dist-info are read: a text kept elsewhere in the wheel is not seen; the licence a text announces is its wheel author\'s word, never checked against the content')
        text, lock = lock_text((today() if today else datetime.date.today().isoformat()), wish, got['python'], wheels, floors)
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
        out(cover)
        out(M['sigs'][L])
        out(M['libpy'][L].format(version=py_version, licence='+'.join(wish['python']['licence']), origin=M['o_hand'][L]))
        for n in names:
            out(M['lib'][L].format(name=n, licence='+'.join(wheels[n]['licence']), embeds='+'.join(wheels[n]['embeds']) or M['o_none'][L], origin=M['o_read'][L] if wheels[n]['how'] == 'read' else M['o_hand'][L]))
            out(M['texts'][L].format(n=wheels[n]['texts'][0], names=wheels[n]['texts'][1]))
        out(M['texts_note'][L])
        out(M['done'][L].format(lock=_shown(lock_path, target), diff=_shown(diff_path, target)))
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
