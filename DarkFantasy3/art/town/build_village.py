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
hm.EMIT["WindowGlow"] = 1.3          # render-only: lit leaded windows a touch hotter
hm.EMIT["LampGlass"] = 0.7          # render-only: keeps lantern glass orange, not blown white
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
    A.light((x, y, z_top - drop - 1.45), power=power, roblox_range=20, brightness=1.2)      # just under the glass (inside it the light is trapped)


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
        drop = rnd.uniform(0.3, 0.8)
        A.tube("Cloth", [(x, 0, z), (x, 0, z - drop)], 0.025, segs=4)
        k = rnd.uniform(0.75, 1.1)
        A.lathe("Bark" if rnd.random() < 0.35 else "Moss", [(0.05, 0), (0.15 * k, -0.25), (0.2 * k, -0.6 * k), (0.17 * k, -0.85 * k), (0.06, -1.0 * k)],
                segs=9, center=(x, 0, z - drop), rot=(rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08), rnd.uniform(0, 3)), cap_top=True)
        A.tube("Cloth", [(x - 0.12, 0, z - drop - 0.05), (x + 0.12, 0, z - drop - 0.05)], 0.04, segs=4)
        x += rnd.uniform(0.45, 0.8)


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


def ext_shot(H, d=None, lens=22):
    d = d or max(LX, LY) * 0.75 + 6
    SHOTS["ext"] = ((LX + d * 0.75, LY + d, 5.5), (LX / 2, LY / 2 + 1.5, H * 0.55), lens)


def shop_counter(A, L=12.0, seed=1):
    """a panelled oak shop counter (origin centre foot, customer side toward +Y), with the apothecary's things on it:
    brass scales, a mortar and pestle, stoppered bottles, a ledger and two candles."""
    rnd = random.Random(seed)
    h, dep = 3.6, 2.0
    A.box("DoorPlanks", (0, 0, h / 2 - 0.1), (L, dep - 0.3, h - 0.2), bev=0.05, grain=(0, 0, 1))
    A.box("Wood", (0, 0, h - 0.1), (L + 0.4, dep + 0.2, 0.28), bev=0.07, grain=(1, 0, 0))
    for x in [(-L / 2 + 0.2) + i * (L - 0.4) / 4 for i in range(5)]:
        A.box("Timber", (x, dep / 2 - 0.1, h / 2 - 0.1), (0.4, 0.25, h - 0.3), bev=0.05, grain=(0, 0, 1))
    A.box("Timber", (0, dep / 2 - 0.1, 0.25), (L, 0.3, 0.5), bev=0.05, grain=(1, 0, 0))
    z = h + 0.04
    # scales
    A.lathe("Iron", [(0.4, 0), (0.15, 0.15), (0.08, 0.2), (0.06, 1.7)], segs=10, center=(-L / 2 + 1.6, 0.1, z))
    A.box("Iron", (-L / 2 + 1.6, 0.1, z + 1.75), (1.8, 0.08, 0.08), bev=0.02)
    for sx in (-1, 1):
        A.tube("Iron", [(-L / 2 + 1.6 + sx * 0.85, 0.1, z + 1.75), (-L / 2 + 1.6 + sx * 0.85, 0.1, z + 0.85)], 0.02, segs=4)
        A.lathe("Gold", [(0.0, 0), (0.38, 0.06), (0.42, 0.16)], segs=12, center=(-L / 2 + 1.6 + sx * 0.85, 0.1, z + 0.72), cap_top=False)
    # mortar + pestle
    A.lathe("StoneAtlas", [(0.35, 0), (0.45, 0.1), (0.48, 0.5), (0.38, 0.55)], segs=12, center=(-1.0, -0.2, z), cap_top=False)
    A.tube("Wood", [(-1.0, -0.2, z + 0.25), (-0.8, -0.05, z + 1.1)], 0.07, segs=6)
    # ledger
    A.box("Cloth", (1.2, 0.0, z + 0.08), (1.4, 1.0, 0.16), rot=(0, 0, 0.12), bev=0.03)
    A.box("Plaster", (1.2, 0.0, z + 0.17), (1.3, 0.9, 0.03), rot=(0, 0, 0.12), bev=0.0)
    for i in range(5):
        x = 2.4 + i * 0.55; r = rnd.uniform(0.15, 0.24); hh = rnd.uniform(0.5, 0.9)
        mat = "MagicGlow" if i == 2 else "BottleGlass"
        A.lathe("BottleGlass", [(r, 0), (r, hh * 0.7), (r * 0.45, hh * 0.85), (r * 0.4, hh)], segs=10, center=(x, -0.3, z))
        if mat == "MagicGlow":
            A.lathe("MagicGlow", [(r * 0.85, 0), (r * 0.85, hh * 0.5)], segs=10, center=(x, -0.3, z + 0.03))
        A.lathe("Wood", [(r * 0.42, 0), (r * 0.42, 0.14)], segs=6, center=(x, -0.3, z + hh))
    props.candle(A, -L / 2 + 3.2, -0.4, z, rnd, power=55)
    props.candle(A, L / 2 - 0.8, -0.3, z, rnd, power=55)
    A.collider((0, 0, h / 2), (L + 0.4, dep + 0.2, h))


def upper_timber(A, z0, H2, T2, ops, seed):
    """a timber-framed upper storey on the stone ground storey, windows in its openings."""
    for i, (nm, p0, d, L) in enumerate(side_walls(LX, LY, T2)):
        wops = ops.get(nm, [])
        A.push(M((0, 0, z0)) @ wall_xf(p0, d))
        kit.timber_storey(A, L, H2, T=T2, openings=wops, seed=seed + i)
        for o in wops:
            kit.window(A, o, T2, seed=seed + 20 + i * 7 + int(o["x"]), depth_in=T2 * 0.55, glow=o.get("glow", 0.0))
        A.pop()


def ceiling(A, T, z, step=4.0):
    A.box("Planks", (LX / 2, LY / 2, z + 0.2), (LX - 2 * T + 0.2, LY - 2 * T + 0.2, 0.4), bev=0.0, grain=(1, 0, 0), front_axis="z")
    x = T + step / 2
    while x < LX - T:
        A.box("Timber", (x, LY / 2, z - 0.4), (0.9, LY - 2 * T + 0.2, 1.1), bev=0.08, grain=(0, 1, 0))
        x += step


def hanging_sign(A, sx, sy, z, seed=1, glow_bottle=False):
    """an iron bracket off the front wall with a hanging plank board (bottle silhouette for the apothecary)."""
    A.box("Iron", (sx, sy + 1.6, z + 1.4), (0.18, 3.4, 0.18), bev=0.03, grain=(0, 1, 0))
    A.tube("Iron", [(sx, sy + 0.2, z - 0.2), (sx, sy + 1.4, z + 0.8), (sx, sy + 2.6, z + 1.35)], 0.06, segs=6)
    for yy in (sy + 1.2, sy + 2.9):
        A.tube("Iron", [(sx, yy, z + 1.35), (sx, yy, z + 0.6)], 0.03, segs=4)
    A.box("DoorPlanks", (sx, sy + 2.05, z - 0.3), (0.2, 2.4, 1.8), bev=0.05, grain=(0, 1, 0))
    if glow_bottle:
        for s in (-1, 1):
            A.lathe("BottleGlass", [(0.38, 0), (0.42, 0.5), (0.18, 0.75), (0.14, 1.0)], segs=10, center=(sx + s * 0.16, sy + 2.05, z - 0.95), rot=(0, 0, 0))
            A.lathe("MagicGlow", [(0.33, 0), (0.36, 0.35)], segs=10, center=(sx + s * 0.16, sy + 2.05, z - 0.9))


def apothecary(A):
    """Apothecary: 32 x 26, a stone shop storey (10) under a timber-framed upper storey (7), terracotta roof.  Enterable:
    an iron-strapped front door that starts open (outward, like the tavern's), a counter across the shop with scales,
    mortar and pestle and bottles, floor-to-ceiling shelving of jars on the back and side walls, herbs drying from a
    pole, a cauldron with a violet tincture in the corner."""
    T, H1, H2, T2, PITCH = 2.0, 10.0, 7.0, 1.2, 52.0
    L = LX - T
    door = dict(x=(L - 4.6) / 2, w=4.6, z=0.0, h=8.2, arch=True, door=True, threshold=True)
    win = lambda x, g=0.0, w=3.6: dict(x=x, w=w, z=2.6, h=5.4, arch=True, sill=True, glow=g)
    ops = {"N": [win(3.4, 1.0, 4.4), door, win(L - 3.4 - 4.4, 1.0, 4.4)],
           "S": [win(6.0), win(L - 9.6)],
           "E": [win((LY - T) / 2 - 1.8, 0.5)],
           "W": [win((LY - T) / 2 - 1.8)]}
    stone_shell(A, T, H1, ops, inner="plaster", seed=600, goth=dict(plinth=True, strings=(), cornice=True))
    sq = lambda x, g=0.0: dict(x=x, w=3.0, z=1.9, h=3.4, arch=False, sill=True, glow=g)
    L2 = LX - T2
    upper_timber(A, H1, H2, T2, {"N": [sq(4.0, 0.55), sq(L2 / 2 - 1.5), sq(L2 - 7.0, 0.5)],
                                 "S": [sq(5.0), sq(L2 - 8.0)], "E": [sq((LY - T2) / 2 - 1.5)], "W": [sq((LY - T2) / 2 - 1.5, 0.4)]}, 640)
    footing(A, T, seed=601)
    plank_floor(A, T, seed=602)
    A.collider((LX / 2, LY / 2, -0.5), (LX, LY, 1.0))
    ceiling(A, T, H1)
    rz = roof_and_gables(A, T2, H1 + H2, PITCH, mat="TerracottaAtlas", seed=610, gable_window=True, glow=0.35, trusses=False,
                         chimney_at=(LX * 0.78, T + 1.9))
    dx0, dx1 = front_x(door)
    swing_door("FrontDoor", wall_xf((LX, LY), (-1, 0)), door["x"], door["w"], door["h"], True, T * 0.55, 621, "left", -78.0, True)
    doorway("Front door (onto the square)", dx0, dx1, 0.0, LY + 2.0, LY - T - 2.0)
    # inside: counter across the shop, shelves behind and on the sides
    cy = T + 7.5
    put(A, shop_counter, (LX / 2 + 2.0, cy, 0.0), L=12.0, seed=630)
    put(A, shelf_unit, (LX / 2 - 6.0, T, 0.0), rz=math.pi, L=8.0, H=9.0, seed=631)
    put(A, shelf_unit, (LX / 2 + 6.0, T, 0.0), rz=math.pi, L=8.0, H=9.0, seed=632)
    put(A, shelf_unit, (T, LY / 2 + 1.0, 0.0), rz=math.pi / 2, L=7.0, H=9.0, seed=633)
    put(A, shelf_unit, (LX - T, LY / 2 + 5.5, 0.0), rz=-math.pi / 2, L=5.0, H=9.0, seed=634)
    put(A, herb_bundles, (LX / 2 + 2.0, cy - 1.6, 0.0), L=12.0, z=9.0, seed=635)          # over the counter
    put(A, herb_bundles, (T + 1.6, LY / 2 + 1.0, 0.0), rz=math.pi / 2, L=8.0, z=9.0, seed=636)
    put(A, cauldron, (T + 3.0, LY - T - 3.2, 0.0), seed=637)
    for (x, y, s) in ((LX - T - 1.8, LY - T - 1.8, 1), (LX - T - 1.8, LY - T - 4.4, 2)):
        put(A, props.barrel, (x, y, 0.0), seed=640 + s, r=1.05, h=2.7)
        A.collider((x, y, 1.35), (2.2, 2.2, 2.7))
    props.crate(A, 2.2, 645, LX - T - 1.6, T + 1.6, 0.0, 0.15); A.collider((LX - T - 1.6, T + 1.6, 1.1), (2.4, 2.4, 2.2), 0.15)
    hanging_lantern(A, LX * 0.32, LY * 0.6, H1 - 0.2, 3.0, power=150)
    hanging_lantern(A, LX * 0.7, cy + 1.0, H1 - 0.2, 3.0, power=150)
    A.light((LX / 2, LY - 1.0, 4.5), colour=(1.0, 0.55, 0.25), power=800, radius=0.8, roblox_range=14, brightness=0.6, kind="spill")
    A.push(M((dx1 + 1.4, LY, 0.0), rz=math.pi)); GS.lantern_bracket(A, seed=650, mount=7.8); A.pop()
    A.light((dx1 + 1.4, LY + 1.0, 7.0), colour=(1.0, 0.58, 0.28), power=260, radius=0.3, roblox_range=12, brightness=0.8, kind="spill")
    hanging_sign(A, dx0 - 1.6, LY, 9.0, glow_bottle=True)
    path_probe("Door to the counter (shop floor)", LX / 2 - 2.0, LX / 2 + 2.0, cy + 1.4, LY - T - 0.5)
    path_probe("Round the counter's west end to the shelves", LX / 2 - 8.0, LX / 2 - 4.2, T + 1.6, cy + 3.0)
    ext_shot(H1 + H2)
    SHOTS["int_counter"] = ((LX / 2 - 2.0, LY - T - 1.2, 5.6), (LX / 2 + 1.0, T + 2.0, 4.0), 18)
    return dict(eave=H1 + H2, ridge=round(H1 + H2 + rz, 2), inside=[LX - 2 * T, LY - 2 * T])


HOUSE_V = {"House1": dict(seed=700, upper="timber", roof="SlateAtlas", door_x=0.3, glow=(0.9, 0.0, 0.5)),
           "House2": dict(seed=720, upper="stone", roof="TerracottaAtlas", door_x=0.62, glow=(0.0, 0.9, 0.0)),
           "House3": dict(seed=740, upper="stone", roof="SlateAtlas", door_x=0.4, glow=(0.9, 0.0, 0.0)),
           "House4": dict(seed=760, upper="timber", roof="TerracottaAtlas", door_x=0.55, glow=(0.0, 0.9, 0.45))}


def house(A):
    """A village house (exterior; the door is shut): coursed stone ground storey, a timber-framed or stone upper storey,
    slate or terracotta roof, chimney, lit or dark windows, a bench / barrel / wood by the door."""
    V = HOUSE_V[NAME]; s = V["seed"]; rnd = random.Random(s)
    T, H1, H2, T2, PITCH = 2.0, 9.0, 7.0, 1.2, 50.0 + rnd.uniform(-2, 4)
    L = LX - T
    dw = 4.2
    door = dict(x=L * V["door_x"] - dw / 2, w=dw, z=0.0, h=7.6, arch=True, door=True, threshold=True)
    g = V["glow"]
    win = lambda x, gl=0.0: dict(x=x, w=3.0, z=2.8, h=4.6, arch=True, sill=True, glow=gl)
    cand = [x / 2.0 for x in range(5, int((L - 5.6) * 2) + 1)]
    free = [x for x in cand if x + 3.0 + 1.6 < door["x"] or x - 1.6 > door["x"] + dw]
    others = sorted({min(free), max(free)})
    assert len(others) == 2 and others[1] - others[0] > 5.0, others
    ops = {"N": [door] + [win(x, max(g[k], 0.9)) for k, x in enumerate(others)], "S": [win(L / 2 - 1.5)],
           "E": [win((LY - T) / 2 - 1.5)], "W": [win((LY - T) / 2 - 1.5, g[2] * 0.6)]}
    if V["upper"] == "stone":
        upw = lambda x, gl=0.0: dict(x=x, w=2.8, z=H1 + 1.4, h=4.2, arch=True, sill=True, glow=gl)
        ops["N"] = ops["N"] + [upw(3.2, g[1]), upw(L - 6.0, g[0] * 0.8)]
        ops["S"] = ops["S"] + [upw(L / 2 - 1.4)]
        stone_shell(A, T, H1 + H2, ops, inner=None, seed=s, goth=dict(plinth=True, strings=(H1,), cornice=True))
        Tr = T
    else:
        stone_shell(A, T, H1, ops, inner=None, seed=s, goth=dict(plinth=True, strings=(), cornice=True))
        sq = lambda x, gl=0.0: dict(x=x, w=2.8, z=1.8, h=3.2, arch=False, sill=True, glow=gl)
        L2 = LX - T2
        upper_timber(A, H1, H2, T2, {"N": [sq(3.2, g[1]), sq(L2 - 6.0, g[0] * 0.8)], "S": [sq(L2 / 2 - 1.4)],
                                     "E": [sq((LY - T2) / 2 - 1.4)], "W": [sq((LY - T2) / 2 - 1.4)]}, s + 30)
        Tr = T2
    footing(A, T, seed=s + 1)
    A.box("Dirt", (LX / 2, LY / 2, -0.3), (LX - 2 * T + 0.2, LY - 2 * T + 0.2, 0.6), front_axis="z")
    rz = roof_and_gables(A, Tr, H1 + H2, PITCH, mat=V["roof"], seed=s + 10, gable_window=True, glow=0.3 if g[0] else 0.0,
                         trusses=False, chimney_at=(LX * (0.22 if V["door_x"] > 0.5 else 0.78), LY - T - 1.9))
    # the shut door (in the main mesh) + its collider
    A.push(wall_xf((LX, LY), (-1, 0)))
    kit.door_leaf(A, door["x"], dw, 0.0, door["h"], arch=True, y=T * 0.55, seed=s + 5)
    A.collider((door["x"] + dw / 2, T * 0.55 + 0.16, door["h"] / 2), (dw, 0.5, door["h"]))
    A.pop()
    dx0, dx1 = front_x(door)
    path_probe("Approach to the (shut) front door", (dx0 + dx1) / 2 - 2.0, (dx0 + dx1) / 2 + 2.0, LY + 0.4, LY + 4.4)
    # outside dressing: a bench or a wood pile and a barrel by the door
    side = 1 if dx1 + 6.0 < LX else -1
    bx = dx1 + 3.4 if side > 0 else dx0 - 3.4
    if rnd.random() < 0.5:
        put(A, props.bench, (bx, LY + 1.4, 0.0), L=4.0, seed=s + 6)
        A.collider((bx, LY + 1.4, 1.0), (4.2, 1.4, 2.0))
    else:
        for k in range(9):                               # stacked firewood
            r = 0.32
            A.lathe("Bark", [(r, 0), (r, 3.2)], segs=8, center=(bx - 1.2 + (k % 3) * 0.75, LY + 0.9 + (k // 3) * 0.0, 0.35 + (k // 3) * 0.62),
                    rot=(math.pi / 2, 0, 0))
        A.collider((bx, LY + 2.5, 1.0), (2.6, 3.4, 2.0))
    bx2 = dx0 - 1.8 if side > 0 else dx1 + 1.8
    put(A, props.barrel, (bx2, LY + 1.4, 0.0), seed=s + 7, r=1.0, h=2.6)
    A.collider((bx2, LY + 1.4, 1.3), (2.1, 2.1, 2.6))
    for k, lx in enumerate((dx0 - 1.3, dx1 + 1.3)):            # iron lanterns either side of the door: the warm practicals
        A.push(M((lx, LY, 0.0), rz=math.pi)); GS.lantern_bracket(A, seed=s + 8 + k, mount=7.4); A.pop()
        A.light((lx, LY + 1.0, 6.6), colour=(1.0, 0.58, 0.28), power=300, radius=0.3, roblox_range=12, brightness=0.8, kind="spill")
    A.light(((dx0 + dx1) / 2, LY + 1.6, 5.0), colour=(1.0, 0.55, 0.25), power=120, radius=0.6, roblox_range=0, brightness=0, kind="spill")
    ext_shot(H1 + H2)
    return dict(eave=H1 + H2, ridge=round(H1 + H2 + rz, 2), upper=V["upper"], roof=V["roof"])


def wall_run(A, p0, d, segs, T, seed):
    """consecutive pieces along one wall line: ('wall', L, H, ops) | ('ruin', L, H) | ('gap', L)."""
    x = 0.0
    for k, sg in enumerate(segs):
        A.push(wall_xf((p0[0] + d[0] * x, p0[1] + d[1] * x), d))
        if sg[0] == "wall":
            kit.stone_wall(A, sg[1], sg[2], T, sg[3], inner="stone", seed=seed + k, ends=(k == 0, False), plinth=True,
                           strings=(6.5,) if sg[2] > 8 else ())
        elif sg[0] == "ruin":
            GS.ruin_wall_end(A, seed=seed + k, L=sg[1], T=T, H=sg[2])
        elif sg[0] == "rubble":
            GS.rubble_pile(A, seed=seed + k, r=sg[1] * 0.55, cx=sg[1] / 2, cy=T / 2)
        A.pop()
        x += sg[1]


def chapel_ruin(A):
    """Chapel ruin: a roofless gothic nave (26 x 48, walls 3 thick) - the west front still stands to its gable with an
    empty lancet doorway, the side walls break down in ragged steps to rubble, square piers of the lost arcade stand
    at different heights, an altar with candles at the east end; a graveyard with leaning stones and an iron fence
    on the north side (local x 28..40)."""
    T, H, NX = 3.0, 15.0, 26.0
    lan = lambda x, w=3.4, h=8.0, z=4.0: dict(x=x, w=w, z=z, h=h, arch=True, empty=True, sill=True)
    # back (east) wall, full height, a big empty east window
    wall_run(A, (0, 0), (1, 0), [("wall", NX - T, H, [lan((NX - T) / 2 - 3.0, 6.0, 9.5, 3.5)])], T, 800)
    # side walls (E side = +x at x=NX, W side x=0), broken
    wall_run(A, (NX, 0), (0, 1), [("wall", 18.0, H, [lan(4.0), lan(12.0)]), ("ruin", 12.0, H), ("rubble", 8.0),
                                  ("wall", 48.0 - T - 38.0, 4.5, [])], T, 810)
    door = dict(x=(NX - T) / 2 - 3.0, w=6.0, z=0.0, h=12.0, arch=True, door=True, threshold=True)
    wall_run(A, (NX, 48.0), (-1, 0), [("wall", NX - T, H, [door])], T, 820)
    wall_run(A, (0, 48.0), (0, -1), [("wall", 10.0, H, [lan(3.5)]), ("ruin", 11.0, H - 1.0), ("rubble", 6.0),
                                     ("wall", 48.0 - T - 27.0, 9.0, [lan(8.0, 3.0, 4.5, 2.2)])], T, 830)
    # the west gable over the door, still standing
    A.push(wall_xf((NX, 48.0), (-1, 0)))
    kit.gable_stone(A, NX - T, H, H + 11.0, T=T, window_o=dict(x=(NX - T) / 2 - 1.4, w=2.8, z=H + 2.0, h=5.0, arch=True), seed=840, glow=0.0)
    A.pop()
    dx0, dx1 = NX - door["x"] - door["w"], NX - door["x"]
    doorway("West door (empty lancet)", dx0, dx1, 0.0, 48.0 + 2.0, 48.0 - T - 2.0)
    # floor: broken flags on dirt
    rnd = random.Random(850)
    A.box("Dirt", (NX / 2, 24.0, -0.3), (NX - 2 * T + 0.2, 48.0 - 2 * T + 0.2, 0.6), front_axis="z")
    y = T + 0.1
    while y < 48.0 - T - 0.5:
        rh = rnd.uniform(2.4, 3.6); x = T + 0.1
        while x < NX - T - 0.5:
            rw = min(rnd.uniform(2.6, 4.4), NX - T - x)
            if rnd.random() > 0.22:
                A.box("StoneAtlas", (x + rw / 2, y + rh / 2, -0.1 + rnd.uniform(-0.06, 0.04)), (rw - 0.16, min(rh, 48 - T - y) - 0.16, 0.26),
                      rot=(rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02), rnd.uniform(-0.03, 0.03)), bev=0.08, cell=rnd.randrange(12), front_axis="z")
            x += rw
        y += rh
    A.collider((NX / 2, 24.0, -0.5), (NX, 48.0, 1.0))
    # arcade piers (square, stepped plinth), broken at different heights
    hs = [11.0, 4.0, 8.5, 2.2, 12.5, 6.0, 1.4, 9.5]
    k = 0
    for px in (7.5, NX - 7.5):
        for py in (12.0, 20.0, 28.0, 36.0):
            h = hs[k]; k += 1
            GS.worn_block(A, rnd, (px, py, 0.5), (3.4, 3.4, 1.0), round_=0.2, cell=rnd.randrange(12))
            z = 1.0
            while z < h - 0.2:
                ch = min(rnd.uniform(1.3, 1.9), h - z)
                GS.worn_block(A, rnd, (px, py, z + ch / 2), (2.6, 2.6, ch), yaw=rnd.uniform(-0.04, 0.04), round_=0.22, cell=rnd.randrange(12))
                z += ch
            A.collider((px, py, h / 2), (3.4, 3.4, h))
            if h < 5:
                GS.rubble_pile(A, seed=860 + k, r=2.6, cx=px + rnd.uniform(-1.5, 1.5), cy=py + rnd.uniform(-1.5, 1.5), n=18)
    # altar at the east end, candles
    GS.worn_block(A, rnd, (NX / 2, T + 4.0, 0.5), (8.0, 4.0, 1.0), round_=0.2, cell=3)
    GS.worn_block(A, rnd, (NX / 2, T + 4.0, 2.2), (6.0, 2.6, 2.4), round_=0.25, cell=5)
    GS.worn_block(A, rnd, (NX / 2, T + 4.0, 3.65), (6.8, 3.0, 0.5), round_=0.15, cell=7)
    A.collider((NX / 2, T + 4.0, 1.95), (8.0, 4.0, 3.9))
    for i, x in enumerate((NX / 2 - 2.4, NX / 2 - 1.6, NX / 2 + 1.9, NX / 2 + 2.6)):
        props.candle(A, x, T + 4.0 + (0.4 if i % 2 else -0.3), 3.9, rnd, holder=False, light=(i % 2 == 0), power=70)
    GS.rubble_pile(A, seed=870, r=4.0, cx=NX - T - 4.0, cy=30.0, n=40)
    GS.rubble_pile(A, seed=871, r=3.0, cx=T + 2.6, cy=19.0, n=26)
    path_probe("Nave aisle, west door to the altar", NX / 2 - 2.0, NX / 2 + 2.0, T + 6.6, 48.0 - T - 0.5)
    # graveyard: x 28..40
    gx = [30.5, 34.0, 37.5]
    for j, gy in enumerate(range(4, 46, 6)):
        for i, x in enumerate(gx):
            if (i + j) % 4 == 3:
                continue
            gravestone(A, rnd, x + rnd.uniform(-0.5, 0.5), gy + rnd.uniform(-0.6, 0.6), kind=(i + j) % 3 == 0)
    for y0 in (0.6, 26.0):
        A.push(M((39.6, y0, 0.0), rz=math.pi / 2)); GS.fence_iron(A, L=21.0 if y0 < 1 else 21.4, seed=880 + int(y0)); A.pop()
    path_probe("Graveyard path (between the rows)", 31.9, 32.0 + 0.1, 1.0, 46.0) if False else None
    path_probe("Graveyard path (between the stones)", 32.0 - 2.0 + 0.2, 32.0 + 0.2, 6.6, 9.4)
    A.light((NX / 2, T + 6.0, 5.0), colour=(1.0, 0.55, 0.25), power=120, radius=0.8, roblox_range=0, brightness=0, kind="int")
    for k, xx in enumerate((dx0 - 1.6, dx1 + 1.6)):                 # iron lanterns either side of the west door
        A.push(M((xx, 48.0, 0.0), rz=math.pi)); GS.lantern_bracket(A, seed=890 + k, mount=8.0); A.pop()
        A.light((xx, 48.0 + 1.0, 7.1), colour=(1.0, 0.58, 0.28), power=260, radius=0.3, roblox_range=12, brightness=0.8, kind="spill")
    put(A, GS.brazier, (dx1 + 3.6, 48.0 + 4.2, 0.0), seed=895)        # a lit brazier before the west door
    for (gx_, gy_) in ((30.5, 16.0), (34.0, 28.0), (37.5, 40.0)):    # grave candles in the graveyard
        props.candle(A, gx_ + 0.9, gy_ - 0.9, 0.0, rnd, holder=False, light=True, power=60)
    ext_shot(H, d=46, lens=20)
    SHOTS["ext"] = ((LX + 20, 48.0 + 20, 13.0), (NX / 2 + 6, 30.0, 4.0), 24)
    SHOTS["nave"] = ((NX / 2 + 2.0, 48.0 - T - 2.0, 5.5), (NX / 2, T + 4.0, 3.5), 18)
    return dict(walls_max=H, gable_top=H + 11.0, nave=[NX, 48.0], graveyard_x=[28, 40])


def well(A):
    """the village well: a coursed stone drum, a timber winch frame with a little slate roof, rope, bucket."""
    rnd = random.Random(900)
    cx, cy, R = LX / 2, LY / 2, 3.1
    n = 14
    for c in range(3):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (c % 2)) / n
            GS.worn_block(A, rnd, (cx + math.cos(a) * R, cy + math.sin(a) * R, 0.45 + c * 0.9), (1.5, 0.9, 0.86), yaw=a + math.pi / 2,
                          round_=0.18, cell=rnd.randrange(12))
    for i in range(n):                                   # coping
        a = 2 * math.pi * (i + 0.25) / n
        GS.worn_block(A, rnd, (cx + math.cos(a) * R, cy + math.sin(a) * R, 2.95), (1.55, 1.25, 0.4), yaw=a + math.pi / 2, round_=0.12, cell=rnd.randrange(12))
    A.disc("WindowDark", (cx, cy, 0.6), R - 0.35, segs=20)          # still black water: reflects the violet sky
    for sx in (-1, 1):
        x = cx + sx * (R + 0.2)
        A.box("Timber", (x, cy, 4.2), (0.7, 0.7, 8.4), bev=0.07, grain=(0, 0, 1))
        A.box("Timber", (x, cy, 0.9), (0.9, 1.8, 0.6), bev=0.06)
        A.collider((x, cy, 4.2), (0.8, 0.8, 8.4))
    A.lathe("Wood", [(0.35, 0), (0.35, 2 * R + 0.4)], segs=10, center=(cx - R - 0.2, cy, 6.2), rot=(0, math.pi / 2, 0))
    A.box("Iron", (cx + R + 0.7, cy, 6.2), (0.12, 0.12, 1.4), bev=0.02)
    A.box("Iron", (cx + R + 0.7, cy - 0.5, 5.5), (0.12, 1.1, 0.12), bev=0.02)
    A.tube("Cloth", [(cx, cy, 6.0), (cx, cy, 3.6)], 0.05, segs=5)
    A.lathe("Wood", [(0.45, 0), (0.55, 0.9), (0.58, 1.0)], segs=12, center=(cx, cy, 2.6), cap_top=False)
    for z in (2.8, 3.4):
        A.lathe("Iron", [(0.5 + (z - 2.6) * 0.1, 0), (0.52 + (z - 2.6) * 0.1, 0.08)], segs=12, center=(cx, cy, z), cap_top=False, cap_bot=False)
    A.push(M((cx - R - 1.0, cy - 2.6, 7.8)))
    kit.gable_roof(A, 2 * R + 2.0, 5.2, 0.0, pitch_deg=38, overhang=0.6, mat="SlateAtlas", seed=910, sag=0.15, expo=1.0, sh_w=1.3, gable_ext=0.4)
    A.pop()
    A.collider((cx, cy, 1.6), (2 * R + 1.2, 2 * R + 1.2, 3.2))
    A.tube("Iron", [(cx + R + 0.2, cy + 0.4, 7.4), (cx + R + 0.2, cy + 1.6, 7.4)], 0.05, segs=4)     # lantern arm off the post
    hanging_lantern(A, cx + R + 0.2, cy + 1.6, 7.4, 1.4, power=450)
    A.lathe("Wood", [(0.45, 0), (0.55, 0.9), (0.58, 1.0)], segs=12, center=(cx + R + 1.4, cy + 2.0, 0.0), cap_top=False)   # a spare bucket
    for (nm, x0, x1, y0, y1) in (("north", cx - 2, cx + 2, LY + 0.2, LY + 4.2), ("south", cx - 2, cx + 2, -4.2, -0.2),
                                 ("east", LX + 0.2, LX + 4.2, cy - 2, cy + 2), ("west", -4.2, -0.2, cy - 2, cy + 2)):
        path_probe(f"Walk round the well ({nm})", x0, x1, y0, y1)
    SHOTS["ext"] = ((LX + 6, LY + 9, 4.6), (cx, cy, 3.8), 24)
    return dict(drum_r=R, height=11.0)


def notice_board_post(A):
    """the notice board by the tavern door: two oak posts, a little slate roof, papers pinned up, a lantern."""
    cx = LX / 2; cy = 1.4
    for sx in (-1, 1):
        A.box("Timber", (cx + sx * 2.9, cy, 4.3), (0.6, 0.6, 8.6), bev=0.07, grain=(0, 0, 1))
        A.box("StoneAtlas", (cx + sx * 2.9, cy, 0.25), (1.2, 1.2, 0.5), bev=0.08, cell=12)
        A.collider((cx + sx * 2.9, cy, 4.3), (0.7, 0.7, 8.6))
    put(A, props.notice_board, (cx, cy - 0.3, 0.0), rz=math.pi, seed=920)
    A.box("Timber", (cx, cy, 7.9), (6.6, 0.6, 0.5), bev=0.06, grain=(1, 0, 0))
    A.collider((cx, cy + 0.2, 5.5), (5.6, 0.6, 4.2))
    A.push(M((cx - 3.8, cy - 1.6, 8.2)))
    kit.gable_roof(A, 7.6, 3.2, 0.0, pitch_deg=40, overhang=0.4, mat="SlateAtlas", seed=921, sag=0.1, expo=0.9, sh_w=1.1, gable_ext=0.3)
    A.pop()
    hanging_lantern(A, cx + 3.4, cy + 1.1, 8.3, 1.8, power=450)
    A.light((cx, cy + 2.2, 5.5), colour=(1.0, 0.58, 0.28), power=40, radius=0.4, roblox_range=0, brightness=0, kind="spill")
    path_probe("In front of the board", cx - 2.0, cx + 2.0, LY + 0.3, LY + 4.3)
    SHOTS["ext"] = ((LX + 5.5, LY + 9, 4.8), (cx, cy, 5.0), 26)
    return dict(board=[5.0, 3.6])


# ------------------------------------------------------------------ dungeon gate (plan item 9)
EXTRA_COLLIDERS = []     # named Roblox-local boxes added after the mesh colliders (PortalTrigger, GateArrival)
GATE = {}                # extra handoff data (opening, portal, terrain carve)


def rl_box(name, b0, b1, **kw):
    """a named box from Blender-local corners -> Roblox-local collider entry."""
    (x0, y0, z0), (x1, y1, z1) = b0, b1
    d = dict(name=name, pos=[round((x0 + x1) / 2, 3), round((z0 + z1) / 2, 3), round(-(y0 + y1) / 2, 3)],
             size=[round(x1 - x0, 3), round(z1 - z0, 3), round(y1 - y0, 3)], yaw_deg=0.0)
    d.update(kw)
    return d


def boulder(A, rnd, c, r, sq=(1.0, 1.0, 0.75), yaw=0.0, tilt=0.0, mat="Limestone", nlat=6, nlon=10, rough=0.22, flat=0.55):
    """a weathered rock: a lumpy, faceted ellipsoid with a flattened bed (sits on the ground / its neighbours)."""
    ph = [rnd.uniform(0, 6.3) for _ in range(6)]
    R = Matrix.Translation(Vector(c)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
    cuts = [(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.2, 1))).normalized(), rnd.uniform(0.5, 0.74))
            for _ in range(5)]                                       # sheared facets: broken rock, not a pebble
    def P(th, a):
        d = Vector((math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)))
        n = 1 + rough * (math.sin(d.x * 2.3 + ph[0]) * math.sin(d.y * 2.1 + ph[1]) +
                         0.6 * math.sin(d.z * 3.1 + ph[2]) * math.sin(d.x * 3.7 + ph[3]) + 0.4 * math.sin(d.y * 5.3 + ph[4]))
        n += rnd.uniform(-rough * 0.3, rough * 0.3)
        for cn, cd in cuts:                                          # clamp to the cut planes
            if d.dot(cn) * n > cd:
                n = cd / max(0.2, d.dot(cn))
        p = Vector((d.x * sq[0], d.y * sq[1], d.z * sq[2])) * r * n
        p.z = max(p.z, -r * sq[2] * flat)
        return tuple(R @ p)
    rings = [[P(math.pi * i / nlat, 2 * math.pi * k / nlon + (0.3 if i % 2 else 0.0)) for k in range(nlon)]
             for i in range(1, nlat)]
    top, bot = P(0.0, 0.0), P(math.pi, 0.0)
    for k in range(nlon):
        k2 = (k + 1) % nlon
        A.quad_tiled(mat, [top, rings[0][k], rings[0][k2]])
        A.quad_tiled(mat, [bot, rings[-1][k2], rings[-1][k]])
        for i in range(len(rings) - 1):
            A.quad_tiled(mat, [rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]])


def mound_h(x, y):
    """height of the barrow over Blender-local (x, y): an elongated earth mound behind the facade, kept 2.5 studs
    above the tunnel vault everywhere over it."""
    u = ((x - 20.0) / 24.0) ** 2 + ((y - 14.0) / 15.0) ** 2
    base = 40.0 * max(0.0, 1.0 - u) ** 0.42
    lump = 1.2 * math.sin(x * 0.37 + 1.3) * math.sin(y * 0.41 + 0.4) + 0.6 * math.sin(x * 0.9 + y * 0.7) + 0.35 * math.sin(x * 2.1 - y * 1.7)
    h = base + lump * min(1.0, base / 5.0)
    if 12.0 <= x <= 28.0 and 6.0 <= y <= 24.6:
        h = max(h, (17.6 if y > 15.5 else 12.6) + 2.5)
    return max(0.0, h)


def relief_effigy(A, rnd, cx, z0, h=9.4, seed=0):
    """a worn carved effigy in half relief on a wall face (wall frame: face at y=0, outward -y): a hooded knight
    standing on a plinth, hands folded on a sword held point-down, cloak folds, under a pointed canopy."""
    s = h / 9.4
    A.push(M((cx, -0.15, z0)) @ Matrix.Diagonal((s, 0.62 * s, s, 1.0)))
    A.lathe("Limestone", [(1.2, 0.0), (1.25, 0.3), (1.05, 1.8), (0.93, 3.6), (0.82, 5.0), (0.95, 5.9), (1.06, 6.6),
                          (0.98, 7.15), (0.55, 7.5), (0.3, 7.65)], segs=14)
    A.lathe("Limestone", [(0.0, 0.0), (0.5, 0.1), (0.64, 0.55), (0.6, 1.05), (0.42, 1.45), (0.12, 1.75), (0.0, 1.8)], segs=12,
            center=(0, 0, 7.35), lean=(0.0, -0.25))
    for k in range(6):                                                   # cloak folds over the front half
        a = -math.pi / 2 + (k - 2.5) * 0.36 + rnd.uniform(-0.05, 0.05)
        pts = []
        for z in (0.15, 1.2, 2.4, 3.6, 4.6):
            r = 1.22 - 0.06 * z + (0.04 if z > 4 else 0.0)
            pts.append((math.cos(a + 0.04 * math.sin(z * 2 + k)) * r, math.sin(a) * r, z))
        A.tube("Limestone", pts, 0.11, segs=5)
    A.pop()
    S = lambda x, y, z: (cx + x * s, -0.15 + 1.45 * y * s, z0 + z * s)
    for sx in (-1, 1):                                                   # arms down to the folded hands
        A.tube("Limestone", [S(sx * 0.92, -0.25, 6.5), S(sx * 0.9, -0.55, 5.35), S(sx * 0.3, -0.78, 5.95)], 0.24 * s, segs=6)
    A.box("Limestone", S(0, -0.72, 3.25), (0.34 * s, 0.14 * s, 4.6 * s), bev=0.04)             # blade, point down
    A.box("Limestone", S(0, -0.74, 5.6), (1.7 * s, 0.22 * s, 0.24 * s), bev=0.05)              # crossguard
    A.box("Limestone", S(0, -0.76, 6.05), (0.24 * s, 0.24 * s, 0.75 * s), bev=0.04)            # grip
    for zz in (5.85, 6.25):                                               # the two hands round the grip
        A.lathe("Limestone", [(0.0, 0.0), (0.3, 0.07), (0.33, 0.2), (0.0, 0.33)], segs=8, center=S(0, -0.8, zz - 0.17))
    A.lathe("Limestone", [(0.0, 0.0), (0.2, 0.06), (0.0, 0.3)], segs=8, center=S(0, -0.76, 6.42))
    A.box("StoneAtlas", (cx, -0.55, z0 - 0.45), (2.9 * s, 1.15, 0.9), bev=0.1, cell=rnd.randrange(12))   # plinth
    # pointed canopy (a little gable with a cusp) over the head
    zc = z0 + 9.45 * s                                                    # a solid gablet canopy with a cusped arch under it
    A.tri_prism("Limestone", [(cx - 1.75 * s, zc), (cx + 1.75 * s, zc), (cx, zc + 1.9 * s)], -0.95, 0.0)
    for sx in (-1, 1):
        A.box("StoneAtlas", (cx + sx * 0.88 * s, -1.0, zc + 0.98 * s), (2.3 * s, 0.4, 0.34), rot=(0, sx * math.atan2(1.9, 1.75), 0),
              bev=0.05, cell=rnd.randrange(12))
        A.box("Limestone", (cx + sx * 1.62 * s, -0.55, zc - 1.6 * s), (0.36, 0.7, 3.4 * s), bev=0.05)      # little shafts
    A.lathe("Limestone", [(0.24, 0.0), (0.16, 0.5), (0.0, 0.9)], segs=6, center=(cx, -0.85, zc + 1.85 * s))


def mourner(A, rnd, cx, z0, h=3.6, pose=0):
    """a small hooded weeper for the frieze over the arch: broad cloaked shoulders, a rounded bowed hood, hands to
    the face or folded."""
    s = h / 3.6
    A.push(M((cx, -0.15, z0)) @ Matrix.Diagonal((s, 0.7 * s, s, 1.0)))
    A.lathe("Limestone", [(0.78, 0.0), (0.76, 0.5), (0.62, 1.5), (0.66, 2.15), (0.7, 2.45), (0.5, 2.7), (0.22, 2.8)], segs=12,
            lean=(rnd.uniform(-0.06, 0.06), -0.1))
    A.lathe("Limestone", [(0.0, 0.0), (0.36, 0.06), (0.46, 0.38), (0.42, 0.72), (0.24, 0.95), (0.0, 1.0)], segs=10, center=(0, -0.14, 2.55),
            lean=(0.0, -0.28))
    if pose == 0:                                                         # hands raised to the face
        for sx in (-1, 1):
            A.tube("Limestone", [(sx * 0.46, -0.1, 2.45), (sx * 0.4, -0.55, 2.0), (sx * 0.12, -0.6, 2.75)], 0.12, segs=5)
    else:                                                                 # hands folded at the waist
        for sx in (-1, 1):
            A.tube("Limestone", [(sx * 0.48, -0.1, 2.45), (sx * 0.45, -0.45, 1.75), (sx * 0.05, -0.62, 1.7)], 0.12, segs=5)
    A.pop()


def portcullis(A, rnd, x0, x1, z_bot, z_top, y):
    """an iron portcullis, raised: square bars on a grid with rivets, spiked feet, set in the jamb groove."""
    n = 9
    xs = [x0 + 0.35 + (x1 - x0 - 0.7) * k / (n - 1) for k in range(n)]
    for x in xs:
        A.box("Iron", (x, y, (z_bot + z_top) / 2), (0.3, 0.3, z_top - z_bot), bev=0.03, grain=(0, 0, 1))
        A.lathe("Iron", [(0.0, 0.0), (0.21, 0.75)], segs=4, center=(x, y, z_bot - 0.75), cap_bot=False)   # spiked foot
    z = z_bot + 0.35
    while z < z_top - 0.3:
        A.box("Iron", ((x0 + x1) / 2, y + 0.02, z), (x1 - x0, 0.36, 0.26), bev=0.03, grain=(1, 0, 0))
        for x in xs:
            A.box("Iron", (x, y + 0.22, z), (0.16, 0.08, 0.16), bev=0.02)           # rivet heads (outer face)
        z += 1.45


def cresset_pillar(A, h=7.6, seed=1):
    rnd = random.Random(seed)
    """a tall stone pillar crowned with an iron fire bowl (a beacon either side of the forecourt): stacked worn
    drums, a moulded cap, a deep riveted bowl of embers and tall tongues of flame, the light just above the bowl."""
    GS.worn_block(A, rnd, (0, 0, 0.45), (2.4, 2.4, 0.9), round_=0.18, cell=rnd.randrange(12, 16))
    z = 0.9
    while z < h - 0.9:
        ch = min(rnd.uniform(1.1, 1.5), h - 0.9 - z)
        GS.worn_block(A, rnd, (0, 0, z + ch / 2), (1.7, 1.7, ch - 0.06), yaw=rnd.uniform(-0.05, 0.05), round_=0.22, cell=rnd.randrange(12))
        z += ch
    GS.worn_block(A, rnd, (0, 0, h - 0.45), (2.2, 2.2, 0.9), round_=0.16, cell=rnd.randrange(12))
    zb = h
    A.lathe("Iron", [(0.35, 0.0), (0.9, 0.2), (1.35, 0.6), (1.5, 1.05), (1.38, 1.1), (1.22, 0.75), (0.7, 0.4), (0.2, 0.32)],
            segs=16, center=(0, 0, zb), cap_bot=True, cap_top=False)
    for k in range(8):                                                    # bowl straps
        a = 2 * math.pi * k / 8
        A.box("Iron", (1.18 * math.cos(a), 1.18 * math.sin(a), zb + 0.62), (0.12, 0.12, 0.85), rot=(0, 0, a), bev=0.02)
    for i in range(30):
        a = rnd.uniform(0, 2 * math.pi); d = 1.0 * math.sqrt(rnd.random())
        sz = rnd.uniform(0.18, 0.36)
        GS.rough_block(A, rnd, (math.cos(a) * d, math.sin(a) * d, zb + 0.75 + 0.25 * (1 - d)), (sz, sz * 0.85, sz * 0.6),
                       yaw=rnd.uniform(0, 3), mat=("Ember" if rnd.random() < 0.5 else "Soot"), jag=0.25)
    GS.flame_cards(A, rnd, 0, 0, zb + 0.85, 24, w=(0.8, 1.6), hh=(2.6, 5.2), spread=0.8)
    A.light((0, 0, zb + 2.6), colour=(1.0, 0.55, 0.22), power=600, roblox_range=30, brightness=2.4, radius=0.7, kind="spill")
    A.collider((0, 0, h / 2 + 0.5), (2.4, 2.4, h + 1.0))


def dead_tree(A, rnd, base, h=11.0):
    """a gnarled dead hawthorn on the barrow: twisted trunk, crooked bare limbs (a silhouette against the sky)."""
    def limb(p, d, L, r, depth):
        pts = [p]
        q = Vector(p); dd = Vector(d).normalized()
        for i in range(5):
            dd = (dd + Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), rnd.uniform(-0.1, 0.25)))).normalized()
            q = q + dd * (L / 5)
            pts.append(tuple(q))
        A.tube("Bark", pts, r, segs=6 if depth < 2 else 4)
        if depth < 3:
            for _ in range(4 if depth == 0 else 3 if depth == 1 else 2):
                i = rnd.randrange(1 if depth == 0 else 2, 6)
                a = rnd.uniform(0, 2 * math.pi)
                nd = Vector(dd) * 0.5 + Vector((math.cos(a), math.sin(a), rnd.uniform(0.05, 0.55)))
                limb(pts[i], nd, L * rnd.uniform(0.55, 0.8), r * 0.58, depth + 1)
    limb(base, (0.35, -0.2, 1.0), h * 0.5, 0.65, 0)
    for k in range(4):                                                    # roots clutching the mound
        a = k * math.pi / 2 + rnd.uniform(-0.4, 0.4)
        A.tube("Bark", [base, (base[0] + math.cos(a) * 1.4, base[1] + math.sin(a) * 1.4, base[2] - 0.5),
                        (base[0] + math.cos(a) * 2.6, base[1] + math.sin(a) * 2.6, base[2] - 1.2)], 0.28, segs=5)


def dungeon_gate(A):
    """The Sunken Crypt's mouth (plan item 9): a heavy gothic portal set into a barrow mound and two rock piles at the
    village west edge, facing east down the lane to the square.  A deep pointed arch with big voussoirs and a raised
    iron portcullis opens on a landing; a stair of worn treads drops 8 studs under a stepped stone vault to a
    lower arch full of black.  Carved worn reliefs: two hooded knight effigies flanking the arch, a frieze of
    weepers over it, a wheel sigil in the gable.  Two lantern posts and two braziers light the forecourt (warm);
    nothing lights the stair foot.
    Blender-local: front (east) = +Y.  Facade face y=28, tunnel y 7..24 (inside x 15..25), forecourt y 28..37.5,
    front steps to y 40.  PortalTrigger just inside the opening; GateArrival on the forecourt (faces out)."""
    rnd = random.Random(1000)
    H, T, FY = 24.0, 4.0, 28.0
    door = dict(x=13.0, w=10.0, z=0.0, h=16.0, arch=True, door=True, threshold=True)
    # ---- facade (wall frame: local x = 38 - world x, outward = +Y world)
    A.push(M((38.0, FY, 0.0), rz=math.pi))
    kit.stone_wall(A, 36.0, H, T, [door], inner="stone", seed=1001, ends=(True, True), frame_m=1.9, plinth=True,
                   strings=(18.4,), cornice=True)
    for k, lx in enumerate((2.2, 33.8)):                                  # buttresses at both ends
        kit.buttress(A, lx, 22.0, d=3.6, w=3.4, seed=1010 + k)
        A.box("StoneAtlas", (lx, -0.4, 19.9), (1.8, 1.8, 2.4), bev=0.1, cell=rnd.randrange(12))       # pinnacle shaft
        q = [(lx + 1.05 * sx, -0.4 + 1.05 * sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        A.slab("StoneAtlas", [(lx + (x - lx) * 0.1, -0.4 + (y + 0.4) * 0.1, 26.2) for x, y in q], [(x, y, 21.1) for x, y in q],
               cell=rnd.randrange(12))
        GS.jag_cyl(A, rnd, "Limestone", lx, -0.4, 0.22, 26.0, 26.9, 0.25, segs=8)                    # snapped finial
    for k, lx in enumerate((7.6, 28.4)):                                  # relief panels: frame, field, effigy
        A.box("Limestone", (lx, 0.0, 9.1), (5.0, 0.5, 13.2), bev=0.06)       # recessed field (front at -0.25)
        for sx in (-1, 1):
            A.box("StoneAtlas", (lx + sx * 2.75, -0.45, 9.1), (0.55, 0.9, 13.8), bev=0.08, cell=rnd.randrange(12))
        A.box("StoneAtlas", (lx, -0.45, 2.25), (6.05, 0.95, 0.55), bev=0.08, cell=rnd.randrange(12))
        A.box("StoneAtlas", (lx, -0.45, 15.95), (6.05, 0.95, 0.55), bev=0.08, cell=rnd.randrange(12))
        relief_effigy(A, rnd, lx, 3.35, h=10.2, seed=k)
    # frieze of weepers between the string course and the cornice
    A.box("Limestone", (18.0, 0.0, 20.9), (25.6, 0.4, 4.1), bev=0.05)
    for i in range(11):                                                   # colonnettes
        x = 5.67 + i * 2.47
        A.lathe("Limestone", [(0.26, 0.0), (0.2, 0.25), (0.17, 0.4), (0.17, 2.75), (0.25, 2.95), (0.28, 3.1)], segs=8, center=(x, -0.3, 19.0))
    for i in range(10):
        bx = 6.9 + i * 2.47                                               # pointed bay heads
        A.tri_prism("Limestone", [(bx - 1.24, 22.1), (bx + 1.24, 22.1), (bx, 23.25)], -0.62, -0.1)
        mourner(A, rnd, bx, 19.05, h=2.95 + rnd.uniform(-0.1, 0.08), pose=i % 2)
    # gable over the cornice with a carved wheel and a broken finial
    A.push(M((7.0, 0.0, 0.0)))
    kit.gable_stone(A, 22.0, H, H + 7.5, T=3.0, window_o=None, seed=1020, glow=0.0)
    A.pop()
    wc = (18.0, -0.25, H + 2.9)
    A.tube("Limestone", [(wc[0] + 1.75 * math.cos(2 * math.pi * k / 20), wc[1], wc[2] + 1.75 * math.sin(2 * math.pi * k / 20)) for k in range(20)],
           0.3, segs=6, closed=True)
    for k in range(8):
        a = 2 * math.pi * k / 8 + 0.2
        A.box("Limestone", (wc[0] + 0.85 * math.cos(a), wc[1] - 0.05, wc[2] + 0.85 * math.sin(a)), (1.45, 0.3, 0.26),
              rot=(0, -a, 0), bev=0.05)
    A.lathe("Limestone", [(0.0, 0.0), (0.45, 0.05), (0.42, 0.3), (0.0, 0.45)], segs=10, center=wc, rot=(math.pi / 2, 0, 0))
    GS.jag_cyl(A, rnd, "Limestone", 18.0, 1.5, 0.45, H + 7.3, H + 9.2, 0.45, segs=10)
    kit.decal(A, "GrimeBase", 0.0, 10.9, 3.0, 0.0, y=-0.36)
    kit.decal(A, "GrimeBase", 25.1, 36.0, 3.0, 0.0, y=-0.36)
    A.pop()
    # ---- portcullis, raised into its slot: spiked feet hang at 10.45 (clear opening 8 x 10 below them)
    portcullis(A, rnd, 14.8, 25.2, 11.2, 22.0, FY - 2.0)
    # ---- the passage floor (in the wall) and the top landing: worn flags at z 0
    def flags(x0, x1, y0, y1, z, seed):
        r2 = random.Random(seed)
        y = y0 + 0.05
        while y < y1 - 0.3:
            rh = min(r2.uniform(1.6, 2.6), y1 - y)
            x = x0 + 0.05
            while x < x1 - 0.3:
                rw = min(r2.uniform(1.8, 3.4), x1 - x)
                A.box("StoneAtlas", (x + rw / 2, y + rh / 2, z - 0.15 + r2.uniform(-0.03, 0.02)), (rw - 0.12, rh - 0.12, 0.3),
                      rot=(0, 0, r2.uniform(-0.02, 0.02)), bev=0.07, cell=r2.randrange(16), front_axis="z")
                x += rw
            y += rh
    flags(15.0, 25.0, 19.5, 28.0, 0.0, 1031)
    A.box("Soot", (20.0, 23.75, -0.6), (10.0, 8.5, 0.6))                  # bed under the flags (no gaps to the void)
    A.collider((20.0, 23.75, -0.5), (10.0, 8.5, 1.0))
    # ---- the stair: 7 steps of 1 down (run 1.5) to a landing at -8; each tread two or three worn blocks
    for i in range(1, 8):
        y0, y1, zt = 19.5 - 1.5 * i, 21.0 - 1.5 * i, -float(i)
        xa = 15.0
        for w in ([3.4, 3.3, 3.3] if i % 2 else [4.6, 5.4]):
            GS.worn_block(A, rnd, (xa + w / 2, (y0 + y1) / 2 + 0.02, zt - 0.5), (w - 0.08, 1.56, 1.0), yaw=rnd.uniform(-0.01, 0.01),
                          round_=0.12, cell=rnd.randrange(12, 16) if rnd.random() < 0.4 else rnd.randrange(12))
            xa += w
        A.box("StoneAtlas", (20.0, (y0 + y1) / 2, zt - 1.6), (10.0, 1.5, 1.2), bev=0.04, cell=rnd.randrange(12))
        A.collider((20.0, (y0 + y1) / 2, (zt - 9.5) / 2), (10.0, 1.5, zt + 9.5))
    flags(15.0, 25.0, 7.0, 9.0, -8.0, 1032)
    A.collider((20.0, 8.0, -8.5), (10.0, 2.0, 1.0))
    # ---- tunnel walls (inside x 15..25, 2 thick), two vault sections (front springs at 7.34, back at 2.34)
    SPR = {"front": 7.34, "back": 2.34}
    for (p, rz, L, Hh) in (((15.0, 7.0, -9.0), math.pi / 2, 9.0, 9.0 + SPR["back"]), ((15.0, 16.0, -9.0), math.pi / 2, 8.0, 9.0 + SPR["front"]),
                           ((25.0, 24.0, -9.0), -math.pi / 2, 8.0, 9.0 + SPR["front"]), ((25.0, 16.0, -9.0), -math.pi / 2, 9.0, 9.0 + SPR["back"])):
        A.push(M(p, rz=rz))
        kit.stone_wall(A, L, Hh, 2.0, [], inner=None, seed=1040 + int(p[0] + p[1]), course=(0.9, 1.5), stone_len=(1.2, 2.8))
        A.pop()
    def vault(y0, y1, zs, seed):
        r2 = random.Random(seed)
        o = dict(x=15.0, w=10.0, z=zs + 8.66 - 16.0, h=16.0, arch=True)
        y = y0; ring = 0
        while y < y1 - 0.2:
            ln = min(r2.uniform(1.5, 1.9), y1 - y)
            if y1 - (y + ln) < 0.8:
                ln = y1 - y
            n = 7 if ring % 2 else 8
            A.push(M((0.0, y, 0.0)))
            for half in (kit.arch_left, kit.arch_right):
                for i in range(n):
                    t0, t1 = i / n + (0.01 if i else 0), (i + 1) / n - (0.01 if i < n - 1 else 0)
                    pts = [half(o, t0), half(o, t1), half(o, t1, 1.3), half(o, t0, 1.3)]
                    if half is kit.arch_right:
                        pts = [pts[1], pts[0], pts[3], pts[2]]
                    kit.wedge_stone(A, pts, ln, r2, out_d=-0.03, in_d=-0.03)
            A.pop()
            y += ln; ring += 1
    vault(16.0, 24.0, SPR["front"], 1051)
    vault(7.0, 16.0, SPR["back"], 1052)
    A.collider((20.0, 20.0, 18.0), (12.0, 8.0, 1.0))                     # roof slabs over the vault (mound cover)
    A.collider((20.0, 11.5, 13.0), (12.0, 9.0, 1.0))
    # the step down in the vault at y 16: a spandrel wall over the lower arch, facing the descent
    A.push(M((25.0, 16.0, -9.0), rz=math.pi))
    kit.stone_wall(A, 10.0, 25.0, 1.0, [dict(x=0.0, w=10.0, z=0.0, h=20.0, arch=True, empty=True)], inner=None, seed=1060, frame_m=1.3)
    A.pop()
    # back wall at y 7 with a narrow lancet into black
    A.push(M((25.0, 7.0, -9.0), rz=math.pi))
    kit.stone_wall(A, 10.0, 20.0, 1.2, [dict(x=2.0, w=6.0, z=1.0, h=8.6, arch=True, door=True)], inner=None, seed=1061, frame_m=1.2)
    A.pop()
    A.box("Soot", (20.0, 5.6, -4.0), (8.0, 0.8, 9.0))                     # the dark: an unlit sooty plug, nothing behind
    A.collider((20.0, 6.2, -4.0), (7.0, 1.0, 9.0))
    # ---- the barrow mound over the tunnel (open sheet, authored up) and its colliders
    xs = [-4.0 + i * 1.5 for i in range(33)]; ys = [-1.0 + j * 1.28 for j in range(21)]
    Hm = [[mound_h(x, y) for x in xs] for y in ys]
    P_ = A.P("MoundDirt")
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            hs = (Hm[j][i], Hm[j][i + 1], Hm[j + 1][i + 1], Hm[j + 1][i])
            if max(hs) <= 0.0:
                continue
            zz = [h - 0.25 if h > 0.0 else -1.6 for h in hs]           # the skirt dives into the terrain
            pts = [(xs[i], ys[j], zz[0]), (xs[i + 1], ys[j], zz[1]), (xs[i + 1], ys[j + 1], zz[2]), (xs[i], ys[j + 1], zz[3])]
            P_.face_tiled([A.T(p) for p in pts])
    for cx in range(-4, 44, 4):                                           # columns a little under the surface (walkable)
        for cy in range(-1, 23, 4):
            hmin = min(mound_h(cx + a, cy + b) for a in (0.0, 2.0, 4.0) for b in (0.0, 2.0, 4.0)) - 0.6
            over = cx < 28.0 and cx + 4 > 12.0 and cy + 4 > 6.0          # over the tunnel: start above the vault
            z0 = (18.6 if cy + 4 > 15.5 else 13.6) if over else -1.5
            if hmin - z0 > 0.6 and not (cy + 4 > 22.0 and 2.0 < cx + 2 < 38.0):     # (the facade covers its own strip)
                A.collider((cx + 2.0, cy + 2.0, (z0 + hmin) / 2), (4.0, 4.0, hmin - z0))
    for k in range(34):                                                   # outcrops breaking the turf
        x, y = rnd.uniform(-1, 41), rnd.uniform(0, 22)
        hh = mound_h(x, y)
        if hh < 2.0:
            continue
        r = rnd.uniform(0.9, 2.2)
        boulder(A, rnd, (x, y, hh - r * 0.35), r, sq=(rnd.uniform(1.0, 1.5), rnd.uniform(0.8, 1.2), 0.6), yaw=rnd.uniform(0, 3))
    for k in range(40):                                                   # moss cushions in the turf
        x, y = rnd.uniform(0, 40), rnd.uniform(1, 21)
        hh = mound_h(x, y)
        if hh > 3.0:
            GS.moss_tuft(A, rnd, x, y, hh - 0.25, r=rnd.uniform(0.6, 1.4))
    dead_tree(A, rnd, (27.5, 12.0, mound_h(27.5, 12.0) - 0.4), h=14.0)
    # ---- crags the facade is cut into: front flanks outside the buttresses, shoulders behind rising over the cornice
    for side in (0, 1):
        sx = (lambda x: x) if side == 0 else (lambda x: 40.0 - x)
        for (z, n, r) in ((-1.2, 6, 3.6), (3.4, 5, 3.2), (7.4, 4, 2.8), (10.8, 3, 2.4), (13.6, 2, 2.0)):      # front flank
            for k in range(n):
                x = sx(rnd.uniform(-2.2, 1.2)); y = rnd.uniform(23.0, 32.0 - z * 0.42)
                boulder(A, rnd, (x, y, z + r * 0.45), r * rnd.uniform(0.75, 1.25), sq=(rnd.uniform(0.8, 1.2), rnd.uniform(1.0, 1.5), rnd.uniform(0.65, 0.9)),
                        yaw=rnd.uniform(0, 3.2), tilt=rnd.uniform(-0.25, 0.25))
        for k in range(16):                                               # rear shoulder: crags bedded in the hill flank
            x = sx(rnd.uniform(-2.0, 10.0)); y = rnd.uniform(4.0, 21.5)
            r = rnd.uniform(2.6, 4.6)
            hh = mound_h(x, y)
            boulder(A, rnd, (x, y, hh - r * 0.32), r, sq=(rnd.uniform(0.85, 1.35), rnd.uniform(0.85, 1.35), rnd.uniform(0.7, 1.0)),
                    yaw=rnd.uniform(0, 3.2), tilt=rnd.uniform(-0.3, 0.3))
        A.collider((sx(0.6), 27.5, 6.0), (6.4, 9.0, 14.4))
    # ---- forecourt: worn flags, two front steps down, a stone kerb either side
    flags(4.0, 36.0, 28.0, 37.5, 0.0, 1070)
    A.box("Soot", (20.0, 32.75, -0.7), (32.0, 9.5, 0.8))
    A.collider((20.0, 32.75, -0.6), (36.0, 9.5, 1.2))
    for k, (y0, y1, zt) in enumerate(((37.5, 38.75, -0.45), (38.75, 40.0, -0.9))):
        xa = 8.0
        while xa < 31.9:
            w = min(rnd.uniform(2.2, 3.6), 32.0 - xa)
            GS.worn_block(A, rnd, (xa + w / 2, (y0 + y1) / 2, zt - 0.45), (w - 0.08, y1 - y0 - 0.06, 0.9),
                          round_=0.14, cell=rnd.randrange(12, 16))
            xa += w
        A.box("StoneAtlas", (20.0, (y0 + y1) / 2, zt - 0.9 - FOOT / 2), (24.0, y1 - y0, FOOT), bev=0.05, cell=rnd.randrange(12, 16))
        A.collider((20.0, (y0 + y1) / 2, zt - (FOOT + 0.9) / 2), (24.0, y1 - y0, FOOT + 0.9))
    for x in (4.4, 35.6):                                                 # raised forecourt: dressed side edges
        A.box("StoneAtlas", (x, 32.75, -FOOT / 2 - 0.05), (0.8, 9.5, FOOT), bev=0.05, cell=12)
    for x in (5.6, 34.4):                                                 # cresset pillars at the forecourt corners
        put(A, cresset_pillar, (x, 35.9, 0.0), h=7.6, seed=int(x * 10))
    A.box("StoneAtlas", (20.0, 37.4, -FOOT / 2 - 0.5), (34.0, 0.8, FOOT), bev=0.05, cell=12)        # front footing
    # ---- lights: two braziers by the arch, two lantern posts at the forecourt corners, a cresset on the stair wall
    put(A, GS.brazier, (10.4, 31.6, 0.0), seed=1081)
    put(A, GS.brazier, (29.6, 31.6, 0.0), seed=1082)
    A.push(M((38.0, FY, 0.0), rz=math.pi))                                # iron lanterns on the buttress fronts
    for k, lx in enumerate((2.2, 33.8)):
        A.push(M((lx, -3.6, 0.0))); GS.lantern_bracket(A, seed=1083 + k, mount=9.0); A.pop()
    A.pop()
    A.push(M((15.0, 21.6, 0.0), rz=math.pi / 2)); GS.lantern_bracket(A, seed=1085, mount=8.6); A.pop()
    for L in A.lights:                                                    # outdoor fires -> 'spill', the stair lamp stays 'int'
        if L["p"][2] > 6.0:                                               # lantern lights sit inside the (opaque) glass:
            L["p"][2] -= 1.1                                              # hang them just under the lamp instead
        if L["p"][1] > 26.0:
            L["kind"] = "spill"
        else:                                                             # the one lamp over the top steps: a warm pool
            L.update(w=260.0, range=20, brightness=1.8)
    # dark is never pure black (DF3 target): a faint cold violet fill at the stair foot, no warm light down there
    A.light((20.0, 12.0, -2.0), colour=(0.5, 0.32, 1.0), power=110, radius=1.5, roblox_range=14, brightness=0.6, kind="int")
    # ---- rubble and moss at the foot of the facade, ivy-dark moss on the plinth
    GS.rubble_pile(A, seed=1090, r=1.8, cx=38.0, cy=35.2, n=14)
    for k in range(18):
        x = rnd.choice((rnd.uniform(3.5, 12.0), rnd.uniform(28.0, 36.5))); y = rnd.uniform(28.2, 29.2)
        GS.moss_tuft(A, rnd, x, y, 0.05, r=rnd.uniform(0.35, 0.8))
    A.parts.pop("GrimeStreak", None)                                      # the kit's drip decals read as icicles here
    # ---- door_check probes (Roblox-local)
    doorway("Gate opening: forecourt -> top landing", 15.0, 25.0, 0.0, 37.0, 19.6)
    DOORWAYS.append(dict(name="Clear opening 8 wide x 10 high (through the wall)", probe_min=[16.0, 0.1, -FY - 1.0],
                         probe_max=[24.0, 10.1, -(FY - T) + 0.5]))
    for i in range(1, 8):
        path_probe(f"Stair tread {i} (top {-i})", 18.0, 22.0, 19.55 - 1.5 * i, 20.95 - 1.5 * i, z=-float(i))
    path_probe("Landing at the stair foot", 18.0, 22.0, 7.3, 8.95, z=-8.0)
    path_probe("Front steps up to the forecourt", 18.0, 22.0, 37.55, 38.7, z=-0.45)
    # ---- portal data (named, non-colliding) + the terrain to carve in Studio
    EXTRA_COLLIDERS.append(rl_box("PortalTrigger", (15.5, 19.8, 0.0), (24.5, 25.0, 10.0), can_collide=False, trigger=True,
                                  note="Invisible, CanCollide/CanTouch-query only: PortalService volume just inside the opening "
                                       "(the top landing). Tag 'Portal', PortalId 'CryptGate', Target 'CryptArrival'."))
    EXTRA_COLLIDERS.append(rl_box("GateArrival", (16.0, 30.5, -0.2), (24.0, 34.5, 0.0), can_collide=False, trigger=False,
                                  note="Arrival pad for players coming back out (CryptExit -> here): top face at floor level, "
                                       "LookVector = local -Z = out of the gate toward the square."))
    GATE.update(dict(
        opening=dict(width=10.0, spring=7.34, apex=16.0, clear_box=[8.0, 10.0], portcullis_feet=10.45,
                     centre_local=[20.0, 0.0, -26.0], note="pointed arch, wall 4 thick (local z -28..-24)"),
        stair=dict(steps=7, rise=1.0, run=1.5, top_z=0.0, foot_z=-8.0, foot_local_z=[-9.0, -7.0]),
        terrain_carve=dict(pos=[20.0, -4.75, -17.0], size=[14.0, 10.5, 22.0],
                           note="Fill this box (Roblox-local, yaw with the placement) with Air: the stairwell goes 8-9 studs "
                                "below the village floor. Terrain under the forecourt and mound can stay."),
        darkness="The lancet at the stair foot is plugged with an unlit Soot block 2 studs behind it; no lights below the "
                 "top landing (one wall lamp at local z -21.6, 8.6 up), so the descent fades to black."))
    ox, oy, oz = LAYOUT["origin"]; a = -math.radians(LAYOUT["yaw_deg"])
    def w2b(wx, wy, wz):                                                  # world (Roblox) -> Blender-local
        dx, dy, dz = wx - ox, wy - oy, wz - oz
        xl = dx * math.cos(a) + dz * math.sin(a); zl = -dx * math.sin(a) + dz * math.cos(a)
        return (xl, -zl, dy)
    SHOTS["square"] = (w2b(-44.0, 11.9, 100.0), (20.0, 26.0, 13.0), 40)   # eye level at the square's west edge, ~87 studs out
    SHOTS["close"] = ((27.0, 54.0, 5.2), (20.0, 27.0, 8.6), 24)
    SHOTS["int_stair"] = ((20.6, 23.4, 5.4), (19.6, 8.0, -6.5), 20)
    return dict(facade=[36.0, H], gable_top=H + 9.2, mound_top=40.6, rock_spill_local_x=[-5.7, 46.4], opening=GATE["opening"], stair=GATE["stair"],
                terrain_carve=GATE["terrain_carve"], darkness=GATE["darkness"])


BUILDERS = {"Smithy": smithy, "Apothecary": apothecary, "ChapelRuin": chapel_ruin, "House1": house, "House2": house,
            "House3": house, "House4": house, "Well": well, "NoticeBoard": notice_board_post,
            "DungeonGate": dungeon_gate}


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
                colliders=hm.roblox_colliders(root) + EXTRA_COLLIDERS, lights=lights, doors=doors, doorways=DOORWAYS, info=info,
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


def gate_ground():
    """render-only ground for the gate: dirt ~1 stud under the floor (as the terrain there), a hole over the
    stairwell, the cobbled lane running east to the square."""
    G = hm.Asset("Street", seed=410)
    for (x0, x1, y0, y1) in ((-300, 300, 28, 300), (-300, 13, -300, 28), (27, 300, -300, 28), (13, 27, -300, 6)):
        G.box("Dirt", ((x0 + x1) / 2, (y0 + y1) / 2, -1.5), (x1 - x0, y1 - y0, 1.0), bev=0.0, front_axis="z")
    for j in range(4):
        G.push(Matrix.Translation((12.0, 40.0 + 16.0 * j, -1.0))); kit.cobble_tile(G, 16.0, 410 + j); G.pop()
    coll = bpy.data.collections.new("Street"); bpy.context.scene.collection.children.link(coll)
    G.finish(coll)


def renders(root):
    moon = violet_night()
    if NAME == "DungeonGate":
        gate_ground()
        # render-only stand-in for Studio's violet Ambient/OutdoorAmbient (LightingConfig): a weak up-bounce off the
        # forecourt so down-facing soffits and deep joints read dark violet, not crushed black (nothing exported)
        b = bpy.data.lights.new("AmbientBounce", "AREA"); b.shape = "RECTANGLE"; b.size, b.size_y = 34.0, 14.0
        b.energy = float(os.environ.get("GATE_BOUNCE", "900")); b.color = (0.55, 0.42, 1.0)
        bo = bpy.data.objects.new("AmbientBounce", b); bpy.context.scene.collection.objects.link(bo)
        bo.location = (20.0, 33.0, 0.6); bo.rotation_euler = (math.pi, 0.0, 0.0)
    else:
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
