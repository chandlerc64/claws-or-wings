#!/usr/bin/env bash
# package.sh - build -> GLB (maps embedded, metal zeroed except Iron) -> clean-reload verify.
#   bash package.sh            (Blender 5.2 + Python 3 with Pillow)
# Output: glb/source/P##<Room>_NN.glb + .json (the placed proof source Atlas imports), build/parts_glb/ (verify only),
#         build/verify_*.txt.
set -e
cd "$(dirname "$0")"
HERE="$(cygpath -m "$PWD" 2>/dev/null || pwd)"
BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
PY="${PYTHON:-$HOME/AppData/Local/Programs/Python/Python313/python.exe}"
TOOLS="$HERE/../../town/tavern/studio/tools"
ZERO="$HERE/../../town/village/tools/glb_zero_metal.py"
"$PY" make_materials.py
rm -rf build/source build/parts
"$BL" -b --factory-startup --python-exit-code 1 -P "$HERE/build_drowned.py" -- build | grep -E "^(LANE|BUILD|PLACE)"
rm -rf glb/source build/parts_glb; mkdir -p glb/source build/parts_glb
conv() {   # fbx outdir
  local n; n="$(basename "$1" .fbx)"
  "$BL" -b --factory-startup --python-exit-code 1 -P "$TOOLS/fbx_to_glb.py" -- "$1" "$HERE/materials.json" "$2/$n.glb" 1024 >/dev/null
  for g in "$2/${n}"_[0-9][0-9].glb; do "$PY" "$ZERO" "$g" "$g" "Iron" >/dev/null; done
}
for f in build/source/*.fbx; do conv "$HERE/$f" "$HERE/glb/source"; done
for f in build/parts/*.fbx; do conv "$HERE/$f" "$HERE/build/parts_glb"; done
"$PY" - <<'PY'
import json, glob, os
meta = json.load(open("build/meta.json"))
for grp, d in (("source", "glb/source"), ("parts", "build/parts_glb")):
    glbs, missing = [], []
    for j in sorted(glob.glob(d + "/*.json")):
        info = json.load(open(j)); glbs += info["files"]; missing += info["missing"]
    assert not missing, missing
    cols = [c for s in meta["source"] for c in s["colliders"]] if grp == "source" else []
    json.dump({"glbs": glbs, "colliders": cols, "doorways": []}, open(f"build/{grp}_studio.json", "w"), indent=1)
    print(grp, len(glbs), "glbs", round(sum(g["mb"] for g in glbs), 1), "MB")
PY
"$BL" -b --factory-startup --python-exit-code 1 -P "$TOOLS/verify_glbs.py" -- "$HERE/build/source_studio.json" "$HERE/glb/source" "$HERE/build/verify_source" 2>&1 | grep "^\[verify\]" > build/verify_source.txt || true
"$BL" -b --factory-startup --python-exit-code 1 -P "$TOOLS/verify_glbs.py" -- "$HERE/build/parts_studio.json" "$HERE/build/parts_glb" "$HERE/build/verify_parts" 2>&1 | grep "^\[verify\]" > build/verify_parts.txt || true
for t in source parts; do
  grep -h "bbox mismatches" build/verify_$t.txt | sed "s/^/$t: /"; echo "$t plain-colour materials: $(grep -o "materials \[[^]]*\]" build/verify_$t.txt | grep -v "\[\]" | sort -u | tr "\n" " ")"
done
