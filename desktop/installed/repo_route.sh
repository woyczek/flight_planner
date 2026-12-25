#!/usr/bin/env bash
# Build farm: BEFORE « dnf install » in the container of Fedora, the index of each repository the trial names is
# asked here first, by its headers only, and no redirection is followed (docs/technique/BUILD_FARM.md, section 12).
#     bash desktop/installed/repo_route.sh <host> <address of a repository>...
# Each address must be on <host>, and <host> must answer itself (200). Any other answer stops the job and prints
# what was named: nothing is asked of a host that was not allowed.
# What this proves: that the server of the dependencies does not send the index of these repositories elsewhere, a
# moment before the installation. It does NOT prove where each package then comes from: the package manager asks
# for them by itself, follows what it is answered, and nothing here constrains it.
set -euo pipefail
host=$1
shift
test $# -ge 1
work=$(mktemp -d)
for base in "$@"; do
  # an address read from the container is used only when it has exactly this form, on exactly this host
  if ! [[ $base =~ ^https://[a-z0-9.-]+/[A-Za-z0-9._/-]+/$ ]] || [ "$(printf '%s' "$base" | sed -n 's|^https://\([^/?#]*\)/.*$|\1|p')" != "$host" ]; then
    echo "::error::not an address of $host: nothing asked"
    exit 1
  fi
  url="${base}repodata/repomd.xml"
  # ONE request, headers only (no --location: curl follows nothing)
  code=$(curl -q --silent --show-error --proto '=https' --connect-timeout 20 --max-time 60 --head --output /dev/null \
    --dump-header "$work/headers" --write-out '%{http_code}' "$url")
  if [ "$code" != 200 ]; then
    echo "::error::$host answered $code for the index of a repository, not 200: nothing more was asked"
    echo "  asked: $url"
    echo "  $(grep -iE '^(location|www-authenticate):' "$work/headers" | tr -d '\r' | cut -c1-200 || true)"
    exit 1
  fi
  echo "  $url: $host answers itself"
done
echo "$# repositories, each index answered by $host itself"
