#!/bin/sh
# Build farm, A TRIAL AND NOTHING ELSE (docs/technique/BUILD_FARM.md, sections 11 and 14): what macOS does with a
# library that is not signed, laid by a package that is not signed. Asked by the ergonomist on 31 December 2026: to be
# TRIED on a machine of GitHub and said, not supposed. The macOS installer of the suite carries NO compiled module;
# this file changes nothing to that, and the package it makes is not the installer of the suite.
#     sh .github/farm/macos_unsigned_trial.sh <folder of the module of this run>
# Run by the job « macos, an unsigned library » of route_core.yml, never on a workstation.
#
# What it does: reads what the machine says of its own guards (never changes one); reads the signature of each half of
# the module; makes with pkgbuild a package of ONE folder, named « trial-only », with no script, not signed, and reads
# what macOS says of it (pkgutil, spctl); ADDS to it the mark a browser puts on a downloaded file (the quarantine: it
# is added, never removed, on a file made here) and reads again; installs it with « installer -pkg » as an
# administrator; reads the laid files (owner, mode, marks, SHA-256); then asks each Python of the machine at the floor
# of the module or above, as the ordinary account of the job, to LOAD the laid library. Then takes the folder away.
#
# What is JUDGED: that the trial could be played (the package made, installed, the laid module the one of the run).
# What is TOLD, never judged: what macOS says of the package, and whether each Python loads the library.
#
# ITS LIMITS, to read with its results: a machine of GitHub is not the Mac of a pilot (its guards are printed as it
# says them, and may be set otherwise there); the package is installed from a command, not by the window of the
# Installer a double click opens (spctl says what that window would meet, nothing is clicked); the quarantine mark
# is written by this script, in the form a browser writes; nothing here removes or works around a protection of
# macOS, and nothing is concluded here about a signed or notarised file. The package is installed from a command,
# WITHOUT the question macOS asks a person: what this trial tells is never an advice to a pilot, and no tutorial may
# draw one from it (security review, 31 December 2026).
set -eu
if [ "${GITHUB_ACTIONS:-}" != true ] || [ "${RUNNER_ENVIRONMENT:-}" != github-hosted ]; then
  echo "macos_unsigned_trial: a machine of the build farm only, never a workstation"
  exit 2
fi
[ $# -eq 1 ] && [ -d "$1" ] || { echo "usage: macos_unsigned_trial.sh <folder of the module of this run>"; exit 2; }
from=$1
MODULE=libroute_core_native.dylib
# a folder of this trial alone, which says what it is; nothing of the suite is put or read
PLACE="/Library/Application Support/sog-trial-only-unsigned-library"
IDENTIFIER=invalid.sog.trial-only.unsigned-library
work="$RUNNER_TEMP/unsigned"
package="$work/trial-only-unsigned-library.pkg"
told="$work/told.txt"

say() { printf '\n== %s\n' "$1"; }
# what a tool of the machine says: printable characters only, cut, always after two spaces
clean() { tr -cd '[:print:]\n' | cut -c1-300 | sed 's/^/  /'; }
# a tool whose answer is the result: its words, then how it ended; never a fault of the trial
ask() {
  ended=0
  "$@" > "$work/said.txt" 2>&1 || ended=$?
  clean < "$work/said.txt"
  echo "  (ended with $ended)"
}
tell() { printf '%s\n' "$1" >> "$told"; printf 'RESULT: %s\n' "$1"; }

if [ -e "$PLACE" ] || [ -e "$work" ]; then echo "::error::the folder of the trial is already there on a new machine"; exit 1; fi
mkdir -p "$work/tree"
: > "$told"

say "The machine, and what it says of its own guards (read, never changed)"
sw_vers | clean
arch=$(uname -m)
echo "  processor: $arch"
ask csrutil status
ask spctl --status
ask id

say "The module of this run, and the signature of each half"
test "$(ls "$from" | LC_ALL=C sort | tr '\n' ' ')" = "THIRD_PARTY_LICENSES.txt $MODULE manifest.json "
sum=$(shasum -a 256 "$from/$MODULE" | cut -d' ' -f1)
echo "  $MODULE: sha256 $sum"
ask lipo -info "$from/$MODULE"
for half in arm64 x86_64; do
  echo "  the $half half:"
  ask codesign --display --verbose=2 --arch "$half" "$from/$MODULE"
done
echo "  codesign --verify, of the half of this processor:"
ask codesign --verify --verbose=2 "$from/$MODULE"
tell "the module, $arch half: codesign --verify ended with $ended (0: a signature macOS accepts as it stands, of any kind)"

say "A package of this trial only: one folder, no script, not signed"
for name in "$MODULE" manifest.json THIRD_PARTY_LICENSES.txt; do install -m 0644 "$from/$name" "$work/tree/$name"; done
/usr/bin/pkgbuild --root "$work/tree" --install-location "$PLACE" --identifier "$IDENTIFIER" --version 0 --ownership recommended "$package" 2>&1 | clean
test -f "$package"
echo "  what macOS says of its signature:"
ask /usr/sbin/pkgutil --check-signature "$package"
tell "the package: pkgutil --check-signature ended with $ended (not 0: no signature)"
echo "  what the guard of macOS says of opening it, as it was made here:"
ask spctl --assess --verbose=2 --type install "$package"

say "The mark of a downloaded file, ADDED as a browser writes it (never removed)"
xattr -w com.apple.quarantine "0083;$(printf '%x' "$(date +%s)");Safari;" "$package"
ask xattr -l "$package"
echo "  what the guard of macOS says of opening it, with that mark:"
ask spctl --assess --verbose=2 --type install "$package"
tell "the package with the mark of a download: spctl --assess --type install ended with $ended (not 0: the window of the Installer would not open it by a double click)"

say "installer -pkg, as an administrator, from a command (no window)"
code=0
sudo /usr/sbin/installer -pkg "$package" -target / > "$work/installer.txt" 2>&1 || code=$?
clean < "$work/installer.txt"
echo "  installer ended with $code"
tell "installer -pkg, from a command, of the unsigned package with the mark of a download: ended with $code"
if [ "$code" != 0 ] || [ ! -f "$PLACE/$MODULE" ]; then
  tell "nothing was laid: the loading could not be tried"
  cat "$told" | sed 's/^/- /' >> "$GITHUB_STEP_SUMMARY"
  echo "::error::the package of the trial was not installed: the trial could not be played"
  exit 1
fi

say "What was laid: owner, mode, marks, SHA-256"
ls -lnO@ "$PLACE" | clean
for name in "$MODULE" manifest.json THIRD_PARTY_LICENSES.txt; do
  echo "  marks of $name:"
  ask xattr -l "$PLACE/$name"
done
laid=$(shasum -a 256 "$PLACE/$MODULE" | cut -d' ' -f1)
echo "  laid $MODULE: sha256 $laid"
if [ "$laid" != "$sum" ]; then echo "::error::the laid module is not the module of this run"; exit 1; fi
marked=no
if xattr -p com.apple.quarantine "$PLACE/$MODULE" > /dev/null 2>&1; then marked=yes; fi
tell "the laid library carries the mark of a download: $marked"

say "Each Python of this machine, as the ordinary account of the job, asked to load the laid library"
# the module is built for Python 3.10 and above (abi3); the floor of the suite is 3.11. An older Python is named, not tried
tried=0
seen=""
for py in /usr/bin/python3 /usr/local/bin/python3 /opt/homebrew/bin/python3 /Library/Frameworks/Python.framework/Versions/*/bin/python3 "$(command -v python3 || true)"; do
  [ -n "$py" ] && [ -x "$py" ] || continue
  real=$("$py" -I -c 'import sys; print(sys.executable)' 2> /dev/null || true)
  [ -n "$real" ] && [ -x "$real" ] || continue
  case " $seen " in *" $real "*) continue ;; esac
  seen="$seen $real"
  version=$("$real" -I -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2> /dev/null || echo "?")
  echo "  a Python: $(printf '%s' "$real" | tr -cd '[:print:]' | cut -c1-200), version $version"
  if ! "$real" -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2> /dev/null; then
    echo "  under 3.10, the floor of the module: not tried"
    continue
  fi
  echo "  its own signature (what decides which libraries it may load):"
  codesign --display --verbose=2 "$real" 2>&1 | grep -E '^(Identifier|Format|CodeDirectory|Signature|TeamIdentifier|Authority|Runtime Version)' | clean || true
  rights=$(codesign --display --entitlements - "$real" 2> /dev/null | tr -cd '[:print:]\n' | grep -o -E 'com\.apple\.security[0-9A-Za-z.-]*' | LC_ALL=C sort -u | tr '\n' ' ' | cut -c1-600 || true)
  echo "  its entitlements: ${rights:-none read}"
  ended=0
  "$real" -I -c '
import importlib.machinery, importlib.util, sys
path = sys.argv[1]
loader = importlib.machinery.ExtensionFileLoader("route_core_native", path)
native = importlib.util.module_from_spec(importlib.util.spec_from_file_location("route_core_native", path, loader=loader))
try:
    loader.exec_module(native)
except BaseException as error:
    print("NOT LOADED: %s: %s" % (type(error).__name__, str(error)[:240]))
    sys.exit(1)
print("LOADED: version %s, sources %s" % (str(getattr(native, "VERSION", "?"))[:40], str(getattr(native, "SOURCES", "?"))[:40]))
' "$PLACE/$MODULE" > "$work/said.txt" 2>&1 || ended=$?
  clean < "$work/said.txt"
  tried=$((tried + 1))
  if [ "$ended" = 0 ]; then
    tell "Python $version ($arch) LOADED the unsigned library the unsigned package laid"
  else
    tell "Python $version ($arch) did NOT load the unsigned library the unsigned package laid (ended with $ended; its words are in the log)"
  fi
done
if [ "$tried" = 0 ]; then tell "no Python at 3.10 or above on this machine: the loading was not tried"; fi

say "The folder of the trial taken away"
sudo rm -rf "$PLACE"
sudo /usr/sbin/pkgutil --forget "$IDENTIFIER" 2>&1 | clean || true
test ! -e "$PLACE"
echo "  gone"

{
  echo "### macOS, an unsigned library laid by an unsigned package: A TRIAL, told and not judged ($(sw_vers -productVersion | tr -cd '0-9.'), $arch)"
  sed 's/^/- /' "$told"
  echo
  echo "A machine of GitHub is not the Mac of a pilot; the package was installed from a command, not by a double click. The macOS installer of the suite carries no compiled module."
} >> "$GITHUB_STEP_SUMMARY"
