# La recherche de Python, UNE seule : lue (« . tools/find_python.sh ») par lancer.sh et par installer_bibliotheques.sh, jamais lancée seule.
# Les deux scripts emploient donc le même Python (une bibliothèque se pose dans le Python que le lanceur emploie) et le disent de la même façon.
#
# find_python : pose PY (la commande ou le chemin à lancer) et PY_WHY (la raison, en mots), dit au démarrage « Python retenu : … » ; échoue sans rien dire d'autre quand aucun Python 3.11 ou plus n'est trouvé.
# Règle (relais ergonomie, 14 déc. 2026) :
#   1. l'environnement virtuel ACTIF ($VIRTUAL_ENV) d'abord, quand son Python est en 3.11 au moins : l'utilisateur l'a activé, c'est son choix (sous Windows, Git Bash : Scripts/python.exe, sans python3.x à côté, qui laissait passer python3.14 d'une autre installation devant) ;
#   2. sinon, dans l'ordre de la suite : python3.12 et python3.11 d'abord (SOG-0899 : l'OCR ne s'installe que sous ces deux versions), puis python3.14 et python3.13 (Homebrew installe « python@3.14 » sous le nom python3.14, à côté d'un
#      python3 trop ancien ou trop récent : sous macOS, « python3 » de Homebrew est déjà la 3.15), puis python3 et python ; 3.11 au moins (tools/python_floor.py). Un Python plus récent que 3.14 démarre la suite et tools/launch.py le dit.
# Un environnement virtuel actif dont le Python est trop ancien ou introuvable est dit, une fois, avant la recherche ailleurs.

py_ok() {
  "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1
}

py_version() {
  "$1" -c 'import sys; print("%d.%d.%d" % tuple(sys.version_info[:3]))' 2>/dev/null
}

find_python() {
  PY=''
  PY_WHY=''
  if [ -n "$VIRTUAL_ENV" ]; then
    venv_py=''
    for v in "$VIRTUAL_ENV/bin/python" "$VIRTUAL_ENV/Scripts/python.exe" "$VIRTUAL_ENV/Scripts/python"; do
      if [ -x "$v" ]; then venv_py=$v; break; fi
    done
    if [ -n "$venv_py" ] && py_ok "$venv_py"; then
      PY=$venv_py
      PY_WHY="l'environnement virtuel actif ($VIRTUAL_ENV)"
    elif [ -z "$PY_VENV_SAID" ]; then
      PY_VENV_SAID=1
      if [ -n "$venv_py" ]; then
        echo "L'environnement virtuel actif ($VIRTUAL_ENV) est en Python $(py_version "$venv_py") : trop ancien (3.11 au moins), la suite cherche un autre Python."
      else
        echo "L'environnement virtuel actif ($VIRTUAL_ENV) n'a pas de Python lisible : la suite cherche un autre Python."
      fi
    fi
  fi
  if [ -z "$PY" ]; then
    for c in python3.12 python3.11 python3.14 python3.13 python3 python; do
      if command -v "$c" >/dev/null 2>&1 && py_ok "$c"; then
        PY=$c
        PY_WHY="le premier Python 3.11 ou plus de l'ordre de la suite (python3.12, 3.11, 3.14, 3.13, python3, python)"
        break
      fi
    done
  fi
  [ -n "$PY" ] || return 1
  echo "Python retenu : $PY ($(py_version "$PY")) : $PY_WHY."
}
