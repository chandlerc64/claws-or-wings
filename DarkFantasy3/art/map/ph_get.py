import json, sys, os, urllib.request
out = sys.argv[1]; res = sys.argv[2]; ids = sys.argv[3:]
def get(u): 
    req = urllib.request.Request(u, headers={"User-Agent": "blender-asset-fetch"})
    return urllib.request.urlopen(req, timeout=120).read()
for aid in ids:
    f = json.loads(get("https://api.polyhaven.com/files/" + aid))
    d = os.path.join(out, aid); os.makedirs(d, exist_ok=True)
    if "hdri" in f:
        u = f["hdri"][res]["hdr"]["url"]; open(os.path.join(d, aid + ".hdr"), "wb").write(get(u)); print(aid, "hdr"); 
        if "tonemapped" in f: open(os.path.join(d, aid + "_tm.jpg"), "wb").write(get(f["tonemapped"]["url"]))
        continue
    for key in ("Diffuse", "nor_gl", "Rough", "AO", "Displacement"):
        if key in f and res in f[key]:
            fmt = "jpg" if "jpg" in f[key][res] else "png"
            u = f[key][res][fmt]["url"]
            open(os.path.join(d, f"{key}.{fmt}"), "wb").write(get(u))
    print(aid, sorted(os.listdir(d)))
