#!/usr/bin/env bash
# One village building -> Studio package in village/<Name>/studio/:
#   GLBs (fbx_to_glb, zero-metal), door GLBs, <Name>_studio.json, door_check, verify_glbs previews.
#   bash village/tools/package.sh <Name>        (run from art/town, after build_village.py -- <Name>)
set -euo pipefail
N="$1"; B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
T=tavern/studio/tools; V=village/tools; S="village/$N/studio"; low=$(echo "$N" | tr 'A-Z' 'a-z')
rm -rf "$S"; mkdir -p "$S/raw" "$S/preview"
"$B" -b --factory-startup --python-exit-code 1 -P $T/fbx_to_glb.py -- "village/$N/$N.fbx" materials.json "$S/raw/$low.glb" | grep "\[glb\]"
for f in "$S"/raw/${low}_*.glb; do py $V/glb_zero_metal.py "$f" "$S/$(basename "$f")"; done
mv "$S/raw/$low.json" "$S/${low}_glbinfo.json"
for door in village/$N/${N}_*.fbx; do
  [ -e "$door" ] || continue
  dn=$(basename "$door" .fbx); dn=${dn#${N}_}
  "$B" -b --factory-startup --python-exit-code 1 -P $V/rename_door.py -- "$door" "$S/raw/$dn.fbx" "$N" | grep "\[door\]" || true
  "$B" -b --factory-startup --python-exit-code 1 -P $T/fbx_to_glb.py -- "$S/raw/$dn.fbx" materials.json "$S/raw/door_$dn.glb" | grep "\[glb\]"
  for f in "$S"/raw/door_${dn}_*.glb; do py $V/glb_zero_metal.py "$f" "$S/$(basename "$f")"; done
done
rm -rf "$S/raw"
py $V/handoff.py "village/$N/$N.json" "$S/${low}_glbinfo.json" "$S/${N}_studio.json"
py $T/door_check.py "$S/${N}_studio.json"
"$B" -b --factory-startup --python-exit-code 1 -P $T/verify_glbs.py -- "$S/${N}_studio.json" "$(cygpath -m "$PWD")/$S" "$(cygpath -m "$PWD")/$S/preview/$low" | grep "\[verify\]\|bad\|FAIL\|OK" || true
