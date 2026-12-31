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

# Rien n'est installé sans que VOUS le demandiez (règle du 16 novembre) : UNE phrase (ce qui manque), puis la question SEULE sur sa ligne, dans la langue du
# système (fr par défaut, en, de, es), avec « N » pour défaut (31 déc. 2026, SOG-0997 ; avis de Sécurisation : cela installe pour tout l'ordinateur) : la lettre (o, y, j, s) ou le mot
# entier acceptent ; Entrée, « n » ou tout autre mot refuse ; « d » dit la commande exacte et d'où vient le paquet, puis la question revient. Sans terminal (une entrée qui n'en est pas
# un) ou fin de saisie : RIEN n'est installé, le script s'arrête (jamais de boucle sur un refus). `default_yes` (dans ask_install) est le seul réglage de la touche Entrée.
python_cmd() { # $1 = brew | pkg : la commande qui sera lancée (celle de install_python plus bas), dite par « d »
  if [ "$1" = brew ]; then echo "brew install python@3.14"
  elif command -v apt-get >/dev/null 2>&1; then echo "sudo apt-get update && sudo apt-get install -y python3"
  elif command -v dnf >/dev/null 2>&1; then echo "sudo dnf install -y python3"
  elif command -v pacman >/dev/null 2>&1; then echo "sudo pacman -S --noconfirm python"
  elif command -v zypper >/dev/null 2>&1; then echo "sudo zypper install -y python3"
  else echo "-"
  fi
}
flush_input() { # vide ce qui a été TAPÉ AVANT la question (une frappe en avance ne répond jamais : Sécurisation, 31 déc. 2026) ; sans terminal ou en cas d'échec, rien
  g=$(stty -g 2>/dev/null) && { stty -icanon min 0 time 0; dd bs=4096 count=1 >/dev/null 2>&1; stty "$g"; }
  return 0
}
is_terminal() { [ -t 0 ]; } # le terminal de la saisie : une fonction à part pour que les cas puissent le simuler (jamais une variable d'environnement : rien du poste ne l'ouvre)
ask_install() { # $1 = qui installe : brew (Homebrew) ou pkg (le gestionnaire de paquets du système, avec le mot de passe administrateur)
  default_yes= # le défaut de CETTE question reste « non » (31 déc. 2026 : winget, brew et apt installent pour tout l'ordinateur, avis de Sécurisation) ; un petit commit le met à 1 si l'utilisateur le dit
  cmd=$(python_cmd "$1")
  case "${LC_ALL:-${LC_MESSAGES:-${LANG:-fr}}}" in
    en*) if [ "$1" = brew ]; then how="Homebrew"; org="Homebrew (formula python@3.14)"; else how="the system's package manager"; org="your system's repositories (administrator password asked)"; fi
      say="Python is missing on this computer, or too old: the suite needs it."; ask="Install it now with $how? [y/N]   (d: details) "; yes=y; word=yes
      det_cmd="Command run: $cmd"; det_org="Package origin: $org"; det_alone="Only you answer, in this window: \"y\" or \"yes\" install; Enter, \"n\" or any other word refuses."
      silent="No answer: nothing is installed."
      later="Nothing is installed. Install Python 3.11 to 3.14 yourself (https://www.python.org/downloads/), then run again: sh lancer.sh" ;;
    de*) if [ "$1" = brew ]; then how="Homebrew"; org="Homebrew (Formel python@3.14)"; else how="dem Paketmanager des Systems"; org="den Paketquellen Ihres Systems (Administratorkennwort wird verlangt)"; fi
      say="Python fehlt auf diesem Rechner oder ist zu alt: Die Suite braucht es."; ask="Jetzt mit $how installieren? [j/N]   (d: Details) "; yes=j; word=ja
      det_cmd="Ausgeführter Befehl: $cmd"; det_org="Herkunft des Pakets: $org"; det_alone="Nur Sie antworten, in diesem Fenster: „j“ oder „ja“ installieren; Enter, „n“ oder jedes andere Wort lehnt ab."
      silent="Keine Antwort: Es wird nichts installiert."
      later="Es wurde nichts installiert. Installieren Sie Python 3.11 bis 3.14 selbst (https://www.python.org/downloads/), dann starten Sie erneut: sh lancer.sh" ;;
    es*) if [ "$1" = brew ]; then how="Homebrew"; org="Homebrew (fórmula python@3.14)"; else how="el gestor de paquetes del sistema"; org="los repositorios de su sistema (se pide la contraseña de administrador)"; fi
      say="Falta Python en este equipo, o es demasiado antiguo: la suite lo necesita."; ask="¿Instalarlo ahora con $how? [s/N]   (d: detalles) "; yes=s; word=sí
      det_cmd="Comando que se lanza: $cmd"; det_org="Origen del paquete: $org"; det_alone="Solo usted responde, en esta ventana: «s» o «sí» instalan; Intro, «n» o cualquier otra palabra rechaza."
      silent="Sin respuesta: no se instala nada."
      later="No se instaló nada. Instale usted mismo Python 3.11 a 3.14 (https://www.python.org/downloads/) y vuelva a lanzar: sh lancer.sh" ;;
    *) if [ "$1" = brew ]; then how="Homebrew"; org="Homebrew (formule python@3.14)"; else how="le gestionnaire de paquets du système"; org="les dépôts de votre système (mot de passe administrateur demandé)"; fi
      say="Python manque sur ce poste, ou est trop ancien : la suite en a besoin."; ask="L’installer maintenant avec $how ? [o/N]   (d : détails) "; yes=o; word=oui
      det_cmd="Commande lancée : $cmd"; det_org="Origine du paquet : $org"; det_alone="Vous seul répondez, dans cette fenêtre : « o » ou « oui » installent ; Entrée, « n » ou tout autre mot refuse."
      silent="Pas de réponse : rien n’est installé."
      later="Rien n’est installé. Installez Python 3.11 à 3.14 vous-même (https://www.python.org/downloads/), puis relancez : sh lancer.sh" ;;
  esac
  if ! is_terminal; then echo "$later"; exit 1; fi      # sans terminal : rien n'est demandé ni installé (une ligne vide qui viendrait d'un tube n'est PAS Entrée)
  echo
  echo "$say"
  while :; do
    flush_input
    printf '%s' "$ask"
    if ! IFS= read -r answer; then echo; echo "$silent"; exit 1; fi      # fin de saisie : un silence, jamais un oui
    low=$(printf '%s' "$answer" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//' | tr '[:upper:]' '[:lower:]')
    if [ -n "$default_yes" ] && [ -z "$answer" ]; then break; fi      # « » : une vraie touche Entrée, oui SEULEMENT si le défaut est « oui » (voir default_yes)
    if [ "$low" = "$yes" ] || [ "$low" = "$word" ]; then break; fi
    if [ "$low" = d ]; then echo "$det_cmd"; echo "$det_org"; echo "$det_alone"; continue; fi
    echo "$later"; exit 1      # « n » ou tout autre mot : rien n'est installé (pas de seconde question)
  done
  echo "$det_cmd"      # le consentement éclairé : à la demande AVANT (« d »), et toujours PENDANT : ce qui s'installe et d'où
  echo "$det_org"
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
