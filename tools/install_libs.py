"""Installer les bibliothèques Python EN OPTION de la suite (SOG-0376) — lancé par l'UTILISATEUR, par installer_bibliotheques.cmd (Windows) ou installer_bibliotheques.sh (macOS / Linux) ; jamais par le lanceur ni par une page.

Pourquoi un script et pas un bouton : une page ou le lanceur qui installeraient du code pris sur le réseau auraient un pouvoir qu'ils n'ont pas (règle de tools/pdf_guard.py, avis de Sécurisation du 14/11/2026). La page DIT ce qui manque
(verbe `pdf/status`) ; ce script, lancé à la main, INSTALLE. Avis de Sécurisation du 16/11/2026, toutes les conditions sont tenues :
  · la liste et les bornes viennent du SEUL fichier tools/requirements-optional.txt, lu par tools/optional_libs.py (motif strict, liste fermée de noms ; une ligne -e, --index-url, URL, dépôt ou chemin refuse le fichier entier) ;
  · pas de --require-hashes (il gèlerait les correctifs de sécurité) ; à la place --only-binary :all: (aucun code de construction exécuté), --index-url https://pypi.org/simple, --isolated (ni variable PIP_* ni fichier de
    configuration de pip), --no-input ; l'option --allow-pip-config lève --isolated, jamais par défaut ;
  · pour l'utilisateur seulement (--user) ; dans un environnement virtuel --user est omis ; JAMAIS d'élévation, et refus d'être lancé en administrateur ou en root ;
  · toujours « python -m pip », avec -P (Python 3.11 et plus : ni le dossier du script ni le dossier courant ne sont cherchés), un dossier courant VIDE et neutre, sans variable PYTHON* ; jamais -I (il cacherait le dossier de
    l'utilisateur) ;
  · jamais de descente de version : une bibliothèque déjà PLUS RÉCENTE que le maximum du fichier est laissée telle quelle ; seules celles qui manquent ou sont trop anciennes sont passées à pip ;
  · le script dit l'interpréteur et sa version, les paquets et les versions prévus, d'où ils viennent, demande o/N (par défaut non), propose --dry-run (rien n'est lancé), et relit à la fin les versions réellement visibles ;
  · le groupe « pdf » est proposé d'abord ; le groupe « ocr » (lourd) À PART, par une seconde question ; la réponse par défaut est « non » aux deux.
Avec `--propose` (lancer.cmd / lancer.sh, avis de Sécurisation du 22/12/2026, conditions a à g) : UNE proposition de la lecture des PDF seulement (jamais l'OCR), avant le démarrage du lanceur :
  a. l'état est celui que lit déjà pdf_guard (versions lues dans un sous-processus `-I`, jugées contre les bornes du fichier) : ni réseau ni import des bibliothèques ; ce script est lui-même lancé sous `-I` ;
  b. la question et la réponse vivent ICI (ask) : seule la lettre exacte (o, y, j, s) accepte ; ligne vide, fin de saisie, autre mot ou délai sans réponse = refus ; aucun --yes ; lancer.* ne transmet jamais ses arguments ;
  c. stdin ET stdout sous un terminal, sinon rien n'est proposé et le lanceur démarre ; aucune session ne répond à la place de l'utilisateur ;
  d. la liste AVANT la réponse : interpréteur, chaque paquet avec sa borne et son état, la destination, les DEUX origines (pypi.org et files.pythonhosted.org), roues seulement ;
  e. « une seule fois » : le refus s'écrit dans `.launcher/libs_declined` (hors data/, hors git, jamais servi), lu comme simple PRÉSENCE : rien de son contenu n'est cru ;
  f. seulement par lancer.cmd / lancer.sh (donc lancer.command), ouverts à la main : jamais par le lanceur, le lanceur d'essai, launch_bare ni un appareil ;
  g. rien d'autre que la lecture des PDF.
Ce mode n'EMPÊCHE jamais le démarrage (il rend toujours 0 et avale toute erreur) ; il le retient seulement le temps de la question (120 s au plus) et, si l'utilisateur accepte, de pip.
Quatre langues (fr, en, de, es : la langue du système, ou --lang). Bibliothèque standard seulement."""
import argparse
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

if __name__ == '__main__':
    sys.dont_write_bytecode = True   # nothing beside the code until state_roots.bytecode_home says where the bytecode goes (an installed suite: the cache of the account)
import state_roots  # noqa: E402  (where the launcher's own folder is: beside the suite, or the user's when installed)
if __name__ == '__main__':
    state_roots.bytecode_home(os.path.dirname(HERE))
import net_hosts  # noqa: E402  (les hôtes dits dans `origins` : la table fermée PYTHON_LIBS)
import optional_libs  # noqa: E402
import pdf_guard  # noqa: E402
import python_floor  # noqa: E402  (les versions de Python du groupe OCR, I79)

INDEX = 'https://pypi.org/simple'
OPTIONAL = ('ocr',)      # les groupes dont l'absence n'est pas un échec : l'OCR (lourd, rarement utile, jamais pour voir les cartes) ; le groupe « pdf » ne l'est jamais
BAR = '!' * 72      # le bandeau d'avertissement : des lignes pleines de « ! », impossibles à prendre pour une ligne de plus
PIP_FLAGS = ('--only-binary', ':all:', '--index-url', INDEX, '--no-input', '--disable-pip-version-check', '--no-warn-script-location')      # --no-warn-script-location : pip avertit que des PROGRAMMES (scripts) installés sont dans un dossier hors du PATH ; la suite n'en lance aucun, elle importe des bibliothèques
TITLES = {'pdf': ('lecture des PDF', 'reading PDFs', 'Lesen von PDF', 'lectura de PDF'),
          'ocr': ('OCR des constructeurs de poste (lourd)', 'OCR for the workstation builders (heavy)', 'OCR für die Rechner-Builder (schwer)', 'OCR de los constructores del equipo (pesado)')}
YES = {'fr': ('o', 'oui'), 'en': ('y', 'yes'), 'de': ('j', 'ja'), 'es': ('s', 'si', 'sí')}
YES_ONE = {'fr': 'o', 'en': 'y', 'de': 'j', 'es': 's'}      # la proposition du premier lancement (--propose) : SEULE cette lettre accepte, jamais « oui », « yes »…
NO_PIP = 3      # le code de sortie « pip absent » : ni un succès (0), ni un échec de pip (1), ni un refus du script (2) ; rien n'a été lancé
PIP_PROBE = 'import importlib.util, sys; sys.exit(0 if importlib.util.find_spec("pip") else %d)' % NO_PIP      # la question posée au Python de l'installation : le module pip existe-t-il ?
PROPOSE_WAIT = 120      # secondes : sans réponse, c'est un refus (la proposition ne retient jamais le démarrage du lanceur)
STATE_FILE = os.path.join(state_roots.launcher(os.path.dirname(HERE)), 'libs_declined')      # le refus, écrit une fois : hors de data/, ignoré par git (.launcher/), jamais servi (un dossier « . ») ; lu comme simple présence
_asked = {'timed_out': False}
LANGS = ('fr', 'en', 'de', 'es')
M = {      # [fr, en, de, es]
    'python': ('Python : {py} (version {v})', 'Python: {py} (version {v})', 'Python: {py} (Version {v})', 'Python: {py} (versión {v})'),
    'paths': ('Dossier des commandes : {scripts}', 'Command directory: {scripts}', 'Verzeichnis der Befehle: {scripts}', 'Directorio de comandos: {scripts}'),
    'path_warning': ('Ce dossier manque au PATH : les commandes installees ne seront pas trouvees directement. Les imports Python ne dependent pas du PATH.',
                     'This directory is missing from PATH: installed commands cannot be found directly. Python imports do not depend on PATH.',
                     'Dieses Verzeichnis fehlt im PATH: installierte Befehle werden nicht direkt gefunden. Python-Importe haengen nicht vom PATH ab.',
                     'Este directorio falta en PATH: los comandos instalados no se encuentran directamente. Las importaciones de Python no dependen de PATH.'),
    'admin': ('Ce script s’utilise sans droits d’administrateur (il installe pour votre compte seulement) : fermez cette fenêtre et relancez-le comme un utilisateur ordinaire.',
              'This script is run without administrator rights (it installs for your account only): close this window and run it again as an ordinary user.',
              'Dieses Skript läuft ohne Administratorrechte (es installiert nur für Ihr Konto): Fenster schließen und als normaler Benutzer neu starten.',
              'Este script se usa sin derechos de administrador (instala solo para su cuenta): cierre esta ventana y vuelva a lanzarlo como usuario normal.'),
    'refused': ('Le fichier des bornes (tools/requirements-optional.txt) est refusé : {why}. Rien n’est installé.', 'The bounds file (tools/requirements-optional.txt) is refused: {why}. Nothing is installed.',
                'Die Datei der Grenzen (tools/requirements-optional.txt) wird abgelehnt: {why}. Es wird nichts installiert.', 'El archivo de límites (tools/requirements-optional.txt) se rechaza: {why}. No se instala nada.'),
    'managed': ('Ce Python est géré par un autre outil (Homebrew, par exemple) : pip refuse d’y installer (« externally-managed-environment », PEP 668), et ce script ne force jamais cette interdiction. Les bibliothèques seront posées dans un dossier de la suite, propre à cette version de Python : {target}',
                'This Python is managed by another tool (Homebrew, for example): pip refuses to install into it ("externally-managed-environment", PEP 668), and this script never forces that refusal. The libraries will be put in a folder of the suite, specific to this Python version: {target}',
                'Dieses Python wird von einem anderen Werkzeug verwaltet (zum Beispiel Homebrew): pip weigert sich, dort zu installieren („externally-managed-environment“, PEP 668), und dieses Skript umgeht die Sperre nie. Die Bibliotheken werden in einem Ordner der Suite abgelegt, passend zu dieser Python-Version: {target}',
                'Este Python lo gestiona otra herramienta (Homebrew, por ejemplo): pip se niega a instalar en él («externally-managed-environment», PEP 668), y este script nunca fuerza esa prohibición. Las bibliotecas se pondrán en una carpeta de la suite, propia de esta versión de Python: {target}'),
    'group': ('Groupe « {title} »', 'Group “{title}”', 'Gruppe „{title}“', 'Grupo «{title}»'),
    'row': ('  {name:<22} installée : {have:<10} demandée : {want}   → {todo}', '  {name:<22} installed: {have:<10} wanted: {want}   → {todo}', '  {name:<22} installiert: {have:<10} verlangt: {want}   → {todo}', '  {name:<22} instalada: {have:<10} pedida: {want}   → {todo}'),
    'none': ('absente', 'absent', 'fehlt', 'ausente'),
    'do_install': ('à installer', 'to install', 'zu installieren', 'por instalar'),
    'do_upgrade': ('TROP ANCIENNE : à mettre à jour', 'TOO OLD: to upgrade', 'ZU ALT: zu aktualisieren', 'DEMASIADO ANTIGUA: por actualizar'),
    'do_ok': ('rien à faire', 'nothing to do', 'nichts zu tun', 'nada que hacer'),
    'do_new': ('plus récente que la borne : laissée telle quelle (jamais de descente de version)', 'newer than the bound: left as it is (a version is never lowered)',
               'neuer als die Grenze: bleibt unverändert (nie eine ältere Version)', 'más reciente que el límite: se deja tal cual (nunca se baja de versión)'),
    'source': ('Ces paquets viennent de {index} (PyPI), en versions précompilées seulement, pour votre compte seulement.', 'These packages come from {index} (PyPI), as prebuilt wheels only, for your account only.',
               'Diese Pakete kommen von {index} (PyPI), nur als fertige Wheels, nur für Ihr Konto.', 'Estos paquetes vienen de {index} (PyPI), solo como ruedas precompiladas, solo para su cuenta.'),
    'ask': ('Installer le groupe « {title} » ? [o/N] ', 'Install the group “{title}”? [y/N] ', 'Gruppe „{title}“ installieren? [j/N] ', '¿Instalar el grupo «{title}»? [s/N] '),
    'skipped': ('Groupe « {title} » : non installé.', 'Group “{title}”: not installed.', 'Gruppe „{title}“: nicht installiert.', 'Grupo «{title}»: no instalado.'),
    'dry': ('Essai à blanc : voici la commande, rien n’est lancé :', 'Dry run: this is the command, nothing is run:', 'Probelauf: dies ist der Befehl, nichts wird ausgeführt:', 'Ensayo: este es el comando, no se lanza nada:'),
    'nothing': ('Groupe « {title} » : rien à installer.', 'Group “{title}”: nothing to install.', 'Gruppe „{title}“: nichts zu installieren.', 'Grupo «{title}»: nada que instalar.'),
    'pip_failed': ('L’installation du groupe « {title} » a échoué (code {code}) : lisez les lignes de pip ci-dessus.', 'The installation of the group “{title}” failed (code {code}): read the pip lines above.',
                   'Die Installation der Gruppe „{title}“ ist fehlgeschlagen (Code {code}): lesen Sie die pip-Zeilen oben.', 'La instalación del grupo «{title}» ha fallado (código {code}): lea las líneas de pip de arriba.'),
    'python_range': ('Groupe « {title} » : il demande pour l’instant Python {lo} ou {hi} (ici {v}) ; il n’est pas proposé. Pour l’OCR, lancez la suite et ce script avec Python {hi}.',
                     'Group “{title}”: it needs Python {lo} or {hi} for now (here {v}); it is not offered. For the OCR, run the suite and this script with Python {hi}.',
                     'Gruppe „{title}“: sie verlangt vorerst Python {lo} oder {hi} (hier {v}); sie wird nicht angeboten. Für die OCR starten Sie die Suite und dieses Skript mit Python {hi}.',
                     'Grupo «{title}»: por ahora pide Python {lo} o {hi} (aquí {v}); no se ofrece. Para el OCR, lance la suite y este script con Python {hi}.'),
    'python_old': ('Python {v} est trop ancien : la suite demande Python 3.11 à 3.14. Rien n’est installé.', 'Python {v} is too old: the suite needs Python 3.11 to 3.14. Nothing is installed.',
                   'Python {v} ist zu alt: die Suite verlangt Python 3.11 bis 3.14. Es wird nichts installiert.', 'Python {v} es demasiado antiguo: la suite pide Python 3.11 a 3.14. No se instala nada.'),
    'no_pip_posix': ('Ce Python n’a pas pip, l’outil qui installe les bibliothèques. Installez le paquet « python3-pip » de votre système, puis relancez.',
                     'This Python has no pip, the tool that installs the libraries. Install the “python3-pip” package of your system, then run this again.',
                     'Dieses Python hat kein pip, das Werkzeug, das die Bibliotheken installiert. Installieren Sie das Paket „python3-pip“ Ihres Systems und starten Sie dann erneut.',
                     'Este Python no tiene pip, la herramienta que instala las bibliotecas. Instale el paquete «python3-pip» de su sistema y vuelva a lanzarlo.'),
    'no_pip_windows': ('Ce Python n’a pas pip, l’outil qui installe les bibliothèques. Réinstallez Python depuis python.org avec pip, ou utilisez un Python qui l’inclut, puis relancez.',
                       'This Python has no pip, the tool that installs the libraries. Reinstall Python from python.org with pip, or use a Python that includes it, then run this again.',
                       'Dieses Python hat kein pip, das Werkzeug, das die Bibliotheken installiert. Installieren Sie Python von python.org neu, mit pip, oder verwenden Sie ein Python, das es enthält, und starten Sie dann erneut.',
                       'Este Python no tiene pip, la herramienta que instala las bibliotecas. Reinstale Python desde python.org con pip, o use un Python que lo incluya, y vuelva a lanzarlo.'),
    'no_pip_mac': ('Ce Python n’a pas pip, l’outil qui installe les bibliothèques. Utilisez un Python qui l’inclut (celui de python.org ou celui de Homebrew), puis relancez.',
                   'This Python has no pip, the tool that installs the libraries. Use a Python that includes it (the one from python.org or the one from Homebrew), then run this again.',
                   'Dieses Python hat kein pip, das Werkzeug, das die Bibliotheken installiert. Verwenden Sie ein Python, das es enthält (das von python.org oder das von Homebrew), und starten Sie dann erneut.',
                   'Este Python no tiene pip, la herramienta que instala las bibliotecas. Use un Python que lo incluya (el de python.org o el de Homebrew) y vuelva a lanzarlo.'),
    'no_pip_venv': ('Cet environnement virtuel n’a pas pip, l’outil qui installe les bibliothèques. Recréez-le avec pip, puis relancez.',
                    'This virtual environment has no pip, the tool that installs the libraries. Create it again with pip, then run this again.',
                    'Diese virtuelle Umgebung hat kein pip, das Werkzeug, das die Bibliotheken installiert. Erstellen Sie sie mit pip neu und starten Sie dann erneut.',
                    'Este entorno virtual no tiene pip, la herramienta que instala las bibliotecas. Vuelva a crearlo con pip y vuelva a lanzarlo.'),
    'alert_head': ('ATTENTION', 'WARNING', 'ACHTUNG', 'ATENCIÓN'),      # le bandeau d'avertissement (SOG-0754, 14/12/2026) : une version sous le plancher ou un groupe non offert ne se lisent jamais comme « rien à faire » ou « prêt »
    'alert_old': ('{name} {have} est SOUS le minimum de sécurité {want} (des correctifs publiés manquent) : à mettre à jour. Tant que ce n’est pas fait, la lecture des PDF qui l’utilise refuse.',
                  '{name} {have} is BELOW the security minimum {want} (published fixes are missing): it must be upgraded. Until then, the PDF reads that use it refuse to run.',
                  '{name} {have} liegt UNTER dem Sicherheitsminimum {want} (veröffentlichte Korrekturen fehlen): aktualisieren. Bis dahin verweigern die PDF-Lesungen, die sie verwenden.',
                  '{name} {have} está POR DEBAJO del mínimo de seguridad {want} (faltan correcciones publicadas): hay que actualizarla. Mientras tanto, la lectura de PDF que la usa se niega.'),
    'alert_group': ('Groupe « {title} » : PAS PRÊT — {why}.', 'Group “{title}”: NOT READY — {why}.', 'Gruppe „{title}“: NICHT bereit — {why}.', 'Grupo «{title}»: NO LISTO — {why}.'),
    'notoffered': ('Groupe « {title} » : non offert avec ce Python (facultatif).', 'Group “{title}”: not offered with this Python (optional).', 'Gruppe „{title}“: mit diesem Python nicht angeboten (optional).', 'Grupo «{title}»: no se ofrece con este Python (opcional).'),      # jamais « prêt » pour un groupe que ce Python ne permet pas, même si ses bibliothèques s'y trouvent
    'declined': ('Groupe « {title} » : non installé, à votre demande.', 'Group “{title}”: not installed, at your request.', 'Gruppe „{title}“: auf Ihren Wunsch nicht installiert.', 'Grupo «{title}»: no instalado, a petición suya.'),      # un groupe FACULTATIF refusé à la question n'est pas un échec : une ligne, ni bandeau ni code 1 (le relais, 18/12/2026)
    'ocr_note': ('Ce groupe ne sert pas à voir les cartes : appuyez simplement sur Entrée pour le passer.', 'This group is not needed to see the charts: just press Enter to skip it.',
                 'Diese Gruppe wird nicht gebraucht, um die Karten zu sehen: drücken Sie einfach die Eingabetaste, um sie zu überspringen.', 'Este grupo no hace falta para ver las cartas: pulse simplemente Intro para saltarlo.'),
    'st_old': ('trop ancienne', 'too old', 'zu alt', 'demasiado antigua'),
    'st_new': ('trop récente', 'too new', 'zu neu', 'demasiado reciente'),
    'after': ('Versions visibles maintenant :', 'Versions visible now:', 'Jetzt sichtbare Versionen:', 'Versiones visibles ahora:'),
    'ready': ('Groupe « {title} » : prêt.', 'Group “{title}”: ready.', 'Gruppe „{title}“: bereit.', 'Grupo «{title}»: listo.'),
    'notready': ('Groupe « {title} » : pas prêt.', 'Group “{title}”: not ready.', 'Gruppe „{title}“: nicht bereit.', 'Grupo «{title}»: no listo.'),
    'restart': ('Si le lanceur tourne déjà, fermez sa fenêtre puis relancez-le (lancer.cmd sous Windows, lancer.command sous macOS) : il lit les versions au démarrage de la page.',
                'If the launcher is already running, close its window and start it again (lancer.cmd on Windows, lancer.command on macOS): it reads the versions when the page starts.',
                'Läuft der Starter schon, schließen Sie sein Fenster und starten Sie ihn neu (lancer.cmd unter Windows, lancer.command unter macOS): er liest die Versionen beim Start der Seite.',
                'Si el lanzador ya está en marcha, cierre su ventana y vuelva a lanzarlo (lancer.cmd en Windows, lancer.command en macOS): lee las versiones al abrir la página.'),
    'dest_user': ('Elles seraient posées pour votre compte seulement (--user), sans droits d’administrateur.', 'They would be put in place for your account only (--user), without administrator rights.',
                  'Sie würden nur für Ihr Konto abgelegt (--user), ohne Administratorrechte.', 'Se pondrían solo para su cuenta (--user), sin derechos de administrador.'),
    'dest_venv': ('Elles seraient posées dans l’environnement virtuel actif.', 'They would be put in place in the active virtual environment.',
                  'Sie würden in der aktiven virtuellen Umgebung abgelegt.', 'Se pondrían en el entorno virtual activo.'),
    'origins': ('Elles viennent des origines de PyPI : {hosts} (index : {index}) ; roues précompilées seulement : aucun code de construction n’est exécuté.',
                'They come from the origins of PyPI: {hosts} (index: {index}); prebuilt wheels only: no build code is run.',
                'Sie kommen von den Herkunftsorten von PyPI: {hosts} (Index: {index}); nur fertige Wheels: kein Build-Code wird ausgeführt.',
                'Vienen de los orígenes de PyPI: {hosts} (índice: {index}); solo ruedas precompiladas: no se ejecuta ningún código de construcción.'),
    'prop_say': ('Il manque des bibliothèques Python pour lire les cartes PDF (VAC, procédures).', 'Python libraries needed to read the PDF charts (VAC, procedures) are missing.',
                 'Zum Lesen der PDF-Karten (VAC, Verfahren) fehlen Python-Bibliotheken.', 'Faltan bibliotecas de Python para leer las cartas PDF (VAC, procedimientos).'),
    'prop_ask': ('Les installer maintenant ? [O/n]   (d : détails) ', 'Install them now? [Y/n]   (d: details) ', 'Jetzt installieren? [J/n]   (d: Details) ', '¿Instalarlas ahora? [S/n]   (d: detalles) '),
    'prop_alone': ('Vous seul répondez, dans cette fenêtre : Entrée, « o » ou « oui » installent ; « n » ou tout autre mot refuse ; {wait} secondes sans réponse : rien n’est installé. Cette proposition n’est faite qu’une fois.',
                   'Only you answer, in this window: Enter, “y” or “yes” install; “n” or any other word refuses; {wait} seconds without an answer: nothing is installed. This offer is made only once.',
                   'Nur Sie antworten, in diesem Fenster: Enter, „j“ oder „ja“ installieren; „n“ oder jedes andere Wort lehnt ab; {wait} Sekunden ohne Antwort: es wird nichts installiert. Dieses Angebot wird nur einmal gemacht.',
                   'Solo usted responde, en esta ventana: Intro, «s» o «sí» instalan; «n» o cualquier otra palabra rechaza; {wait} segundos sin respuesta: no se instala nada. Esta propuesta se hace una sola vez.'),
    'prop_silence': ('Pas de réponse : rien n’est installé.', 'No answer: nothing is installed.', 'Keine Antwort: Es wird nichts installiert.', 'Sin respuesta: no se instala nada.'),
    'prop_later': ('Rien n’est installé. Plus tard : lancez installer_bibliotheques.', 'Nothing is installed. Later: run installer_bibliotheques.',
                   'Es wird nichts installiert. Später: starten Sie installer_bibliotheques.', 'No se instala nada. Más tarde: lance installer_bibliotheques.'),
    'prop_failed': ('La lecture des PDF n’est pas prête : le lanceur démarre quand même. Le prochain démarrage reproposera ; ou lancez installer_bibliotheques.',
                    'PDF reading is not ready: the launcher starts anyway. The next start will offer again; or run installer_bibliotheques.',
                    'PDF-Lesen ist nicht bereit: der Starter startet trotzdem. Der nächste Start bietet es erneut an; oder starten Sie installer_bibliotheques.',
                    'La lectura de PDF no está lista: el lanzador arranca igualmente. El próximo arranque lo volverá a proponer; o lance installer_bibliotheques.'),
}


def origins(lang):
    """La phrase des origines (`origins`) dans une langue : les hôtes viennent de la table fermée `net_hosts.PYTHON_LIBS`, l'index de INDEX ; jamais écrits dans la phrase."""
    return M['origins'][LANGS.index(lang) if lang in LANGS else 0].format(hosts=', '.join(sorted(net_hosts.PYTHON_LIBS)), index=INDEX)


def language(forced=None, env=None):
    """fr | en | de | es : `--lang`, sinon la langue du système (LC_ALL, LC_MESSAGES, LANG, LANGUAGE ; sous Windows la langue de l'interface), sinon le français."""
    env = os.environ if env is None else env
    if forced in LANGS:
        return forced
    for key in ('LC_ALL', 'LC_MESSAGES', 'LANGUAGE', 'LANG'):
        code = str(env.get(key, ''))[:2].lower()
        if code in LANGS:
            return code
    if sys.platform == 'win32':
        try:
            import ctypes
            return {0x0c: 'fr', 0x09: 'en', 0x07: 'de', 0x0a: 'es'}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0xff, 'fr')
        except Exception:
            pass
    return 'fr'


def is_admin():
    """Vrai quand le script tourne avec des droits d'administrateur (Windows) ou en root (ailleurs) : il refuse alors de s'exécuter."""
    try:
        if sys.platform == 'win32':
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        return os.geteuid() == 0
    except Exception:
        return False


def in_venv():
    return sys.prefix != getattr(sys, 'base_prefix', sys.prefix)


def plan(group, have):
    """[(paquet, version lue, état, décision)] d'un groupe : install (absent) | upgrade (trop ancienne) | ok | new (plus récente que la borne : jamais de descente). Seuls install et upgrade sont donnés à pip."""
    out = []
    for pkg in group['packages']:
        state = pdf_guard.judge(pkg[0], have.get(pkg[0]))
        out.append((pkg, have.get(pkg[0]), state, {'missing': 'install', 'old': 'upgrade', 'ok': 'ok', 'new': 'new'}[state]))
    return out


def externally_managed(venv=None):
    """Vrai quand ce Python est « géré » par un autre outil (PEP 668 : le fichier EXTERNALLY-MANAGED à côté de la bibliothèque standard, Homebrew, Debian, Fedora…) : pip refuse d'y installer, même « --user ». Jamais dans un environnement virtuel (pip n'y regarde pas le fichier)."""
    if in_venv() if venv is None else venv:
        return False
    try:
        return os.path.exists(os.path.join(sysconfig.get_path('stdlib'), 'EXTERNALLY-MANAGED'))
    except Exception:
        return False


def pip_command(specs, py=None, venv=None, isolated=True, version=None, target=None):
    """La commande pip, sous forme de LISTE (jamais passée à un shell) : « python [-P] -m pip install … » ; --user hors d'un environnement virtuel ; --isolated sauf demande. `target` (SOG-0899 : Python géré par un autre
    outil) : « --upgrade --target <dossier de la suite> » à la place de --user, que pip n'oppose pas à l'interdiction de PEP 668 ; jamais --break-system-packages."""
    version = version or sys.version_info
    cmd = [py or sys.executable] + (['-P'] if tuple(version[:2]) >= (3, 11) else []) + ['-m', 'pip', 'install'] + list(PIP_FLAGS)
    if isolated:
        cmd.append('--isolated')
    if target:
        cmd += ['--upgrade', '--target', target]
    elif not (in_venv() if venv is None else venv):
        cmd.append('--user')
    return cmd + list(specs)


def no_pip_key(platform=None, venv=None):
    """La clé de la phrase « pip absent » : celle de l'environnement virtuel, sinon celle du système (Windows, macOS, le reste : le paquet « python3-pip » du système). Aucune commande n'y est inventée."""
    if in_venv() if venv is None else venv:
        return 'no_pip_venv'
    platform = sys.platform if platform is None else platform
    return 'no_pip_windows' if platform == 'win32' else 'no_pip_mac' if platform == 'darwin' else 'no_pip_posix'


KEEP_ENV = ('PYTHONUSERBASE',)      # le dossier « --user » de l'utilisateur : sans elle, la bibliothèque irait dans un autre site que celui que lit le lanceur


def clean_env(env=None):
    """L'environnement du sous-processus : celui de l'utilisateur sans aucune variable PYTHON* (PYTHONPATH, PYTHONHOME, PYTHONSTARTUP… ne détournent pas pip), sauf PYTHONUSERBASE, que l'utilisateur a posée pour dire où vont ses bibliothèques « --user » (celle que le lanceur lit aussi)."""
    return {k: v for k, v in (os.environ if env is None else env).items() if not k.upper().startswith('PYTHON') or k.upper() in KEEP_ENV}


def pip_present(py=None, version=None, env=None):
    """Vrai quand « python -m pip » trouvera pip : la même sonde que l'installation — même interpréteur, même -P, même environnement épuré, un dossier courant vide. Faux seulement sur la réponse nette de la sonde (code NO_PIP) :
    une sonde qui ne répond pas (délai, erreur du système) ne dit rien, pip est supposé là et l'installation dira elle-même ce qui ne va pas. Rien n'est importé ni lancé de pip."""
    version = version or sys.version_info
    cmd = [py or sys.executable] + (['-P'] if tuple(version[:2]) >= (3, 11) else []) + ['-c', PIP_PROBE]
    work = tempfile.mkdtemp(prefix='suite-libs-')
    try:
        return subprocess.run(cmd, cwd=work, env=clean_env(env), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30).returncode != NO_PIP
    except Exception:
        return True
    finally:
        shutil.rmtree(work, ignore_errors=True)


def scripts_directory():
    if in_venv():
        return sysconfig.get_path('scripts')
    if hasattr(sysconfig, 'get_preferred_scheme'):
        scheme = sysconfig.get_preferred_scheme('user')
    else:      # Python 3.8 / 3.9, encore acceptes par le lanceur
        scheme = 'osx_framework_user' if sys.platform == 'darwin' and getattr(sys, '_framework', None) else os.name + '_user'
    return sysconfig.get_path('scripts', scheme=scheme)


def flush_pending():
    """Vide ce qui a été TAPÉ AVANT la question (une frappe en avance pendant le démarrage : une Entrée ne doit jamais installer sans que la question ait été vue ; Sécurisation, 31 déc. 2026). Posix : termios.tcflush ; Windows : msvcrt.kbhit/getwch (borné) ; tout échec est ignoré."""
    try:
        if os.name == 'nt':
            import msvcrt
            for _ in range(10000):
                if not msvcrt.kbhit():
                    break
                msvcrt.getwch()
        else:
            import termios
            termios.tcflush(sys.stdin.fileno(), termios.TCIFLUSH)
    except Exception:
        pass


def ask_within(question, seconds, ask=input, flush=None):
    """La ligne tapée, TELLE QUELLE (« » : une vraie touche Entrée), ou None : fin de saisie, interruption, erreur de lecture, ou `seconds` sans réponse (31 déc. 2026, SOG-0997 : « O » est le défaut du consentement, mais seulement pour une vraie
    touche Entrée ; un silence n'est jamais un oui). La saisie est lue dans un fil à part, jamais attendue au-delà du délai (`_asked['timed_out']` le dit : le processus se termine alors sans attendre ce fil, __main__)."""
    box = []

    def read():
        try:
            if flush:
                try:
                    flush()      # juste avant la question : ce qui a été tapé avant elle n'est jamais une réponse
                except Exception:
                    pass
            box.append(ask(question))
        except (EOFError, KeyboardInterrupt, OSError, ValueError):
            box.append(None)
    th = threading.Thread(target=read, daemon=True, name='libs-propose-ask')
    th.start()
    th.join(seconds)
    if th.is_alive():
        _asked['timed_out'] = True
        return None
    return box[0] if box and isinstance(box[0], str) else None


def accepts(line, words):
    """Vrai si la ligne tapée accepte : une vraie touche Entrée (la ligne est EXACTEMENT « » : des espaces ne sont pas Entrée), la lettre du oui ou le mot entier (`words`, sans tenir compte de la casse) ; None (silence), « n » ou tout autre mot refusent."""
    return line is not None and (line == '' or line.strip().lower() in words)


def _details(L, rows, version, target, wait, alone):
    """Les détails de l'offre : l'interpréteur, le groupe, chaque paquet et sa borne, la destination, les origines (roues seulement) ; `alone` : ajoute qui répond et ce que vaut chaque réponse. Dits À LA DEMANDE (la touche « d ») et TOUJOURS au moment d'installer."""
    out = [M['python'][L].format(py=sys.executable, v='.'.join(map(str, version[:3]))), M['group'][L].format(title=TITLES['pdf'][L])]
    out += [M['row'][L].format(name=pkg[0], have=ver or M['none'][L], want=optional_libs.spec(pkg)[len(pkg[0]):], todo=M['do_' + todo][L]) for pkg, ver, _state, todo in rows]
    out.append(M['managed'][L].format(target=target) if target else M['dest_venv' if in_venv() else 'dest_user'][L])
    out.append(origins(LANGS[L]))
    if alone:
        out.append(M['prop_alone'][L].format(wait=wait))
    return out


def decline_once(path=None):
    """Écrit le refus : un fichier VIDE, créé s'il n'existe pas (jamais suivi s'il est un lien) ; une erreur d'écriture est avalée (la proposition se refera au prochain lancement)."""
    path = path or STATE_FILE
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        os.close(os.open(path, os.O_WRONLY | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o600))
    except OSError:
        pass


def propose(*, lang='fr', ask=input, out=print, have_of=None, run=subprocess.run, admin=None, version=None, managed=None, tty=None, state=None, wait=PROPOSE_WAIT, pip_of=None, platform=None, flush=None):
    """La proposition du premier lancement (--propose, conditions a à g de Sécurisation) : rend toujours 0 et avale toute erreur, pour ne jamais empêcher le démarrage du lanceur."""
    try:
        return _propose(lang, ask, out, have_of, run, admin, version, managed, tty, state, wait, pip_of, platform, flush_pending if (flush is None and ask is input) else flush)
    except Exception:
        return 0


def _propose(lang, ask, out, have_of, run, admin, version, managed, tty, state, wait, pip_of, platform, flush=None):
    if not ((sys.stdin.isatty() and sys.stdout.isatty()) if tty is None else tty):      # c : pas de question hors terminal (un tube, un sous-processus) : rien n'est proposé
        return 0
    version = tuple(version or sys.version_info)
    if version[:2] < python_floor.MIN_PYTHON or (is_admin() if admin is None else admin):
        return 0      # le lanceur démarre et dit ce qui manque ; ce script n'installe jamais pour l'administrateur
    path = state or STATE_FILE
    if os.path.lexists(path):      # e : la présence seule (rien de son contenu n'est cru)
        return 0
    try:
        groups = optional_libs.load()
    except ValueError:
        return 0
    group = next((g for g in groups if g['id'] == 'pdf'), None)      # g : la lecture des PDF et rien d'autre (jamais l'OCR)
    if group is None:
        return 0
    have = (have_of or pdf_guard.versions)([p[0] for p in group['packages']])      # a : l'état que lit pdf_guard (sous-processus -I), sans réseau ni import
    rows = plan(group, have)
    if not any(todo in ('install', 'upgrade') for *_x, todo in rows):
        return 0
    L = LANGS.index(lang if lang in LANGS else 'fr')
    title = TITLES['pdf'][L]
    say = lambda key, **kw: out(M[key][L].format(**kw))
    if not (pip_of or (lambda: pip_present(version=version)))():      # pip absent : rien à proposer ; la phrase le dit à la place de la question, UNE fois (la marque `libs_nopip`, à PART du refus : le pilote n'a rien refusé),
        said = os.path.join(os.path.dirname(path), 'libs_nopip')      # puis le silence tant que pip manque ; le jour où pip est là, la proposition se fait normalement, une fois, comme si rien n'avait été dit
        if not os.path.lexists(said):
            out('')
            say(no_pip_key(platform))
            decline_once(said)
        return 0
    target = optional_libs.suite_libs_dir(version) if (externally_managed() if managed is None else managed) else None
    out('')
    say('prop_say')      # UNE phrase, puis la question SEULE sur sa ligne (31 déc. 2026, SOG-0997 : la question ne se noie pas dans le texte) ; le détail est derrière « d »
    while True:
        answer = ask_within(M['prop_ask'][L], wait, ask, flush)      # b : la question et la réponse vivent ICI ; une VRAIE touche Entrée, la lettre du oui ou le mot entier accepte (le défaut est « O »), jamais un silence
        if answer is None:
            decline_once(path)
            say('prop_silence')
            return 0
        if answer.strip().lower() == 'd':
            for line in _details(L, rows, version, target, wait, True):
                out(line)
            continue
        if not accepts(answer, YES[lang if lang in LANGS else 'fr']):
            decline_once(path)
            say('prop_later')
            return 0
        break
    for line in _details(L, rows, version, target, wait, False):      # le consentement éclairé : à la demande AVANT, et toujours PENDANT (ce qui s'installe, d'où, où)
        out(line)
    specs = [optional_libs.spec(pkg) for pkg, _v, _s, todo in rows if todo in ('install', 'upgrade')]
    work = tempfile.mkdtemp(prefix='suite-libs-')
    try:
        r = run(pip_command(specs, version=version, target=target), cwd=work, env=clean_env(), stdin=subprocess.DEVNULL)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if r.returncode != 0:
        say('pip_failed', title=title, code=r.returncode)
    after = (have_of or pdf_guard.versions)([p[0] for p in group['packages']])      # « prêt » seulement si le contrôle le prouve après coup
    if r.returncode == 0 and all(pdf_guard.judge(p[0], after.get(p[0])) == 'ok' for p in group['packages']):
        say('ready', title=title)
    else:
        say('notready', title=title)
        say('prop_failed')
    return 0


def main(argv=None, *, run=subprocess.run, ask=input, out=print, have_of=None, admin=None, version=None, managed=None, pip_of=None, platform=None, tty=None, flush=None):
    ap = argparse.ArgumentParser(description='Installe les bibliothèques Python en option de la suite (tools/requirements-optional.txt).')
    ap.add_argument('--dry-run', action='store_true', help='affiche ce qui serait lancé, ne lance rien')
    ap.add_argument('--allow-pip-config', action='store_true', help='lève --isolated : pip lit alors sa configuration et ses variables PIP_*')
    ap.add_argument('--lang', choices=LANGS)
    ap.add_argument('--propose', action='store_true', help='la proposition UNIQUE du premier lancement (lancer.cmd / lancer.sh) : la lecture des PDF seulement, dans un terminal')
    args = ap.parse_args(argv)
    lang = language(args.lang)
    if args.propose:
        return propose(lang=lang, ask=ask, out=out, have_of=have_of, run=run, admin=admin, version=version, managed=managed, pip_of=pip_of, platform=platform)
    L = LANGS.index(lang)
    tty = (sys.stdin.isatty() and sys.stdout.isatty()) if tty is None else tty      # Entrée = oui ne vaut que pour une ligne lue sur un terminal
    flush = flush_pending if (flush is None and ask is input) else flush

    def say(key, **kw):
        out(M[key][L].format(**kw))

    def banner(lines):
        """Le bandeau : ce que l'utilisateur lit en dernier, et qui ne peut pas passer pour « rien à faire » ou « prêt »."""
        out(BAR)
        out('!! ' + M['alert_head'][L] + ' !!')
        for line in lines:
            out('!! ' + line)
        out(BAR)

    version = tuple(version or sys.version_info)
    out(M['python'][L].format(py=sys.executable, v='.'.join(map(str, version[:3]))))
    if version[:2] < python_floor.MIN_PYTHON:      # I79 : Pillow 13 demande la 3.11
        say('python_old', v='.'.join(map(str, version[:3])))
        return 2
    if (is_admin() if admin is None else admin):
        say('admin')
        return 2
    target = optional_libs.suite_libs_dir(version) if (externally_managed() if managed is None else managed) else None      # SOG-0899 : un Python géré par un autre outil : le dossier de la suite
    if target:
        say('managed', target=target)
    else:
        scripts = scripts_directory()
        say('paths', scripts=scripts)
        normalize = lambda p: os.path.normcase(os.path.abspath(p))
        path_dirs = [normalize(p) for p in os.environ.get('PATH', '').split(os.pathsep) if p]
        if normalize(scripts) not in path_dirs:
            say('path_warning')
    try:
        groups = optional_libs.load()
    except ValueError as e:
        say('refused', why=str(e))
        return 2
    names = [p[0] for g in groups for p in g['packages']]
    have = (have_of or pdf_guard.versions)(names)
    isolated = not args.allow_pip_config
    code = 0
    pip_here = []      # la sonde de pip, posée une fois, au premier groupe qui a quelque chose à installer
    tried = set()      # les groupes dont pip a été lancé : un groupe facultatif refusé n'est pas un échec, un groupe lancé qui n'est pas prêt en est un
    not_offered = set()      # les groupes que ce Python ne permet pas d'installer (l'OCR sous 3.13 et plus)
    for g in groups:
        title = TITLES.get(g['id'], (g['id'],) * 4)[L]
        rows = plan(g, have)
        short = g['id'] == 'pdf' and not args.dry_run      # 31 déc. 2026 : le groupe PDF a la forme courte du démarrage (une phrase, la question seule, « O » pour défaut) ; le détail est derrière « d »

        def details():
            out('')
            say('group', title=title)
            for pkg, ver, state, todo in rows:
                out(M['row'][L].format(name=pkg[0], have=ver or M['none'][L], want=optional_libs.spec(pkg)[len(pkg[0]):], todo=M['do_' + todo][L]))
        olds = [(pkg, ver) for pkg, ver, state, _todo in rows if state == 'old']
        shown = not short or bool(olds)      # la forme courte garde ses détails derrière « d », SAUF une bibliothèque sous le plancher : ses lignes (« trop ancienne ») se disent toujours (K1710)
        if shown:
            details()
        if olds:      # SOG-0754 : sous le plancher de sécurité, dit AVANT la question et en bandeau, pas seulement dans la colonne « à mettre à jour »
            banner([M['alert_old'][L].format(name=pkg[0], have=ver, want='>=' + pkg[1]) for pkg, ver in olds])
        lo, hi = python_floor.OCR_PYTHON
        if g['id'] == 'ocr' and not lo <= version[:2] <= hi:      # I79 : le groupe OCR (rapidocr-onnxruntime, requires_python <3.13) ne s'installerait pas : il n'est pas proposé
            not_offered.add(g['id'])
            if not shown:
                details()
            say('python_range', title=title, lo='.'.join(map(str, lo)), hi='.'.join(map(str, hi)), v='.'.join(map(str, version[:3])))
            continue
        specs = [optional_libs.spec(pkg) for pkg, _v, _s, todo in rows if todo in ('install', 'upgrade')]
        if not specs:
            if not shown:
                details()
            say('nothing', title=title)
            continue
        if not pip_here:
            pip_here.append((pip_of or (lambda: pip_present(version=version)))())
        if not pip_here[0] and not shown:
            details()
        if not pip_here[0]:      # pip absent : ni question ni commande (même avec --dry-run) ; le bandeau le dit, le code est NO_PIP (ni échec de pip ni refus)
            out('')
            banner([M[no_pip_key(platform)][L]])
            return NO_PIP
        if not short:
            say('source', index=INDEX)
        cmd = pip_command(specs, isolated=isolated, version=version, target=target)
        if args.dry_run:
            say('dry')
            out('  ' + ' '.join(f'"{x}"' if any(ch in x for ch in ' <>') else x for x in cmd))      # pour l'AFFICHAGE seulement (copiable) : la commande lancée est la liste, jamais passée à un shell
            continue
        if short:
            out('')
            say('prop_say')
            while True:
                answer = ask_within(M['prop_ask'][L], None, ask, flush)      # None : fin de saisie ou interruption ; « » : une VRAIE touche Entrée (sur un terminal seulement)
                if answer is not None and answer.strip().lower() == 'd':
                    details()
                    say('source', index=INDEX)
                    continue
                break
            if not (accepts(answer, YES[lang]) and (answer != '' or tty)):
                say('prop_silence' if answer is None else 'skipped', title=title)
                continue
            details()      # le consentement éclairé : à la demande AVANT, et toujours PENDANT
            say('source', index=INDEX)
        else:
            if g['id'] in OPTIONAL:
                say('ocr_note')      # la seconde question : elle dit que les cartes n'en dépendent pas, et qu'Entrée suffit
            answer = ''
            try:
                answer = ask(M['ask'][L].format(title=title)).strip().lower()
            except (EOFError, KeyboardInterrupt):
                answer = ''
            if answer not in YES[lang]:
                say('skipped', title=title)
                continue
        work = tempfile.mkdtemp(prefix='suite-libs-')      # un dossier courant VIDE pour pip, effacé après le passage
        try:
            r = run(cmd, cwd=work, env=clean_env(), stdin=subprocess.DEVNULL)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        if r.returncode != 0:
            say('pip_failed', title=title, code=r.returncode)
            code = 1
        tried.add(g['id'])
    if not args.dry_run:
        after = (have_of or pdf_guard.versions)(names)
        out('')
        say('after')
        problems = []      # ce qui reste à faire, redit en bandeau à la TOUTE FIN
        for g in groups:
            title = TITLES.get(g['id'], (g['id'],) * 4)[L]
            for pkg in g['packages']:
                out(f'  {pkg[0]:<22} {after.get(pkg[0]) or M["none"][L]}')
            states = [(p[0], pdf_guard.judge(p[0], after.get(p[0]))) for p in g['packages']]
            ok = all(s == 'ok' for _n, s in states)      # comme `pdf/status` : une version plus récente que la borne n'est pas « prête » non plus
            if g['id'] in not_offered:      # un groupe non offert ne finit jamais sur « prêt », même si ses bibliothèques sont là (SOG-0754, 14/12 : l'utilisateur a lu « OCR : prêt » sous le bandeau)
                say('notoffered', title=title)      # facultatif et impossible avec ce Python : une ligne, ni bandeau ni code 1 (la phrase « il demande Python … » a été dite au groupe)
                continue
            if g['id'] in OPTIONAL and g['id'] not in tried and all(s in ('ok', 'missing') for _n, s in states) and any(s == 'missing' for _n, s in states):      # facultatif et ABSENT (au moins une bibliothèque manque), refusé à la question : une ligne neutre ; tout « ok » va à « prêt » (le texte ne contredit jamais l'état)
                say('declined', title=title)
                continue
            say('ready' if ok else 'notready', title=title)
            if ok:
                continue
            word = {'missing': M['none'][L], 'old': M['st_old'][L], 'new': M['st_new'][L]}
            problems.append(M['alert_group'][L].format(title=title, why=', '.join(f'{n} {word[s]}' for n, s in states if s != 'ok')))
            if any(s in ('missing', 'old') for _n, s in states):
                code = 1      # un groupe proposé qui n'est pas prêt à la fin (refusé à la question, ou pip a échoué) : pas un succès ; une version plus récente que la borne, que le script ne descend jamais, n'est pas un échec de sa part
        if tried:
            out('')
            say('restart')      # la phrase ne dit rien de l'état (« prêt » est dit par le contrôle d'après, groupe par groupe, jamais ici) : elle n'est dite que si pip a été lancé
        if problems:
            out('')
            banner(problems)
    return code


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(errors='replace')
    except Exception:
        pass
    rc = main()
    if _asked['timed_out']:      # la saisie du délai dépassé tient encore un fil : on sort sans l'attendre (sinon l'interpréteur peut bloquer ou se plaindre à l'arrêt)
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(rc)
    raise SystemExit(rc)
