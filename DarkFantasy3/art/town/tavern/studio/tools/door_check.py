"""Doorway clearance: sweep a 4-wide x 7-tall box straight through each doorway (wall depth + 2 studs each side),
lifted 0.1 off the floor, and list every collider it touches.  Frame: the asset's Roblox-local frame.
usage: door_check.py <handoff.json>   (reads colliders[] and doorways[])"""
import json, math, sys
d = json.load(open(sys.argv[1]))
def aabb(c):
    (x, y, z), (sx, sy, sz) = c["pos"], c["size"]
    a = math.radians(c.get("yaw_deg", 0.0)); ca, sa = abs(math.cos(a)), abs(math.sin(a))
    hx, hz = (sx * ca + sz * sa) / 2, (sx * sa + sz * ca) / 2
    return (x - hx, y - sy / 2, z - hz), (x + hx, y + sy / 2, z + hz)
boxes = [aabb(c) if c.get("can_collide", True) else None for c in d["colliders"]]   # triggers (PortalTrigger) are walk-through
bad = 0
for w in d["doorways"]:
    lo, hi = w["probe_min"], w["probe_max"]
    hits = [i for i, ab in enumerate(boxes) if ab and all(ab[0][k] < hi[k] - 1e-3 and ab[1][k] > lo[k] + 1e-3 for k in range(3))]
    ok = not hits
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'} {w['name']}: 4x7 probe {lo} -> {hi}" + ("" if ok else f" hits colliders {hits}"))
print(f"{len(d['doorways']) - bad}/{len(d['doorways'])} doorways clear")
sys.exit(1 if bad else 0)
