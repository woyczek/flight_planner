#!/bin/sh
# Build farm: the .rpm of the installed suite, really installed in a container of Fedora on a machine of the farm
# (docs/technique/BUILD_FARM.md, section 12). Run by .github/workflows/packages_linux.yml, never on a workstation:
#     sh /trial/rpm_trial.sh look      # as root, NO network: what the image carries and what the package still asks
#     sh /trial/rpm_trial.sh nopython  # as root, NO network, a container of its own: the launcher without Python,
#                                      # never from a terminal; nothing may be installed
#     sh /trial/rpm_trial.sh repos     # as root, NO network: the two addresses « install » will take the dependencies from
#     sh /trial/rpm_trial.sh install   # as root, network on: « dnf install ./<file>.rpm », as a pilot would type it
#     sh /trial/rpm_trial.sh start rpm # as the user « pilot », NETWORK CUT by the job: the command of the menu entries
#     sh <copy>/rpm_trial.sh start deb # the same start for the .deb, on a machine of Ubuntu: an ordinary account, in a
#                                      # network of its own that holds the loopback interface and nothing else
#     sh /trial/rpm_trial.sh remove    # as root, network still cut: « dnf remove », and what is left
# and, for the trial of the upgrade (rpm or deb, between two starts, the process seeing NO network):
#     sh <copy>/rpm_trial.sh witness   # as the pilot: one file of his own in what the suite keeps
#     sh <copy>/rpm_trial.sh libs dry|real # as the pilot: the script of the suite that installs the optional libraries.
#                                      # « dry »: asked what it would do (« --dry-run », nothing run, no network);
#                                      # « real »: then run for good, yes to the PDF group only: pip asks PyPI
#     sh <copy>/rpm_trial.sh start rpm|deb libs  # the start, and the launcher asked what it finds of those libraries
#     sh <copy>/rpm_trial.sh upgrade rpm|deb <following package> <older package> <home of the pilot>
#                                      # as root: the following number over the installed one with the tool of the
#                                      # system, then the older package over it; the state must not change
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
# the compiled module of the route engine the package lays (section 11): the line the launcher must write on its
# console once it has loaded it, in its own words (tools/route_engine/rust_core.py, LINES). ENGINE_JUDGED says whether
# a start fails without that line: « yes » since the loader reads the folder the installer lays (state_roots.route_core
# and rust_core.py of 31 December 2026); it was « no » on the base before them, where the loader said, rightly, that
# the station had no module. Written here and nowhere else: no argument, no variable of the job changes it.
SHIPPED=/opt/sog-suite/tools/route_core/shipped
ENGINE_LINE="Moteur de route : module compilé (Rust)."
ENGINE_JUDGED=yes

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

# The launcher on a system WITHOUT Python (asked by the ergonomist, 31 Dec 2026): what its question does when nobody
# can answer it. A container of its own, thrown away, with NO network: the files of the package are laid without
# its dependencies (« rpm -i --nodeps »: the package manager would refuse it otherwise, and that refusal is the trial
# of the job « floor »), so that the suite is there and Python is not. The command of the menu entries is then
# played three times by an ordinary account, never from a terminal: with nothing to read, with a « o » coming from a
# pipe, with an empty line coming from a pipe. Judged: the suite does not start, no Python appears, the list of
# the packages is the same after. What the launcher SAYS is printed, not judged: its sentences are its owner's.
# NOT played: the question itself, which needs a terminal and a hand
trial_nopython() {
  system
  say "The network of this container"
  echo "interfaces: $(ls /sys/class/net | tr '\n' ' ')"
  test "$(ls /sys/class/net)" = lo
  say "No Python in the image"
  for tool in python3.12 python3.11 python3.14 python3.13 python3 python; do
    if command -v "$tool" > /dev/null 2>&1; then
      echo "::error::$tool is in the image: this trial needs a system without Python, and proves nothing here"
      exit 1
    fi
  done
  echo "none of python3.12, python3.11, python3.14, python3.13, python3, python"
  say "The files of the package laid without its dependencies (rpm -i --nodeps), nothing downloaded"
  rpm -i --nodeps --nosignature /pkg/*.rpm
  test -f /opt/sog-suite/lancer.sh
  test -x /usr/bin/sog-suite
  rpm -qa | sort > /tmp/nopython-before.txt
  echo "$(wc -l < /tmp/nopython-before.txt) packages, the suite among them"
  mkdir /tmp/pilot
  chown 1000:1000 /tmp/pilot
  played=0
  for input in nothing yes-from-a-pipe empty-line-from-a-pipe; do
    say "The command of the menu entries, as an ordinary account, not from a terminal: $input"
    code=0
    case "$input" in
      nothing) timeout 60 chroot --userspec=1000:1000 / env HOME=/tmp/pilot sh /usr/bin/sog-suite < /dev/null > /tmp/nopython.txt 2>&1 || code=$? ;;
      yes-from-a-pipe) printf 'o\n' | timeout 60 chroot --userspec=1000:1000 / env HOME=/tmp/pilot sh /usr/bin/sog-suite > /tmp/nopython.txt 2>&1 || code=$? ;;
      *) printf '\n' | timeout 60 chroot --userspec=1000:1000 / env HOME=/tmp/pilot sh /usr/bin/sog-suite > /tmp/nopython.txt 2>&1 || code=$? ;;
    esac
    tr -cd '[:print:]\n\200-\377' < /tmp/nopython.txt | cut -c1-300 | sed -n '1,30p' | sed 's/^/  | /'
    echo "it ended with code $code, after $(wc -l < /tmp/nopython.txt) line(s)"
    if [ "$code" = 0 ]; then
      echo "::error::the launcher ended with 0 on a system without Python"
      exit 1
    fi
    if [ "$code" = 124 ]; then
      echo "::error::the launcher was still waiting after 60 s with no terminal: it must stop at once"
      exit 1
    fi
    for tool in python3.12 python3.11 python3.14 python3.13 python3 python; do
      if command -v "$tool" > /dev/null 2>&1; then
        echo "::error::$tool appeared: something was installed with no terminal ($input)"
        exit 1
      fi
    done
    rpm -qa | sort > /tmp/nopython-after.txt
    # « comm », of coreutils: the image of Fedora has neither « cmp » nor « diff » (first run 53006545517, red by that)
    # the comparison ALONE in its line, never the head of a pipe: this shell has no « pipefail », and a « comm » absent
    # or failing would otherwise give no line, read as « nothing changed » (Sécurisation, 31 Dec 2026)
    if ! comm -3 /tmp/nopython-before.txt /tmp/nopython-after.txt > /tmp/nopython-moved.txt; then
      echo "::error::the two lists of packages could not be compared ($input)"
      exit 1
    fi
    if [ -s /tmp/nopython-moved.txt ]; then
      tr -cd '[:print:]\n' < /tmp/nopython-moved.txt | cut -c1-120 | sed -n '1,20p' | sed 's/^/  | /'
      echo "::error::the list of the packages changed with no terminal ($input): $(wc -l < /tmp/nopython-moved.txt) line(s)"
      exit 1
    fi
    echo "no Python appeared; the list of the packages is the same ($(wc -l < /tmp/nopython-after.txt) packages)"
    played=$((played + 1))
  done
  echo "verdict: on a system without Python and with no terminal ($played plays: nothing to read, a « o » from a pipe, an empty line from a pipe), the launcher stops, installs nothing and the list of the packages does not change; the question itself, which needs a terminal, is not played"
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

  # the package recommends python3-pip (the script of the optional libraries needs pip): read before, judged after
  say "pip before the installation"
  if command -v python3 > /dev/null 2>&1 && python3 -m pip --version > /dev/null 2>&1; then
    pip_before=present
    echo "pip is already in this image: that the installation brings it is NOT proved by this run"
  else
    pip_before=absent
    echo "no pip in this image (python3: $(command -v python3 || echo none)): the installation has to bring it"
  fi

  # the package recommends python3-tkinter (the window « choose a folder » of the launcher): read before, judged after
  say "The window module of Python (tkinter) before the installation"
  if command -v python3 > /dev/null 2>&1 && python3 -c 'import tkinter' 2> /dev/null; then
    tk_before=present
    echo "tkinter is already in this image: that the installation brings it is NOT proved by this run"
  else
    tk_before=absent
    echo "no tkinter in this image (python3: $(command -v python3 || echo none)): the installation has to bring it"
  fi

  say "dnf install, the command of the tutorial"
  ls -l /pkg/*.rpm
  # the size of each log file, taken here: what follows it is what this run made the package manager write
  log_mark
  # THE WEIGHT, measured before anything is installed: dnf is asked twice and answered no (« --assumeno »), with
  # what the package recommends and without. This image is a bare Fedora: the numbers are what dnf would bring
  # there, more than at a pilot's who already has a desktop. Counted in the table dnf prints: its rows, and the
  # sum of its column « Size » (what dnf says each package takes once installed)
  say "The weight of the installation on this bare image: asked, answered no, nothing installed"
  for weak in True False; do
    dnf install --assumeno --setopt=install_weak_deps=$weak /pkg/*.rpm > "$KEEP/weight.txt" 2>&1 || true
    tr -cd '[:print:]\n' < "$KEEP/weight.txt" | awk -v weak="$weak" '
      $NF ~ /^(B|KiB|MiB|GiB)$/ && $(NF - 1) ~ /^[0-9.]+$/ && NF >= 6 {
        n += 1
        size = $(NF - 1) + 0
        if ($NF == "B") size /= 1048576; else if ($NF == "KiB") size /= 1024; else if ($NF == "GiB") size *= 1024
        total += size
      }
      /^ *(Total size|After this operation|Need to download)/ { said = said "\n  | " substr($0, 1, 200) }
      END { printf "weight: with install_weak_deps=%s, dnf would install %d package(s), %.0f MiB once installed (the sum of its table)%s\n", weak, n, total, said }'
  done
  if rpm -q sog-suite > /dev/null 2>&1; then
    echo "::error::the measure installed the package: « --assumeno » did not hold"
    exit 1
  fi
  dnf install -y /pkg/*.rpm

  say "pip after the installation"
  if ! python3 -m pip --version > /dev/null 2>&1; then
    echo "::error::« dnf install » of the package left python3 without pip: the script of the optional libraries cannot run"
    exit 1
  fi
  python3 -m pip --version | tr -cd '[:print:]\n' | cut -c1-200 | sed 's/^/  | /'
  rpm -q python3-pip
  echo "verdict: pip before « dnf install »: $pip_before; after: present, brought with the package (it recommends python3-pip)"

  say "The window module of Python (tkinter) after the installation"
  if ! python3 -c 'import tkinter' 2> /dev/null; then
    echo "::error::« dnf install » of the package left python3 without tkinter: the launcher cannot open its window to choose a folder"
    exit 1
  fi
  # imported only: no window is opened (the container has no screen). The package that owns the file is READ
  tk_file=$(python3 -c 'import _tkinter; print(_tkinter.__file__)')
  python3 -c 'import sys, tkinter; print("  | import tkinter answers: Python %d.%d.%d, Tk %s" % (sys.version_info[:3] + (tkinter.TkVersion,)))'
  tk_owner=$(rpm -qf --qf '%{NAME}' "$tk_file" 2> /dev/null | tr -cd 'A-Za-z0-9+._-' | cut -c1-80)
  if [ -z "$tk_owner" ]; then tk_owner='no package rpm names'; fi
  echo "  | $(printf '%s' "$tk_file" | tr -cd '[:print:]' | cut -c1-200) belongs to the package: $tk_owner"
  rpm -q python3-tkinter
  echo "verdict: tkinter before « dnf install »: $tk_before; after: « import tkinter » answers, brought with the package (it recommends python3-tkinter; the file of the module belongs to $tk_owner)"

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
  python3 - "$form" "${2:-}" << 'PY' || code=$?
import json, sys, time, urllib.request
want = sys.argv[1]
libs = sys.argv[2] == 'libs'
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
        # the route engine: the launcher loads the laid module once, in a bounded child of its own, then writes ONE
        # line on its console. Its diagnostic is asked until it says the module serves or why it does not (90 s at
        # most: the launcher gives its child 60), then the line is waited for in the console. Printed here, judged
        # by the shell below
        engine, until = None, time.time() + 90
        while time.time() < until:
            try:
                engine = ask(port, '__setup/workstation').get('routeEngine')
            except Exception:
                engine = None      # the launcher is busy with the first load, or the answer is not read: asked again
            if isinstance(engine, dict) and (engine.get('ready') is True or engine.get('cause')):
                break
            time.sleep(1)
        if isinstance(engine, dict):
            print('  the diagnostic of the route engine: ' + ', '.join(f'{k} {said(engine.get(k))}' for k in ('engine', 'ready', 'cause', 'built', 'source', 'provenance')))
        else:
            print('  the diagnostic of the route engine was not read')
        until = time.time() + 15
        while time.time() < until:
            try:
                with open('launcher.log', 'rb') as f:
                    if b'Moteur de route' in f.read(1048576):
                        break
            except OSError:
                pass
            time.sleep(0.5)
        if libs:
            # the question the page of the suite asks (the read-only verb « pdf/status »): what the RUNNING launcher
            # finds of the optional libraries. Asked as the page does: answered in the request itself when it is
            # short, else read by the number of the question, once a second, thirty times at most. JUDGED: the
            # launcher must say the group « pdf » ready, in its own words (« ready: true »)
            def groups(value, depth=0):
                # the list « groups » of an answer: in the result of the question, itself in what is returned
                if isinstance(value, dict) and depth < 5:
                    if isinstance(value.get('groups'), list):
                        return value['groups']
                    for inner in value.values():
                        found = groups(inner, depth + 1)
                        if found is not None:
                            return found
                return None
            try:
                body = json.dumps({'set': 'pdf', 'verb': 'status', 'args': {}, 'answer': True}).encode()
                request = urllib.request.Request(f'http://127.0.0.1:{port}/__setup/regen/job', data=body, headers={'X-SOG-Setup': '1', 'Content-Type': 'application/json'})
                with urllib.request.urlopen(request, timeout=30) as r:
                    answer = json.loads(r.read(262144))
                number = answer.get('job') if isinstance(answer, dict) else None
                found = groups(answer)
                turns = 0
                while found is None and isinstance(number, str) and number.isalnum() and turns < 30:
                    turns += 1
                    time.sleep(1)
                    answer = ask(port, '__setup/regen/job?id=' + number[:40])
                    found = groups(answer)
                print(f"  pdf/status asked of the running launcher: keys {said(sorted(answer))}, read again {turns} time(s)")
                ready = {}
                for group in found or []:
                    if isinstance(group, dict):
                        ready[str(group.get('id'))[:20]] = group.get('ready')
                        print(f"  the running launcher: group {said(group.get('id'))}, ready: {said(group.get('ready'))}")
                if ready.get('pdf') is not True:
                    print('::error::the running launcher does not say the PDF group of the optional libraries ready')
                    sys.exit(1)
                print('verdict: started again in an empty network, the launcher of the installed suite says the PDF group of the optional libraries ready (its verb pdf/status, « ready: true »)')
            except SystemExit:
                raise
            except Exception as e:
                print(f'  pdf/status asked of the running launcher: {str(e)[:120]}')
                print('::error::the running launcher did not say what it finds of the optional libraries')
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
  say "The route engine the launcher says, and the module the package laid"
  ls -ln "$SHIPPED" 2>&1 | tr -cd '[:print:]\n' | cut -c1-200 | sed 's/^/  /'
  # the three laid files, judged here as the builder judged them (against the installed version.json), and the module
  # LOADED by the Python of this system, as the pilot and in the cut network: a package that lays a module this
  # distribution cannot load is a fault, whatever the launcher does with it. « -I »: nothing else is imported
  if loaded=$(python3 -I "$(dirname "$0")/shipped_module.py" laid /opt/sog-suite linux-x86_64 2>&1); then
    printf '%s\n' "$loaded" | tr -cd '[:print:]\n' | cut -c1-400 | sed 's/^/  /'
  else
    printf '%s\n' "$loaded" | tr -cd '[:print:]\n' | cut -c1-400 | sed 's/^/  /'
    echo "::error::the compiled module the package laid is not the one of its version.json, or does not load in the Python of this system"
    code=1
  fi
  said=$(grep -m 1 'Moteur de route' launcher.log | tr -cd '[:print:]\n' | sed 's/^.*Moteur de route/Moteur de route/' | cut -c1-300 || true)
  shown=$(printf '%s' "$ENGINE_LINE" | tr -cd '[:print:]\n')
  if [ -z "$said" ]; then
    echo "  no line « Moteur de route » on the console"
  else
    echo "  the console says: $said"
  fi
  if [ -n "$said" ] && [ "$said" = "$shown" ]; then
    echo "verdict: the launcher of the installed suite loaded the compiled module the package laid, and says so"
  elif [ "$ENGINE_JUDGED" = yes ]; then
    echo "::error::the launcher of the installed suite does not say it loaded the compiled module the package laid"
    code=1
  else
    echo "NOT PROVED: the launcher does not say it loaded the compiled module. Told, not judged (ENGINE_JUDGED is not « yes »)"
  fi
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
  if [ "${2:-}" = libs ]; then
    # after the libraries: the cache pip keeps for the account, written by pip in the step before, is told and
    # counted, and is not a fault of this start
    pips=$(grep -c "^$HOME/\.cache/pip\(/\|\$\)" "$stray_list" || true)
    echo "$pips paths of the cache pip keeps for the account (~/.cache/pip), left by the installation of the libraries"
    grep -v "^$HOME/\.cache/pip\(/\|\$\)" "$stray_list" > "$stray_list.kept" || true
    mv "$stray_list.kept" "$stray_list"
  fi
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

# What the file of the pilot says, in the trial of the upgrade
WITNESS="a file of the pilot, written before the upgrade"

# As the pilot: one file of his own in the folder of what the suite keeps, which a start has made
trial_witness() {
  keep="${XDG_DATA_HOME:-$HOME/.local/share}/sog-suite"
  if [ "$(id -u)" = 0 ] || [ ! -d "$keep" ] || [ -L "$keep" ]; then
    echo "::error::the file of the pilot is written by an ordinary account, in the folder of state a start has made"
    return 1
  fi
  printf '%s\n' "$WITNESS" > "$keep/upgrade-witness.txt"
  echo "the pilot wrote his file in the folder of what the suite keeps"
}

# What a pilot has in the two folders of the state ($1: his home): every path with its kind, a file with its size and
# the time of its last writing, a link with its target (never followed, never read), then the sha256 of every file.
# Sorted: two of these lists are compared
kept() {
  for folder in "$1/.local/share/sog-suite" "$1/.cache/sog-suite"; do
    if [ -L "$folder" ]; then
      echo "l (a link, not entered) $folder"
    elif [ -d "$folder" ]; then
      find "$folder" \( -type f -printf 'f %s %T@ %p\n' \) -o \( -type l -printf 'l %l %p\n' \) -o -printf '%y %p\n'
      find "$folder" -type f -exec sha256sum {} +
    fi
  done | sort
}

# The version of the installed package, and the one a package file carries: the signs of a version only
version_installed() {
  if [ "$1" = rpm ]; then rpm -q --queryformat '%{VERSION}\n' sog-suite; else dpkg-query -W -f='${Version}\n' sog-suite; fi | tr -cd '0-9A-Za-z.~\n' | cut -c1-40
}
version_of() {
  if [ "$1" = rpm ]; then rpm -qp --nosignature --queryformat '%{VERSION}\n' "$2"; else dpkg-deb -f "$2" Version; fi | tr -cd '0-9A-Za-z.~\n' | cut -c1-40
}

# What a tool of the system wrote ($1: the file, $2: the fixed word before each line): printable signs, cut, 60 lines
told() { tr -cd '[:print:]\n' < "$1" | cut -c1-200 | head -60 | sed "s/^/  $2: /"; }

# After the following package, and again after the older one was asked: ONE package of the suite, at the version
# expected ($2); every file as the package holds it; version.json of the installed suite says that version; the file
# of the pilot and every path of the state as they were ($4: the list taken before). $1: rpm or deb; $3: the home;
# $5: when
upgraded() {
  wrong=0
  got=$(version_installed "$1")
  echo "$5: the installed package is at version $got ($(printf '%s\n' "$got" | grep -c .) package of the suite); the version expected: $2"
  if [ -z "$2" ] || [ "$got" != "$2" ]; then
    echo "::error::$5: the installed package is not ONE package at the version expected"
    wrong=1
  fi
  if [ "$1" = rpm ]; then changed=$(rpm -V sog-suite 2>&1 || true); else changed=$(dpkg --verify sog-suite 2>&1 || true); fi
  if [ -n "$changed" ]; then
    printf '%s\n' "$changed" > "$WORK/changed.txt"
    told "$WORK/changed.txt" "verify"
    echo "::error::$5: a file of the installed package is not the one the package holds"
    wrong=1
  fi
  said=$(grep -cE "\"$(printf '%s' "$2" | tr '~' '-' | sed 's/[.]/[.]/g')-g[0-9a-f]{10}\"" /opt/sog-suite/version.json || true)
  if [ "$said" != 1 ]; then
    echo "::error::$5: version.json of the installed suite does not say the version of the installed package"
    wrong=1
  fi
  # shellcheck disable=SC2086
  if [ -n "$(find $OWNED /usr/share/applications/sog-suite-*.desktop \( ! -user root -o -perm /022 \) -print -quit)" ]; then
    echo "::error::$5: a path of the package is not root's, or can be written by another"
    wrong=1
  fi
  kept "$3" > "$WORK/now.txt"
  # the comparison ALONE in its line (no « pipefail » here: a « comm » that fails must not read as « nothing moved »)
  if ! comm -3 "$4" "$WORK/now.txt" > "$WORK/moved.txt"; then
    echo "::error::$5: what the account kept could not be compared"
    exit 1
  fi
  moved=$(wc -l < "$WORK/moved.txt")
  whole=no
  if [ "$(cat "$3/.local/share/sog-suite/upgrade-witness.txt" 2> /dev/null || true)" = "$WITNESS" ]; then whole=yes; fi
  echo "$5: every file of the package as the package holds it: $([ -z "$changed" ] && echo yes || echo no); version.json says that version: $([ "$said" = 1 ] && echo yes || echo no); the file of the pilot says what he wrote: $whole; $(wc -l < "$WORK/now.txt") lines of the state ($(wc -l < "$4") before the upgrade), not the same as before: $moved"
  if [ "$whole" != yes ] || [ "$moved" != 0 ]; then
    told "$WORK/moved.txt" "not the same"
    echo "::error::$5: the file of the pilot or what the suite kept in his home changed"
    wrong=1
  fi
  return "$wrong"
}

# What the folder pip fills may hold, by the names pip writes there (lower case, « - »): the libraries of the PDF
# group, which must all be there, and what they bring with them, which may. Any other name fails the trial
LIBS_ASKED="pdfminer-six pdfplumber pillow pypdf pypdfium2"
LIBS_BROUGHT="cffi charset-normalizer cryptography pycparser"

# As the pilot: the script of the installed suite that installs the optional libraries ($1: dry or real)
trial_libs() {
  mode=$1
  if [ "$(id -u)" = 0 ]; then
    echo "::error::the script of the libraries is run by an ordinary account"
    return 1
  fi
  cd "$HOME"
  keep="${XDG_DATA_HOME:-$HOME/.local/share}/sog-suite"
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/sog-suite"
  script=/opt/sog-suite/installer_bibliotheques.sh
  # the notes of this trial: out of the home of the pilot, which the trial lists
  notes=$(mktemp -d)
  : > "$notes/before"
  # nothing of the installed suite is newer than that file, or the script of the libraries wrote there ($1: when)
  untouched() {
    left=$(find /opt/sog-suite -newer "$notes/before" 2> /dev/null | head -50)
    if [ -n "$left" ]; then
      printf '%s\n' "$left" | tr -cd '[:print:]\n' | cut -c1-200 | sed 's/^/  written: /'
      echo "::error::$1 wrote under /opt/sog-suite"
      return 1
    fi
    echo "nothing written under /opt/sog-suite by $1"
  }
  say "The script of the suite, asked what it would do (« --dry-run »: it runs nothing)"
  code=0
  sh "$script" --dry-run --lang en > "$notes/libs-dry.txt" 2>&1 < /dev/null || code=$?
  told "$notes/libs-dry.txt" "script"
  echo "the script ended with $code"
  if [ "$code" != 0 ]; then
    echo "::error::the script of the libraries, asked what it would do, did not end well"
    return 1
  fi
  # what it printed is read and judged by libs_asked.py, the same on every system: the Python it names, the facts
  # that Python says of itself AS THE PILOT (the mark « managed by another tool », pip, its folder for the account),
  # and where the command would put the libraries: never in the installed suite
  asked=$(dirname "$0")/libs_asked.py
  py=$(python3 "$asked" python "$notes/libs-dry.txt" | tr -cd '[:print:]' | cut -c1-400) || py=""
  if [ -z "$py" ] || [ ! -x "$py" ]; then
    echo "::error::the script of the libraries did not name the Python it takes"
    return 1
  fi
  "$py" -P - facts < "$asked" > "$notes/libs-facts.txt" 2> /dev/null || true
  if ! python3 "$asked" judge "$notes/libs-dry.txt" "$notes/libs-facts.txt" /opt/sog-suite "$keep" || ! untouched "the question"; then
    rm -rf "$notes"
    return 1
  fi
  managed=no
  pip=ABSENT
  if grep -qx 'marker: yes' "$notes/libs-facts.txt"; then managed=yes; fi
  if grep -qx 'pip: present' "$notes/libs-facts.txt"; then pip=present; fi
  target=$(python3 "$asked" target "$notes/libs-dry.txt" | tr -cd '[:print:]' | cut -c1-300) || target=""
  if [ "$mode" != real ]; then
    rm -rf "$notes"
    return 0
  fi

  if [ "$managed" != yes ] || [ "$pip" != present ] || [ -z "$target" ]; then
    echo "::error::the installation is only played with a Python managed by another tool that has pip: nothing is installed"
    rm -rf "$notes"
    return 1
  fi
  mine() { find "$HOME" -mindepth 1 | sort; }
  mine > "$notes/libs-before.txt"
  say "The script of the suite, for good: yes to the PDF group, no to what follows"
  bad=0
  code=0
  printf 'y\nn\n' | sh "$script" --lang en > "$notes/libs-real.txt" 2>&1 || code=$?
  tr -cd '[:print:]\n' < "$notes/libs-real.txt" | cut -c1-200 | head -200 | sed 's/^/  script: /'
  echo "the script ended with $code"
  if [ "$code" != 0 ]; then
    echo "::error::the script of the libraries did not end well"
    bad=1
  fi
  say "What it wrote in the home of the pilot: names only"
  mine > "$notes/libs-after.txt"
  comm -13 "$notes/libs-before.txt" "$notes/libs-after.txt" > "$notes/libs-new.txt"
  inside=$(grep -c "^$target\(/\|\$\)" "$notes/libs-new.txt" || true)
  strays "$notes/libs-new.txt" "$keep" "$cache" > "$notes/libs-out.txt"
  # pip keeps a cache of its own in the home of the account: told, counted, and nothing of the suite
  pips=$(grep -c "^$HOME/\.cache/pip\(/\|\$\)" "$notes/libs-out.txt" || true)
  others=$(grep -vc "^$HOME/\.cache/pip\(/\|\$\)" "$notes/libs-out.txt" || true)
  echo "$(wc -l < "$notes/libs-new.txt") new paths: $inside in the folder of the libraries, $pips in the cache pip keeps for the account (~/.cache/pip), $others out of the state of the account and of that cache"
  grep -v "^$HOME/\.cache/pip\(/\|\$\)" "$notes/libs-out.txt" | tr -cd '[:print:]\n' | head -50 | cut -c1-200 | sed 's/^/  out of the state: /'
  if [ "$inside" = 0 ] || [ "$others" != 0 ]; then
    echo "::error::the libraries are not in the state of the account, or something was written out of it"
    bad=1
  fi
  untouched "the installation" || bad=1
  say "The libraries pip put there, by the names it writes"
  found=$(ls "$target" 2> /dev/null | sed -n 's/^\(.*\)-[0-9][^-]*\.dist-info$/\1/p' | tr 'A-Z' 'a-z' | tr '_.' '--' | tr -cd 'a-z0-9\n-' | sort -u)
  for name in $found; do
    case " $LIBS_ASKED $LIBS_BROUGHT " in
      *" $name "*) echo "  $name" ;;
      *)
        echo "  $name: NOT in the closed list"
        echo "::error::pip put a library that is neither one of the PDF group nor one they are known to bring"
        bad=1 ;;
    esac
  done
  for name in $LIBS_ASKED; do
    case " $(echo $found) " in
      *" $name "*) ;;
      *)
        echo "::error::a library of the PDF group is not in the folder of the libraries: $name"
        bad=1 ;;
    esac
  done
  say "What the reader of the launcher finds (tools/pdf_guard.py, what its verb « pdf/status » returns)"
  ready=0
  (cd /opt/sog-suite && "$py" -B -c '
import json, sys
sys.path.insert(0, "tools")
import pdf_guard
state = pdf_guard.status()
for package in state.get("packages", []):
    print("  %s: %s" % (json.dumps(str(package.get("name"))[:40]), json.dumps(str(package.get("state"))[:20])))
groups = {str(g.get("id")): g.get("ready") for g in state.get("groups", [])}
print("  groups ready: " + json.dumps(groups)[:200])
sys.exit(0 if groups.get("pdf") is True else 1)
') || ready=$?
  if [ "$ready" != 0 ]; then
    echo "::error::the reader of the launcher does not find the PDF group ready"
    bad=1
  fi
  rm -rf "$notes"
  if [ "$bad" = 0 ]; then
    echo "verdict: run for good by the pilot, the script of the libraries put $inside paths in the state of the account (the folder « --target » it had said), nothing out of it but the cache of pip ($pips paths); the libraries of the PDF group are there with nothing out of the closed list, and the reader of the launcher finds the PDF group ready"
  fi
  return "$bad"
}

# As root, the process seeing no network: the following package over the installed one, then the older one over it
trial_upgrade() {
  form=$1
  following=$2
  older=$3
  home=$4
  say "The network, and the two packages"
  if [ "$(id -u)" != 0 ] || [ ! -f "$following" ] || [ ! -f "$older" ] || [ ! -d "$home" ]; then
    echo "::error::the upgrade is played by root, with the two package files and the home of the pilot"
    return 1
  fi
  # nothing may be downloaded for an upgrade: what the suite needs is already there. Proved before anything is asked
  if ! alone; then
    echo "::error::this process sees a network, or cannot read it: nothing is upgraded"
    return 1
  fi
  WORK=$(mktemp -d)
  from=$(version_installed "$form")
  to=$(version_of "$form" "$following")
  back=$(version_of "$form" "$older")
  echo "installed: $from; the following package, built for this trial only: $to; the older package: $back"
  if [ -z "$from" ] || [ -z "$to" ] || [ "$from" != "$back" ] || [ "$to" = "$from" ]; then
    echo "::error::the two packages are not the installed version and one that follows it: nothing is upgraded"
    return 1
  fi
  # root reads the state of the pilot below: never through a link the suite, run by him, could have left there
  for folder in "$home" "$home/.local" "$home/.local/share" "$home/.local/share/sog-suite" "$home/.cache" "$home/.cache/sog-suite"; do
    if [ -L "$folder" ]; then
      echo "::error::a folder that leads to the state of the pilot is a link: nothing is read through it, nothing is upgraded"
      return 1
    fi
  done
  # and never while a program of his still runs (the start stops the launcher it started: proved here, on the list of
  # the processes this one sees): nothing can then change a file between two readings
  owner=$(stat -c %u "$home")
  if [ "$owner" = 0 ]; then
    # asked first: with a home that is root's, the loop below would print every process of root
    echo "::error::the home of the pilot is root's: his state is not read, nothing is upgraded"
    return 1
  fi
  running=0
  for process in /proc/[0-9]*; do
    if [ "$(stat -c %u "$process" 2> /dev/null || true)" = "$owner" ]; then
      running=$((running + 1))
      # its name, as the kernel says it: printable signs only, cut, after fixed words
      echo "  still running: $(tr -cd '[:print:]' < "$process/comm" 2> /dev/null | cut -c1-40 || true)"
    fi
  done
  echo "processes of the account of the pilot still running: $running"
  if [ "$running" != 0 ]; then
    echo "::error::a program of the pilot still runs: his state is not read, nothing is upgraded"
    return 1
  fi
  if [ "$(cat "$home/.local/share/sog-suite/upgrade-witness.txt" 2> /dev/null || true)" != "$WITNESS" ]; then
    echo "::error::the pilot has no file of his own in the folder of state: nothing is upgraded"
    return 1
  fi
  kept "$home" > "$WORK/before.txt"
  echo "$(wc -l < "$WORK/before.txt") lines of the state of the pilot before the upgrade, his file among them"

  # the line of the tutorial, with « -y » since nobody answers, and for dnf « --cacheonly » since no network is seen
  code=0
  if [ "$form" = rpm ]; then
    say "dnf install of the following package, over the installed one"
    dnf install -y --cacheonly "$following" > "$WORK/tool.txt" 2>&1 || code=$?
  else
    say "apt install of the following package, over the installed one"
    apt install -y "$following" > "$WORK/tool.txt" 2>&1 || code=$?
  fi
  told "$WORK/tool.txt" "tool"
  echo "the tool ended with $code"
  if [ "$code" != 0 ]; then
    echo "::error::the upgrade failed"
    return 1
  fi
  bad=0
  upgraded "$form" "$to" "$home" "$WORK/before.txt" "after the upgrade" || bad=1
  lines=$(wc -l < "$WORK/before.txt")
  if [ "$bad" = 0 ]; then
    echo "verdict: the following package ($to) replaced the installed one ($from) with the tool of the system, no network seen: one package, its files as the package holds them, the file of the pilot and the $lines lines of his state unchanged"
  fi

  # The older package over the following one. Neither package carries a script: only the tool of the system can
  # refuse, and neither tool does: each NAMES the downgrade and asks (run 52535565581: apt, answered « n », stopped;
  # dnf, given « -y », went back to the older version, the state of the pilot untouched). So both are given the line
  # of the tutorial as it is, without « -y », and the answer « n » (a choice of this trial, no tutorial says it):
  # the tool must name the downgrade and stop, and nothing may change; a pilot who answers yes there goes back to the
  # older version, and nothing of the package can prevent it. Whether dnf prints its question when nobody is at a
  # keyboard is told, not judged (never played)
  code=0
  if [ "$form" = rpm ]; then
    say "dnf install of the OLDER package over the following one, answered « n »"
    printf 'n\n' | dnf install --cacheonly "$older" > "$WORK/tool.txt" 2>&1 || code=$?
    told "$WORK/tool.txt" "tool"
    named=$(grep -ci 'downgrad' "$WORK/tool.txt" || true)
    asked=$(grep -ci 'is this ok' "$WORK/tool.txt" || true)
    echo "dnf ended with $code; lines that name a downgrade: $named; told, not judged: lines that ask whether it is ok: $asked"
    if [ "$code" = 0 ] || [ "$named" = 0 ]; then
      echo "::error::dnf did not name the downgrade and stop on the answer « n »"
      bad=1
    fi
    fact="dnf named the downgrade and stopped on the answer « n » (a pilot who answers yes, or who adds « -y », goes back to the older version: the package carries no script and cannot refuse)"
  else
    say "apt install of the OLDER package over the following one, answered « n »"
    # the image of a machine of the farm may tell apt to answer yes to every question (a setting of its own, which
    # a pilot's computer does not have): switched off for this line, so that apt asks as it asks a pilot
    printf 'n\n' | apt install -o APT::Get::Assume-Yes=false "$older" > "$WORK/tool.txt" 2>&1 || code=$?
    told "$WORK/tool.txt" "tool"
    named=$(grep -ci 'downgrad' "$WORK/tool.txt" || true)
    asked=$(grep -ci 'continue' "$WORK/tool.txt" || true)
    echo "apt ended with $code; lines that name a downgrade: $named; lines that ask whether to continue: $asked"
    if [ "$code" = 0 ] || [ "$named" = 0 ] || [ "$asked" = 0 ]; then
      echo "::error::apt did not name the downgrade, ask, and stop on the answer « n »"
      bad=1
    fi
    fact="apt named the downgrade, asked, and stopped on the answer « n » (a pilot who answers yes goes back to the older version: the package carries no script and cannot refuse)"
  fi
  upgraded "$form" "$to" "$home" "$WORK/before.txt" "after the older package was asked" || bad=1
  if [ "$bad" = 0 ]; then
    echo "verdict: asked for the older package ($back) over the following one, $fact; one package, its files as the package holds them, the file of the pilot and the $lines lines of his state unchanged"
  fi
  rm -rf "$WORK"
  return "$bad"
}

case "${1:-}" in
  look) trial_look ;;
  nopython) trial_nopython ;;
  repos) repos ;;
  install) trial_install ;;
  start)
    case "${2:-}" in
      rpm | deb) trial_start "$2" "${3:-}" ;;
      *) echo "usage: rpm_trial.sh start rpm|deb [libs]"; exit 2 ;;
    esac ;;
  remove) trial_remove ;;
  witness) trial_witness ;;
  libs)
    case "${2:-}" in
      dry | real) trial_libs "$2" ;;
      *) echo "usage: rpm_trial.sh libs dry|real"; exit 2 ;;
    esac ;;
  upgrade)
    case "${2:-}" in
      rpm | deb) if [ $# = 5 ]; then trial_upgrade "$2" "$3" "$4" "$5"; else echo "usage: rpm_trial.sh upgrade rpm|deb <following> <older> <home>"; exit 2; fi ;;
      *) echo "usage: rpm_trial.sh upgrade rpm|deb <following> <older> <home>"; exit 2 ;;
    esac ;;
  *) echo "usage: rpm_trial.sh look | nopython | repos | install | start rpm|deb [libs] | remove | witness | libs dry|real | upgrade rpm|deb <following> <older> <home>"; exit 2 ;;
esac
