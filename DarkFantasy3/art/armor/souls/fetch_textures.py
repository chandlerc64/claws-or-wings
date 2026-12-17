# fetch_textures.py - download the CC0 Poly Haven scans the souls pass uses into souls/textures/ (run once: py fetch_textures.py)
import json, os, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "textures")
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "armor-build/1.0"}
MAPS = ["Diffuse", "Rough", "nor_gl"]

# id: resolution (1k keeps the repo light; the armour pieces are a few studs wide)
TEXTURES = {
    "rusty_metal_04": "1k",       # pitted, streaked steel: blackened Voidcrystal plate
    "rusty_metal_02": "1k",       # grey steel with rust pitting: Ironbound plate
    "rust_coarse_01": "1k",       # rust bleed in cavities and under rivets
    "rough_linen": "1k",          # tabard, surcoat, cape
    "hessian_230": "1k",          # Ironbound's patches
    "brown_leather": "1k",        # belts, straps, pouches, scabbard
    "brown_mud": "1k",            # mud on greaves and sabatons
    "cobblestone_floor_04": "1k", # the stage floor
}
HDRI = ("moonlit_golf", "1k")


def get(url):
    for attempt in range(5):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError:
            if attempt == 4:
                raise
            time.sleep(4)


def save(url, name):
    path = os.path.join(OUT, name)
    if not os.path.exists(path):
        data = get(url)
        with open(path, "wb") as f:
            f.write(data)
    print("ok", name)


for tid, res in TEXTURES.items():
    files = json.loads(get(f"https://api.polyhaven.com/files/{tid}"))
    for m in MAPS:
        fmt = "png" if m == "nor_gl" else "jpg"
        save(files[m][res][fmt]["url"], f"{tid}_{m.lower()}.{fmt}")

files = json.loads(get(f"https://api.polyhaven.com/files/{HDRI[0]}"))
save(files["hdri"][HDRI[1]]["hdr"]["url"], f"{HDRI[0]}_{HDRI[1]}.hdr")
