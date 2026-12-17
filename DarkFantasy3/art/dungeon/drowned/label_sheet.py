"""label_sheet.py - draw part names on the kit sheet (system Python + Pillow): build/kit_sheet_raw.png -> renders/kit_sheet.png"""
import json, os, sys, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "build_drowned.py"), encoding="utf-8").read()
code = src[src.index("def label_sheet"):src.index("\n\n\nif MODE")]
ns = {}; exec(code, ns)
ns["label_sheet"](os.path.join(HERE, "build", "kit_sheet_raw.png"), json.load(open(os.path.join(HERE, "build", "sheet_labels.json"))),
                  os.path.join(HERE, "renders", "kit_sheet.png"))
print("renders/kit_sheet.png")
