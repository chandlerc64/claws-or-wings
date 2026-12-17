"""build_tavern.py - The Gilded Raven, Hollowmere's tavern (Dark Fantasy 3 social hub), built from the town kit.

Footprint 64 x 52 studs outside (walls 2 thick) -> hall 60 x 48 inside.  Front door on the NORTH wall (+Y), facing the
market square.  Ground storey fieldstone (16 high, stone inside too), timber-frame upper storey (12), steep terracotta
roof (ridge along X), open hall to the roof trusses, south third has an upper floor at z=16 (5 inn rooms behind a railed
walkway) with the bar under it; hearth on the west wall, stairs along the east wall, bard stage in the NE corner,
6 long tables + 2 card tables, 3 candle chandeliers.  A round tower with a witch-hat cap stands on the NE corner.

Coordinates: Blender X east, Y north, Z up, origin = SW outside corner at floor level (z=0 = hall floor top).
Roblox: (x, y, z) -> (x, z, -y); see tavern/GildedRaven.json for colliders, lights and the placement note.
usage: blender -b --factory-startup --python-exit-code 1 -P build_tavern.py [-- norender]
"""
import sys, os, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
import bpy
from mathutils import Vector, Matrix
import hm, kit
import nightrender as NR
from kit import M
try:
    import props
except Exception as e:          # props.py is built in parallel; the shell still builds without it
    props = None
    print("PROPS MISSING:", e)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(HERE, "tavern"); REN = os.path.join(HERE, "renders", "tavern")
os.makedirs(OUT, exist_ok=True); os.makedirs(REN, exist_ok=True)

LX, LY = 64.0, 52.0       # outside footprint
T = 2.0                   # stone wall thickness
G = 16.0                  # ground storey height (upper floor top)
U = 12.0                  # upper storey height
EAVE = G + U              # 28
PITCH = 48.0
GAL_Y = 19.0              # upper floor covers y 2..19 (inside)
ROOM_Y = 12.0             # partition between inn rooms and walkway


def wall_xf(p0, d):
    """kit walls run +X with their outer face -Y; walking the footprint CCW, this puts every outer face outside."""
    return M((p0[0], p0[1], 0), rz=math.atan2(d[1], d[0]))


def stone_storey(A):
    # (start corner, direction, length, openings in local x)
    win = lambda x, w=4.5, h=8.0, z=3.5: dict(x=x, w=w, z=z, h=h, arch=True, sill=True)
    door = dict(x=28.0, w=8.0, z=0.0, h=11.5, arch=True, threshold=True)
    walls = [
        ("S", (0, 0), (1, 0), LX - T, [win(5.0), win(44.0), win(53.5)]),
        ("E", (LX, 0), (0, 1), LY - T, [win(6.0), win(23.0), win(33.0), win(43.0)]),
        ("N", (LX, LY), (-1, 0), LX - T, [win(7.0), win(17.0), door, win(42.5), win(52.5)]),
        ("W", (0, LY), (0, -1), LY - T, [win(3.0), win(31.5), win(41.5)]),
    ]
    out = {}
    for i, (nm, p0, d, L, ops) in enumerate(walls):
        A.push(wall_xf(p0, d))
        kit.stone_wall(A, L, G, T, ops, inner="stone", seed=300 + i, ends=(True, False))
        for o in ops:
            if o is door:
                continue
            kit.window(A, o, T, seed=310 + i * 7 + int(o["x"]), depth_in=1.0)
        for c in kit.wall_colliders(L, G, T, ops):
            A.collider((c[0], c[1], c[2]), (c[3], c[4], c[5]))
        A.pop()
        out[nm] = (p0, d, L, ops)
    # front door: two plank leaves swung open into the hall + an arched glowing fanlight above them
    A.push(wall_xf((LX, LY), (-1, 0)))
    xo, w, spring = door["x"], door["w"], door["h"] - door["w"] / 2
    kit.door_leaf(A, xo, w / 2, 0.0, spring, arch=False, y=T - 0.4, seed=321, open_deg=100, hinge="left")
    kit.door_leaf(A, xo + w / 2, w / 2, 0.0, spring, arch=False, y=T - 0.4, seed=322, open_deg=100, hinge="right")
    A.box("Timber", (xo + w / 2, T - 0.6, spring + 0.3), (w + 0.4, 0.8, 0.6), bev=0.06, grain=(1, 0, 0))
    fan = dict(x=xo, w=w, z=spring, h=w / 2, arch=False)
    pts = [(xo + w / 2 + (w / 2 - 0.1) * math.cos(math.pi * k / 16), spring + 0.6 + (w / 2 - 0.7) * math.sin(math.pi * k / 16)) for k in range(17)]
    A.panel("WindowGlow", pts, [], 1.0, 1.08)
    for k in range(1, 4):
        a = math.pi * k / 4
        p = Vector((xo + w / 2, spring + 0.6)); q = p + Vector((math.cos(a), math.sin(a))) * (w / 2 - 0.4)
        mid = (p + q) / 2; dv = q - p
        A.box("Timber", (mid.x, 0.9, mid.y), (dv.length, 0.3, 0.25), rot=(0, -math.atan2(dv.y, dv.x), 0), bev=0.03)
    A.pop()
    return out


def upper_storey(A):
    win = lambda x, w=4.0, h=5.0: dict(x=x, w=w, z=3.2, h=h, arch=False)
    walls = [
        ("S", (0, 0), (1, 0), LX - 1.2, [win(6.0), win(18.0), win(30.0), win(42.0), win(54.0)]),
        ("E", (LX, 0), (0, 1), LY - 1.2, [win(14.0), win(30.0), win(40.0)]),
        ("N", (LX, LY), (-1, 0), LX - 1.2, [win(6.0), win(17.0), win(30.0), win(43.0), win(54.0)]),
        ("W", (0, LY), (0, -1), LY - 1.2, [win(10.0), win(38.0)]),
    ]
    for i, (nm, p0, d, L, ops) in enumerate(walls):
        A.push(M((0, 0, G)) @ wall_xf(p0, d) @ M((0, -0.5, 0)))     # small jetty: 0.5 proud of the stone below
        kit.timber_storey(A, L, U, 1.2, ops, seed=330 + i)
        for o in ops:
            kit.window(A, o, 1.2, seed=340 + i * 5 + int(o["x"]), depth_in=0.55, shutters=(nm in ("N", "S")))
        A.pop()
    # a stone string course where the timber storey sits on the stone (sinks into both)
    rnd = __import__("random").Random(9)
    for (p0, d, L) in (((0, 0), (1, 0), LX), ((LX, 0), (0, 1), LY), ((LX, LY), (-1, 0), LX), ((0, LY), (0, -1), LY)):
        A.push(M((0, 0, G)) @ wall_xf(p0, d))
        x = -0.6
        while x < L + 0.4:
            sl = min(rnd.uniform(2.0, 3.4), L + 0.6 - x)
            A.box("StoneAtlas", (x + sl / 2, 0.4, -0.1), (sl - 0.08, 2.6, 0.7), bev=0.08, cell=rnd.randrange(16), front_axis="y")
            x += sl
        A.pop()


def roof(A):
    A.push(M((0, 0, EAVE)))
    rz = kit.gable_roof(A, LX, LY, 0.0, pitch_deg=PITCH, overhang=2.4, mat="TerracottaAtlas", seed=360, sag=1.1, expo=1.3,
                        sh_w=1.9, gable_ext=1.6)
    A.pop()
    # gable ends (timber + plaster) with a window each
    for (xf, wo) in ((M((0, LY, EAVE), rz=-math.pi / 2), dict(x=LY / 2 - 2.5, w=5.0, z=EAVE + 5.0, h=7.0, arch=True)),
                     (M((LX, 0, EAVE), rz=math.pi / 2), dict(x=LY / 2 - 2.5, w=5.0, z=EAVE + 5.0, h=7.0, arch=True))):
        A.push(xf @ M((0, 0, -EAVE)))
        kit.gable_end(A, LY, EAVE, EAVE + rz, T=1.2, window_o=wo, seed=361)
        A.pop()
    # dormers: 3 on the north (front) slope, 2 on the south
    tanp = math.tan(math.radians(PITCH))
    for x in (14.0, 32.0, 50.0):
        yf = LY - 4.0; zb = EAVE + (LY - yf) * tanp - 0.6
        A.push(M((x, yf, zb), rz=math.pi))
        kit.dormer(A, 0.0, w=6.5, h=6.0, mat="TerracottaAtlas", seed=370 + int(x))
        A.pop()
    for x in (20.0, 44.0):
        yf = 4.0; zb = EAVE + yf * tanp - 0.6
        A.push(M((x, yf, zb)))
        kit.dormer(A, 0.0, w=6.5, h=6.0, mat="TerracottaAtlas", seed=380 + int(x))
        A.pop()
    # chimney from the hearth (west wall, y ~34) up through the north slope
    yc = 34.0
    zr = EAVE + (LY - yc) * tanp
    kit.chimney(A, 4.5, yc, zr - 4.0, (EAVE + LY / 2 * tanp) - zr + 9.0, w=4.4, d=4.0, seed=390, pots=3)
    # interior roof structure: tie beams with king posts and raking struts every 8, purlins
    for x in [4.0 + 8.0 * i for i in range(8)]:
        A.box("Timber", (x, LY / 2, EAVE - 0.6), (1.3, LY - 1.0, 1.7), bev=0.1, grain=(0, 1, 0))
        A.box("Timber", (x, LY / 2, EAVE + (LY / 2 * tanp) / 2), (1.1, 1.1, LY / 2 * tanp - 1.0), bev=0.08, grain=(0, 0, 1))
        for sgn in (-1, 1):
            p = Vector((x, LY / 2, EAVE + 0.4)); q = Vector((x, LY / 2 + sgn * (LY / 2 - 3.0), EAVE + 3.0 * tanp * 0.95))
            mid = (p + q) / 2; dv = q - p
            A.box("Timber", tuple(mid), (0.9, dv.length, 0.9), rot=(math.atan2(dv.z, dv.y), 0, 0), bev=0.07, grain=(0, 1, 0))
    for frac in (0.33, 0.66):
        for sgn in (-1, 1):
            y = LY / 2 + sgn * (LY / 2) * (1 - frac)
            z = EAVE + (LY / 2) * frac * tanp - 1.9
            A.box("Timber", (LX / 2, y, z), (LX - 1.0, 1.0, 1.0), bev=0.07, grain=(1, 0, 0))
    return rz


def floors(A):
    import random
    rnd = random.Random(42)
    # hall floor: boards along X, random lengths, tiny height jitter
    y = T
    while y < LY - T - 0.1:
        bw = min(1.25, LY - T - y)
        x = T - rnd.uniform(0, 6)
        while x < LX - T:
            ln = rnd.uniform(7, 14)
            xa, xb = max(T, x), min(LX - T, x + ln)
            if xb - xa > 0.4:
                A.box("Planks", ((xa + xb) / 2, y + bw / 2, -0.15 + rnd.uniform(-0.015, 0.015)), (xb - xa - 0.04, bw - 0.05, 0.3),
                      bev=0.02, grain=(1, 0, 0), front_axis="z")
            x += ln
        y += bw
    A.box("Dirt", (LX / 2, LY / 2, -0.8), (LX + 1, LY + 1, 1.0), front_axis="z")
    A.collider((LX / 2, LY / 2, -0.5), (LX, LY, 1.0))
    # upper floor over the south third (z = G), joists + boards + a carrying beam on posts at y = GAL_Y
    for x in [T + 0.5 + 2.6 * i for i in range(int((LX - 2 * T) / 2.6) + 1)]:
        A.box("Timber", (x, (T + GAL_Y) / 2, G - 1.1), (0.7, GAL_Y - T + 1.0, 1.1), bev=0.05, grain=(0, 1, 0))
    A.box("Timber", (LX / 2, GAL_Y - 0.3, G - 1.3), (LX - 2 * T + 0.6, 1.4, 1.6), bev=0.1, grain=(1, 0, 0))
    for x in (2.6, 14.0, 26.0, 38.0, 50.0, 61.4):
        A.box("Timber", (x, GAL_Y - 0.3, (G - 2.0) / 2), (1.3, 1.3, G - 2.0), bev=0.1, grain=(0, 0, 1))
        A.collider((x, GAL_Y - 0.3, (G - 2.0) / 2), (1.3, 1.3, G - 2.0))
    y = T
    while y < GAL_Y + 0.3:
        bw = 1.25
        A.box("Planks", (LX / 2, y + bw / 2, G - 0.25), (LX - 2 * T - 0.1, bw - 0.05, 0.5), bev=0.02, grain=(1, 0, 0), front_axis="z")
        y += bw
    A.collider((LX / 2, (T + GAL_Y) / 2, G - 0.5), (LX - 2 * T, GAL_Y - T, 1.0))
    # partition between inn rooms and the walkway: timber frame + plaster with 5 doors
    rooms = 5; rw = (LX - 2 * T) / rooms
    ops = [dict(x=rw * i + rw / 2 - 2.0, w=4.0, z=0.0, h=8.0, arch=False) for i in range(rooms)]
    A.push(M((LX - T, ROOM_Y, G), rz=math.pi))
    kit.timber_storey(A, LX - 2 * T, U - 0.5, 0.8, ops, seed=400, braces=False)
    for i, o in enumerate(ops):
        kit.door_leaf(A, o["x"], o["w"], 0.0, o["h"], arch=False, y=0.2, seed=410 + i, open_deg=(70 if i == 2 else 0))
    for c in kit.wall_colliders(LX - 2 * T, U - 0.5, 0.8, ops):
        A.collider((c[0], c[1], c[2]), (c[3], c[4], c[5]))
    A.pop()
    # room dividers (plaster) between the 5 inn rooms
    for i in range(1, rooms):
        x = T + rw * i
        A.push(M((x, T, G), rz=math.pi / 2))
        A.panel("Plaster", [(0, 0), (ROOM_Y - T, 0), (ROOM_Y - T, U - 0.5), (0, U - 0.5)], [], -0.3, 0.3)
        A.pop()
        A.collider((x, (T + ROOM_Y) / 2, G + U / 2), (0.6, ROOM_Y - T, U))
    return rw


def tower(A):
    c = (LX + 4.2, -4.2)                     # SE (back) corner: the facade stays clear, the cap reads over the roof
    A.push(M((c[0], c[1], 0)))
    kit.round_tower(A, r=7.0, h=EAVE + 12.0, seed=450, windows=[dict(a=math.radians(-45), z=6.0, w=2.6, h=4.8),
                                                                  dict(a=math.radians(-45), z=20.0, w=2.6, h=4.8),
                                                                  dict(a=math.radians(10), z=31.0, w=2.6, h=4.8)],
                    lean=(0.8, 0.5))
    A.pop()
    A.push(M((c[0] + 0.8, c[1] + 0.5, EAVE + 12.0)))
    kit.witch_hat(A, r=7.4, h=20.0, mat="SlateAtlas", seed=451)
    A.pop()


def exterior_dressing(A):
    # hanging sign on an iron bracket left of the door, two lantern posts flanking the entrance, door steps
    sx, sy = LX - 24.0, LY
    A.box("Iron", (sx, sy + 2.0, 13.2), (0.25, 4.4, 0.25), bev=0.03, grain=(0, 1, 0))
    A.tube("Iron", [(sx, sy + 0.2, 11.4), (sx, sy + 1.2, 12.4), (sx, sy + 2.6, 13.1)], 0.08, segs=6)
    for k in (0.8, 3.4):
        A.tube("Iron", [(sx, sy + k, 13.1), (sx, sy + k, 12.3)], 0.05, segs=4)
    # sign board: Wood frame + Sign face (double-sided: two faces back to back)
    A.box("Wood", (sx, sy + 2.1, 10.9), (0.35, 4.6, 2.6), bev=0.06, grain=(0, 1, 0))
    for side, xo in ((1, 0.19), (-1, -0.19)):
        pts = [(sx + xo, sy + 2.1 - 2.15 * side, 9.75), (sx + xo, sy + 2.1 + 2.15 * side, 9.75),
               (sx + xo, sy + 2.1 + 2.15 * side, 12.05), (sx + xo, sy + 2.1 - 2.15 * side, 12.05)]
        P = A.P("Sign")
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        P.add_face([A.T(p) for p in pts] if side == 1 else [A.T(p) for p in pts], uvs)
    for lx in (LX / 2 - 8.0, LX / 2 + 8.0):
        A.push(M((lx, LY + 4.5, 0), rz=(math.pi if lx < LX / 2 else 0.0)))
        kit.lantern_post(A, h=11.0, seed=int(lx))
        A.pop()
    for k in range(2):
        A.box("StoneAtlas", (LX / 2, LY + 1.4 + k * 1.2, -0.25 - k * 0.35), (11.0 - k * 0.4, 1.6, 0.7), bev=0.1,
              cell=(7 + k) % 16, front_axis="z")


def interior_props(A, rw):
    if props is None:
        return []
    placed = []
    def put(fn, loc, rz=0.0, **kw):
        A.push(M(loc, rz=rz))
        fn(A, **kw)
        A.pop()
        placed.append(fn.__name__)
    put(props.hearth, (T, 34.0, 0.0), rz=math.pi / 2, w=16.0, d=5.0, h_room=EAVE)
    put(props.bar_counter, (29.0, 15.2, 0.0), rz=math.pi, L=22.0, ret=8.0)
    put(props.back_bar, (29.0, T + 0.05, 0.0), rz=math.pi, L=22.0)
    put(props.stairs, (58.0, 44.0, 0.0), rz=math.pi, width=6.0, rise=G, run=25.0)
    put(props.stage, (46.0, 45.5, 0.0), rz=0.0, w=12.0, d=8.0, h=1.5)
    for (x, y) in ((17.0, 23.0), (17.0, 30.0), (17.0, 37.0), (45.0, 23.0), (45.0, 30.0), (45.0, 36.5)):
        put(props.long_table, (x, y, 0.0), L=10.0, seed=int(x * 10 + y))
    put(props.card_table, (14.0, 45.0, 0.0), seed=501)
    put(props.card_table, (24.0, 45.5, 0.0), seed=502)
    for (x, y) in ((20.0, 30.0), (36.0, 33.0), (52.0, 30.0)):
        put(props.chandelier, (x, y, EAVE - 1.5), r=3.4, drop=10.5, candles=12, seed=int(x))
    for x in (8.0, 56.0):
        put(props.wall_sconce, (x, LY - T - 0.1, 8.5), rz=0.0)
    for y in (24.0, 40.0):
        put(props.wall_sconce, (LX - T - 0.1, y, 8.5), rz=-math.pi / 2)
    put(props.notice_board, (39.0, LY - T - 0.05, 4.5), rz=0.0)
    # hanging lanterns under the gallery (light the bar zone)
    for x in (9.0, 21.0, 37.0, 49.0):
        A.tube("Iron", [(x, GAL_Y - 0.3, G - 2.1), (x, GAL_Y - 0.3, G - 3.6)], 0.05, segs=4)
        A.lathe("Iron", [(0.05, 0.9), (0.5, 0.45), (0.55, 0.32)], segs=8, center=(x, GAL_Y - 0.3, G - 5.0), cap_top=False)
        A.lathe("LampGlass", [(0.36, 0), (0.44, 0.5), (0.4, 0.95)], segs=8, center=(x, GAL_Y - 0.3, G - 5.95))
        A.lathe("Iron", [(0.5, 0), (0.45, 0.15), (0.15, 0.22)], segs=8, center=(x, GAL_Y - 0.3, G - 6.2))
        A.light((x, GAL_Y - 0.3, G - 5.5), power=230, roblox_range=22, brightness=1.5)
    # walkway railing along the gallery edge (gap for the stairs at the east end)
    put(props.railing, (T + 0.4, GAL_Y + 0.2, G), L=LX - 2 * T - 8.0)
    # inn rooms: bed, chest, side table in each
    for i in range(5):
        x0 = T + rw * i
        put(props.bed, (x0 + 3.2, T + 3.6, G), rz=math.pi, seed=600 + i)
        put(props.chest, (x0 + rw - 2.4, T + 1.5, G), rz=math.pi, seed=610 + i)
        put(props.side_table, (x0 + 6.4, T + 1.3, G), seed=620 + i)
    return placed


def main():
    hm.reset()
    t0 = time.time()
    A = hm.Asset("GildedRaven", seed=7)
    stone_storey(A)
    upper_storey(A)
    rz = roof(A)
    rw = floors(A)
    tower(A)
    exterior_dressing(A)
    placed = interior_props(A, rw)
    coll = bpy.data.collections.new("GildedRaven"); bpy.context.scene.collection.children.link(coll)
    root, objs = A.finish(coll)
    mats, tot = A.report()
    parts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}
    bad = {k: v for k, v in parts.items() if v > hm.TRI_LIMIT}
    if bad:
        raise SystemExit(f"VALIDATION FAILED: MeshParts over {hm.TRI_LIMIT}: {bad}")
    meta = dict(building="The Gilded Raven", tris_total=tot, tris_by_material=mats, meshparts=parts,
                footprint_studs=[LX, LY], hall_inside_studs=[LX - 2 * T, LY - 2 * T], ground_storey=G, eave=EAVE,
                ridge=round(EAVE + rz, 2), props=placed, colliders=hm.roblox_colliders(root), lights=hm.roblox_lights(root),
                placement="Origin = SW outside corner at hall-floor level. Front door faces +Y Blender = -Z Roblox (north). "
                          "Put it on the south edge of the market square with its door facing the square.")
    json.dump(meta, open(os.path.join(OUT, "GildedRaven.json"), "w"), indent=1)
    hm.export_fbx(root, os.path.join(OUT, "GildedRaven.fbx"))
    hm.save_blend(os.path.join(OUT, "GildedRaven.blend"))
    print(f"TAVERN {tot} tris, {len(objs)} MeshParts (max {max(parts.values())}), {len(meta['colliders'])} colliders, "
          f"{len(meta['lights'])} lights, props {len(placed)}, built in {round(time.time() - t0, 1)} s")
    if "norender" not in ARGS:
        renders(root)


def street_dressing():
    """render-only set dressing around the tavern (the props are exported as kit pieces Prop_Crates / Prop_Cart):
    crates and barrels by the front wall, a cart in the square, barrels and a crate stack in the back yard."""
    D = hm.Asset("StreetDressing", seed=77)
    def put(fn, loc, rz=0.0, **kw):
        D.push(M(loc, rz=rz)); fn(D, **kw); D.pop()
    put(props.crate_stack, (LX - 12.0, LY + 3.0, 0.0), rz=0.1, seed=900)
    put(props.cart, (13.0, LY + 17.0, 0.0), rz=2.6, seed=901)
    put(props.barrel, (LX / 2 - 11.5, LY + 2.2, 0.0), seed=902)
    put(props.barrel, (LX / 2 - 13.6, LY + 2.6, 0.0), r=1.15, h=2.9, seed=903)
    put(props.crate_stack, (10.0, -6.0, 0.0), rz=2.9, seed=904)
    put(props.barrel, (24.0, -3.4, 0.0), seed=905)
    put(props.barrel, (27.0, -4.6, 0.0), seed=906, lying=True)
    coll = bpy.data.collections.new("StreetDressing"); bpy.context.scene.collection.children.link(coll)
    D.finish(coll)


def renders(root):
    NR.setup(samples=int(os.environ.get("TAV_SAMPLES", "160")), res=(1600, 1000), moon_strength=2.4, sky_strength=0.10)
    # the square in front (north, +Y) is cobbled; a dirt yard behind and to the sides
    NR.street(kit.cobble_tile, -500, 500, -500, 500, cobble_rects=[(-16.0, LY + 0.5, 6, 3), (-16.0, -16.0, 1, 4)], seed=400)
    street_dressing()
    NR.wet()
    NR.hills()
    NR.no_card_shadows()
    lights_ext = []
    mist = NR.haze((-500, -500, -1), (500, 500, 70), density=0.0012, colour=(0.55, 0.48, 0.78), anisotropy=0.3, name="Mist")
    smoke = NR.haze((T + 0.1, T + 0.1, 0.05), (LX - T - 0.1, LY - T - 0.1, EAVE + 6), density=0.0035, colour=(0.95, 0.82, 0.66),
                    anisotropy=0.55, name="Smoke")
    NR.add_asset_lights(root, scale=3.0, kinds=("int", "spill"))
    moon = bpy.data.objects["Moon"]
    glass = bpy.data.materials["WindowGlow"]
    gb = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gcol = gb.inputs["Base Color"].links[0].from_socket
    shots = {
        "ext_front_34": ((LX + 40, LY + 70, 22), (LX / 2, LY / 2, 18), 30),
        "ext_front_street": ((LX / 2 - 22, LY + 34, 5.5), (LX / 2, LY, 13), 24),
        "ext_back_34": ((-35, -55, 30), (LX / 2, LY / 2, 18), 30),
        "int_hall_from_door": ((LX / 2, LY - 5, 6.0), (LX / 2 - 6, 12, 7), 18),
        "int_hearth": ((24, 30, 6.0), (T, 34, 6), 22),
        "int_bar": ((36, 30, 6.0), (26, 8, 5), 24),
        "int_gallery": ((40, 17, G + 5.5), (20, 40, 10), 20),
        "int_stage_cards": ((28, 30, 7.0), (40, 46, 4), 20),
    }
    only = os.environ.get("TAV_SHOTS")
    for name, (loc, tgt, lens) in shots.items():
        if only and name not in only.split(","):
            continue
        ext = name.startswith("ext")
        for o in [o for o in bpy.data.objects if o.name.startswith("MoonDisc")]:
            bpy.data.objects.remove(o)
        # moon from behind the camera's side for exteriors (the front faces north)
        az = 160.0 if loc[1] > LY / 2 else -55.0
        moon.rotation_euler = (math.radians(90 - 30), 0, math.radians(az))
        mist.hide_render = not ext
        smoke.hide_render = ext
        # night glass: lit from inside seen from the street, dark (reflecting the room) seen from inside
        gb.inputs["Emission Strength"].default_value = hm.EMIT["WindowGlow"] if ext else 0.0
        if ext and not gb.inputs["Base Color"].links:
            glass.node_tree.links.new(gcol, gb.inputs["Base Color"])
        elif not ext and gb.inputs["Base Color"].links:
            glass.node_tree.links.remove(gb.inputs["Base Color"].links[0])
            gb.inputs["Base Color"].default_value = (0.03, 0.025, 0.02, 1)       # night outside: dark leaded glass
        bpy.context.scene.view_settings.exposure = float(os.environ.get("TAV_EXP_EXT" if ext else "TAV_EXP_INT", "0.75" if ext else "1.65"))
        cam = NR.camera(loc, tgt, lens=lens)
        if ext:
            NR.moon_in_view(cam, right=-0.5 if name == "ext_back_34" else 0.66, up=0.62, size_deg=5.0)
        NR.render(os.path.join(REN, name + ".png"))

main()
