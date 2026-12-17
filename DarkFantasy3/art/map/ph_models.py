# ph_models.py - fetch Poly Haven (CC0) scanned models as glTF + textures.
#   python ph_models.py <out_dir> <res: 1k|2k> <asset ids...>
import json, sys, os, urllib.request

out, res, ids = sys.argv[1], sys.argv[2], sys.argv[3:]


def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": "blender-asset-fetch"})
    return urllib.request.urlopen(req, timeout=300).read()


for aid in ids:
    d = os.path.join(out, aid)
    f = json.loads(get("https://api.polyhaven.com/files/" + aid))
    g = f["gltf"][res]["gltf"]
    os.makedirs(d, exist_ok=True)
    main = os.path.join(d, os.path.basename(g["url"]))
    if not os.path.exists(main):
        open(main, "wb").write(get(g["url"]))
    for rel, inc in g.get("include", {}).items():
        p = os.path.join(d, rel)
        if os.path.exists(p) and os.path.getsize(p) == inc.get("size", -1):
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(get(inc["url"]))
    print(aid, "ok", main)
