#!/usr/bin/env bash
# Lanceur de la suite DEFA (macOS / Linux) : dans un terminal, « sh lancer.sh » (ou ./lancer.sh).
# Trouve Python (propose de l'installer au besoin), récupère les données (data/), démarre le serveur local et ouvre la
# page des paramètres. Tout le reste est dans tools/launch.py.
# Python 3.11 à 3.14 (tools/python_floor.py) : python3.12 et python3.11 d'abord (SOG-0899 : l'OCR ne s'installe que sous ces deux versions ; une bibliothèque se pose dans le Python que le lanceur emploie, donc l'installateur
# cherche dans le même ordre), puis python3.14 et python3.13 (Homebrew installe « python@3.14 » sous le nom python3.14, à côté
# d'un python3 trop ancien ou trop récent : sous macOS, « python3 » de Homebrew est déjà la 3.15), puis python3 et python en 3.11 au moins ;
# un Python plus récent que 3.14 démarre la suite et tools/launch.py le dit (pas d'OCR).
cd "$(dirname "$0")" || exit 1

find_python() {
  for c in python3.12 python3.11 python3.14 python3.13 python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
      echo "$c"
      return 0
    fi
  done
  return 1
}

# la version d'un Python trop ancien (python3, sinon python), pour la nommer ; rien s'il n'y en a pas
old_python() {
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then
      "$c" -c 'import sys; print("%d.%d.%d" % tuple(sys.version_info[:3]))' 2>/dev/null && return 0
    fi
  done
  return 1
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
    printf "Installer Python 3 maintenant (mot de passe administrateur demandé) ? [O/n] "
    read -r answer
    case "$answer" in [nN]*) echo "Installez Python 3.11 à 3.14, puis relancez : sh lancer.sh"; exit 1 ;; esac
    if command -v apt-get >/dev/null 2>&1; then sudo apt-get update && sudo apt-get install -y python3
    elif command -v dnf >/dev/null 2>&1; then sudo dnf install -y python3
    elif command -v pacman >/dev/null 2>&1; then sudo pacman -S --noconfirm python
    elif command -v zypper >/dev/null 2>&1; then sudo zypper install -y python3
    else echo "Gestionnaire de paquets inconnu : installez Python 3.11 à 3.14, puis relancez."; exit 1
    fi
  fi
}

PY=$(find_python) || { install_python; PY=$(find_python) || { echo "Python 3.11 à 3.14 toujours introuvable : https://www.python.org/downloads/"; exit 1; }; }
exec "$PY" tools/launch.py "$@"
