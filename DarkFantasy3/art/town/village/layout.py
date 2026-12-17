"""layout.py - Hollowmere village placement (Roblox world coords), written to layout.json.
usage: python layout.py <dir holding valley_core.py>   (valley_core.py from relay/751 DarkFantasy3/art/map)

Every building is built in its own Roblox-local frame (origin = SW outside corner of its footprint at floor level,
+X east along the front, +Z south; the front faces local -Z), exactly like the Gilded Raven.
World = CFrame.new(origin) * CFrame.Angles(0, rad(yaw_deg), 0) * localPos.
Rules: inside VillageBounds X -170..250, Z -40..320 (docs/WORLD.md); off the square's middle (spawn (0,7,20),
training dummy (8,34)); clear of the tavern x 8..72, z 100..152 and its tower x 60..75, z 89..100 and the dungeon gate (-150, 120).
Floor = highest ground under the footprint + 0.25; the footing goes down past the lowest ground.
"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
import valley_core as V

BOUNDS = (-170.0, -40.0, 250.0, 320.0)
# name: local footprint (LX along the front, LY deep), yaw, world AABB min corner (x, z), what faces where
B = {
    "Smithy":     dict(L=(36.0, 28.0), yaw=-90, wmin=(-92.0, 42.0), faces="east, onto the west side of the square"),
    "Apothecary": dict(L=(32.0, 26.0), yaw=0,   wmin=(-48.0, 102.0), faces="north, onto the square (south row, west of the south lane)"),
    "ChapelRuin": dict(L=(40.0, 48.0), yaw=90,  wmin=(112.0, 44.0), faces="west, toward the square (graveyard on its north side)"),
    "House1":     dict(L=(26.0, 20.0), yaw=180, wmin=(-42.0, -14.0), faces="south, onto the main lane north of the square"),
    "House2":     dict(L=(26.0, 20.0), yaw=180, wmin=(14.0, -16.0), faces="south, onto the main lane north of the square"),
    "House3":     dict(L=(26.0, 20.0), yaw=0,   wmin=(84.0, 108.0), faces="north (east of the tavern)"),
    "House4":     dict(L=(26.0, 20.0), yaw=-90, wmin=(-132.0, 48.0), faces="east (west of the smithy)"),
    "Well":       dict(L=(9.0, 9.0),   yaw=0,   wmin=(-24.5, 57.5), faces="square, west half"),
    "NoticeBoard": dict(L=(7.0, 3.0),  yaw=0,   wmin=(18.5, 91.0), faces="north, beside the tavern door"),
    # plan item 9: the Sunken Crypt mouth at the west edge, opening centred on world z 120, facing east down the lane
    "DungeonGate": dict(L=(40.0, 40.0), yaw=-90, wmin=(-170.0, 100.0), faces="east, toward the square (opening at world z 120)", own="gate"),
}
AVOID = {"tavern": (8.0, 100.0, 72.0, 152.0), "tavern tower": (60.0, 89.0, 75.0, 100.0), "spawn+dummy": (-6.0, 14.0, 14.0, 40.0), "gate": (-162.0, 108.0, -138.0, 132.0)}


def rot(yaw, x, z):
    a = math.radians(yaw); c, s = math.cos(a), math.sin(a)
    return x * c + z * s, -x * s + z * c


def aabb(L, yaw):
    pts = [rot(yaw, x, z) for x in (0.0, L[0]) for z in (0.0, -L[1])]
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(zs), max(xs), max(zs)


out = {}
rects = dict(AVOID)
for name, b in B.items():
    lx0, lz0, lx1, lz1 = aabb(b["L"], b["yaw"])
    ox, oz = b["wmin"][0] - lx0, b["wmin"][1] - lz0
    wx0, wz0, wx1, wz1 = ox + lx0, oz + lz0, ox + lx1, oz + lz1
    xs, zs = np.meshgrid(np.linspace(wx0, wx1, 33), np.linspace(wz0, wz1, 33))
    h = V.height(xs, zs)
    floor = round(float(h.max()) + 0.25, 2)
    assert BOUNDS[0] <= wx0 and wx1 <= BOUNDS[2] and BOUNDS[1] <= wz0 and wz1 <= BOUNDS[3], (name, "outside VillageBounds")
    for k, (ax0, az0, ax1, az1) in rects.items():
        if k == b.get("own"):
            continue                      # the gate reservation is this building's own spot
        assert wx1 <= ax0 or wx0 >= ax1 or wz1 <= az0 or wz0 >= az1, (name, "overlaps", k)
    rects[name] = (wx0, wz0, wx1, wz1)
    fwd = rot(b["yaw"], 0.0, -1.0)
    out[name] = dict(origin=[round(ox, 3), floor, round(oz, 3)], yaw_deg=b["yaw"], footprint_local=list(b["L"]),
                     world_aabb=dict(min=[round(wx0, 2), round(wz0, 2)], max=[round(wx1, 2), round(wz1, 2)]),
                     ground=dict(min=round(float(h.min()), 2), max=round(float(h.max()), 2)),
                     footing_depth=round(floor - float(h.min()) + 1.0, 2),
                     front_faces_world=[round(fwd[0], 3), 0, round(fwd[1], 3)], faces=b["faces"])
    print(f"{name:12s} origin {out[name]['origin']} yaw {b['yaw']:4d} aabb x {wx0:.0f}..{wx1:.0f} z {wz0:.0f}..{wz1:.0f} "
          f"ground {h.min():.2f}..{h.max():.2f}")
json.dump(dict(frame="World = CFrame.new(origin) * CFrame.Angles(0, math.rad(yaw_deg), 0) * localPos. "
                     "Local frame per building: origin = SW outside corner at floor level, +X along the front, +Y up, "
                     "+Z to the back (the front faces local -Z). Ground from valley_core.height (relay/751).",
               bounds=dict(x=[BOUNDS[0], BOUNDS[2]], z=[BOUNDS[1], BOUNDS[3]]), avoid=AVOID, buildings=out),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json"), "w"), indent=1)
