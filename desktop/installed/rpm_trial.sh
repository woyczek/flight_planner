#!/bin/sh
# Build farm: the .rpm of the installed suite, really installed in a container of Fedora on a machine of the farm
# (docs/technique/BUILD_FARM.md, section 12). Run by .github/workflows/packages_linux.yml, never on a workstation:
#     sh /trial/rpm_trial.sh look      # as root, NO network: what the image carries and what the package still asks
#     sh /trial/rpm_trial.sh repos     # as root, NO network: the two addresses « install » will take the dependencies from
#     sh /trial/rpm_trial.sh install   # as root, network on: « dnf install ./<file>.rpm », as a pilot would type it
#     sh /trial/rpm_trial.sh start rpm # as the user « pilot », NETWORK CUT by the job: the command of the menu entries
#     sh <copy>/rpm_trial.sh start deb # the same start for the .deb, on a machine of Ubuntu: an ordinary account, in a
#                                      # network of its own that holds the loopback interface and nothing else
#     sh /trial/rpm_trial.sh remove    # as root, network still cut: « dnf remove », and what is left
# The package is read in /pkg (read-only). Nothing here is part of a package.
# The only site « install » contacts is Fedora's own server, at two fixed addresses: no mirror picked from a list.
set -eu
export LC_ALL=C
HOST=dl.fedoraproject.org
# the hosts the package manager may name in what THIS run makes it write, a closed list compared exactly: ONE host,
# the server of the dependencies. kojipkgs.fedoraproject.org, which the owner's word of 26 December 2026 names, is
# NOT in it: it was read in the log of run 51853197692, and run 51956308094, its log cut in two, showed every one of
# those lines in the part the image already carried and none in what the run made dnf write. If dnf is one day sent
# there, or anywhere else, the job stops and says it: the question goes back to the owner with that fact
LOG_HOSTS="https://dl.fedoraproject.org"
# the log files of the package manager: the image carries one already, written when it was built
LOGS="/var/log/dnf5.log* /var/log/dnf.log*"
# « file:// » with an EMPTY authority is a file of the container itself (the key the image carries is written so in
# the repository file of the trial): no host. « file://anything » is not this entry
LOG_LOCAL="file://"
KEEP=/root/trial
OWNED="/opt/sog-suite /usr/bin/sog-suite /usr/share/doc/sog-suite /usr/share/icons/hicolor/scalable/apps/sog-suite.svg"

say() { printf '\n== %s\n' "$*"; }
entries() { ls /usr/share/applications/sog-suite-*.desktop 2> /dev/null || true; }
# every path of the system but the kernel's views, the two folders of the job and the notes of this trial
snapshot() { find / -xdev \( -path /pkg -o -path /trial -o -path "$KEEP" \) -prune -o -print | sort; }

system() {
  say "The system of the image"
  . /etc/os-release
  echo "$PRETTY_NAME"
  rpm --version
  dnf --version | head -2
  echo "$(rpm -qa | wc -l) packages"
  for tool in python3.12 python3.11 python3.14 python3.13 python3 git git-lfs xdg-open; do
    if command -v "$tool" > /dev/null; then echo "in the image: $tool ($("$tool" --version 2>&1 | head -1))"; else echo "not in the image: $tool"; fi
  done
  say "What the package manager of the image would read by default"
  grep -hE '^\[|^(metalink|mirrorlist|baseurl|enabled)=' /etc/yum.repos.d/*.repo || true
  key="/etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-$VERSION_ID-$(uname -m)"
  if [ -e "$key" ]; then echo "the key of Fedora $VERSION_ID is in the image: $key"; else echo "the key of Fedora $VERSION_ID is not in the image: $key"; fi
}

# the release and its updates, on Fedora's own server: the job asks these two addresses before « install » uses them
repos() {
  . /etc/os-release
  echo "https://$HOST/pub/fedora/linux/releases/$VERSION_ID/Everything/$(uname -m)/os/"
  echo "https://$HOST/pub/fedora/linux/updates/$VERSION_ID/Everything/$(uname -m)/"
}

# The cut between what the log already held and what THIS run makes the package manager write: the size of each log
# file, taken by this script right before « dnf install ». Never a date or a line read in the log itself: no line of
# a log can say where this run begins.
log_mark() {
  : > "$KEEP/log-mark.txt"
  # shellcheck disable=SC2086
  for file in $LOGS; do
    if [ -f "$file" ]; then printf '%s %s\n' "$(wc -c < "$file")" "$file" >> "$KEEP/log-mark.txt"; fi
  done
}

# The two parts. « before »: the first bytes of each file, up to its mark. « since »: every byte after the mark, and
# the WHOLE of a file that has no mark or is now shorter than its mark (a new file, a log turned over): counted as
# written by this run, which can only widen what the guard judges, never narrow it.
log_split() {
  : > "$KEEP/before.log"
  : > "$KEEP/since.log"
  # shellcheck disable=SC2086
  for file in $LOGS; do
    [ -f "$file" ] || continue
    mark=""
    while read -r size name; do
      if [ "$name" = "$file" ]; then mark=$size; fi
    done < "$KEEP/log-mark.txt"
    now=$(wc -c < "$file")
    if [ -n "$mark" ] && [ "$now" -ge "$mark" ]; then
      head -c "$mark" "$file" >> "$KEEP/before.log"
      # a last line the log held unfinished is read again with what follows it: the mark cannot cut an address in two
      if [ "$mark" -gt 0 ] && [ -n "$(head -c "$mark" "$file" | tail -c 1)" ]; then
        head -c "$mark" "$file" | tail -n 1 >> "$KEEP/since.log"
      fi
      tail -c "+$((mark + 1))" "$file" >> "$KEEP/since.log"
      echo "  $file: $mark bytes before this run, $((now - mark)) written since"
    else
      cat "$file" >> "$KEEP/since.log"
      echo "  $file: no size taken before this run, or shorter than it: read whole as written since ($now bytes)"
    fi
  done
}

# What a part of the log names (« before » or « since »): every address « scheme://authority » of any scheme, the
# authority taken whole (up to « / », « ? », « # », a space, a double quote or an angle bracket: an apostrophe and a
# parenthesis may be part of an authority, so they do not end it). For each one: how many lines name a package file
# there, how many different package files, and a few of those lines.
# « since » is JUDGED: each address is compared exactly, case included, with the closed list: a port, a « user@ », an
# address in brackets, a capital letter or another scheme is NOT in the list, on purpose, and stops the job.
# « before » is only TOLD: the history of the image, nothing this run asked.
# This says what the package manager WROTE, at best what it asked: never a redirection its server answered with,
# unless the log itself writes it; a line with a package file is not the proof of a download. And it speaks
# AFTERWARDS: a third site the package manager was sent to would be contacted before the job stops.
# The log is the package manager's, and is still not trusted: its control characters are removed BEFORE anything is
# read in it, and its lines are printed after fixed words, cut, so none can start a command of the job's log.
log_addresses() {
  part=$1
  tr -cd '[:print:]\n' < "$KEEP/$part.log" > "$KEEP/$part.txt"
  grep -oiE "[a-z][a-z0-9+.-]*://[^/?#[:space:]\"<>]*" "$KEEP/$part.txt" | sort | uniq -c > "$KEEP/$part-hosts.txt" || true
  if [ ! -s "$KEEP/$part-hosts.txt" ]; then
    if [ "$part" = since ]; then
      # no address to read is NOT a check passed: the run says so, and proves nothing about what was asked
      echo "::warning::NOT CHECKED: what the package manager wrote in this run names no address, so this run does not prove which addresses it asked"
    else
      echo "  no address"
    fi
    return 0
  fi
  other=0
  while read -r lines address; do
    with=$(grep -F -e "$address/" "$KEEP/$part.txt" | grep -c '\.rpm' || true)
    files=$(grep -F -e "$address/" "$KEEP/$part.txt" | grep -oE '[A-Za-z0-9._+~-]+\.rpm' | sort -u | wc -l)
    printf '  address %s: %s mentions; %s lines with a package file (.rpm), %s different package files\n' \
      "$(printf '%s' "$address" | cut -c1-200)" "$lines" "$with" "$files"
    grep -F -e "$address" "$KEEP/$part.txt" | head -2 | cut -c1-300 | sed 's/^/    first lines: /'
    grep -F -e "$address/" "$KEEP/$part.txt" | grep '\.rpm' | head -2 | cut -c1-300 | sed 's/^/    with a package: /'
    case " $LOG_HOSTS $LOG_LOCAL " in
      *" $address "*) ;;
      *) other=$((other + 1)); if [ "$part" = since ]; then echo "    NOT in the list"; else echo "    not in the list (told, not judged)"; fi ;;
    esac
  done < "$KEEP/$part-hosts.txt"
  if [ "$part" = since ] && [ "$other" != 0 ]; then
    echo "::error::what the package manager wrote in this run names $other address(es) out of the closed list"
    return 1
  fi
}

# Each site of the closed list, for this run: named or not in what the package manager wrote since the cut, and how
# many times the log named it before. Only fixed words, the names of the list and counts: the job copies these
# lines in its summary. « no trace » is what a log can say: it is not the proof that the site was not contacted.
log_sites() {
  : > "$KEEP/sites.txt"
  for host in $LOG_HOSTS; do
    since=0
    before=0
    while read -r lines address; do
      if [ "$address" = "$host" ]; then since=$lines; fi
    done < "$KEEP/since-hosts.txt"
    while read -r lines address; do
      if [ "$address" = "$host" ]; then before=$lines; fi
    done < "$KEEP/before-hosts.txt"
    if [ "$since" != 0 ]; then
      echo "- \`$host\`, contacted in this run: YES, the package manager names it $since times since « dnf install » began ($before times in the log before)" >> "$KEEP/sites.txt"
    else
      echo "- \`$host\`, contacted in this run: NO TRACE, the package manager does not name it since « dnf install » began ($before times in the log before, the history of the image)" >> "$KEEP/sites.txt"
    fi
  done
  cat "$KEEP/sites.txt"
}

trial_look() {
  system
  say "The network of this container"
  echo "interfaces: $(ls /sys/class/net | tr '\n' ' ')"
  test "$(ls /sys/class/net)" = lo
  say "What the package asks"
  rpm -qp --nosignature --requires /pkg/*.rpm
  echo "recommended:"
  rpm -qp --nosignature --recommends /pkg/*.rpm
  say "What the image lacks for it (nothing is installed: « rpm --test »)"
  if rpm -i --test --nosignature /pkg/*.rpm; then echo "nothing: the image already has what the package requires"; fi
}

trial_install() {
  system
  mkdir -p "$KEEP/stock-repos"
  mv /etc/yum.repos.d/*.repo "$KEEP/stock-repos/"
  test -e "$key"
  # the release and its updates, signatures checked with the key the image carries: the very addresses « repos » says
  # shellcheck disable=SC2046
  set -- $(repos)
  test $# = 2
  cat > /etc/yum.repos.d/trial.repo << EOF
[trial-fedora]
name=Fedora $VERSION_ID, release (the trial of the farm)
baseurl=$1
enabled=1
gpgcheck=1
gpgkey=file://$key
[trial-updates]
name=Fedora $VERSION_ID, updates (the trial of the farm)
baseurl=$2
enabled=1
gpgcheck=1
gpgkey=file://$key
EOF
  # the pilot of the trial: an ordinary account, written by hand (no tool of the image is needed)
  echo 'pilot:x:1000:1000:pilot:/home/pilot:/bin/sh' >> /etc/passwd
  echo 'pilot:x:1000:' >> /etc/group
  mkdir -p /home/pilot
  chown 1000:1000 /home/pilot
  rpm -qa | sort > "$KEEP/packages-before.txt"
  snapshot > "$KEEP/files-before.txt"

  say "dnf install, the command of the tutorial"
  ls -l /pkg/*.rpm
  # the size of each log file, taken here: what follows it is what this run made the package manager write
  log_mark
  dnf install -y /pkg/*.rpm

  say "The log of the package manager, cut at the size each file had before « dnf install »"
  log_split
  say "The addresses in the log BEFORE this run (the history of the image): told, not judged"
  log_addresses before
  say "The addresses the package manager wrote SINCE « dnf install » began: the closed list"
  log_addresses since
  say "Each site of the closed list, in this run"
  log_sites

  say "The installed package"
  rpm -q sog-suite
  rpm -qi sog-suite | grep -E '^(Name|Version|Release|Architecture|Signature|Build Host) *:'
  test "$(cat /opt/sog-suite/installed.txt)" = rpm
  test -z "$(rpm -q --scripts --triggers sog-suite)"
  # every file is the one the package holds: sizes, digests, owners, modes
  rpm -V sog-suite
  # shellcheck disable=SC2046,SC2086
  test -z "$(find $OWNED $(entries) \( ! -user root -o -perm /022 \) -print -quit)"
  rpm -ql sog-suite > "$KEEP/owned.txt"
  echo "$(wc -l < "$KEEP/owned.txt") paths, all owned by root and writable by root alone; no script, no trigger"
  entries

  say "The packages the package manager added with it"
  rpm -qa | sort > "$KEEP/packages-installed.txt"
  comm -13 "$KEEP/packages-before.txt" "$KEEP/packages-installed.txt" > "$KEEP/added.txt"
  echo "$(wc -l < "$KEEP/added.txt") packages:"
  cat "$KEEP/added.txt"
  for py in python3.12 python3.11 python3.14 python3.13 python3; do
    if command -v "$py" > /dev/null; then echo "$py: $("$py" --version 2>&1)"; fi
  done
}

# The network THIS process sees, read and never tried (no connection is attempted to prove anything): the loopback
# interface alone in /proc/net/dev, and no route in /proc/net/route. Those two files show the network of the process
# that reads them; a file that cannot be read is not a proof, and nothing is started.
alone() {
  if [ ! -r /proc/net/dev ] || [ ! -r /proc/net/route ]; then
    echo "the network of this process cannot be read"
    return 1
  fi
  links=$(sed '1,2d' /proc/net/dev | cut -d: -f1 | tr -d ' ' | sort | tr '\n' ' ')
  routes=$(sed '1d' /proc/net/route | grep -c . || true)
  echo "interfaces: ${links:-none}; routes: $routes"
  [ "$links" = "lo " ] && [ "$routes" = 0 ]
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

# $1: the word the installed form must say, « rpm » (the container of Fedora) or « deb » (a machine of Ubuntu)
trial_start() {
  form=$1
  say "The pilot, and the network"
  id
  # an ordinary account, in no group but its own: it inherits nothing of the machine
  if [ "$(id -u)" = 0 ] || [ "$(id -Gn)" != "$(id -un)" ]; then
    echo "::error::the account that starts the suite is root, or belongs to another group than its own"
    return 1
  fi
  # the job has cut the network (the container disconnected, or a network of its own for this process): nothing the
  # launcher starts can leave the machine. Proved here, before anything is started; otherwise nothing is started
  if ! alone; then
    echo "::error::this process sees a network, or cannot read it: the suite is NOT started"
    return 1
  fi
  cd "$HOME"
  say "The marker of the installed form"
  # the file that tells the launcher it is installed (tools/state_roots.py): a file of the package, one word. On
  # Ubuntu the job reads the list of the package itself, as root, before this start
  listed=1
  if [ "$form" = rpm ]; then listed=$(rpm -ql sog-suite | grep -cx /opt/sog-suite/installed.txt || true); fi
  if [ "$listed" = 1 ] && [ "$(cat /opt/sog-suite/installed.txt)" = "$form" ]; then
    echo "installed.txt says: $form"
  else
    echo "::error::installed.txt is not a file of the installed package, or does not say « $form »"
    return 1
  fi
  say "The help of the launcher"
  sog-suite --help > help.txt
  head -8 help.txt
  grep -q -- '--page' help.txt
  say "The suite, started once (no browser on this machine)"
  sog-suite --no-browser > launcher.log 2>&1 &
  pid=$!
  code=0
  python3 - "$form" << 'PY' || code=$?
import json, sys, time, urllib.request
want = sys.argv[1]
deadline = time.time() + 60


def ask(port, path):
    # a question of the launcher's own page: the header that page sends, an answer of bounded size
    request = urllib.request.Request(f'http://127.0.0.1:{port}/{path}', headers={'X-SOG-Setup': '1'})
    with urllib.request.urlopen(request, timeout=5) as r:
        return json.loads(r.read(262144))


def said(value):
    # a value of an answer, quoted and cut: it cannot start a line of the job's log
    return json.dumps(value)[:200]


while time.time() < deadline:
    for port in range(8000, 8020):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/config/repository_tree', timeout=1.5) as r:
                if b'REPOSITORY_TREE' not in r.read(4096):
                    continue
        except Exception:
            continue
        # the same question the launcher asks itself to know the suite is already running; then the two first pages
        print(f'the launcher answers on 127.0.0.1:{port}')
        for path in ('', 'frame/'):
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/{path}', timeout=5) as r:
                    print(f'  /{path}: {r.status}, {len(r.read())} bytes')
            except Exception as e:
                print(f'  /{path}: {str(e)[:120]}')
        # what the launcher says of itself: the form it runs in, the word of installed.txt. null is the zip form
        # (the launcher believes it is not installed) and a missing field is a base that cannot say it: both fail
        try:
            status = ask(port, '__setup/status')
            print(f"  /__setup/status: form {said(status.get('form'))}, script {said(status.get('script'))}, version {said(status.get('version'))}")
            if status.get('form') != want:
                print(f'::error::the launcher of the installed suite does not say the form "{want}"')
                sys.exit(1)
        except Exception as e:
            print(f'  /__setup/status: {str(e)[:120]}')
            print('::error::the launcher of the installed suite did not say the form it runs in')
            sys.exit(1)
        sys.exit(0)
    time.sleep(0.5)
print('the launcher did not answer in 60 s')
sys.exit(1)
PY
  if kill -0 "$pid" 2> /dev/null; then
    echo "the launcher was still running: stopped"
    kill -TERM "$pid"
  else
    echo "the launcher had ended by itself"
  fi
  wait "$pid" 2> /dev/null || true
  say "What the launcher wrote on its console"
  tr -cd '[:print:]\n' < launcher.log | sed 's/^/  /'
  say "The folder the launcher says it runs from"
  if grep -q 'Dossier :' launcher.log; then
    grep -m 1 'Dossier :' launcher.log | tr -cd '[:print:]\n' | cut -c1-200 | sed 's/^/  the console says: /'
  else
    echo "  no line « Dossier : » on the console"
  fi
  # a fault of the suite is said here and fails the trial: it is never worked around in this script
  say "No fault on the console of the launcher"
  if grep -iE 'error|permission denied|traceback' launcher.log | tr -cd '[:print:]\n' | cut -c1-300 | sed 's/^/  a fault: /' | grep .; then
    echo "::error::the console of the launcher of the installed suite carries a fault"
    code=1
  else
    echo "no line with « error », « Permission denied » or « Traceback »"
  fi
  say "What the start wrote in the home folder of the pilot: names only, never a content"
  # the folders of the installed form (tools/state_roots.py): what is kept, and what may be evicted
  keep="${XDG_DATA_HOME:-$HOME/.local/share}/sog-suite"
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/sog-suite"
  stray_list=$(mktemp)
  find "$HOME" -mindepth 1 ! -path "$HOME/help.txt" ! -path "$HOME/launcher.log" ! -path "$HOME/wrote.txt" | sort > "$HOME/wrote.txt"
  echo "$(wc -l < "$HOME/wrote.txt") paths:"
  head -200 "$HOME/wrote.txt" | tr -cd '[:print:]\n' | cut -c1-200 | sed 's/^/  /'
  if [ -d "$keep" ]; then
    echo "the folder of the state of the pilot is there: $keep"
  else
    echo "::error::the launcher of the installed suite made no folder of state in the home of the pilot"
    code=1
  fi
  # every path written is one of the two folders, inside one of them, or a folder that leads to one of them
  strays "$HOME/wrote.txt" "$keep" "$cache" > "$stray_list"
  out=$(wc -l < "$stray_list")
  tr -cd '[:print:]\n' < "$stray_list" | head -50 | cut -c1-200 | sed 's/^/  out of the folders of the state: /'
  rm -f "$stray_list"
  if [ "$out" != 0 ]; then
    echo "::error::the start wrote $out path(s) of the home of the pilot out of the folders of the state"
    code=1
  else
    echo "nothing written in the home of the pilot out of the folders of the state"
  fi
  say "What the start left in the installed suite"
  if [ "$form" != rpm ]; then
    echo "the files of the package are read again by the job, as root, after this start"
  elif rpm -V sog-suite; then
    echo "the files of the package are unchanged"
  else
    echo "::error::rpm -V reports the lines above: a file of the package changed"
    code=1
  fi
  left=$(find /opt/sog-suite -newer "$HOME/help.txt" | head -50)
  if [ -n "$left" ]; then
    printf '%s\n' "$left" | tr -cd '[:print:]\n' | cut -c1-200 | sed 's/^/  written: /'
    echo "::error::the start wrote under /opt/sog-suite"
    code=1
  else
    echo "nothing written under /opt/sog-suite"
  fi
  return "$code"
}

trial_remove() {
  say "dnf remove (the network is still cut)"
  test "$(ls /sys/class/net)" = lo
  dnf remove -y sog-suite
  if rpm -q sog-suite > /dev/null; then echo "the package is still installed"; exit 1; fi

  say "What is left of the package"
  # shellcheck disable=SC2046,SC2086
  left=$(find $OWNED $(entries) 2> /dev/null || true)
  if [ -n "$left" ]; then echo "$left" | head -100; else echo "nothing: none of its paths is left"; fi
  still=0
  while IFS= read -r path; do
    if [ -e "$path" ] || [ -L "$path" ]; then echo "still there: $path"; still=$((still + 1)); fi
  done < "$KEEP/owned.txt"
  echo "$still of the $(wc -l < "$KEEP/owned.txt") paths of the package still there"

  say "The packages that came with it and stay"
  rpm -qa | sort > "$KEEP/packages-after.txt"
  comm -13 "$KEEP/packages-before.txt" "$KEEP/packages-after.txt" > "$KEEP/kept.txt"
  echo "$(wc -l < "$KEEP/kept.txt") of the $(wc -l < "$KEEP/added.txt") packages added with it stay:"
  cat "$KEEP/kept.txt"

  say "Every other path the system gained since before the installation"
  snapshot > "$KEEP/files-after.txt"
  comm -13 "$KEEP/files-before.txt" "$KEEP/files-after.txt" > "$KEEP/gained.txt"
  # the package manager's own records and caches, the logs and the pilot's home are counted, not listed
  own='^/(var/cache|var/lib/dnf|var/lib/rpm|var/log|usr/lib/sysimage|home/pilot|etc/yum\.repos\.d|tmp|run)(/|$)'
  echo "$(wc -l < "$KEEP/gained.txt") paths gained, $(grep -cE "$own" "$KEEP/gained.txt" || true) of them the package manager's records, caches and logs, or the pilot's home"
  grep -vE "$own" "$KEEP/gained.txt" > "$KEEP/others.txt" || true
  echo "$(wc -l < "$KEEP/others.txt") others (what the removed packages left behind, and the files of those that stay), by folder:"
  cut -d/ -f1-4 "$KEEP/others.txt" | sort | uniq -c | sort -rn | head -40
  test -z "$left" && test "$still" -eq 0
}

case "${1:-}" in
  look) trial_look ;;
  repos) repos ;;
  install) trial_install ;;
  start)
    case "${2:-}" in
      rpm | deb) trial_start "$2" ;;
      *) echo "usage: rpm_trial.sh start rpm|deb"; exit 2 ;;
    esac ;;
  remove) trial_remove ;;
  *) echo "usage: rpm_trial.sh look | repos | install | start rpm|deb | remove"; exit 2 ;;
esac
