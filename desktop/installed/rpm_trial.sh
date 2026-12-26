#!/bin/sh
# Build farm: the .rpm of the installed suite, really installed in a container of Fedora on a machine of the farm
# (docs/technique/BUILD_FARM.md, section 12). Run by .github/workflows/packages_linux.yml, never on a workstation:
#     sh /trial/rpm_trial.sh look      # as root, NO network: what the image carries and what the package still asks
#     sh /trial/rpm_trial.sh repos     # as root, NO network: the two addresses « install » will take the dependencies from
#     sh /trial/rpm_trial.sh install   # as root, network on: « dnf install ./<file>.rpm », as a pilot would type it
#     sh /trial/rpm_trial.sh start     # as the user « pilot », NETWORK CUT by the job: the command of the menu entries
#     sh /trial/rpm_trial.sh remove    # as root, network still cut: « dnf remove », and what is left
# The package is read in /pkg (read-only). Nothing here is part of a package.
# The only site « install » contacts is Fedora's own server, at two fixed addresses: no mirror picked from a list.
set -eu
export LC_ALL=C
HOST=dl.fedoraproject.org
# the hosts the log of the package manager may name, a closed list compared exactly: the server of the dependencies,
# and the host its log was seen to name beside it (run 51853197692; the owner's word of 26 December 2026 names it)
LOG_HOSTS="https://dl.fedoraproject.org https://kojipkgs.fedoraproject.org"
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

# What the log of the package manager names: every address « scheme://authority » of any scheme, the authority taken
# whole (up to « / », « ? », « # », a space, a double quote or an angle bracket: an apostrophe and a parenthesis may
# be part of an authority, so they do not end it) and compared exactly, case included, with the closed list: a port,
# a « user@ », an address in brackets, a capital letter or another scheme is NOT in the list, on purpose.
# For each one: how many lines name a package file there, how many different package files, and a few of those
# lines. This says what the package manager WROTE, at best what it asked: never a redirection its server answered
# with, unless the log itself writes it; a line with a package file is not the proof of a download. And it speaks
# AFTERWARDS: a third site the package manager was sent to would be contacted before the job stops.
# The log is the package manager's, and is still not trusted: its control characters are removed BEFORE anything is
# read in it, and its lines are printed after fixed words, cut, so none can start a command of the job's log.
log_addresses() {
  tr -cd '[:print:]\n' < "$1" > "$KEEP/manager.txt"
  grep -oiE "[a-z][a-z0-9+.-]*://[^/?#[:space:]\"<>]*" "$KEEP/manager.txt" | sort | uniq -c > "$KEEP/hosts.txt" || true
  if [ ! -s "$KEEP/hosts.txt" ]; then
    # no address to read is NOT a check passed: the run says so, and proves nothing about what was asked
    echo "::warning::NOT CHECKED: the log of the package manager names no address, so this run does not prove which addresses it asked"
    return 0
  fi
  other=0
  while read -r lines address; do
    with=$(grep -F -e "$address/" "$KEEP/manager.txt" | grep -c '\.rpm' || true)
    files=$(grep -F -e "$address/" "$KEEP/manager.txt" | grep -oE '[A-Za-z0-9._+~-]+\.rpm' | sort -u | wc -l)
    printf '  address %s: %s mentions; %s lines with a package file (.rpm), %s different package files\n' \
      "$(printf '%s' "$address" | cut -c1-200)" "$lines" "$with" "$files"
    grep -F -e "$address" "$KEEP/manager.txt" | head -2 | cut -c1-300 | sed 's/^/    first lines: /'
    grep -F -e "$address/" "$KEEP/manager.txt" | grep '\.rpm' | head -2 | cut -c1-300 | sed 's/^/    with a package: /'
    case " $LOG_HOSTS $LOG_LOCAL " in
      *" $address "*) ;;
      *) other=$((other + 1)); echo "    NOT in the list" ;;
    esac
  done < "$KEEP/hosts.txt"
  if [ "$other" != 0 ]; then
    echo "::error::the log of the package manager names $other address(es) out of the closed list"
    return 1
  fi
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
  dnf install -y /pkg/*.rpm

  say "The addresses in the log of the package manager"
  cat /var/log/dnf5.log* /var/log/dnf.log* > "$KEEP/manager.log" 2> /dev/null || true
  log_addresses "$KEEP/manager.log"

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

trial_start() {
  say "The pilot, and the network"
  id
  # the job has cut the network of the container: nothing the launcher starts can leave the machine
  test "$(ls /sys/class/net)" = lo
  echo "interfaces: $(ls /sys/class/net)"
  cd "$HOME"
  say "The help of the launcher"
  sog-suite --help > help.txt
  head -8 help.txt
  grep -q -- '--page' help.txt
  say "The suite, started once (no browser on this machine)"
  sog-suite --no-browser > launcher.log 2>&1 &
  pid=$!
  code=0
  python3 - << 'PY' || code=$?
import sys, time, urllib.request
deadline = time.time() + 60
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
  cat launcher.log
  say "What the start left in the home folder of the pilot"
  find "$HOME" -mindepth 1 ! -name help.txt ! -name launcher.log | sort | head -100
  say "What the start left in the installed suite"
  if rpm -V sog-suite; then echo "the files of the package are unchanged"; else echo "rpm -V reports the lines above"; fi
  left=$(find /opt/sog-suite -newer "$HOME/help.txt" | head -50)
  if [ -n "$left" ]; then echo "$left"; else echo "nothing written under /opt/sog-suite"; fi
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
  echo "$(wc -l < "$KEEP/others.txt") others (the files of the packages that stay), by folder:"
  cut -d/ -f1-4 "$KEEP/others.txt" | sort | uniq -c | sort -rn | head -40
  test -z "$left" && test "$still" -eq 0
}

case "${1:-}" in
  look) trial_look ;;
  repos) repos ;;
  install) trial_install ;;
  start) trial_start ;;
  remove) trial_remove ;;
  *) echo "usage: rpm_trial.sh look | repos | install | start | remove"; exit 2 ;;
esac
