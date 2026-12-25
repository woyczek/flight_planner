#!/usr/bin/env bash
# Build farm: BEFORE a pinned image is pulled, every address the pull will ask is asked here first, one request at a
# time, and no redirection is ever followed blindly (docs/technique/BUILD_FARM.md, section 12).
#     bash desktop/installed/image_route.sh <registry host> <repository> <digest of the image> <delivery host>
# The registry may answer itself (200) or send to ONE host, the delivery host the owner allowed, which must then
# answer itself. Any other answer stops the job and prints the host that was named: nothing is asked of a host that
# was not allowed. A blob (the configuration, a layer) is asked the way the pull asks it, by GET, for its FIRST BYTE
# only (a server may answer a request for headers itself and send a GET elsewhere): nothing of it is kept.
# What this proves: the answers given to these requests, a moment before the pull. The container tool then asks the
# same addresses by itself; nothing here constrains it.
set -euo pipefail
registry=$1 name=$2 image=$3 delivery=$4
work=$(mktemp -d)
accept='Accept: application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json'
digest='^sha256:[0-9a-f]{64}$'
asked=0

# ONE request (no --location: curl follows nothing); a body is kept only when a file is given
one() {
  local url=$1 body=$2 ended=0
  # a blob: GET of its first byte, nothing kept, never more than 1 MiB read and never longer than 30 s
  local args=(--request GET --header 'Range: bytes=0-0' --max-filesize 1048576 --max-time 30 --output /dev/null)
  # a kept body is a manifest: a few thousand bytes, never more than 4 MiB
  if [ -n "$body" ]; then args=(--max-filesize 4194304 --max-time 120 --output "$body"); fi
  code=$(curl -q --silent --show-error --proto '=https' --connect-timeout 20 --header "$accept" \
    "${args[@]}" --dump-header "$work/headers" --write-out '%{http_code}' "$url") || ended=$?
  # 63 for a blob: a server that ignores the range announced the whole body and curl refused to read it; the answer
  # itself was read, and its code stands. Any other failure of curl stops the job
  if [ "$ended" != 0 ] && { [ -n "$body" ] || [ "$ended" != 63 ]; }; then
    echo "::error::the request ended with the code $ended of curl: nothing more was asked"
    exit 1
  fi
  asked=$((asked + 1))
}

# the answer of a server that answers itself: 200, or 206 for the first byte of a blob
itself() {
  [ "$code" = 200 ] || { [ -z "$1" ] && [ "$code" = 206 ]; }
}

# ask <manifests | blobs> <digest> <file for the body, or nothing>
ask() {
  local kind=$1 what=$2 body=${3:-} where host
  [[ $what =~ $digest ]] || { echo "::error::not a digest, nothing asked"; exit 1; }
  one "https://$registry/v2/$name/$kind/$what" "$body"
  if itself "$body"; then
    echo "  $kind/$what: $registry answers itself ($code)"
    code=answered
  fi
  case "$code" in
    answered) ;;
    301 | 302 | 303 | 307 | 308)
      where=$(grep -i '^location:' "$work/headers" | head -1 | tr -d '\r' | cut -d' ' -f2- || true)
      host=$(printf '%s' "$where" | sed -n 's|^https://\([^/?#]*\)/.*$|\1|p')
      if [ "$host" != "$delivery" ]; then
        # the name read is printed after fixed words: it cannot start a line of the log
        echo "::error::$registry sends $kind elsewhere than to $delivery: nothing was asked there"
        echo "  the address it names: $(printf '%s' "$where" | cut -c1-200)"
        exit 1
      fi
      one "$where" "$body"
      if ! itself "$body"; then
        echo "::error::$delivery answered $code, not by itself: nothing more was asked"
        echo "  $(grep -i '^location:' "$work/headers" | head -1 | tr -d '\r' | cut -c1-200 || true)"
        exit 1
      fi
      echo "  $kind/$what: $registry sends to $delivery, which answers itself ($code)" ;;
    *)
      echo "::error::$registry answered $code for $kind"
      echo "  $(grep -iE '^(location|www-authenticate):' "$work/headers" | tr -d '\r' | cut -c1-200 || true)"
      exit 1 ;;
  esac
  if [ -n "$body" ]; then
    # a manifest is what its digest says, byte for byte
    test "sha256:$(sha256sum "$body" | cut -d' ' -f1)" = "$what"
  fi
}

echo "The route of $registry/$name@$image"
ask manifests "$image" "$work/image.json"
# the manifest of this machine's platform, when the image is a list of platforms
platform=$(python3 - "$work/image.json" << 'PY'
import json, sys
d = json.load(open(sys.argv[1]))
if 'manifests' in d:
    found = [m['digest'] for m in d['manifests'] if m.get('platform', {}).get('os') == 'linux' and m.get('platform', {}).get('architecture') == 'amd64']
    if len(found) != 1:
        sys.exit('not exactly one linux/amd64 manifest in the list')
    print(found[0])
PY
)
platform=$(printf '%s' "$platform" | tr -d '\r')
if [ -n "$platform" ]; then
  ask manifests "$platform" "$work/platform.json"
else
  cp "$work/image.json" "$work/platform.json"
fi
blobs=$(python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); print("\n".join([d["config"]["digest"]] + [layer["digest"] for layer in d["layers"]]))' "$work/platform.json" | tr -d '\r')
for blob in $blobs; do
  ask blobs "$blob"
done
echo "$asked requests, each answered by $registry or by $delivery; $(echo "$blobs" | wc -l) blobs of the image, asked by GET for one byte, none kept"
