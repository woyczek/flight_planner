#!/usr/bin/env bash
# Build farm: BEFORE a pinned image is pulled, every address the pull will ask is asked here first, one request at a
# time, and no redirection is ever followed blindly (docs/technique/BUILD_FARM.md, section 12).
#     bash desktop/installed/image_route.sh <registry host> <repository> <digest of the image> <delivery host>
# The registry may answer itself (200) or send to ONE host, the delivery host the owner allowed, which must then
# answer itself. Any other answer stops the job and prints the host that was named: nothing is asked of a host that
# was not allowed. Layers are asked by their headers only: nothing of them is downloaded here.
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
  local url=$1 body=$2
  local args=(--head --output /dev/null)
  if [ -n "$body" ]; then args=(--output "$body"); fi
  code=$(curl -q --silent --show-error --proto '=https' --connect-timeout 20 --max-time 120 --header "$accept" \
    "${args[@]}" --dump-header "$work/headers" --write-out '%{http_code}' "$url")
  asked=$((asked + 1))
}

# ask <manifests | blobs> <digest> <file for the body, or nothing>
ask() {
  local kind=$1 what=$2 body=${3:-} where host
  [[ $what =~ $digest ]] || { echo "::error::not a digest, nothing asked"; exit 1; }
  one "https://$registry/v2/$name/$kind/$what" "$body"
  case "$code" in
    200)
      echo "  $kind/$what: $registry answers itself" ;;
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
      if [ "$code" != 200 ]; then
        echo "::error::$delivery answered $code, not 200: nothing more was asked"
        echo "  $(grep -i '^location:' "$work/headers" | head -1 | tr -d '\r' | cut -c1-200 || true)"
        exit 1
      fi
      echo "  $kind/$what: $registry sends to $delivery, which answers itself" ;;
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
echo "$asked requests, each answered by $registry or by $delivery; $(echo "$blobs" | wc -l) blobs of the image, none downloaded"
