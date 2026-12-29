#!/bin/sh
# Build farm: the .pkg of the installed suite, really installed on a Mac of the farm, thrown away with the run
# (docs/technique/BUILD_FARM.md, section 14). Run by .github/workflows/packages_macos.yml, never on a workstation:
#     sh macos_trial.sh install <package.pkg> <files.json>   # « installer -pkg », then what macOS registered and put
#     sh macos_trial.sh start <files.json>                   # an ordinary account, every network service off first
#     sh macos_trial.sh remove                               # the folder taken away, as the last page tells the pilot
# The script downloads nothing and reaches no site. It fails on a fault of the suite and never works around one.
# Nothing here signs anything, and nothing reads, removes or works around the quarantine of macOS.
set -eu
export LC_ALL=C
if [ "${GITHUB_ACTIONS:-}" != true ] || [ "${RUNNER_ENVIRONMENT:-}" != github-hosted ]; then
  echo "macos_trial: a machine of the build farm only, never a workstation"
  exit 2
fi
HERE=$(cd "$(dirname "$0")" && pwd)
# the Python of the scripts of the trial (the comparison, the question asked to the launcher): the one the step
# image_python.sh took in the image; none is installed
PYTHON="${PYTHON:?image_python.sh gives PYTHON in the step before}"
PLACE="/Applications/SOG Suite"
SUITE="$PLACE/suite"
IDENTIFIER=org.sogvirtual.sog-suite
PILOT=sogpilot
PILOT_ID=4711
HOME_OF="/Users/$PILOT"
STATE="$HOME_OF/Library/Application Support/sog-suite"
CACHE="$HOME_OF/Library/Caches/sog-suite"
KEEP="${RUNNER_TEMP:?}/trial"
# what a window of Terminal gives a pilot who followed the page « Python »: the folders of Homebrew and of python.org
# before the ones of macOS. Nothing of the account of the machine
PILOT_PATH=/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:/usr/bin:/bin:/usr/sbin:/sbin
mkdir -p "$KEEP"

say() { printf '\n== %s\n' "$*"; }
# lines that come from the machine or from the suite: printable characters only, cut, behind a fixed mark, so that
# none of them can start as an order to the job (« ::error:: », « ::add-mask:: »)
clean() { tr -cd '[:print:]\n' | cut -c1-200 | sed 's/^/  | /'; }

# a command run as the pilot: the environment of a window of Terminal and nothing of this job. The last variable is
# the one macOS sets in every session of a pilot; without it the first program that asks macOS its text encoding
# writes a file in the account, which no pilot would see written
as_pilot() {
  sudo -u "$PILOT" -H env -i HOME="$HOME_OF" USER="$PILOT" LOGNAME="$PILOT" SHELL=/bin/sh TERM=dumb PATH="$PILOT_PATH" \
    __CF_USER_TEXT_ENCODING="$(printf '0x%X' "$PILOT_ID"):0:0" "$@"
}

# What this machine sees of a network, READ in its tables. Nothing is tried: no name is resolved, no connection is
# opened. True when, out of the loopback interface: no IPv4 address, no IPv4 route, and no IPv6 address but the
# link-local ones (fe80::) macOS keeps on its own inner interfaces. The IPv6 routes of those interfaces are counted
# and printed, NOT judged: with no address to leave by and every network service off, they lead nowhere. This is
# less than the Linux trial reads (an interface list that holds the loopback alone)
alone() {
  ifconfig -a > "$KEEP/ifconfig.txt" || return 1
  netstat -rn -f inet > "$KEEP/routes4.txt" || return 1
  netstat -rn -f inet6 > "$KEEP/routes6.txt" || return 1
  awk '/^[a-z0-9]+: / { name = $1 } $1 == "inet" && name != "lo0:" { print name, $2 }' "$KEEP/ifconfig.txt" > "$KEEP/a4.txt"
  awk '/^[a-z0-9]+: / { name = $1 } $1 == "inet6" && name != "lo0:" && $2 !~ /^fe80:/ { print name, $2 }' "$KEEP/ifconfig.txt" > "$KEEP/a6.txt"
  awk 'NF >= 4 && $1 != "Destination" && $1 != "Routing" && $1 != "Internet:" && $NF != "lo0" && $4 != "lo0" { print }' "$KEEP/routes4.txt" > "$KEEP/r4.txt"
  awk 'NF >= 4 && $1 != "Destination" && $1 != "Routing" && $1 != "Internet6:" && $NF != "lo0" && $4 != "lo0" { print }' "$KEEP/routes6.txt" > "$KEEP/r6.txt"
  grep -q '^lo0: ' "$KEEP/ifconfig.txt" || { echo "no loopback interface read"; return 1; }
  echo "out of the loopback: $(wc -l < "$KEEP/a4.txt" | tr -d ' ') IPv4 address(es), $(wc -l < "$KEEP/r4.txt" | tr -d ' ') IPv4 route(s), $(wc -l < "$KEEP/a6.txt" | tr -d ' ') IPv6 address(es) that are not link-local; $(wc -l < "$KEEP/r6.txt" | tr -d ' ') IPv6 route(s), not judged"
  cat "$KEEP/a4.txt" "$KEEP/a6.txt" "$KEEP/r4.txt" | head -40 | clean
  head -20 "$KEEP/r6.txt" | clean
  [ ! -s "$KEEP/a4.txt" ] && [ ! -s "$KEEP/a6.txt" ] && [ ! -s "$KEEP/r4.txt" ]
}

# The paths of a list ($1) that are neither one of the two folders of the state ($2, $3), nor inside one of them,
# nor a folder that leads to one of them
strays() {
  while IFS= read -r path; do
    case "$path" in
      "$2" | "$2"/* | "$3" | "$3"/*) ;;
      *) case "$2/ $3/" in
           "$path"/* | *" $path"/*) ;;
           *) printf '%s\n' "$path" ;;
         esac ;;
    esac
  done < "$1"
}

compare() {
  "$PYTHON" "$HERE/build_macos.py" compare "$1" /Applications
}

trial_install() {
  package=$1
  files=$2
  say "The machine, and the package"
  sw_vers | clean
  uname -m
  # what macOS itself says of the signature of the package: none is expected, none is made
  pkgutil --check-signature "$package" 2>&1 | head -5 | clean || true
  if [ -e "$PLACE" ] || pkgutil --pkg-info "$IDENTIFIER" > /dev/null 2>&1; then
    echo "::error::this machine already has the suite before the installation"
    return 1
  fi
  say "installer -pkg, as an administrator (what the window of the installer asks the pilot's password for)"
  code=0
  sudo installer -pkg "$package" -target / > "$KEEP/installer.txt" 2>&1 || code=$?
  clean < "$KEEP/installer.txt"
  if [ "$code" != 0 ]; then
    echo "::error::installer ended with $code"
    return 1
  fi
  say "What macOS registered"
  pkgutil --pkg-info "$IDENTIFIER" | clean
  echo "paths macOS lists for the package: $(pkgutil --files "$IDENTIFIER" | wc -l | tr -d ' ')"
  say "The installed files, against the list of the build"
  compare "$files"
  if [ "$(cat "$SUITE/installed.txt")" != macos ]; then
    echo "::error::installed.txt does not say macos"
    return 1
  fi
  echo "installed.txt says: macos"
  # everything belongs to root and only root can write: the pilot's account, administrator or not, changes nothing there
  loose=$(find "$PLACE" \( ! -user root -o -perm -020 -o -perm -002 \) -print | wc -l | tr -d ' ')
  echo "paths not owned by root, or that others than root can write: $loose"
  if [ "$loose" != 0 ]; then
    find "$PLACE" \( ! -user root -o -perm -020 -o -perm -002 \) -print | head -20 | clean
    echo "::error::a path of the installed suite can be changed by an account that is not root"
    return 1
  fi
  say "The three applications"
  for app in "$PLACE"/*.app; do
    program=$(plutil -extract CFBundleExecutable raw "$app/Contents/Info.plist")
    echo "$(basename "$app"): $(plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist"), program $program"
    if [ ! -x "$app/Contents/MacOS/$program" ] || [ ! -x "$app/Contents/Resources/start.command" ]; then
      echo "::error::$(basename "$app") has no program, or no script to start"
      return 1
    fi
    tail -1 "$app/Contents/Resources/start.command" | clean
  done
  [ "$(ls -d "$PLACE"/*.app | wc -l | tr -d ' ')" = 3 ]
  echo "The applications are NOT opened here: that a window of Terminal opens on a click is not proved by this trial."
}

# The script of the optional libraries of the installed suite (installer_bibliotheques.command, what the pilot opens),
# as the pilot, asked what it would do: « --dry-run --lang en » prints its Python and the pip command, and runs
# nothing. What it printed is read and judged by libs_asked.py, the same file on every system: the Python it names,
# what that Python says of itself AS THE PILOT (marked « managed by another tool » or not, pip, its folder for the
# account), and where the command would put the libraries: never in the installation folder. Nothing is installed;
# every network service is off. $1: the list of the build
libs_asked() {
  say "The script of the optional libraries, asked what it would do (« --dry-run »: nothing is installed)"
  ended=0
  as_pilot /bin/sh "$SUITE/installer_bibliotheques.command" --dry-run --lang en < /dev/null > "$KEEP/libs-dry.txt" 2>&1 || ended=$?
  head -60 "$KEEP/libs-dry.txt" | clean
  echo "the script ended with $ended"
  if [ "$ended" != 0 ]; then
    echo "::error::the script of the libraries, asked what it would do, did not end well"
    return 1
  fi
  named=$("$PYTHON" "$HERE/libs_asked.py" python "$KEEP/libs-dry.txt" | tr -cd '[:print:]' | cut -c1-400) || named=""
  # the Python the script names is started AS THE PILOT only
  if [ -z "$named" ] || ! as_pilot /bin/test -x "$named"; then
    echo "::error::the script of the libraries did not name the Python it takes"
    return 1
  fi
  as_pilot "$named" -P - facts < "$HERE/libs_asked.py" > "$KEEP/libs-facts.txt" 2> /dev/null || true
  asked=0
  "$PYTHON" "$HERE/libs_asked.py" judge "$KEEP/libs-dry.txt" "$KEEP/libs-facts.txt" "$PLACE" "$STATE" || asked=1
  # what asking wrote: nothing of the account out of the two folders of the suite, nothing in the installation folder
  sudo find "$HOME_OF" -mindepth 1 | sort > "$KEEP/libs-written.txt"
  strays "$KEEP/libs-written.txt" "$STATE" "$CACHE" > "$KEEP/libs-strays.txt"
  echo "paths in the account of the pilot after the question: $(wc -l < "$KEEP/libs-written.txt" | tr -d ' ')"
  if [ -s "$KEEP/libs-strays.txt" ]; then
    head -50 "$KEEP/libs-strays.txt" | clean
    echo "::error::asking the script of the libraries wrote in the account out of the two folders of the suite"
    asked=1
  fi
  compare "$1" || asked=1
  return "$asked"
}

trial_start() {
  files=$1
  say "The pilot: an ordinary account, made for this trial, with a folder of its own, empty"
  # the name, the number and the folder must be new on this machine: the trial makes its account, it never takes one
  # that exists (its programs are stopped by number at the end). The search by number is read by what it prints: if
  # « dscl » fails there or prints nothing for a number that is taken, this refusal does not fall and the account is
  # made over it; the read by name and the folder are the two other bars
  if dscl . -read "/Users/$PILOT" > /dev/null 2>&1 || [ -n "$(dscl . -search /Users UniqueID "$PILOT_ID" 2> /dev/null)" ] || [ -e "$HOME_OF" ]; then
    echo "::error::an account « $PILOT », the number $PILOT_ID or the folder $HOME_OF exists on this machine before the trial: nothing is made, nothing is started"
    return 1
  fi
  sudo dscl . -create "/Users/$PILOT"
  sudo dscl . -create "/Users/$PILOT" UserShell /bin/sh
  sudo dscl . -create "/Users/$PILOT" UniqueID "$PILOT_ID"
  sudo dscl . -create "/Users/$PILOT" PrimaryGroupID 20
  sudo dscl . -create "/Users/$PILOT" NFSHomeDirectory "$HOME_OF"
  sudo mkdir "$HOME_OF"
  sudo chown "$PILOT":staff "$HOME_OF"
  sudo chmod 700 "$HOME_OF"
  as_pilot id | clean
  if [ "$(as_pilot id -u)" != "$PILOT_ID" ] || as_pilot id -Gn | tr ' ' '\n' | grep -qx admin; then
    echo "::error::the account that starts the suite is not the ordinary account of the trial"
    return 1
  fi
  before=$(sudo find "$HOME_OF" -mindepth 1 | wc -l | tr -d ' ')
  echo "paths in its folder before the start: $before"
  if [ "$before" != 0 ]; then
    echo "::error::the folder of the pilot is not empty before the start: nothing is started"
    return 1
  fi
  say "The Python this machine carries, as the launcher will look for it (nothing is installed)"
  for name in python3.12 python3.11 python3.14 python3.13 python3; do
    as_pilot /bin/sh -c "command -v $name && $name --version" 2>&1 | clean || true
  done

  say "The network of this machine, every service off for the time of the start"
  networksetup -listallnetworkservices | tail -n +2 | grep -v '^\*' > "$KEEP/services.txt"
  clean < "$KEEP/services.txt"
  back() {
    while IFS= read -r service; do
      sudo networksetup -setnetworkserviceenabled "$service" on || true
    done < "$KEEP/services.txt"
    # the pilot's programs, all of them: the account exists for this trial only
    sudo pkill -TERM -u "$PILOT_ID" 2> /dev/null || true
    n=0
    until netstat -rn -f inet | grep -q '^default' || [ "$n" -ge 90 ]; do sleep 1; n=$((n + 1)); done
    echo "the network of the machine is back after $n s: $(netstat -rn -f inet | grep -c '^default') default route(s)"
  }
  trap back EXIT
  while IFS= read -r service; do
    sudo networksetup -setnetworkserviceenabled "$service" off
  done < "$KEEP/services.txt"
  sleep 3
  if ! alone; then
    echo "::error::this machine still sees a network, or it cannot be read: the suite is NOT started"
    return 1
  fi

  code=0
  say "The help of the launcher, through lancer.command"
  as_pilot /bin/sh "$SUITE/lancer.command" --help < /dev/null > "$KEEP/help.txt" 2>&1 || code=$?
  head -12 "$KEEP/help.txt" | clean
  if ! grep -q -- '--page' "$KEEP/help.txt"; then
    echo "::error::the help of the launcher does not name --page (the launcher ended with $code)"
    return 1
  fi
  libs=0
  libs_asked "$files" || libs=1
  say "The suite, started once: what the entry SOG Pilot starts, without opening a browser"
  as_pilot /bin/sh "$SUITE/lancer.command" --no-browser < /dev/null > "$KEEP/launcher.log" 2>&1 &
  code=0
  "$PYTHON" "$HERE/trial_probe.py" macos || code=$?
  if [ "$code" != 0 ]; then
    # the verdict is given and stays: the launcher did not answer in time. What follows only says WHERE it stands,
    # read before it is stopped: its listening sockets, and what its program is doing as macOS samples it for two
    # seconds (the functions at the top of each thread; a Python program shows there the system call it waits in)
    say "The launcher did not answer: where its program stands (read only)"
    pgrep -u "$PILOT_ID" > "$KEEP/pilot-programs.txt" 2> /dev/null || true
    echo "programs of the pilot still running: $(wc -l < "$KEEP/pilot-programs.txt" | tr -d ' ')"
    while IFS= read -r pid; do
      case "$pid" in ''|*[!0-9]*) continue ;; esac
      ps -o pid=,etime=,command= -p "$pid" < /dev/null 2>&1 | clean
      sudo lsof -nP -a -p "$pid" -iTCP -sTCP:LISTEN < /dev/null 2>&1 | tail -n +2 | head -6 | clean
      sudo /usr/bin/sample "$pid" 2 -mayDie -file "$KEEP/sample.$pid.txt" < /dev/null > /dev/null 2>&1 || true
      if [ -s "$KEEP/sample.$pid.txt" ]; then
        grep -E '_socket|getaddrinfo|gethostby|getnameinfo|mdns|dns_|si_|bind|listen|connect|recv|select|poll|kevent|flock|fcntl|read|write|open|sleep|wait|lock' "$KEEP/sample.$pid.txt" | head -40 | clean
        sed -n '/Sort by top of stack/,/Binary Images/p' "$KEEP/sample.$pid.txt" | head -25 | clean
      else
        echo "  no sample of the program $pid"
      fi
    done < "$KEEP/pilot-programs.txt"
    # one more minute, to tell a slow start from one that never ends; it changes nothing in the verdict
    if "$PYTHON" "$HERE/trial_probe.py" macos > "$KEEP/second-wait.txt" 2>&1; then
      echo "the launcher answered in its second minute: a slow start, not a dead one. The verdict stays: no answer in 60 s"
    else
      echo "the launcher did not answer in its second minute either"
    fi
  fi
  # the network is read again with the suite running: still none
  if ! alone; then
    echo "::error::a network came back while the suite was running"
    code=1
  fi
  sudo pkill -TERM -u "$PILOT_ID" 2> /dev/null && echo "the launcher was still running: stopped" || echo "the launcher had already ended"
  sleep 2
  trap - EXIT
  back

  say "What the launcher wrote on its console"
  clean < "$KEEP/launcher.log"
  for word in 'Python retenu' 'Dossier'; do
    if grep -q "$word" "$KEEP/launcher.log"; then
      grep -m1 "$word" "$KEEP/launcher.log" | clean
    else
      echo "  no line with the words « $word » on the console"
    fi
  done
  if grep -Eiq 'error|permission denied|traceback' "$KEEP/launcher.log"; then
    grep -Ei 'error|permission denied|traceback' "$KEEP/launcher.log" | head -20 | clean
    echo "::error::the console of the launcher of the installed suite carries a fault"
    code=1
  else
    echo "no line with « error », « Permission denied » or « Traceback »"
  fi

  say "What the start wrote in the pilot's account"
  sudo find "$HOME_OF" -mindepth 1 | sort > "$KEEP/written.txt"
  head -200 "$KEEP/written.txt" | clean
  if ! sudo test -d "$STATE"; then
    echo "::error::the launcher of the installed suite made no folder of state in the account"
    code=1
  fi
  strays "$KEEP/written.txt" "$STATE" "$CACHE" > "$KEEP/strays.txt"
  if [ -s "$KEEP/strays.txt" ]; then
    head -50 "$KEEP/strays.txt" | clean
    echo "::error::the start wrote $(wc -l < "$KEEP/strays.txt" | tr -d ' ') path(s) of the account out of the two folders of the suite"
    code=1
  else
    echo "nothing out of the two folders of the suite (Library/Application Support/sog-suite, Library/Caches/sog-suite)"
  fi
  say "What the start left in the installation folder"
  compare "$files" || code=1
  if [ "$libs" != 0 ]; then
    echo "::error::the script of the libraries, asked what it would do before the start, is not judged good (above)"
    code=1
  fi
  return "$code"
}

trial_remove() {
  say "The folder taken away, as the last page of the installer tells the pilot (the Trash, with an administrator's password)"
  kept=$(sudo find "$HOME_OF" -mindepth 1 2> /dev/null | wc -l | tr -d ' ')
  sudo rm -rf "/Applications/SOG Suite"
  if [ -e "$PLACE" ]; then
    echo "::error::the folder of the suite is still there"
    return 1
  fi
  # the last page of the installer tells the pilot both gestures; each is read here, so that the page says what a run saw:
  # the folder gone, macOS still keeps the receipt of the package; the line of the page makes it forget it
  if /usr/sbin/pkgutil --pkg-info "$IDENTIFIER" > /dev/null 2>&1; then
    echo "the folder taken away, macOS still keeps the receipt of the package $IDENTIFIER (what the last page says)"
  else
    echo "::error::the folder taken away, macOS knows no package $IDENTIFIER any more: the last page says it keeps a receipt"
    return 1
  fi
  sudo /usr/sbin/pkgutil --forget "$IDENTIFIER" | clean || true
  if /usr/sbin/pkgutil --pkg-info "$IDENTIFIER" > /dev/null 2>&1; then
    echo "::error::« sudo pkgutil --forget $IDENTIFIER », the line of the last page, left the receipt of the package"
    return 1
  fi
  echo "« sudo pkgutil --forget $IDENTIFIER », the line of the last page: macOS knows no such package any more"
  after=$(sudo find "$HOME_OF" -mindepth 1 2> /dev/null | wc -l | tr -d ' ')
  echo "the folder of the suite is gone; $after path(s) of the state of the account stay in its own folder ($kept before the removal)"
  [ "$after" = "$kept" ]
}

case "${1:-} $#" in
  "install 3") trial_install "$2" "$3" ;;
  "start 2") trial_start "$2" ;;
  "remove 1") trial_remove ;;
  *) echo "usage: macos_trial.sh install <package.pkg> <files.json> | start <files.json> | remove"; exit 2 ;;
esac
