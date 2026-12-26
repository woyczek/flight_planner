#!/usr/bin/env bash
# Lanceur de la suite DEFA (macOS / Linux) : dans un terminal, « sh lancer.sh » (ou ./lancer.sh).
# Trouve Python (propose de l'installer au besoin), récupère les données (data/), démarre le serveur local et ouvre la
# page des paramètres. Tout le reste est dans tools/launch.py.
# Moteur de route : Python. Le coeur Rust, plus rapide, se compile dans le dépôt de développement (dossier tools/route_core, absent de
# cette archive) : rien à faire ici, le moteur Python sert sans lui.
# Python 3.11 à 3.14 (tools/python_floor.py ; la recherche est tools/find_python.sh) : python3.12 et python3.11 d'abord (SOG-0899 : l'OCR ne s'installe que sous ces deux versions ; une bibliothèque se pose dans le Python que le lanceur emploie, donc l'installateur
# cherche dans le même ordre), puis python3.14 et python3.13 (Homebrew installe « python@3.14 » sous le nom python3.14, à côté
# d'un python3 trop ancien ou trop récent : sous macOS, « python3 » de Homebrew est déjà la 3.15), puis python3 et python en 3.11 au moins ;
# un Python plus récent que 3.14 démarre la suite et tools/launch.py le dit (pas d'OCR).
cd "$(dirname "$0")" || exit 1
. tools/find_python.sh # la recherche de Python, la même que celle de installer_bibliotheques.sh : le venv actif d'abord (3.11 au moins), puis l'ordre ci-dessus ; elle dit le Python retenu et pourquoi

# la version d'un Python trop ancien (python3, sinon python), pour la nommer ; rien s'il n'y en a pas
old_python() {
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then
      "$c" -c 'import sys; print("%d.%d.%d" % tuple(sys.version_info[:3]))' 2>/dev/null && return 0
    fi
  done
  return 1
}

# Rien n'est installé sans que VOUS le demandiez (règle du 16 novembre) : la question dit ce qui s'installe et d'où, dans la langue
# du système (fr par défaut, en, de, es) ; seules les lettres o, y, j, s (en minuscule ou majuscule) acceptent ; Entrée seule, n, un autre mot ou la fin
# de la saisie refusent : rien n'est installé, le script s'arrête (jamais de boucle).
ask_install() { # $1 = qui installe : brew (Homebrew) ou pkg (le gestionnaire de paquets du système, avec le mot de passe administrateur)
  if [ "$1" = brew ]; then how_en="Homebrew (brew install python@3.14)"; how_de="$how_en"; how_es="$how_en"; how_fr="$how_en"
  else how_en="your system's package manager (administrator password asked)"; how_de="dem Paketmanager Ihres Systems (Administratorkennwort wird verlangt)"; how_es="el gestor de paquetes de su sistema (se pide la contrasena de administrador)"; how_fr="le gestionnaire de paquets de votre système (mot de passe administrateur demandé)"; fi
  case "${LC_ALL:-${LC_MESSAGES:-${LANG:-fr}}}" in
    en*) printf "Python is not installed on this computer, or is too old. The suite needs it.\nInstall it now with %s? [y/N] " "$how_en"; yes=y ;;
    de*) printf "Python ist auf diesem Rechner nicht installiert oder zu alt. Die Suite braucht es.\nJetzt mit %s installieren? [j/N] " "$how_de"; yes=j ;;
    es*) printf "Python no esta instalado en este equipo, o es demasiado antiguo. La suite lo necesita.\nInstalarlo ahora con %s? [s/N] " "$how_es"; yes=s ;;
    *) printf "Python n'est pas installé sur ce poste, ou est trop ancien. La suite en a besoin.\nL'installer maintenant avec %s ? [o/N] " "$how_fr"; yes=o ;;
  esac
  answer=""
  read -r answer || answer=""
  case "$answer" in "$yes"|"$(printf %s "$yes" | tr a-z A-Z)") return 0 ;; esac
  case "${LC_ALL:-${LC_MESSAGES:-${LANG:-fr}}}" in
    en*) echo "Nothing was installed. Install Python 3.11 to 3.14 yourself (https://www.python.org/downloads/), then run again: sh lancer.sh" ;;
    de*) echo "Es wurde nichts installiert. Installieren Sie Python 3.11 bis 3.14 selbst (https://www.python.org/downloads/), dann starten Sie erneut: sh lancer.sh" ;;
    es*) echo "No se instalo nada. Instale usted mismo Python 3.11 a 3.14 (https://www.python.org/downloads/) y vuelva a lanzar: sh lancer.sh" ;;
    *) echo "Rien n'a été installé. Installez Python 3.11 à 3.14 vous-même (https://www.python.org/downloads/), puis relancez : sh lancer.sh" ;;
  esac
  exit 1
}

install_python() {
  OLD=$(old_python)
  if [ -n "$OLD" ]; then
    echo "Python $OLD est trop ancien : la suite demande Python 3.11 à 3.14."
  else
    echo "Python 3 est introuvable."
  fi
  if [ "$(uname)" = "Darwin" ]; then
    if command -v brew >/dev/null 2>&1; then
      ask_install brew
      echo "Installation par Homebrew : brew install python@3.14"
      brew install python@3.14
    else
      echo "Installez Python 3.14 (la page de python.org s'ouvre ; ou Homebrew : brew install python@3.14), puis relancez : sh lancer.sh"
      open "https://www.python.org/downloads/macos/" 2>/dev/null
      exit 1
    fi
  elif [ -n "$OLD" ]; then
    echo "Installez Python 3.11 à 3.14 (paquet python3.12 de votre distribution, par exemple, ou https://www.python.org/downloads/), puis relancez : sh lancer.sh"
    exit 1
  else
    ask_install pkg
    if command -v apt-get >/dev/null 2>&1; then sudo apt-get update && sudo apt-get install -y python3
    elif command -v dnf >/dev/null 2>&1; then sudo dnf install -y python3
    elif command -v pacman >/dev/null 2>&1; then sudo pacman -S --noconfirm python
    elif command -v zypper >/dev/null 2>&1; then sudo zypper install -y python3
    else echo "Gestionnaire de paquets inconnu : installez Python 3.11 à 3.14, puis relancez."; exit 1
    fi
  fi
}

find_python || { install_python; find_python || { echo "Python 3.11 à 3.14 toujours introuvable : https://www.python.org/downloads/"; exit 1; }; }
# Lecture des PDF (bibliothèques Python facultatives) : UNE proposition, dans CETTE fenêtre, avec un terminal seulement ; la réponse « o » est la vôtre (tools/install_libs.py : la question, la liste, les deux origines).
# Aucun argument n'est transmis (jamais "$@"). -I : ni le dossier courant ni PYTHON* ne sont lus. Elle n'empêche jamais le démarrage (elle ne le retient que le temps de la question, 120 s au plus, et de pip si vous acceptez) : son code de sortie n'est pas lu.
"$PY" -I tools/install_libs.py --propose
# Le nom du script qui a lance la suite, dit a la page (GET /__setup/status, SOG-0984) : lancer.command pose le sien avant d'arriver ici ; une liste fermee de trois noms, jamais un chemin.
SOG_START="${SOG_START:-lancer.sh}"
export SOG_START
exec "$PY" tools/launch.py "$@"
