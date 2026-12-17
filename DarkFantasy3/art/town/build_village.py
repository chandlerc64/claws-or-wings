"""build_village.py - Hollowmere village buildings (Dark Fantasy 3, plan item 8), built from the town kit at the
Gilded Raven's gothic bar: coursed limestone with dressed openings, deep lancet windows (glass set back, no coplanar
faces), steep slate / terracotta roofs, iron-strapped doors, soot and grime, few warm practicals.

One building per run:
  blender -b --factory-startup --python-exit-code 1 -P build_village.py -- <Name> [norender]
  Name: Smithy | Apothecary | ChapelRuin | House1..House4 | Well | NoticeBoard
Writes village/<Name>/<Name>.{fbx,json,blend} (+ <Name>_<Door>.fbx swing doors) and renders/village/<Name>_*.png.
Frame (same as the tavern): Blender X along the front, Y to the FRONT (+Y = front face), Z up; origin = SW outside
corner at floor level.  Roblox-local (x, y, z) = Blender (x, z, -y): the front faces local -Z.  World placement:
village/layout.json (origin, yaw, floor height from the valley terrain).
"""
import sys, os, math, json, time, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
import bpy
from mathutils import Vector, Matrix
import hm, kit, props
sys.path.insert(0, os.path.join(HERE, "..", "gothic", "lib"))
import gothic as GS
GS.register(hm, os.path.join(HERE, "..", "gothic", "textures"))
import nightrender as NR
hm.EMIT["FlameCard"] = 0.55
from kit import M

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NAME = ARGS[0] if ARGS else "Smithy"
LAYOUT = json.load(open(os.path.join(HERE, "village", "layout.json")))["buildings"][NAME]
OUT = os.path.join(HERE, "village", NAME); REN = os.path.join(HERE, "renders", "village")
os.makedirs(OUT, exist_ok=True); os.makedirs(REN, exist_ok=True)
LX, LY = LAYOUT["footprint_local"]
FOOT = max(1.5, LAYOUT["footing_depth"])
DOORS = []          # swing doors (own FBX + hinge data)
DOORWAYS = []       # door_check probes, Roblox-local
GOTH = dict(plinth=True, strings=(6.5,), cornice=True)
SHOTS = {}
ROBLOX_LIGHT = {"int": 0.35, "spill": 0.5, "win": 0.5}    # Atlas's tavern tuning (v35): interior lights ~1/3


# ------------------------------------------------------------------ shared pieces
def wall_xf(p0, d):
    return M((p0[0], p0[1], 0), rz=math.atan2(d[1], d[0]))


def side_walls(LXo, LYo, T):
    """(name, start corner, direction, length) walking the footprint CCW so every outer face is outside.
    Opening x on each wall runs from its start corner: S from the SW corner east, E from SE north,
    N (FRONT) from the NE corner west, W from NW south."""
    return [("S", (0, 0), (1, 0), LXo - T), ("E", (LXo, 0), (0, 1), LYo - T),
            ("N", (LXo, LYo), (-1, 0), LXo - T), ("W", (0, LYo), (0, -1), LYo - T)]


def front_x(o, T=0.0):
    """world-x span (Blender) of an opening on the front (N) wall."""
    return LX - o["x"] - o["w"], LX - o["x"]


def doorway(name, x0, x1, z, y_out, y_in):
    """a 4 x 7 probe centred in x0..x1 (Blender x), from y_out (outside, larger Blender y) to y_in, at floor z."""
    xc = (x0 + x1) / 2
    DOORWAYS.append(dict(name=name, probe_min=[round(xc - 2.0, 3), round(z + 0.1, 3), round(-y_out, 3)],
                         probe_max=[round(xc + 2.0, 3), round(z + 7.1, 3), round(-y_in, 3)]))


def path_probe(name, x0, x1, y0, y1, z=0.0):
    """a clear-walk probe (axis aligned, Blender rect x0..x1, y0..y1), 7 tall."""
    DOORWAYS.append(dict(name=name, probe_min=[round(x0, 3), round(z + 0.1, 3), round(-y1, 3)],
                         probe_max=[round(x1, 3), round(z + 7.1, 3), round(-y0, 3)]))


def swing_door(name, frame, x0, w, h, arch, y, seed, hinge, open_deg, start_open):
    D = hm.Asset(NAME + "_" + name, seed=seed)
    D.push(frame)
    kit.door_leaf(D, x0, w, 0.0, h, arch=arch, y=y, seed=seed, open_deg=0.0, hinge=hinge)
    hinge_w = D.T(((x0 if hinge == "left" else x0 + w), y, 0.0))
    D.pop()
    sgn = 1 if hinge == "left" else -1
    DOORS.append(dict(name=name, asset=D, hinge=hinge_w, h=h, open_yaw=sgn * open_deg, start_open=start_open))


def stone_shell(A, T, H, ops, inner="stone", seed=100, goth=GOTH, glow=None, ends=(True, False), course=(0.8, 1.65),
                stone_len=(1.0, 3.3), base_plinth=True, z0=0.0):
    """four coursed-stone walls with their openings; windows (kit.window) in every non-door opening."""
    for i, (nm, p0, d, L) in enumerate(side_walls(LX, LY, T)):
        wops = ops.get(nm, [])
        A.push(M((0, 0, z0)) @ wall_xf(p0, d))
        kit.stone_wall(A, L, H, T, wops, inner=inner, seed=seed + i, ends=ends, course=course, stone_len=stone_len,
                       base_plinth=base_plinth, **goth)
        for o in wops:
            if o.get("door") or o.get("empty"):
                continue
            kit.window(A, o, T, seed=seed + 10 + i * 7 + int(o["x"]), depth_in=T * 0.55, glow=o.get("glow", 0.0))
            if o.get("glow", 0.0) > 0:            # a dim warm light just inside the lit window (Roblox)
                A.light((o["x"] + o["w"] / 2, T + 1.2, o["z"] + o["h"] * 0.45), colour=(1.0, 0.6, 0.3), power=0,
                        roblox_range=10, brightness=0.6, kind="win")
        A.pop()


def footing(A, T, seed=1):
    """the stone footing under the walls, down past the lowest ground under the footprint (layout.json)."""
    rnd = random.Random(seed)
    for (cx, cy, sx, sy) in ((LX / 2, T / 2, LX + 0.6, T + 0.6), (LX / 2, LY - T / 2, LX + 0.6, T + 0.6),
                             (T / 2, LY / 2, T + 0.6, LY), (LX - T / 2, LY / 2, T + 0.6, LY)):
        A.box("StoneAtlas", (cx, cy, -FOOT / 2 - 0.02), (sx, sy, FOOT), bev=0.12, cell=12 + rnd.randrange(4), front_axis="y")


def plank_floor(A, T, x0=None, x1=None, y0=None, y1=None, seed=42, mat="Planks"):
    rnd = random.Random(seed)
    x0 = T if x0 is None else x0; x1 = LX - T if x1 is None else x1
    y0 = T if y0 is None else y0; y1 = LY - T if y1 is None else y1
    y = y0
    while y < y1 - 0.1:
        bw = min(1.25, y1 - y)
        x = x0 - rnd.uniform(0, 6)
        while x < x1:
            ln = rnd.uniform(7, 14)
            xa, xb = max(x0, x), min(x1, x + ln)
            if xb - xa > 0.4:
                A.box(mat, ((xa + xb) / 2, y + bw / 2, -0.15 + rnd.uniform(-0.015, 0.015)), (xb - xa - 0.04, bw - 0.05, 0.3),
                      bev=0.02, grain=(1, 0, 0), front_axis="z")
            x += ln
        y += bw


def flag_floor(A, T, seed=43):
    """worn stone flags (smithy): irregular slabs, dirt joints."""
    rnd = random.Random(seed)
    A.box("Dirt", (LX / 2, LY / 2, -0.4), (LX - 2 * T + 0.2, LY - 2 * T + 0.2, 0.6), front_axis="z")
    y = T + 0.05
    while y < LY - T - 0.3:
        rh = min(rnd.uniform(2.2, 3.4), LY - T - y)
        x = T + 0.05
        while x < LX - T - 0.3:
            rw = min(rnd.uniform(2.4, 4.2), LX - T - x)
            A.box("StoneAtlas", (x + rw / 2, y + rh / 2, -0.12 + rnd.uniform(-0.03, 0.03)), (rw - 0.14, rh - 0.14, 0.26),
                  rot=(0, 0, rnd.uniform(-0.02, 0.02)), bev=0.07, cell=rnd.randrange(12), front_axis="z")
            x += rw
        y += rh


def floor_collider(T):
    A_ = CUR[0]
    A_.collider((LX / 2, LY / 2, -0.5), (LX, LY, 1.0))


def roof_and_gables(A, T, eave, pitch, mat="SlateAtlas", seed=300, gable_window=True, glow=0.0, overhang=1.8,
                    trusses=True, chimney_at=None):
    tanp = math.tan(math.radians(pitch))
    A.push(M((0, 0, eave)))
    rz = kit.gable_roof(A, LX, LY, 0.0, pitch_deg=pitch, overhang=overhang, mat=mat, seed=seed, sag=0.7, expo=1.2,
                        sh_w=1.8, gable_ext=1.2)
    A.pop()
    for (xf, side) in ((M((0, LY, eave), rz=-math.pi / 2), 0), (M((LX, 0, eave), rz=math.pi / 2), 1)):
        wo = None
        if gable_window and LY >= 18:
            wo = dict(x=LY / 2 - 1.6, w=3.2, z=eave + 2.4, h=min(6.0, rz - 4.0), arch=True)
        A.push(xf @ M((0, 0, -eave)))
        kit.gable_stone(A, LY, eave, eave + rz, T=min(T, 2.4), window_o=wo, seed=seed + 1 + side, glow=glow if side else 0.0)
        A.pop()
    if trusses:
        n = max(2, int(LX / 8))
        for i in range(n):
            x = LX * (i + 0.5) / n
            A.box("Timber", (x, LY / 2, eave - 0.6), (1.1, LY - 2 * T + 0.8, 1.4), bev=0.1, grain=(0, 1, 0))
            A.box("Timber", (x, LY / 2, eave + (LY / 2 * tanp) / 2), (0.9, 0.9, LY / 2 * tanp - 1.0), bev=0.08, grain=(0, 0, 1))
    if chimney_at:
        xc, yc = chimney_at
        zr = eave + (min(yc, LY - yc)) * tanp
        kit.chimney(A, xc, yc, zr - 3.0, (eave + LY / 2 * tanp) - zr + 7.0, w=3.6, d=3.4, seed=seed + 9, pots=2)
    return rz


def grime_base(A, T, H):
    """rising damp and soot streaks on the outer faces (decals on all four walls)."""
    rnd = random.Random(7)
    for i, (nm, p0, d, L) in enumerate(side_walls(LX, LY, T)):
        A.push(wall_xf(p0, d))
        kit.decal(A, "GrimeBase", 0.0, L, 2.6 + rnd.uniform(0, 0.8), 0.25, y=-0.36)
        A.pop()


CUR = [None]


def put(A, fn, loc, rz=0.0, **kw):
    A.push(M(loc, rz=rz)); r = fn(A, **kw); A.pop()
    return r


# ------------------------------------------------------------------ props made for the village
def hanging_lantern(A, x, y, z_top, drop, power=200):
    """an iron lantern on a rod under a beam, with its light."""
    A.tube("Iron", [(x, y, z_top), (x, y, z_top - drop + 1.5)], 0.05, segs=4)
    A.lathe("Iron", [(0.05, 0.9), (0.5, 0.45), (0.55, 0.32)], segs=8, center=(x, y, z_top - drop + 0.1), cap_top=False)
    A.lathe("LampGlass", [(0.36, 0), (0.44, 0.5), (0.4, 0.95)], segs=8, center=(x, y, z_top - drop - 0.85))
    A.lathe("Iron", [(0.5, 0), (0.45, 0.15), (0.15, 0.22)], segs=8, center=(x, y, z_top - drop - 1.1))
    A.light((x, y, z_top - drop - 0.4), power=power, roblox_range=20, brightness=1.2)


def anvil(A, seed=1):
    """a horned anvil on an elm stump (origin = stump foot centre)."""
    rnd = random.Random(seed)
    A.lathe("Bark", [(1.15, 0), (1.05, 0.2), (0.98, 2.1), (1.0, 2.3)], segs=14, center=(0, 0, 0), cap_top=False)
    A.disc("Wood", (0, 0, 2.3), 1.0, segs=14)
    z = 2.3
    A.box("Iron", (0, 0, z + 0.35), (1.5, 0.95, 0.7), bev=0.08)                # foot
    A.box("Iron", (0, 0, z + 0.9), (0.9, 0.6, 0.5), bev=0.06)                   # waist
    A.box("Iron", (-0.2, 0, z + 1.4), (2.4, 0.95, 0.55), bev=0.07)              # face
    pts = [(1.0, 0, z + 1.45), (1.7, 0, z + 1.4), (2.3, 0, z + 1.3), (2.7, 0, z + 1.15)]
    A.tube("Iron", pts, 0.22, segs=8)                                           # horn
    A.box("Iron", (-1.55, 0, z + 1.5), (0.6, 0.8, 0.35), bev=0.05)              # heel
    # a hammer and tongs on the face
    A.box("Wood", (0.1, 0.15, z + 1.72), (1.6, 0.14, 0.14), rot=(0, 0, 0.3), bev=0.03)
    A.box("Iron", (-0.6, -0.08, z + 1.78), (0.24, 0.5, 0.26), rot=(0, 0, 0.3), bev=0.04)
    A.tube("Iron", [(0.6, -0.3, z + 1.7), (1.6, -0.55, z + 1.7), (2.2, -0.6, z + 1.72)], 0.05, segs=5)
    A.tube("Iron", [(0.6, -0.36, z + 1.7), (1.6, -0.75, z + 1.7), (2.2, -0.85, z + 1.72)], 0.05, segs=5)
    A.collider((0.2, 0, 1.9), (3.4, 2.2, 3.8))


def forge_hearth(A, w=9.0, d=5.0, seed=1):
    """the smith's forge against a wall (origin on the wall line, sticks out toward -Y): a stone bed 3 high with a
    glowing coal fire, a tapering stone hood up to the roof, a leather bellows on the side, a coal heap."""
    rnd = random.Random(seed)
    yc = -d / 2
    # bed: coursed stone sides, a firebrick top with a coal pit
    for (cx, cy, sx, sy) in ((0, yc, w, d),):
        for k, z in enumerate((0.0, 1.0, 2.0)):
            off = 0.2 if k % 2 else 0.0
            x = -w / 2 - off
            while x < w / 2 - 0.2:
                sl = min(rnd.uniform(1.2, 2.2), w / 2 - x)
                GS.rough_block(A, rnd, (x + sl / 2, -d + 0.35, z + 0.5), (sl - 0.08, 0.7, 0.94), cell=rnd.randrange(12), jag=0.06)
                x += sl
            for sx_ in (-1, 1):
                y = -d + 0.7
                while y < -0.2:
                    sl = min(rnd.uniform(1.1, 1.9), -0.1 - y)
                    GS.rough_block(A, rnd, (sx_ * (w / 2 - 0.35), y + sl / 2, z + 0.5), (0.7, sl - 0.08, 0.94), cell=rnd.randrange(12), jag=0.06)
                    y += sl
    A.box("Mortar", (0, yc, 1.45), (w - 1.2, d - 1.2, 2.9), bev=0.0)
    A.box("StoneAtlas", (0, yc, 3.05), (w + 0.3, d + 0.3, 0.3), bev=0.08, cell=14, front_axis="z")      # top slab
    # coal pit: a dark bowl of embers with flame tongues
    A.box("Soot", (0, yc, 3.22), (3.8, 2.6, 0.12), bev=0.05, front_axis="z")
    for i in range(46):
        x = rnd.uniform(-1.7, 1.7); y = yc + rnd.uniform(-1.1, 1.1)
        r = rnd.uniform(0.12, 0.28)
        hot = (x * x / 3.0 + (y - yc) ** 2 / 1.4) < 1.0
        A.box("Ember" if hot else "Soot", (x, y, 3.3 + rnd.uniform(0, 0.12)), (r * 2, r * 1.6, r), rot=(0, 0, rnd.uniform(0, 3)), bev=0.03)
    GS.flame_cards(A, rnd, 0.0, yc, 3.35, 5, w=(0.4, 0.8), hh=(0.6, 1.2), spread=0.9)
    A.light((0, yc, 4.2), colour=(1.0, 0.42, 0.12), power=900, radius=0.6, roblox_range=26, brightness=1.4, kind="int")
    A.light((0, -d - 1.0, 6.8), colour=(1.0, 0.5, 0.2), power=260, radius=0.8, roblox_range=0, brightness=0, kind="int")   # render-only: fire glow on the hood
    # hood: stone courses stepping in from 8.5 up to the roof, on two iron brackets
    for k in range(9):
        z = 8.2 + k * 1.3
        sx = w + 0.6 - k * 0.75; sy = d + 0.4 - k * 0.42
        A.box("StoneAtlas", (0, -sy / 2, z), (sx, sy, 1.28), bev=0.1, cell=rnd.randrange(12))
    A.box("Soot", (0, -d / 2 - 0.1, 7.9), (w + 0.5, d + 0.2, 0.3), bev=0.0, front_axis="z")     # soot under the hood
    for sx_ in (-1, 1):
        A.tube("Iron", [(sx_ * (w / 2 + 0.1), -0.2, 5.2), (sx_ * (w / 2 + 0.1), -d * 0.6, 6.9), (sx_ * (w / 2 + 0.1), -d - 0.1, 7.95)], 0.12, segs=6)
    # bellows on the right side, nozzle into the bed
    A.push(M((w / 2 + 1.8, yc, 2.2), rz=0.0))
    A.box("Wood", (0, 0, 0), (2.8, 1.6, 0.18), rot=(0, 0.12, 0), bev=0.04)
    A.box("Wood", (0, 0, -0.9), (2.8, 1.6, 0.18), bev=0.04)
    A.lathe("Cloth", [(0.78, -0.85), (0.95, -0.45), (0.9, -0.05)], segs=10, center=(0, 0, 0), rot=(0, math.pi / 2, 0), scale=(1.4, 0.95, 1.0) if False else None)
    A.tube("Iron", [(-1.4, 0, -0.45), (-2.1, 0, -0.6)], 0.14, segs=6)
    A.box("Wood", (1.9, 0, 0.1), (1.6, 0.25, 0.25), bev=0.04)
    A.box("Timber", (0, 0, -1.6), (2.4, 1.2, 1.2), bev=0.06)
    A.pop()
    A.collider((0, yc, 1.55), (w + 0.4, d + 0.4, 3.1))
    A.collider((w / 2 + 1.8, yc, 1.3), (3.0, 1.8, 2.6))


def quench_trough(A, L=5.0, seed=1):
    rnd = random.Random(seed)
    h, wd = 2.4, 1.9
    for sy in (-1, 1):
        A.box("DoorPlanks", (0, sy * (wd / 2 - 0.12), h / 2), (L, 0.24, h), bev=0.04, grain=(1, 0, 0))
    for sx in (-1, 1):
        A.box("DoorPlanks", (sx * (L / 2 - 0.12), 0, h / 2), (0.24, wd - 0.3, h), bev=0.04, grain=(0, 0, 1))
    A.box("Iron", (0, 0, h - 0.25), (L - 0.4, wd - 0.4, 0.04), bev=0.0, front_axis="z")       # dark still water
    for k in (0.4, h - 0.4):
        A.box("Iron", (0, -wd / 2 - 0.02, k), (L + 0.05, 0.06, 0.25), bev=0.02)
    A.collider((0, 0, h / 2), (L, wd, h))


def tool_rack(A, L=6.0, seed=1):
    """wall rack (origin on the wall, sticks out -Y): a timber rail with hammers, tongs, files and a few blades."""
    rnd = random.Random(seed)
    A.box("Timber", (0, -0.2, 6.2), (L, 0.4, 0.5), bev=0.05, grain=(1, 0, 0))
    A.box("Timber", (0, -0.2, 3.6), (L, 0.4, 0.4), bev=0.05, grain=(1, 0, 0))
    x = -L / 2 + 0.6
    while x < L / 2 - 0.4:
        kind = rnd.choice(("hammer", "tongs", "blade", "blade", "file"))
        if kind == "hammer":
            A.box("Wood", (x, -0.5, 5.2), (0.14, 0.14, 1.9), bev=0.03)
            A.box("Iron", (x, -0.5, 4.2), (0.7, 0.3, 0.32), bev=0.04)
        elif kind == "tongs":
            A.tube("Iron", [(x - 0.08, -0.5, 6.0), (x - 0.12, -0.5, 4.2), (x - 0.02, -0.5, 3.8)], 0.05, segs=5)
            A.tube("Iron", [(x + 0.08, -0.5, 6.0), (x + 0.12, -0.5, 4.2), (x + 0.02, -0.5, 3.8)], 0.05, segs=5)
        elif kind == "file":
            A.box("Iron", (x, -0.48, 5.0), (0.12, 0.06, 1.5), bev=0.01)
        else:                                       # an unhilted blade blank hanging point-down
            ln = rnd.uniform(2.4, 3.2)
            A.box("Iron", (x, -0.45, 6.0 - ln / 2), (0.32, 0.05, ln), bev=0.02)
            A.box("Iron", (x, -0.45, 6.05), (0.12, 0.08, 0.5), bev=0.02)
        x += rnd.uniform(0.55, 0.9)


def weapon_rack(A, seed=1):
    """free-standing rack of finished swords and an axe (origin = foot centre, faces -Y)."""
    rnd = random.Random(seed)
    for sx in (-1.6, 1.6):
        A.box("Timber", (sx, 0, 2.0), (0.35, 0.9, 4.0), bev=0.05, grain=(0, 0, 1))
    A.box("Timber", (0, 0, 0.25), (3.6, 1.0, 0.3), bev=0.05)
    A.box("Timber", (0, 0, 3.7), (3.6, 0.5, 0.3), bev=0.05)
    for i in range(4):
        x = -1.1 + i * 0.75
        A.box("Iron", (x, -0.15, 2.0), (0.28, 0.05, 2.9), bev=0.02)          # blade
        A.box("Iron", (x, -0.15, 3.55), (0.9, 0.14, 0.12), bev=0.02)         # guard
        A.box("Cloth", (x, -0.15, 3.95), (0.13, 0.13, 0.7), bev=0.02)        # leather grip
        A.lathe("Iron", [(0.12, 0), (0.15, 0.1), (0.1, 0.2)], segs=8, center=(x, -0.15, 4.3))
    A.collider((0, 0, 2.0), (3.8, 1.0, 4.0))


def grindstone(A, seed=1):
    A.box("Timber", (0, -0.9, 1.3), (0.3, 0.3, 2.6), bev=0.04); A.box("Timber", (0, 0.9, 1.3), (0.3, 0.3, 2.6), bev=0.04)
    A.box("Timber", (0, 0, 0.3), (2.8, 2.2, 0.3), bev=0.04)
    A.lathe("StoneAtlas", [(1.25, -0.22), (1.3, 0.0), (1.25, 0.22)], segs=20, center=(0, 0, 2.2), rot=(math.pi / 2, 0, 0))
    A.tube("Iron", [(0, -1.1, 2.2), (0, -1.5, 2.2), (0.5, -1.5, 2.2)], 0.06, segs=5)
    A.collider((0, 0, 1.5), (2.8, 2.4, 3.0))


def coal_heap(A, seed=1, r=1.8):
    rnd = random.Random(seed)
    for i in range(40):
        a = rnd.uniform(0, 6.28); d = rnd.uniform(0, r) ** 1.0
        s = rnd.uniform(0.2, 0.45)
        GS.rough_block(A, rnd, (math.cos(a) * d, math.sin(a) * d, max(0.1, (r - d) * 0.55) * rnd.uniform(0.6, 1.0)),
                       (s, s * 0.8, s * 0.6), mat="Soot", jag=0.2)


def workbench(A, L=6.0, seed=1):
    rnd = random.Random(seed)
    A.box("Wood", (0, 0, 3.0), (L, 2.2, 0.35), bev=0.06, grain=(1, 0, 0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            A.box("Timber", (sx * (L / 2 - 0.4), sy * 0.8, 1.4), (0.4, 0.4, 2.8), bev=0.05, grain=(0, 0, 1))
    A.box("Timber", (0, 0, 0.6), (L - 0.8, 0.3, 0.3), bev=0.04)
    for i in range(5):                          # horseshoes, nails, a vice
        A.lathe("Iron", [(0.35, 0), (0.35, 0.06)], segs=10, center=(-L / 2 + 0.9 + i * 0.6, rnd.uniform(-0.5, 0.5), 3.18), cap_top=True)
    A.box("Iron", (L / 2 - 0.7, -0.9, 3.4), (0.6, 0.5, 0.6), bev=0.05)
    A.collider((0, 0, 1.6), (L, 2.2, 3.2))


def shelf_unit(A, L=8.0, H=9.0, seed=1, jars=True, glow_every=5):
    """apothecary shelving against a wall (origin on the wall line, front toward -Y): planks, jars, bottles,
    bundles; one jar in glow_every holds a faint violet tincture (MagicGlow)."""
    rnd = random.Random(seed)
    D = 1.4; yc = -D / 2
    A.box("Planks", (0, -0.1, H / 2), (L, 0.2, H), bev=0.0, grain=(1, 0, 0))
    for x in (-L / 2, L / 2):
        A.box("Timber", (x, yc, H / 2), (0.4, D, H), bev=0.05, grain=(0, 0, 1))
    k = 0
    for z in (1.0, 3.2, 5.4, 7.6):
        A.box("Wood", (0, yc, z), (L, D, 0.22), bev=0.04, grain=(1, 0, 0))
        if not jars:
            continue
        x = -L / 2 + 0.6
        while x < L / 2 - 0.5:
            kind = rnd.random()
            r = rnd.uniform(0.22, 0.42); h = rnd.uniform(0.7, 1.4)
            if kind < 0.55:
                k += 1
                mat = "MagicGlow" if (k % glow_every == 0) else rnd.choice(("BottleGlass", "BottleGlass", "Ale"))
                A.lathe("BottleGlass" if mat == "MagicGlow" else mat,
                        [(r, 0), (r * 1.05, h * 0.7), (r * 0.6, h * 0.85), (r * 0.55, h)], segs=10, center=(x, yc + rnd.uniform(-0.2, 0.2), z + 0.1))
                if mat == "MagicGlow":
                    A.lathe("MagicGlow", [(r * 0.85, 0), (r * 0.9, h * 0.55)], segs=10, center=(x, yc, z + 0.14))
                A.lathe("Wood", [(r * 0.5, 0), (r * 0.5, 0.18)], segs=6, center=(x, yc, z + 0.1 + h))
            elif kind < 0.8:
                A.lathe("TerracottaAtlas", [(r * 1.2, 0), (r * 1.4, h * 0.5), (r * 0.8, h * 0.9), (r * 0.9, h)], segs=10,
                        center=(x, yc, z + 0.1))
            else:
                A.box("Cloth", (x, yc, z + 0.35), (r * 2.2, 0.8, 0.5), rot=(0, 0, rnd.uniform(-0.3, 0.3)), bev=0.08)
            x += r * 2.4 + rnd.uniform(0.1, 0.3)
    A.collider((0, yc, H / 2), (L, D, H))


def herb_bundles(A, L=10.0, z=11.0, seed=1):
    """a pole across the room with drying herb bundles hanging on twine."""
    rnd = random.Random(seed)
    A.box("Timber", (0, 0, z), (L, 0.3, 0.3), bev=0.04, grain=(1, 0, 0))
    x = -L / 2 + 0.6
    while x < L / 2 - 0.5:
        drop = rnd.uniform(0.5, 1.2)
        A.tube("Cloth", [(x, 0, z), (x, 0, z - drop)], 0.025, segs=4)
        A.lathe(rnd.choice(("Cloth", "Moss", "Moss")), [(0.08, 0), (0.32, -0.6), (0.36, -1.4), (0.1, -1.7)], segs=7,
                center=(x, 0, z - drop), cap_top=True)
        x += rnd.uniform(0.6, 1.0)


def cauldron(A, seed=1):
    rnd = random.Random(seed)
    A.lathe("Iron", [(0.7, 0.3), (1.25, 0.8), (1.45, 1.6), (1.35, 2.4), (1.4, 2.5)], segs=16, center=(0, 0, 0), cap_top=False)
    A.disc("MagicGlow", (0, 0, 2.2), 1.3, segs=16)
    for a in (0, 2.1, 4.2):
        A.box("Iron", (math.cos(a) * 0.9, math.sin(a) * 0.9, 0.3), (0.25, 0.25, 0.6), bev=0.04)
    A.light((0, 0, 3.2), colour=(0.62, 0.3, 1.0), power=60, radius=0.5, roblox_range=9, brightness=0.6, kind="int")
    A.collider((0, 0, 1.25), (2.9, 2.9, 2.5))


def gravestone(A, rnd, x, y, kind=0):
    h = rnd.uniform(2.2, 3.4); w = rnd.uniform(1.3, 1.9)
    tilt = (rnd.uniform(-0.12, 0.12), rnd.uniform(-0.18, 0.18))
    if kind == 0:
        GS.worn_block(A, rnd, (x, y, h / 2 - 0.4), (w, 0.45, h), yaw=rnd.uniform(-0.15, 0.15), tilt=tilt, round_=0.35, cell=rnd.randrange(12))
    else:                                            # a cross
        GS.worn_block(A, rnd, (x, y, h / 2 - 0.4), (0.5, 0.42, h + 0.6), yaw=rnd.uniform(-0.1, 0.1), tilt=tilt, round_=0.15, cell=rnd.randrange(12))
        GS.worn_block(A, rnd, (x, y, h * 0.75 - 0.4), (1.7, 0.4, 0.45), yaw=rnd.uniform(-0.1, 0.1), tilt=tilt, round_=0.15, cell=rnd.randrange(12))
    GS.moss_tuft(A, rnd, x + rnd.uniform(-0.6, 0.6), y - 0.4, 0.0, rnd.uniform(0.3, 0.6))
    A.collider((x, y, h / 2), (w + 0.2, 0.8, h + 0.4))


# ------------------------------------------------------------------ buildings
def smithy(A):
    """Smithy: 36 x 28 outside, 2.5 thick coursed walls, one tall room (walls 13) open to the slate roof.  The front
    (onto the square) is a wide open forge arch 10 x 11 - smiths work with the doors back - plus a lancet each side.
    Inside: the forge and hood on the back wall with the chimney through the roof, anvil in the light of the fire,
    quench trough, grindstone, workbench, tool racks, a weapon rack, coal heap, barrels."""
    T, H, PITCH = 2.5, 13.0, 50.0
    L_SN = LX - T
    arch = dict(x=(L_SN - 10.0) / 2, w=10.0, z=0.0, h=11.0, arch=True, door=True, threshold=True)
    win = lambda x, g=0.0: dict(x=x, w=3.2, z=3.6, h=6.8, arch=True, sill=True, glow=g)
    ops = {"N": [win(4.0, 0.7), arch, win(L_SN - 7.2, 0.6)],
           "S": [win(5.0), win(L_SN - 8.2)],
           "E": [win(6.5, 0.6), win(LY - T - 10.0, 0.5)],
           "W": [win((LY - T) / 2 - 1.6)]}
    stone_shell(A, T, H, ops, inner="stone", seed=500, goth=GOTH)
    footing(A, T, seed=501)
    flag_floor(A, T)
    A.collider((LX / 2, LY / 2, -0.5), (LX, LY, 1.0))
    rz = roof_and_gables(A, T, H, PITCH, mat="SlateAtlas", seed=510, glow=0.0, chimney_at=(LX / 2, T + 2.2))
    for k, bx in enumerate((LX * 0.25, LX * 0.75)):        # stepped buttresses on the back wall
        A.push(wall_xf((0, 0), (1, 0)))
        kit.buttress(A, bx, H, d=2.8, w=2.4, seed=520 + k)
        A.pop()
    ax0, ax1 = front_x(arch)
    doorway("Forge arch (front, onto the square)", ax0, ax1, 0.0, LY + 2.0, LY - T - 2.0)
    # inside: forge on the back (S) wall, centred, sticking into the room toward +Y
    put(A, forge_hearth, (LX / 2, T, 0.0), rz=math.pi, w=9.0, d=5.0)
    put(A, anvil, (LX / 2 + 1.0, T + 10.0, 0.0), rz=0.25)
    put(A, quench_trough, (LX / 2 - 8.5, T + 8.0, 0.0), rz=math.pi / 2, L=5.0)
    put(A, grindstone, (LX - T - 3.0, T + 12.5, 0.0), rz=0.0)
    put(A, workbench, (T + 1.4, LY / 2 + 3.0, 0.0), rz=math.pi / 2, L=7.0)
    put(A, tool_rack, (T + 0.05, LY / 2 + 3.0, 0.0), rz=math.pi / 2, L=7.0)
    put(A, tool_rack, (LX - T - 0.05, T + 5.0, 0.0), rz=-math.pi / 2, L=6.0, seed=3)
    put(A, weapon_rack, (LX - T - 1.0, LY - T - 5.5, 0.0), rz=-math.pi / 2)
    put(A, coal_heap, (LX / 2 - 7.2, T + 2.4, 0.0), r=1.9)
    for (x, y, s) in ((T + 2.0, T + 2.0, 1), (T + 2.2, T + 4.8, 2), (LX - T - 2.0, LY - T - 1.8, 3)):
        put(A, props.barrel, (x, y, 0.0), seed=530 + s, r=1.15, h=2.9)
        A.collider((x, y, 1.45), (2.4, 2.4, 2.9))
    props.crate(A, 2.4, 540, LX - T - 1.6, T + 1.8, 0.0, 0.2); A.collider((LX - T - 1.6, T + 1.8, 1.2), (2.6, 2.6, 2.4), 0.2)
    for (x, y) in ((T + 0.1, LY - T - 7.0), (LX - T - 0.1, LY - T - 10.0)):
        put(A, props.wall_sconce, (x, y, 8.0), rz=(math.pi / 2 if x < LX / 2 else -math.pi / 2))
    A.light((LX / 2 - 2.0, LY - 1.0, 5.0), colour=(1.0, 0.5, 0.2), power=800, radius=1.0, roblox_range=16, brightness=0.6, kind="spill")
    for k, xx in enumerate((ax0 - 1.6, ax1 + 1.6)):              # iron lanterns either side of the arch
        A.push(M((xx, LY, 0.0), rz=math.pi)); GS.lantern_bracket(A, seed=560 + k, mount=8.5); A.pop()
        A.light((xx, LY + 1.0, 7.6), colour=(1.0, 0.58, 0.28), power=150, radius=0.3, roblox_range=12, brightness=0.8, kind="spill")
    hanging_lantern(A, LX * 0.3, LY * 0.62, H - 0.6, 6.0)
    hanging_lantern(A, LX * 0.72, LY * 0.62, H - 0.6, 6.0)
    # clear-walk probes: arch -> anvil, and round the anvil to the forge
    path_probe("Arch to anvil (walk line inside)", LX / 2 - 3.0, LX / 2 + 1.0, T + 12.4, LY - T - 0.5)
    path_probe("Between trough and anvil, up to the forge", LX / 2 - 5.6, LX / 2 - 2.0, T + 5.2, T + 14.0)
    # exterior: a hanging iron sign (horseshoe on an anvil silhouette), a bench, iron offcuts by the arch
    sx, sy = LX - arch["x"] + 1.4, LY
    A.box("Iron", (sx, sy + 1.8, 12.0), (0.22, 3.8, 0.22), bev=0.03, grain=(0, 1, 0))
    A.tube("Iron", [(sx, sy + 0.2, 10.4), (sx, sy + 1.4, 11.4), (sx, sy + 2.6, 11.95)], 0.07, segs=6)
    A.box("Iron", (sx, sy + 2.4, 10.6), (0.12, 1.9, 1.0), bev=0.04)
    A.lathe("Iron", [(0.55, 0), (0.55, 0.1)], segs=14, center=(sx, sy + 2.4, 9.6), rot=(0, math.pi / 2, 0), cap_top=False, cap_bot=False)
    SHOTS.update({
        "ext": ((LX + 24, LY + 34, 5.5), (LX / 2, LY / 2 + 2, 9.0), 22),
        "int_forge": ((LX / 2 + 4.0, LY - 6.0, 6.0), (LX / 2, T + 2.0, 4.5), 20),
    })
    return dict(eave=H, ridge=round(H + rz, 2), inside=[LX - 2 * T, LY - 2 * T])


BUILDERS = {"Smithy": smithy}


# ------------------------------------------------------------------ export + renders
def main():
    hm.reset()
    t0 = time.time()
    A = hm.Asset(NAME, seed=7)
    CUR[0] = A
    info = BUILDERS[NAME](A)
    coll = bpy.data.collections.new(NAME); bpy.context.scene.collection.children.link(coll)
    root, objs = A.finish(coll)
    mats, tot = A.report()
    parts = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}
    doors = []
    for d in DOORS:
        droot, dobjs = d["asset"].finish(coll)
        hm.export_fbx(droot, os.path.join(OUT, droot.name + ".fbx"))
        meshes = {}
        for o in dobjs:
            vs = [o.matrix_world @ v.co for v in o.data.vertices]
            lo = Vector([min(v[k] for v in vs) for k in range(3)]); hi = Vector([max(v[k] for v in vs) for k in range(3)])
            c = (lo + hi) / 2; hv = d["hinge"] - c
            meshes[o.name] = dict(center=[round(c.x, 3), round(c.z, 3), round(-c.y, 3)],
                                  hinge_from_center=[round(hv.x, 3), round(hv.z, 3), round(-hv.y, 3)])
        hw = d["hinge"]
        doors.append(dict(name=d["name"], fbx=droot.name + ".fbx", hinge=[round(hw.x, 3), round(hw.z, 3), round(-hw.y, 3)],
                          height=d["h"], open_yaw_deg=d["open_yaw"], start_open=d["start_open"], meshes=meshes,
                          tris=d["asset"].report()[1]))
        if d["start_open"]:
            pv = Matrix.Translation(hw) @ Matrix.Rotation(math.radians(d["open_yaw"]), 4, "Z") @ Matrix.Translation(-hw)
            droot.matrix_world = pv @ droot.matrix_world
    bad = {k: v for k, v in parts.items() if v > hm.TRI_LIMIT}
    if bad:
        raise SystemExit(f"VALIDATION FAILED: MeshParts over {hm.TRI_LIMIT}: {bad}")
    lights = hm.roblox_lights(root)
    for L in lights:                     # Roblox brightness tuned down like the tavern (Atlas v35); render power untouched
        k = L.get("kind", "int")
        if "brightness" in L:
            L["brightness"] = round(L["brightness"] * ROBLOX_LIGHT.get(k, 0.35), 3)
    lights = [L for L in lights if L.get("brightness", 1) > 0 and L.get("range", 1) > 0]
    meta = dict(building=NAME, tris_total=tot, tris_by_material=mats, meshparts=parts, footprint_studs=[LX, LY],
                colliders=hm.roblox_colliders(root), lights=lights, doors=doors, doorways=DOORWAYS, info=info,
                doors_note="Each swing door is its own FBX, modelled CLOSED in this building's frame. Import as a Model tagged "
                           "'SwingDoor' with OpenYaw, StartOpen and HingeOffset on its DoorPlanks MeshPart (as the tavern).",
                placement=LAYOUT, frame="Roblox-local: origin = SW outside corner at floor level, +X along the front, +Y up, "
                                        "+Z to the back; the front faces -Z. World = CFrame.new(origin) * CFrame.Angles(0, rad(yaw_deg), 0) * local.")
    json.dump(meta, open(os.path.join(OUT, NAME + ".json"), "w"), indent=1)
    hm.export_fbx(root, os.path.join(OUT, NAME + ".fbx"))
    hm.save_blend(os.path.join(OUT, NAME + ".blend"))
    print(f"VILLAGE {NAME}: {tot} tris, {len(objs)} MeshParts (max {max(parts.values())}), {len(meta['colliders'])} colliders, "
          f"{len(lights)} lights, {len(doors)} doors, {len(DOORWAYS)} probes, built in {round(time.time() - t0, 1)} s")
    if "norender" not in ARGS:
        renders(root)


def violet_night():
    """the DF3 lighting target (Chandler 2026-12-16/17, Atlas's LightingConfig): saturated violet night, violet
    shadows (never black), the blood-red moon as the key, rose-red rim on lit stone, violet mist, few warm lights."""
    NR.setup(samples=int(os.environ.get("VIL_SAMPLES", "128")), res=(1600, 1000), moon_strength=2.0, sky_strength=0.22,
             grade_rgb=(0.8, 0.28, 1.35), exposure=0.6)
    moon = bpy.data.objects["Moon"]; moon.data.color = (1.0, 0.55, 0.62)
    # violet skylight fill so shadows read violet, not black
    w = bpy.context.scene.world; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    fill = bpy.data.lights.new("VioletFill", "SUN"); fill.energy = 0.35; fill.color = (0.55, 0.38, 1.0); fill.angle = math.radians(40)
    fo = bpy.data.objects.new("VioletFill", fill); bpy.context.scene.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(20), 0, math.radians(120))
    return moon


def red_moon_disc(cam, right, up):
    o = NR.moon_in_view(cam, right=right, up=up, size_deg=4.2)
    m = o.data.materials[0]
    em = next(n for n in m.node_tree.nodes if n.type == "EMISSION")
    ramp = next(n for n in m.node_tree.nodes if n.type == "VALTORGB")
    ramp.color_ramp.elements[0].color = (0.32, 0.02, 0.02, 1); ramp.color_ramp.elements[1].color = (0.85, 0.08, 0.05, 1)
    em.inputs["Strength"].default_value = 0.9
    return o


def renders(root):
    moon = violet_night()
    NR.street(kit.cobble_tile, -300, 300, -300, 300, cobble_rects=[(LX / 2 - 24.0, LY + 0.5, 3, 2)], seed=410)
    NR.wet(mat_names=("Dirt",), cover=0.3)
    NR.hills()
    NR.no_card_shadows()
    mist = NR.haze((-300, -300, -1), (300, 300, 60), density=0.0008, colour=(0.5, 0.32, 0.85), anisotropy=0.3, name="Mist")
    NR.add_asset_lights(root, scale=3.0, kinds=("int", "spill"))
    for name, (loc, tgt, lens) in SHOTS.items():
        ext = not name.startswith("int")
        for o in [o for o in bpy.data.objects if o.name.startswith("MoonDisc")]:
            bpy.data.objects.remove(o)
        moon.rotation_euler = (math.radians(90 - 30), 0, math.radians(160 if ext else -40))
        mist.hide_render = not ext
        bpy.context.scene.view_settings.exposure = float(os.environ.get("VIL_EXP_EXT", "0.55")) if ext else float(os.environ.get("VIL_EXP_INT", "2.0"))
        cam = NR.camera(loc, tgt, lens=lens)
        if ext:
            red_moon_disc(cam, right=-0.62, up=0.62)
        NR.render(os.path.join(REN, f"{NAME}_{name}.png"))


main()
