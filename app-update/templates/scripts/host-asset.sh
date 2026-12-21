#!/usr/bin/env bash
# Uploads a big, rarely changing file to its own GitHub pre-release and prints the line that
# declares it in RemoteAssets.kt. The app then downloads it once instead of with every update.
#
#   bash scripts/host-asset.sh path/to/model.bin
#
# Safe to run again: a file that is already hosted is not uploaded twice. A changed file gets
# its own pre-release, so installed older versions keep working. The updater ignores these.
set -euo pipefail
file="$(cd "$(dirname "${1:?usage: scripts/host-asset.sh FILE}")" && pwd)/$(basename "$1")"
cd "$(dirname "$0")/.."
. scripts/github.sh

[ -f "$file" ] || die "$file not found"
name=$(basename "$file")
[[ "$name" =~ ^[A-Za-z0-9._-]+$ ]] || die "rename the file: only letters, digits, dot, dash and underscore"
sha=$(sha256sum "$file" 2>/dev/null || shasum -a 256 "$file")
sha="${sha#\\}"; sha="${sha%% *}"
size=$(wc -c < "$file" | tr -d ' ')
(( size < 2000000000 )) || die "GitHub takes files up to 2 GB"
tag="asset-${sha:0:12}"
url="$WEB/releases/download/$tag/$name"

if ! hosted "$url"; then
  github_login
  id=$(api GET "$API/releases/tags/$tag" 2>/dev/null | json id 2>/dev/null || true)
  if [ -z "$id" ]; then
    payload=$("$PY" -I -c "import json,sys; t,n=sys.argv[1:]; print(json.dumps({'tag_name':t,'target_commitish':'__BRANCH__','name':'App data: '+n,'body':'Downloaded once by the app. Not an app version.','prerelease':True,'make_latest':'false'}))" "$tag" "$name")
    id=$(api POST "$API/releases" -d "$payload" | json id)
  fi
  echo "Uploading $name ($((size / 1000)) kB)..." >&2
  api POST "$UPLOADS/releases/$id/assets?name=$name" -o /dev/null -H "Content-Type: application/octet-stream" --data-binary @"$file"
  for _ in 1 2 3 4 5 6; do hosted "$url" && break; sleep 5; done # GitHub needs a moment
  hosted "$url" || die "uploaded, but $url does not answer yet (is the repository public?)"
fi
echo "Hosted: $url" >&2
echo "Add to RemoteAssets.ALL:" >&2
echo "        RemoteAsset(\"$name\", \"$sha\", ${size}L),"
