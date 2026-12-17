#!/usr/bin/env bash
# upload.sh <Set>... - upload every item FBX (assetType Model: Roblox's importer keeps the cages -> WrapLayer) and its
# re-levelled colour map (Image) through Open Cloud; prints "kind name file assetId" lines. Needs ROBLOX_API_KEY,
# UPLOAD_USER (creator userId). Run from art/avatar_fit.
set -e
up() { # kind file name
  local req="{\"assetType\":\"$1\",\"displayName\":\"$3\",\"description\":\"Dark Fantasy 3 outfit\",\"creationContext\":{\"creator\":{\"userId\":\"$UPLOAD_USER\"}}}"
  local ct; [ "$1" = Model ] && ct=model/fbx || ct=image/png
  local op; op=$(curl -s -X POST https://apis.roblox.com/assets/v1/assets -H "x-api-key: $ROBLOX_API_KEY" \
     --form-string "request=$req" -F "fileContent=@$2;type=$ct" | sed -n 's/.*"operationId":"\([^"]*\)".*/\1/p')
  [ -n "$op" ] || { echo "FAIL upload $2" >&2; return 1; }
  for i in $(seq 1 60); do
    sleep 3
    local r; r=$(curl -s "https://apis.roblox.com/assets/v1/operations/$op" -H "x-api-key: $ROBLOX_API_KEY")
    local id; id=$(echo "$r" | sed -n 's/.*"assetId":"\([0-9]*\)".*/\1/p')
    if [ -n "$id" ]; then echo "$1 $3 $2 $id"; return 0; fi
  done
  echo "FAIL timeout $2" >&2; return 1
}
for set in "$@"; do
  for fbx in export/$set/*.fbx; do
    n=$(basename "$fbx" .fbx)
    up Model "$fbx" "$n"
    up Image "export/$set/T_${n}_BC.png" "T_${n}_BC"
  done
done
