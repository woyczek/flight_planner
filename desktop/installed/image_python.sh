#!/bin/sh
# Build farm: the Python of the image of a machine of GitHub, as it is. NOTHING is installed and no action sets one
# up, so the jobs of the installers contact no site for it. Says every interpreter it finds with its version, takes
# one, and fails, before anything is built or installed, when there is none at 3.11, the floor of the suite.
#   sh image_python.sh <name>...           takes the first of the names that is 3.11 at least (as lancer.sh does)
#   sh image_python.sh --first <name>...   the first of the names that answers must itself be 3.11 at least (as
#                                          lancer.cmd takes it: it does not read the version)
# A name may carry an argument ("py -3"). The path of the one taken goes to the next steps as PYTHON (the file
# GITHUB_ENV) when the name is a single word.
# The names are words written in the workflow file, and only that: never a name that comes from an input of a
# workflow, a title, a branch or a file, which would be run as a command and written into GITHUB_ENV.
# The image is not pinned: two runs may find two versions; each run says the ones it found.
# Each line also says whether that interpreter has the window module of Python (tkinter), which the launcher uses
# for its window « choose a folder »: READ, never judged here, and nothing is installed to have it.
set -eu
mode=floor
if [ "${1:-}" = --first ]; then
  mode=first
  shift
fi
if [ $# -eq 0 ]; then
  echo "image_python: name the interpreters to look for"
  exit 2
fi
echo "The Python of this image (nothing is installed), looked for as: $*"
taken=''
taken_version=''
for name in "$@"; do
  # $name is split on purpose: "py -3" is a command and its argument
  version=$($name -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2> /dev/null | tr -d '\r') || version=''
  case "$version" in
    [0-9]*.[0-9]*.[0-9]*) ;;
    *)
      echo "  $name: not on this image"
      continue ;;
  esac
  where=$(command -v "${name%% *}" 2> /dev/null || true)
  enough=no
  if $name -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2> /dev/null; then enough=yes; fi
  if [ "$enough" = yes ]; then note=''; else note=', under 3.11'; fi
  if $name -c 'import tkinter' 2> /dev/null; then tk=present; else tk=absent; fi
  echo "  $name: Python $version at $where$note; its window module (tkinter): $tk"
  if [ -z "$taken" ]; then
    if [ "$enough" = yes ]; then
      taken=$name
      taken_version=$version
    elif [ "$mode" = first ]; then
      echo "::error::« $name » answers first on this image and is Python $version, under 3.11, the floor of the suite: nothing is built, nothing is installed"
      exit 1
    fi
  fi
done
if [ -z "$taken" ]; then
  echo "::error::no Python 3.11 or newer on this image (looked for: $*): nothing is built, nothing is installed"
  exit 1
fi
echo "taken: « $taken », Python $taken_version"
case "$taken" in
  *' '*) ;;
  *) if [ -n "${GITHUB_ENV:-}" ]; then echo "PYTHON=$(command -v "$taken")" >> "$GITHUB_ENV"; fi ;;
esac
