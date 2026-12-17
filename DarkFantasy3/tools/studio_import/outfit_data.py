"""outfit_data.py - art/armor/blocky/export/roblox_ids.json -> outfit_data.luau (the DATA table build_outfits.luau and
swap_outfits.luau take).
  python outfit_data.py [Set ...]   -> writes outfit_data.luau beside this file (all sets, or only the ones named)
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
IDS = os.path.join(HERE, "..", "..", "art", "armor", "blocky", "export", "roblox_ids.json")


def v3(a):
    return "Vector3.new(" + ", ".join(repr(round(x, 4)) for x in a) + ")"


def main():
    d = json.load(open(IDS))
    want = sys.argv[1:] or list(d["sets"])
    out = ["return {"]
    for s in want:
        out.append(f"\t{s} = {{")
        for name, e in d["sets"][s].items():
            out.append(f'\t\t{{ name = "{name}", id = {e["assetId"]}, part = "{e["part"]}", c = {v3(e["c"])}, '
                       f's = {v3(e["s"])} }},')
        out.append("\t},")
    out.append("}")
    with open(os.path.join(HERE, "outfit_data.luau"), "w", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")


main()
