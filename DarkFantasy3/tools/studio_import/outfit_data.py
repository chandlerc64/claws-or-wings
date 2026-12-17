"""outfit_data.py - roblox_ids.json -> outfit_data luau (the DATA table build_outfits.luau and swap_outfits.luau take).
  python outfit_data.py [Set ...]                      -> art/armor/blocky/export/roblox_ids.json -> outfit_data.luau
  python outfit_data.py --r15 [Set ...]                -> art/armor/r15/<set>/export/roblox_ids.json -> outfit_data_r15.luau
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "..", "art", "armor")


def v3(a):
    return "Vector3.new(" + ", ".join(repr(round(x, 4)) for x in a) + ")"


def main():
    args = sys.argv[1:]
    r15 = "--r15" in args
    args = [a for a in args if a != "--r15"]
    if r15:
        want = args or ["Ironbound"]
        sets = {}
        for s in want:
            sets.update(json.load(open(os.path.join(ART, "r15", s.lower(), "export", "roblox_ids.json")))["sets"])
        out_name = "outfit_data_r15.luau"
    else:
        sets = json.load(open(os.path.join(ART, "blocky", "export", "roblox_ids.json")))["sets"]
        want = args or list(sets)
        out_name = "outfit_data.luau"
    out = ["return {"]
    for s in want:
        out.append(f"\t{s} = {{")
        for name, e in sets[s].items():
            out.append(f'\t\t{{ name = "{name}", id = {e["assetId"]}, part = "{e["part"]}", c = {v3(e["c"])}, '
                       f's = {v3(e["s"])} }},')
        out.append("\t},")
    out.append("}")
    with open(os.path.join(HERE, out_name), "w", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")


main()
