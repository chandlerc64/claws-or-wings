"""build_drowned.py - The Drowned Ossuary: the second dungeon room kit for Dark Fantasy 3 (plan item 9, second half).

Same contract as the Sunken Crypt kit (../crypt/README.md, kit.json, layout.py) so DungeonService only needs a second
kit entry:
  * 1 Blender unit = 1 stud.  East +X, north +Y, up +Z.  Roblox-local (x, y, z) = Blender (x, z, -y).
  * A cell runs (0,0)..(16,16).  Ports are edge midpoints at floor level.  Origin = the SW floor corner.
  * Edge pieces are authored on the SOUTH edge, stone facing inward (+Y): south (0,0,0,0), east (16,0,0,1),
    north (16,16,0,2), west (0,16,0,3).  Corner pieces are authored in the SW corner, rotated the same way.
  * Placement [x, y, z, q] = translation * q positive quarter turns about +Z (Roblox: CFrame.new(x, z, -y) *
    CFrame.Angles(0, q * pi / 2, 0)).  Children compose parent * child.
  * A central 12-stud lane (x 2..14 through a cell) stays clear of every solid piece up to 7 studs.
  * Descent: S high at Z = 0, N low at Z = -12 (placed at z = 12 in the sample, like the crypt's).

Runs (Blender 5.2, from this folder):
  blender -b --factory-startup --python-exit-code 1 -P build_drowned.py -- build      parts + source FBX, metadata, checks
  blender -b --factory-startup --python-exit-code 1 -P build_drowned.py -- render     eye-level renders + kit sheet
Then:  bash package.sh   (FBX -> GLB with materials.json maps, zero-metal, verify_glbs)  and  py layout.py.
"""
import sys, os, math, json, random, time
HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ART, "town", "lib"))
sys.path.insert(0, os.path.join(ART, "gothic", "lib"))
import bpy
from mathutils import Vector, Matrix
import hm, kit
import gothic as GS
from kit import M
GS.register(hm, os.path.join(ART, "gothic", "textures"))
hm.TEX_DIRS.insert(0, os.path.join(HERE, "textures"))          # the drowned grade wins over the town sets
hm.STUDS.update({"Bone": 3.0, "Water": 12.0})
hm.EMIT["FlameCard"] = float(os.environ.get("DR_FLAME", "0.3"))   # render: keep flames orange, not blown to white


ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = ARGS[0] if ARGS else "build"
BUILD = os.path.join(HERE, "build")          # FBX + metadata (gitignored; package.sh turns them into GLBs)
REN = os.path.join(HERE, "renders")
R15J = os.environ.get("R15_JSON") or next((p for p in (os.path.join(ART, "avatar_fit", "reference", "r15_blocky_official.json"),
                                          "C:/tmp/forge/props/ref/r15_blocky_official.json") if os.path.exists(p)), "")

C = 16.0                 # cell
T = 1.0                  # wall core thickness (plinth + stone faces stand up to 0.92 proud: walls stay inside y < 2)
ZS = 11.0                # vault springing (corridor cells)
HZS = 20.0               # vault springing (the boss arena)
LAN = 0.62               # edge-rib lancet ratio (pointed arch radius = 2 * half-span * LAN)
E = 1.85                 # rib springing inset from the cell corner
DOOR_ZS = 10.0           # doorway arch (Lancet) springing at the lane edge x = 2
WARM = (1.0, 0.4, 0.1)
COLD = (0.56, 0.44, 1.0)
LANE_Z = (0.3, 7.0)      # lane height band above the room floor


def J(rnd, s):
    return rnd.uniform(-s, s)


def parch(x0, x1, zs, lan, t):
    """pointed (two-centred) arch intrados from (x0, zs) over the apex to (x1, zs); t 0..1."""
    r = (x1 - x0) / 2.0
    R = max(r, 2.0 * r * lan)
    a_ap = math.acos(max(-1.0, min(1.0, (r - R) / R)))
    def left(tt):
        a = math.pi + (2.0 * tt) * (a_ap - math.pi)
        return (x0 + R + R * math.cos(a), zs + R * math.sin(a))
    if t <= 0.5:
        return left(t)
    x, z = left(1.0 - t)
    return (x0 + x1 - x, z)


def arch_apex(x0, x1, zs, lan):
    return parch(x0, x1, zs, lan, 0.5)[1]


def arch_pts(x0, x1, zs, lan, n=16):
    return [parch(x0, x1, zs, lan, i / n) for i in range(n + 1)]


def rot_cell(q, c=8.0):
    return M((c, c, 0.0), rz=q * math.pi / 2) @ M((-c, -c, 0.0))


def shell(A, mat, grid, th=0.35):
    """a closed thin shell from a grid of bottom-surface points grid[i][j]: bottom + top (+th along z) + rims."""
    ni, nj = len(grid), len(grid[0])
    top = [[(p[0], p[1], p[2] + th) for p in row] for row in grid]
    P = A.P(mat)
    for i in range(ni - 1):
        for j in range(nj - 1):
            P.face_tiled([A.T(grid[i][j]), A.T(grid[i][j + 1]), A.T(grid[i + 1][j + 1]), A.T(grid[i + 1][j])])
            P.face_tiled([A.T(top[i][j]), A.T(top[i + 1][j]), A.T(top[i + 1][j + 1]), A.T(top[i][j + 1])])
    for i in range(ni - 1):
        for j in (0, nj - 1):
            P.face_tiled([A.T(grid[i][j]), A.T(grid[i + 1][j]), A.T(top[i + 1][j]), A.T(top[i][j])])
    for j in range(nj - 1):
        for i in (0, ni - 1):
            P.face_tiled([A.T(grid[i][j]), A.T(top[i][j]), A.T(top[i][j + 1]), A.T(grid[i][j + 1])])


def sphere(A, mat, c, r, segs=6, sq=1.0):
    A.lathe(mat, [(0.01, -r * sq), (r * 0.7, -r * 0.72 * sq), (r, 0.0), (r * 0.7, r * 0.72 * sq), (0.01, r * sq)], segs=segs,
            center=c)


def water(A, x0, x1, y0, y1, z_top, th=0.06):
    A.box("Water", ((x0 + x1) / 2, (y0 + y1) / 2, z_top - th / 2), (x1 - x0, y1 - y0, th), bev=0.0, front_axis="z")


def wall_frame(A):
    """switch to the kit wall frame for a SOUTH-edge piece: local x along the wall, local y = depth with the room face
    at y = 0 facing -Y local (= +Y in the cell), z up."""
    A.push(M((C, T, 0.0), rz=math.pi))


# ===================================================================================================  FLOORS
def flag_field(A, rnd, x0, x1, y0, y1, skip=None, z_top=0.0, sink=0.0):
    """a field of big worn flagstones on a mortar bed.  skip(cx, cy) -> True drops a flag (water shows)."""
    y = y0
    while y < y1 - 0.4:
        h = min(rnd.uniform(2.4, 3.8), y1 - y)
        if y1 - (y + h) < 1.2:
            h = y1 - y
        x = x0 + (rnd.uniform(0.0, 1.4) if rnd.random() < 0.5 else 0.0)
        if x > x0:
            w0 = x - x0
            A.box("StoneAtlas", (x0 + w0 / 2, y + h / 2, z_top - 0.2), (w0 - 0.1, h - 0.1, 0.4), bev=0.06,
                  front_axis="z", cell=rnd.randrange(12))
        while x < x1 - 0.4:
            w = min(rnd.uniform(2.6, 4.4), x1 - x)
            if x1 - (x + w) < 1.2:
                w = x1 - x
            cx, cy = x + w / 2, y + h / 2
            if not (skip and skip(cx, cy)):
                dz = J(rnd, 0.025) - (sink if rnd.random() < 0.15 else 0.0)
                A.box("StoneAtlas", (cx, cy, z_top - 0.2 + dz), (w - 0.1, h - 0.1, 0.4), bev=0.07, front_axis="z",
                      rot=(J(rnd, 0.008), J(rnd, 0.008), J(rnd, 0.01)), cell=rnd.randrange(12) if rnd.random() < 0.8 else rnd.randrange(12, 16))
            x += w
        y += h


def Flags(A):
    """worn wet flagstones; a couple of sunk flags hold black water."""
    rnd = A.rnd
    A.box("Mortar", (8, 8, -0.6), (C, C, 1.0), bev=0.0, front_axis="z")             # bed, top -0.1 (joints)
    sunk = []
    def skip(cx, cy):
        if 3.0 < cx < 13.0 and rnd.random() < 0.06 and len(sunk) < 2:
            sunk.append((cx, cy)); return True
        return False
    flag_field(A, rnd, 0.0, C, 0.0, C, skip=skip, sink=0.04)
    for cx, cy in sunk:                                                                 # puddles in the gaps
        A.box("StoneAtlas", (cx, cy, -0.32), (2.4, 2.4, 0.3), bev=0.05, front_axis="z", cell=rnd.randrange(12, 16))
        water(A, cx - 1.5, cx + 1.5, cy - 1.4, cy + 1.4, -0.05)
    for k in range(7):                                                                  # moss in the damp joints
        side = rnd.randrange(4); d = rnd.uniform(0.3, 2.0); s = rnd.uniform(1.0, 15.0)
        x, y = [(s, d), (C - d, s), (s, C - d), (d, s)][side]
        GS.moss_tuft(A, rnd, x, y, 0.0, rnd.uniform(0.3, 0.6))
    A.collider((8, 8, -0.5), (C, C, 1.0))


def Flooded(A):
    """half the floor is gone under black standing water; the remaining flags stand just proud of it."""
    rnd = A.rnd
    A.box("Mortar", (8, 8, -0.9), (C, C, 1.0), bev=0.0, front_axis="z")
    water(A, 0.0, C, 0.0, C, -0.08, th=0.05)
    flag_field(A, rnd, 0.0, C, 0.0, C, skip=lambda cx, cy: rnd.random() < 0.38, sink=0.03)
    for k in range(12):                                     # drowned rubble and bone breaking the surface
        x, y = rnd.uniform(0.8, 15.2), rnd.uniform(0.8, 15.2)
        if 2.5 < x < 13.5 and rnd.random() < 0.7:
            continue
        s = rnd.uniform(0.3, 0.8)
        GS.rough_block(A, rnd, (x, y, -0.12), (s * 1.4, s, s * 0.6), yaw=rnd.uniform(0, 3), tilt=(J(rnd, 0.3), J(rnd, 0.3)))
    for k in range(5):
        x = rnd.choice((rnd.uniform(0.4, 1.8), rnd.uniform(14.2, 15.6))); y = rnd.uniform(1.0, 15.0)
        A.tube("Bone", [(x, y, -0.06), (x + J(rnd, 0.9), y + rnd.uniform(0.8, 1.5), -0.02)], 0.1, segs=5)
    A.collider((8, 8, -0.55), (C, C, 1.0))


def Grate(A):
    """a junction floor: a stone-kerbed sump of black water under a wrought-iron grate (walk on it)."""
    rnd = A.rnd
    s0, s1 = 3.4, 12.6
    A.box("Mortar", (8, 8, -0.6), (C, C, 1.0), bev=0.0, front_axis="z")
    flag_field(A, rnd, 0.0, C, 0.0, C, skip=lambda cx, cy: (s0 - 0.6) < cx < (s1 + 0.6) and (s0 - 0.6) < cy < (s1 + 0.6))
    # kerb ring (top flush with the floor)
    for (cx, cy, sx, sy) in (((s0 + s1) / 2, s0 - 0.45, s1 - s0 + 1.8, 0.9), ((s0 + s1) / 2, s1 + 0.45, s1 - s0 + 1.8, 0.9),
                             (s0 - 0.45, 8, 0.9, s1 - s0), (s1 + 0.45, 8, 0.9, s1 - s0)):
        A.box("StoneAtlas", (cx, cy, -0.35), (sx, sy, 0.7), bev=0.08, front_axis="z", cell=rnd.randrange(12, 16))
    # sump: walls down to -2.6, black water at -1.6
    for (cx, cy, sx, sy) in (((s0 + s1) / 2, s0 + 0.15, s1 - s0, 0.3), ((s0 + s1) / 2, s1 - 0.15, s1 - s0, 0.3),
                             (s0 + 0.15, 8, 0.3, s1 - s0), (s1 - 0.15, 8, 0.3, s1 - s0)):
        A.box("Mortar", (cx, cy, -1.6), (sx, sy, 2.0), bev=0.0)
    water(A, s0 + 0.3, s1 - 0.3, s0 + 0.3, s1 - 0.3, -1.55)
    for k in range(6):
        GS.rough_block(A, rnd, (rnd.uniform(s0 + 1, s1 - 1), rnd.uniform(s0 + 1, s1 - 1), -1.58), (0.7, 0.5, 0.3),
                       yaw=rnd.uniform(0, 3))
    # the grate: frame + bars both ways, rivets at the crossings
    for z_, (a, b) in ((-0.1, (s0, s1)),):
        for t in (s0 + 0.1, s1 - 0.1):
            A.box("Iron", ((a + b) / 2, t, z_), (b - a, 0.22, 0.2), bev=0.02)
            A.box("Iron", (t, (a + b) / 2, z_), (0.22, b - a, 0.2), bev=0.02)
    n = 11
    for i in range(1, n):
        t = s0 + (s1 - s0) * i / n
        A.box("Iron", (t, 8, -0.1), (0.13, s1 - s0, 0.16), bev=0.015, grain=(0, 1, 0))
        A.box("Iron", (8, t, -0.15), (s1 - s0, 0.13, 0.12), bev=0.015, grain=(1, 0, 0))
    A.collider((8, 8, -0.5), (C, C, 1.0))


def Pool(A):
    """the arena apse floor: flags around a kerbed basin of black water (x 2..14, y 3..13.6), basin floor at -1.2."""
    rnd = A.rnd
    bx0, bx1, by0, by1 = 2.0, 14.0, 3.0, 13.6
    A.box("Mortar", (8, 8, -0.6), (C, C, 1.0), bev=0.0, front_axis="z")
    flag_field(A, rnd, 0.0, C, 0.0, C, skip=lambda cx, cy: bx0 - 0.4 < cx < bx1 + 0.4 and by0 - 0.4 < cy < by1 + 0.4)
    A.box("Mortar", ((bx0 + bx1) / 2, (by0 + by1) / 2, -1.45), (bx1 - bx0, by1 - by0, 0.5), bev=0.0, front_axis="z")
    water(A, bx0 + 0.4, bx1 - 0.4, by0 + 0.4, by1 - 0.4, -0.35)
    # kerb: coped stones 0.7 high, 0.8 wide
    def kerb(x0, x1, y0, y1):
        L = max(x1 - x0, y1 - y0); along_x = (x1 - x0) >= (y1 - y0)
        n = max(1, int(L / 2.2)); seg = L / n
        for i in range(n):
            if along_x:
                c = (x0 + seg * (i + 0.5), (y0 + y1) / 2); sz = (seg - 0.08, y1 - y0)
            else:
                c = ((x0 + x1) / 2, y0 + seg * (i + 0.5)); sz = (x1 - x0, seg - 0.08)
            A.box("StoneAtlas", (c[0], c[1], -0.25), (sz[0], sz[1], 1.9), bev=0.1, cell=rnd.randrange(12, 16))
            A.box("Limestone", (c[0], c[1], 0.62), (sz[0] + 0.12, sz[1] + 0.12, 0.18), bev=0.06)
    kerb(bx0 - 0.4, bx1 + 0.4, by0 - 0.4, by0 + 0.4); kerb(bx0 - 0.4, bx1 + 0.4, by1 - 0.4, by1 + 0.4)
    kerb(bx0 - 0.4, bx0 + 0.4, by0 + 0.4, by1 - 0.4); kerb(bx1 - 0.4, bx1 + 0.4, by0 + 0.4, by1 - 0.4)
    for k in range(10):
        GS.moss_tuft(A, rnd, rnd.uniform(bx0, bx1), rnd.choice((by0 - 0.5, by1 + 0.5)), 0.7, rnd.uniform(0.3, 0.55))
    for (cx, cy, sx, sy) in (((bx0 + bx1) / 2, by0 / 2, C, by0 - 0.4), ((bx0 + bx1) / 2, (by1 + 0.4 + C) / 2, C, C - by1 - 0.4),
                             ((bx0 - 0.4) / 2, (by0 + by1) / 2, bx0 - 0.4, by1 - by0), ((bx1 + 0.4 + C) / 2, (by0 + by1) / 2, C - bx1 - 0.4, by1 - by0)):
        A.collider((cx, cy, -0.5), (sx, sy, 1.0))
    for (cx, cy, sx, sy) in (((bx0 + bx1) / 2, by0, bx1 - bx0 + 0.8, 0.8), ((bx0 + bx1) / 2, by1, bx1 - bx0 + 0.8, 0.8),
                             (bx0, (by0 + by1) / 2, 0.8, by1 - by0), (bx1, (by0 + by1) / 2, 0.8, by1 - by0)):
        A.collider((cx, cy, 0.0), (sx, sy, 1.4))
    A.collider(((bx0 + bx1) / 2, (by0 + by1) / 2, -1.45), (bx1 - bx0, by1 - by0, 0.5))


# ===================================================================================================  VAULT
def Vault(A, zs=ZS, breach=False):
    """quadripartite rib vault over one cell: edge ribs on all four sides (transverse arches, with a soffit band to the
    cell edge so two cells read as one fat arch), diagonal ribs to a carved boss, domical web shells.  breach=True:
    the north-east webs and boss have fallen in; a rough shaft climbs to a cold light."""
    rnd = A.rnd
    apex = arch_apex(E, C - E, zs, LAN)
    zc = apex + 0.9
    yr = E - 0.1
    boss = Vector((8.0, 8.0, zc))
    def diag(u, corner):
        c = Vector(corner)
        p = c.lerp(Vector((8.0, 8.0, 0.0)), u)
        return Vector((p.x, p.y, zs + (zc - zs) * math.sqrt(max(0.0, 1.0 - (1.0 - u) ** 2))))
    for q in range(4):
        broken = breach and q in (1, 2)
        A.push(rot_cell(q))
        # springer block over the corner shaft
        A.box("StoneAtlas", (E - 0.35, E - 0.35, zs + 0.45), (1.5, 1.5, 0.9), bev=0.1, cell=rnd.randrange(12))
        # edge rib + soffit band to the cell edge
        pts = arch_pts(E, C - E, zs, LAN, 18)
        A.tube("Limestone", [(x, yr, z) for x, z in pts], 0.38, segs=6)
        grid = [[(x, 0.0, z + 0.18), (x, yr - 0.2, z + 0.18)] for x, z in pts]
        shell(A, "Limestone", grid, th=0.45)
        # diagonal rib (SW corner -> boss)
        dpts = [diag(u / 12.0, (E, E, 0.0)) for u in range(13)]
        if broken and q == 1:
            dpts = dpts[:7]
        A.tube("Limestone", [tuple(p) for p in dpts], 0.3, segs=6)
        if broken and q == 1:
            GS.jag_cyl(A, rnd, "Limestone", dpts[-1].x, dpts[-1].y, 0.3, dpts[-1].z - 0.2, dpts[-1].z + 0.3, 0.25, segs=6)
        # web: from the edge rib to the two diagonals (SW half and SE half), domical bulge
        nt, ns = 12, 5
        wgrid = []
        cut = [rnd.uniform(0.2, 0.55) for _ in range(nt + 1)] if broken else None
        for i in range(nt + 1):
            t = i / nt
            ex, ez = parch(E, C - E, zs, LAN, t)
            ep = Vector((ex, yr + 0.05, ez + 0.32))
            dp = diag(min(1.0, 2.0 * t), (E, E, 0.0)) if t <= 0.5 else diag(min(1.0, 2.0 * (1.0 - t)), (C - E, E, 0.0))
            dp = dp + Vector((0, 0, 0.22))
            row = []
            for j in range(ns + 1):
                s = j / ns
                if cut is not None:
                    s = s * cut[i]
                p = ep.lerp(dp, s) + Vector((0, 0, 0.7 * math.sin(math.pi * s) * math.sin(math.pi * t)))
                row.append(tuple(p))
            wgrid.append(row)
        shell(A, "Limestone", wgrid, th=0.35)
        A.pop()
    if not breach:
        A.lathe("Limestone", [(0.01, -0.75), (0.55, -0.62), (0.85, -0.3), (0.95, 0.0), (0.7, 0.25), (0.01, 0.3)], segs=10,
                center=(8, 8, zc - 0.15))
        for k in range(6):                                                       # carved leaves round the boss
            a = 2 * math.pi * k / 6
            A.box("Limestone", (8 + 0.85 * math.cos(a), 8 + 0.85 * math.sin(a), zc - 0.35), (0.7, 0.32, 0.18),
                  rot=(0.35, 0, a), bev=0.06)
    else:
        # a ragged shaft climbing out of the hole: rough rock ring, capped high above (closed to the void)
        cx, cy = 10.5, 10.5
        for ring in range(7):
            z = zc - 0.5 + ring * 1.8
            n = 9
            for k in range(n):
                a = 2 * math.pi * (k + 0.5 * (ring % 2)) / n
                r = 3.6 + J(rnd, 0.4)
                GS.rough_block(A, rnd, (cx + r * math.cos(a), cy + r * math.sin(a), z), (2.6, 1.4, 1.9), yaw=a + math.pi / 2,
                               tilt=(J(rnd, 0.2), J(rnd, 0.2)))
        A.box("StoneAtlas", (cx, cy, zc + 12.8), (9.5, 9.5, 1.2), bev=0.3, cell=rnd.randrange(12))
        for k in range(14):                                                      # hanging roots and drips of moss
            a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(2.6, 3.4)
            x0, y0, z0 = cx + r * math.cos(a), cy + r * math.sin(a), zc + rnd.uniform(-0.3, 4.0)
            L = rnd.uniform(1.5, 4.5)
            A.tube("Bark", [(x0, y0, z0), (x0 + J(rnd, 0.5), y0 + J(rnd, 0.5), z0 - L * 0.5), (x0 + J(rnd, 0.8), y0 + J(rnd, 0.8), z0 - L)],
                   rnd.uniform(0.04, 0.09), segs=4)
        A.light((cx, cy, zc + 9.0), colour=COLD, power=2600, roblox_range=40, brightness=1.6, radius=2.5, kind="cold")


def HighVault(A):
    Vault(A, zs=HZS)


def Breach(A):
    Vault(A, zs=ZS, breach=True)


# ===================================================================================================  CORNERS + PIERS
def shaft_stack(A, rnd, x, y, r, z0, z1, mat="Limestone", flare=0.18):
    """a colonnette: base (plinth + torus), the shaft, a bell capital with an abacus (the capital sits above the lane)."""
    A.lathe(mat, [(r + flare, 0.0), (r + flare, 0.45), (r + flare * 0.5, 0.62), (r + flare * 0.75, 0.78), (r + 0.03, 0.95)], segs=8,
            center=(x, y, z0), cap_bot=False)
    A.lathe(mat, [(r, 0.0), (r, z1 - z0 - 2.0)], segs=8, center=(x, y, z0 + 0.95), cap_top=False, cap_bot=False)
    A.lathe(mat, [(r, 0.0), (r + 0.06, 0.15), (r + 0.3, 0.8), (r + 0.42, 0.95), (r + 0.42, 1.1), (0.01, 1.12)], segs=8,
            center=(x, y, z1 - 1.05))


def Inner(A, zs=ZS):
    """engaged corner shaft cluster in the SW corner: an ashlar core with a big diagonal shaft and two small ones,
    carrying the springer of the vault ribs.  Footprint x, y < 2.0 below the capitals (the 12-stud lane stays clear)."""
    rnd = A.rnd
    z = 0.0
    while z < zs - 0.2:
        h = min(rnd.uniform(0.95, 1.3), zs - z)
        A.box("StoneAtlas", (0.75, 0.75, z + h / 2), (1.5, 1.5, h - 0.06), bev=0.07, cell=kit.stone_cell(A, rnd, 0.75, z))
        z += h
    A.box("StoneAtlas", (0.92, 0.92, 0.35), (1.84, 1.84, 0.7), bev=0.1, cell=rnd.randrange(12, 16))
    shaft_stack(A, rnd, 1.38, 1.38, 0.36, 0.0, zs, flare=0.16)
    shaft_stack(A, rnd, 0.35, 1.55, 0.22, 0.0, zs, flare=0.14)
    shaft_stack(A, rnd, 1.55, 0.35, 0.22, 0.0, zs, flare=0.14)
    A.box("Limestone", (1.05, 1.05, zs + 0.1), (2.15, 2.15, 0.25), bev=0.05)
    GS.moss_tuft(A, rnd, 1.6, 0.5, 0.0, 0.3)
    A.collider((0.95, 0.95, zs / 2), (1.9, 1.9, zs))


def HighInner(A):
    Inner(A, zs=HZS)


def Outer(A, zs=ZS):
    """free-standing corner pier for a corner where both edges are open: an octagonal core with four shafts.
    Footprint (0..1.9)^2 so the 12-stud lanes of both open edges pass beside it."""
    rnd = A.rnd
    c = 0.95
    A.box("StoneAtlas", (c, c, 0.35), (1.9, 1.9, 0.7), bev=0.12, cell=rnd.randrange(12, 16))
    A.lathe("Limestone", [(0.66, 0.0), (0.66, zs)], segs=8, center=(c, c, 0.0), cap_bot=False, rot=(0, 0, math.pi / 8))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        shaft_stack(A, rnd, c + 0.62 * math.cos(a), c + 0.62 * math.sin(a), 0.2, 0.0, zs, flare=0.12)
    A.box("Limestone", (1.05, 1.05, zs + 0.1), (2.15, 2.15, 0.25), bev=0.05)
    A.collider((c, c, zs / 2), (1.9, 1.9, zs))


def Pillar(A, zs=HZS):
    """the arena's free pier, centred on (8, 8): a round core with eight shafts, octagonal plinth (radius 1.85, so a
    12-stud lane still passes between two piers 16 apart)."""
    rnd = A.rnd
    A.lathe("StoneAtlas", [(1.85, 0.0), (1.85, 0.9), (1.6, 1.1)], segs=8, center=(8, 8, 0.0), cap_bot=False, rot=(0, 0, math.pi / 8))
    z = 1.1
    while z < zs - 1.0:                                   # drums
        h = rnd.uniform(1.6, 2.4)
        GS.drum(A, "Limestone", 8, 8, 1.15, z, min(h, zs - 1.0 - z), segs=12)
        z += h
    for k in range(8):
        a = 2 * math.pi * k / 8
        shaft_stack(A, rnd, 8 + 1.3 * math.cos(a), 8 + 1.3 * math.sin(a), 0.3, 0.9, zs)
    A.lathe("Limestone", [(1.5, 0.0), (2.2, 0.9), (2.4, 1.2), (0.01, 1.25)], segs=12, center=(8, 8, zs - 0.4))
    for k in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        GS.moss_tuft(A, rnd, 8 + 1.9 * math.cos(a), 8 + 1.9 * math.sin(a), 0.0, rnd.uniform(0.35, 0.6))
    A.collider((8, 8, zs / 2), (3.2, 3.2, zs))


# ===================================================================================================  WALLS (south edge)
def lunette(A, zs, carve=True):
    """(in the wall frame) the infill under the edge rib above the springing, with a carved blind roundel."""
    pts = arch_pts(E, C - E, zs, LAN, 18)
    A.panel("Limestone", [(x, z) for x, z in pts], [], 0.05, T)
    if carve:
        cz = zs + 0.45 * (arch_apex(E, C - E, zs, LAN) - zs)
        r = 1.9
        A.tube("Limestone", [(8 + r * math.cos(2 * math.pi * k / 20), -0.05, cz + r * math.sin(2 * math.pi * k / 20)) for k in range(20)],
               0.2, segs=6, closed=True)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            ox, oz = 8 + 0.8 * math.cos(a), cz + 0.8 * math.sin(a)
            A.tube("Limestone", [(ox + 0.62 * math.cos(2 * math.pi * m / 12), -0.02, oz + 0.62 * math.sin(2 * math.pi * m / 12))
                                 for m in range(12)], 0.1, segs=5, closed=True)
        A.lathe("Limestone", [(0.01, 0.0), (0.32, 0.05), (0.22, 0.25), (0.01, 0.3)], segs=8, center=(8, 0.05, cz), rot=(math.pi / 2, 0, 0))


def wall_dressing(A, rnd, H, tide=2.4, door=False):
    kit.decal(A, "GrimeBase", 0.3, C - 0.3, tide, 0.0, y=-0.34)                     # the tide line: water stood here
    for k in range(3):
        x0 = rnd.uniform(0.5, 11.0)
        kit.decal(A, "GrimeStreak", x0, x0 + rnd.uniform(2.0, 4.5), H - 0.6, rnd.uniform(2.0, 5.0), y=-0.42)
    for k in range(5):
        GS.moss_tuft(A, rnd, rnd.choice((rnd.uniform(0.5, 1.6), rnd.uniform(14.4, 15.5))) if door else rnd.uniform(2.0, 14.0), -0.25, 0.0,
                     rnd.uniform(0.3, 0.42))


def Wall(A, zs=ZS):
    """heavy wet ashlar: battered plinth, a string course, a corbelled cornice at the springing, a tide line, an iron
    ring and a hanging length of chain."""
    rnd = A.rnd
    wall_frame(A)
    kit.stone_wall(A, C, zs, T, [], inner=None, seed=rnd.randrange(10 ** 6), plinth=True, strings=(6.4,), cornice=True)
    lunette(A, zs)
    wall_dressing(A, rnd, zs)
    rx, rz = rnd.uniform(4.0, 12.0), 5.2
    A.lathe("Iron", [(0.22, 0.0), (0.18, 0.15)], segs=6, center=(rx, -0.25, rz + 0.5), rot=(math.pi / 2, 0, 0))
    A.tube("Iron", [(rx + 0.4 * math.sin(2 * math.pi * k / 12), -0.45, rz + 0.4 * math.cos(2 * math.pi * k / 12)) for k in range(12)],
           0.07, segs=5, closed=True)
    for i in range(7):                                                                # a short chain hanging from it
        z = rz - 0.55 - i * 0.36
        if i % 2 == 0:
            pts = [(rx + 0.12 * math.cos(2 * math.pi * k / 8), -0.45, z + 0.2 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
        else:
            pts = [(rx, -0.45 + 0.12 * math.cos(2 * math.pi * k / 8), z + 0.2 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
        A.tube("Iron", pts, 0.045, segs=4, closed=True)
    A.pop()


def skull(A, rnd, c, s=1.0):
    """a skull set in the bone wall, face out (-Y): a rounded cranium, a sloped brow ridge, cheekbones narrowing to
    the maxilla, deep sockets (dark recesses, not dots).  About a fifth are broken: the face gone, the brain case open."""
    x, y, z = c
    s *= 0.8
    A.lathe("Bone", [(0.01, -0.22 * s), (0.24 * s, -0.17 * s), (0.31 * s, 0.02 * s), (0.29 * s, 0.22 * s), (0.17 * s, 0.36 * s),
                     (0.01, 0.4 * s)], segs=8, center=(x, y + 0.04 * s, z), lean=(J(rnd, 0.04), 0.0))
    if rnd.random() < 0.8:
        A.box("Bone", (x, y - 0.2 * s, z + 0.03 * s), (0.5 * s, 0.16 * s, 0.1 * s), rot=(-0.35, 0, 0), bev=0.04 * s)      # brow
        for sx in (-1, 1):                                                                                    # cheekbones
            A.box("Bone", (x + sx * 0.15 * s, y - 0.2 * s, z - 0.16 * s), (0.14 * s, 0.14 * s, 0.12 * s), rot=(0, 0, sx * 0.4),
                  bev=0.04 * s)
            A.box("Soot", (x + sx * 0.1 * s, y - 0.17 * s, z - 0.06 * s), (0.13 * s, 0.1 * s, 0.11 * s), bev=0.03 * s)
        A.box("Bone", (x, y - 0.2 * s, z - 0.25 * s), (0.2 * s, 0.13 * s, 0.14 * s), rot=(0.25, 0, 0), bev=0.04 * s)    # maxilla
        A.box("Soot", (x, y - 0.25 * s, z - 0.15 * s), (0.05 * s, 0.06 * s, 0.07 * s), bev=0.0)                        # nasal
    else:
        A.box("Soot", (x, y - 0.24 * s, z), (0.3 * s, 0.05, 0.22 * s), bev=0.02)


def bone_bay(A, rnd, o):
    """pack a recessed bay (kit opening dict, wall frame) with long bones in courses and rows of skulls."""
    x0, x1 = o["x"] + 0.12, o["x"] + o["w"] - 0.12
    A.box("Mortar", ((x0 + x1) / 2, T - 0.12, o["z"] + o["h"] / 2), (x1 - x0 + 0.2, 0.24, o["h"]), bev=0.0)     # back
    A.box("Soot", ((x0 + x1) / 2, 0.75, o["z"] + o["h"] / 2), (x1 - x0, 0.9, o["h"] - 0.2), bev=0.0)           # dark fill
    z = o["z"] + 0.1; k = 0
    while True:
        top = min(kit.intrados_z(o, x0 + 0.4), kit.intrados_z(o, x1 - 0.4))
        if k % 3 == 2:
            if z + 0.75 > top:
                break
            n = int((x1 - x0) / 0.82)
            for i in range(n):
                xs = x0 + (i + 0.5) * (x1 - x0) / n + J(rnd, 0.08)
                if z + 0.4 < kit.intrados_z(o, xs) - 0.25:
                    skull(A, rnd, (xs, 0.42, z + 0.32), s=rnd.uniform(0.9, 1.08))
            z += 0.78
        else:
            if z + 0.34 > top:
                break
            x = x0 + rnd.uniform(-0.3, 0.2)
            while x < x1 - 0.5:
                L = rnd.uniform(1.4, 2.4); r = rnd.uniform(0.13, 0.17)
                xa, xb = max(x, x0), min(x + L, x1)
                zz = z + r + J(rnd, 0.03)
                if zz + r < kit.intrados_z(o, (xa + xb) / 2) - 0.1 and xb - xa > 0.5:
                    yy = rnd.uniform(0.18, 0.32)
                    A.tube("Bone", [(xa, yy, zz), (xb, yy + J(rnd, 0.05), zz + J(rnd, 0.04))], r, segs=5)
                    for xe in (xa, xb):
                        if x0 + 0.05 < xe < x1 - 0.05:
                            sphere(A, "Bone", (xe, yy, zz), r * 1.45, segs=5)
                x += L + rnd.uniform(-0.1, 0.12)
            z += 0.34
        k += 1


def Ossuary(A, zs=ZS):
    """an ossuary wall: two tall pointed bays packed with long bones and rows of skulls, in a dressed ashlar frame."""
    rnd = A.rnd
    wall_frame(A)
    bays = [dict(x=1.9, w=5.5, z=1.1, h=8.4, arch=True, lancet=0.7), dict(x=8.6, w=5.5, z=1.1, h=8.4, arch=True, lancet=0.7)]
    kit.stone_wall(A, C, zs, T, bays, inner=None, seed=rnd.randrange(10 ** 6), plinth=True, strings=(), cornice=True,
                   colliders=False)
    for o in bays:
        bone_bay(A, rnd, o)
    lunette(A, zs)
    wall_dressing(A, rnd, zs, tide=1.6)
    A.collider((C / 2, T / 2, zs / 2), (C, T, zs))
    A.pop()


def cresset(A, rnd, x, z, out=1.25):
    """(wall frame) a wrought-iron cresset on a bracket: a basket of coals with a small fire.  Warm accent."""
    A.box("Iron", (x, -0.06, z - 0.6), (0.6, 0.12, 1.6), bev=0.02)
    A.tube("Iron", [(x, -0.1, z - 1.2), (x, -out * 0.6, z - 0.6), (x, -out, z - 0.05)], 0.07, segs=5)
    A.tube("Iron", [(x, -0.1, z + 0.1), (x, -out, z + 0.1)], 0.07, segs=5)
    A.lathe("Iron", [(0.12, 0.0), (0.55, 0.3), (0.6, 0.55), (0.52, 0.6), (0.45, 0.4), (0.1, 0.12)], segs=10, center=(x, -out, z))
    for i in range(14):
        a = rnd.uniform(0, 2 * math.pi); d = 0.4 * math.sqrt(rnd.random())
        GS.rough_block(A, rnd, (x + d * math.cos(a), -out + d * math.sin(a), z + 0.45), (0.2, 0.17, 0.12), yaw=rnd.uniform(0, 3),
                       mat=("Ember" if rnd.random() < 0.5 else "Soot"), jag=0.25)
    GS.flame_cards(A, rnd, x, -out, z + 0.5, 6, w=(0.25, 0.5), hh=(0.6, 1.3), spread=0.25)
    A.light((x, -out, z + 1.1), colour=WARM, power=170, roblox_range=22, brightness=1.4, radius=0.35, kind="warm")
    kit.decal(A, "GrimeStreak", x - 0.7, x + 0.7, z + 3.2, z + 0.4, y=-0.4)                        # soot above


def Sluice(A, zs=ZS):
    """a culvert wall: a low round-arched outfall with an iron grille, black water running in from behind, a carved
    spout above weeping a wet stain, and a wall cresset (the warm accent)."""
    rnd = A.rnd
    wall_frame(A)
    cul = dict(x=5.6, w=4.8, z=0.0, h=4.4, arch=True, round=True)
    kit.stone_wall(A, C, zs, T, [cul], inner=None, seed=rnd.randrange(10 ** 6), plinth=True, strings=(6.4,), cornice=True,
                   colliders=False)
    lunette(A, zs)
    water(A, cul["x"], cul["x"] + cul["w"], -0.2, T + 2.0, -0.25)                   # water inside the culvert
    A.box("Mortar", (cul["x"] + cul["w"] / 2, T + 1.0, -0.6), (cul["w"], 2.4, 0.5), bev=0.0)
    A.box("Soot", (cul["x"] + cul["w"] / 2, T + 2.0, 2.2), (cul["w"], 0.2, 4.6), bev=0.0)             # black depth
    for sgn in (-1, 1):                                                                              # tunnel cheeks
        A.box("Mortar", (cul["x"] + cul["w"] / 2 + sgn * (cul["w"] / 2 + 0.1), T + 1.0, 2.2), (0.2, 2.4, 4.6), bev=0.0)
    A.box("Mortar", (cul["x"] + cul["w"] / 2, T + 1.0, 4.5), (cul["w"] + 0.4, 2.4, 0.2), bev=0.0)
    for i in range(7):                                                                               # the grille
        x = cul["x"] + 0.45 + i * (cul["w"] - 0.9) / 6
        top = kit.intrados_z(cul, x) - 0.05
        A.box("Iron", (x, 0.6, top / 2 - 0.2), (0.14, 0.14, top + 0.4), bev=0.02, grain=(0, 0, 1))
    for zb in (1.0, 2.6):
        A.box("Iron", (cul["x"] + cul["w"] / 2, 0.52, zb), (cul["w"] - 0.2, 0.08, 0.2), bev=0.01)
    # spout: a projecting carved block with a lip, wet stain under it
    A.box("Limestone", (8.0, -0.4, 8.2), (1.3, 1.1, 0.9), bev=0.12)
    A.lathe("Limestone", [(0.3, 0.0), (0.22, 0.3)], segs=8, center=(8.0, -0.95, 8.0), rot=(math.pi / 2, 0, 0))
    kit.decal(A, "GrimeStreak", 7.2, 8.8, 7.8, 4.6, y=-0.45)
    cresset(A, rnd, 13.0, 8.7)
    wall_dressing(A, rnd, zs, tide=2.0)
    A.collider((C / 2, T / 2, zs / 2), (C, T, zs))
    A.pop()


def Ruin(A, zs=ZS):
    """a collapsed wall: the ashlar stands to a ragged 4-9 studs, fallen blocks at its foot, and behind it the raw rock
    face of the cave the river broke into (closed behind, so nothing looks into the void)."""
    rnd = A.rnd
    wall_frame(A)
    kit.stone_wall(A, C, 3.6, T, [], inner=None, seed=rnd.randrange(10 ** 6), plinth=True, colliders=False)
    # ragged stepped ends of worn blocks
    for (x0, x1, top) in ((0.0, 3.4, 9.0), (3.4, 5.6, 6.0), (11.8, 16.0, 7.4), (9.8, 11.8, 4.8)):
        z = 3.6
        while z < top - 0.4:
            h = rnd.uniform(1.0, 1.4)
            x = x0
            while x < x1 - 0.3:
                w = min(rnd.uniform(1.4, 2.4), x1 - x)
                GS.worn_block(A, rnd, (x + w / 2, T / 2, z + h / 2), (w - 0.06, T, h - 0.06), yaw=J(rnd, 0.04))
                x += w
            z += h
    # fallen blocks at the foot (inside y < 2 of the cell = local y > -0.4) and spilling outward behind
    for k in range(14):
        if k < 6:                                          # at the foot, inside the 2-stud wall band
            s = rnd.uniform(0.5, 0.8)
            GS.worn_block(A, rnd, (rnd.uniform(1.0, 15.0), -0.05, s * 0.3), (s * 1.3, s * 0.9, s * 0.7), yaw=J(rnd, 0.3),
                          tilt=(J(rnd, 0.2), J(rnd, 0.2)))
        else:                                              # spilled outward over the broken top
            s = rnd.uniform(0.6, 1.4)
            GS.worn_block(A, rnd, (rnd.uniform(1.0, 15.0), rnd.uniform(T, T + 1.4), s * 0.35 + 3.6), (s * 1.6, s, s * 0.8),
                          yaw=rnd.uniform(0, 3), tilt=(J(rnd, 0.3), J(rnd, 0.3)))
    # rock face behind (local y T+1.6 .. T+2.4), full height to the vault
    for zz in range(0, 20, 2):
        for xx in range(0, 16, 3):
            GS.rough_block(A, rnd, (xx + 1.5 + J(rnd, 0.6), T + 2.0 + J(rnd, 0.25), zz + 1.0), (3.6, 1.2, 2.6),
                           yaw=J(rnd, 0.25), tilt=(J(rnd, 0.2), J(rnd, 0.2)), jag=0.3)
    for k in range(6):
        x0 = rnd.uniform(1, 15)
        A.tube("Bark", [(x0, T + 1.3, 18.0), (x0 + J(rnd, 0.6), T + 1.0, 14.0), (x0 + J(rnd, 0.9), T + 0.8, rnd.uniform(6, 11))],
               rnd.uniform(0.05, 0.12), segs=4)
    for k in range(6):
        GS.moss_tuft(A, rnd, rnd.uniform(1, 15), -0.2, 0.0, rnd.uniform(0.3, 0.45))
    A.collider((C / 2, T / 2, zs / 2), (C, T, zs))                                    # keeps everyone in the room
    A.pop()


# ===================================================================================================  CLOSURES
def door_arch_pts(n=14):
    return arch_pts(2.0, 14.0, DOOR_ZS, LAN, n)


def Lancet(A, zs=ZS):
    """the open closure: a dressed doorway in the transverse plane of an edge - jamb piers x 0..2 / 14..16 to the
    springing at 10, a voussoir ring (lancet, clear x 2..14, apex 17.4) under the vault's edge rib, a hood mould."""
    rnd = A.rnd
    wall_frame(A)
    for x0, x1 in ((0.0, 2.0), (14.0, 16.0)):
        z = 0.0; k = 0
        while z < DOOR_ZS - 0.2:
            h = min(rnd.uniform(1.0, 1.35), DOOR_ZS - z)
            w = 0.35 if k % 2 else 0.0
            kit.through_stone(A, x0 - (w if x0 == 0 else 0), x1 + (w if x1 == C else 0), z + 0.04, z + h - 0.04, T, rnd,
                              out_d=0.3, in_d=0.05, ext_in=False)
            z += h; k += 1
        A.box("Limestone", ((x0 + x1) / 2, T / 2 - 0.1, DOOR_ZS + 0.15), (x1 - x0 + 0.5, T + 0.6, 0.3), bev=0.06)   # impost
    inner = door_arch_pts(14)
    # voussoirs: radial offset of the intrados
    def off(i, d):
        x, z = inner[i]
        xa, za = inner[max(0, i - 1)]; xb, zb = inner[min(len(inner) - 1, i + 1)]
        tx, tz = xb - xa, zb - za; L = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / L, tx / L                                                   # outward normal (left of travel)
        if nz < 0:
            nx, nz = -nx, -nz
        if i == 0:
            nx, nz = -1.0, 0.0
        if i == len(inner) - 1:
            nx, nz = 1.0, 0.0
        return (x + nx * d, z + nz * d)
    for i in range(len(inner) - 1):
        q = [inner[i], inner[i + 1], off(i + 1, 1.0), off(i, 1.0)]
        kit.wedge_stone(A, q, T, rnd, out_d=0.32, in_d=0.0, ext_in=False)
    A.tube("Limestone", [(off(i, 1.25)[0], -0.4, off(i, 1.25)[1]) for i in range(len(inner))], 0.17, segs=5)
    for i in (0, len(inner) - 1):                                                          # label stops
        x, z = off(i, 1.25)
        A.box("Limestone", (x, -0.4, z - 0.25), (0.45, 0.35, 0.5), bev=0.08)
    A.collider((1.0, T / 2, zs / 2), (2.0, T, zs))
    A.collider((15.0, T / 2, zs / 2), (2.0, T, zs))
    A.pop()


def Doors(A):
    """(gate closure) two iron-strapped plank leaves closing the Lancet opening, split at x = 8."""
    rnd = A.rnd
    wall_frame(A)
    pts = door_arch_pts(28)
    for side in (0, 1):
        if side == 0:
            arc = [(x, z - 0.05) for x, z in pts if x < 7.98]
            poly = [(2.05, 0.0), (7.98, 0.0), (7.98, arch_apex(2, 14, DOOR_ZS, LAN) - 0.12)] + arc[::-1]
        else:
            arc = [(x, z - 0.05) for x, z in pts if x > 8.02]
            poly = [(8.02, 0.0), (13.95, 0.0)] + arc[::-1] + [(8.02, arch_apex(2, 14, DOOR_ZS, LAN) - 0.12)]
        A.panel("DoorPlanks", poly, [], 0.55, 0.95)
    for zb in (1.6, 5.2, 8.8, 12.2):                                                     # straps with studs
        xs = [x for x, z in pts if z > zb + 0.3]
        if not xs:
            continue
        xa, xb = min(xs) + 0.1, max(xs) - 0.1
        for (a, b) in ((xa, 7.9), (8.1, xb)):
            if b - a < 0.4:
                continue
            A.box("Iron", ((a + b) / 2, 0.5, zb), (b - a, 0.08, 0.32), bev=0.02)
            for k in range(int((b - a) / 0.8)):
                A.lathe("Iron", [(0.07, 0.0), (0.05, 0.06)], segs=5, center=(a + 0.4 + k * 0.8, 0.46, zb), rot=(math.pi / 2, 0, 0))
    for x in (7.3, 8.7):
        A.tube("Iron", [(x + 0.3 * math.sin(2 * math.pi * k / 10), 0.38, 5.0 - 0.3 * math.cos(2 * math.pi * k / 10)) for k in range(10)],
               0.05, segs=4, closed=True)
    A.collider((8.0, 0.75, 8.0), (12.0, 0.6, 16.0))
    A.pop()


def Grille(A):
    """(portcullis closure) a wrought-iron grille of spiked bars and cross bands filling the Lancet opening."""
    wall_frame(A)
    o = dict(x=2, w=12, z=0, h=arch_apex(2, 14, DOOR_ZS, LAN), arch=True, lancet=LAN)
    for i in range(15):
        x = 2.4 + i * (11.2 / 14)
        top = kit.intrados_z(o, x) - 0.08
        A.box("Iron", (x, 0.85, top / 2 + 0.15), (0.16, 0.16, top - 0.3), bev=0.02, grain=(0, 0, 1))
        A.lathe("Iron", [(0.13, 0.0), (0.18, 0.2), (0.01, 0.55)], segs=4, center=(x, 0.85, 0.0), rot=(math.pi, 0, math.pi / 4))
    for zb in (1.4, 3.6, 5.8, 8.0, 10.2, 12.4, 14.6):
        xs = [2.4 + i * (11.2 / 14) for i in range(15) if kit.intrados_z(o, 2.4 + i * (11.2 / 14)) > zb + 0.3]
        if len(xs) < 2:
            continue
        A.box("Iron", ((xs[0] + xs[-1]) / 2, 0.85, zb), (xs[-1] - xs[0] + 0.3, 0.26, 0.2), bev=0.02)
    A.collider((8.0, 0.85, 8.0), (12.0, 0.5, 16.0))
    A.pop()


# ===================================================================================================  DESCENT
FLIGHT_TOP, FLIGHT_BOT, NSTEP = 3.5, 13.1, 16


def flight_zs(y):
    """springing of the sloped descent vault above the stair line (11 over the top landing, -1 over the bottom)."""
    if y <= FLIGHT_TOP - 0.5:
        return ZS
    if y >= FLIGHT_BOT + 0.5:
        return ZS - 12.0
    return ZS - 12.0 * (y - (FLIGHT_TOP - 0.5)) / (FLIGHT_BOT - FLIGHT_TOP + 1.0)


def Flight(A):
    """the entry stair down from the crypt: top landing at Z 0 (y 0..3.5), 16 risers of 0.75 to the bottom landing at
    Z -12 (y 13.1..16), under a sloped pointed vault with transverse ribs; walls are DescentWall pieces."""
    rnd = A.rnd
    flag_field(A, rnd, 1.6, 14.4, 0.0, FLIGHT_TOP, z_top=0.0)
    A.box("Mortar", (8, FLIGHT_TOP / 2, -0.6), (C, FLIGHT_TOP, 1.0), bev=0.0, front_axis="z")
    A.collider((8, FLIGHT_TOP / 2, -0.5), (C, FLIGHT_TOP, 1.0))
    run = (FLIGHT_BOT - FLIGHT_TOP) / NSTEP
    for i in range(NSTEP):
        y0 = FLIGHT_TOP + i * run
        zt = -(i + 1) * 0.75
        A.box("StoneAtlas", (8.0, y0 + run / 2 + 0.05, zt - 0.2), (12.8, run + 0.12, 0.4), bev=0.07, front_axis="z",
              cell=rnd.randrange(12) if rnd.random() < 0.7 else rnd.randrange(12, 16))
        A.box("Mortar", (8.0, y0 + run / 2, (zt - 0.4 - 12.6) / 2), (12.8, run, (zt - 0.4) + 12.6), bev=0.0)
        A.collider((8.0, y0 + run / 2, zt - 0.5), (C, run, 1.0))
        if rnd.random() < 0.35:
            GS.moss_tuft(A, rnd, rnd.choice((2.0, 14.0)), y0 + run / 2, zt, rnd.uniform(0.25, 0.4))
    flag_field(A, rnd, 1.6, 14.4, FLIGHT_BOT, C, z_top=-12.0)
    A.box("Mortar", (8, (FLIGHT_BOT + C) / 2, -12.6), (C, C - FLIGHT_BOT, 1.0), bev=0.0, front_axis="z")
    water(A, 1.7, 14.3, FLIGHT_BOT + 0.4, C, -12.06, th=0.04)                       # the water starts here
    A.collider((8, (FLIGHT_BOT + C) / 2, -12.5), (C, C - FLIGHT_BOT, 1.0))
    # sloped pointed vault: grid along y, profile across x (same arch as the corridor edge ribs)
    prof = arch_pts(E, C - E, 0.0, LAN, 14)
    ys = [i * 1.0 for i in range(17)]
    grid = [[(x, y, flight_zs(y) + z + 0.18) for x, z in prof] for y in ys]
    shell(A, "Limestone", grid, th=0.45)
    for y in (0.9, 5.4, 9.6, 15.1):
        A.tube("Limestone", [(x, y, flight_zs(y) + z) for x, z in prof], 0.38, segs=6)
    for y in (0.9, 15.1):                                                             # springer corbels on the end ribs
        for x in (E - 0.2, C - E + 0.2):
            A.box("StoneAtlas", (x, y, flight_zs(y) - 0.3), (1.2, 1.2, 0.8), bev=0.1, cell=rnd.randrange(12))
    A.light((8, 14.5, -12 + 3.0), colour=COLD, power=380, roblox_range=26, brightness=1.0, radius=1.5, kind="cold")


def DescentWall(A):
    """the stair's side wall (south edge frame): one 23-stud ashlar wall from Z -12 to the springing over the landing,
    with two cressets that light the stair (warm)."""
    rnd = A.rnd
    A.push(M((0, 0, -12.0)))
    wall_frame(A)
    kit.stone_wall(A, C, 23.0, T, [], inner=None, seed=rnd.randrange(10 ** 6), plinth=True, strings=(), cornice=False)
    kit.decal(A, "GrimeBase", 0.3, C - 0.3, 1.8, 0.0, y=-0.34)
    A.pop(); A.pop()
    # cressets: placed in the cell frame (the wall's room face is y = T, the stair runs along y on the E/W walls once
    # rotated, so the dressing for a side wall lives in DescentSide - see recipe); nothing else here.
    A.collider((8.0, T / 2, -0.5), (C, T, 23.0))


def DescentSide(A):
    """dressing for the stair's side walls: one cresset on the west wall high on the flight and one on the east wall
    low on it, each 8.8 studs above the tread under it (clear of the lane), lighting the way down (warm)."""
    rnd = A.rnd
    fl = lambda y: 0.0 if y <= FLIGHT_TOP else -12.0 if y >= FLIGHT_BOT else -12.0 * (y - FLIGHT_TOP) / (FLIGHT_BOT - FLIGHT_TOP)
    for x, y, rz in ((T, 4.6, math.pi / 2), (C - T, 11.4, -math.pi / 2)):
        A.push(M((x, y, 0.0), rz=rz))
        cresset(A, rnd, 0.0, fl(y) + 8.8, out=1.15)
        A.pop()


# ===================================================================================================  SET PIECES
def Saint(A):
    """(shrine) the Drowned Saint: a hooded stone figure, head bowed over a sword held point-down, standing in a raised
    basin of black water against the north wall (basin x 3..13, y 9.4..14.4); candles on two ledges in front."""
    rnd = A.rnd
    bx0, bx1, by0, by1 = 3.0, 13.0, 10.0, 14.4
    for (cx, cy, sx, sy) in (((bx0 + bx1) / 2, by0 + 0.35, bx1 - bx0, 0.7), ((bx0 + bx1) / 2, by1 - 0.2, bx1 - bx0, 0.4),
                             (bx0 + 0.35, (by0 + by1) / 2, 0.7, by1 - by0), (bx1 - 0.35, (by0 + by1) / 2, 0.7, by1 - by0)):
        A.box("StoneAtlas", (cx, cy, 0.45), (sx, sy, 0.9), bev=0.08, cell=rnd.randrange(12, 16))
        A.box("Limestone", (cx, cy, 0.95), (sx + 0.1, sy + 0.1, 0.12), bev=0.04)
    water(A, bx0 + 0.7, bx1 - 0.7, by0 + 0.7, by1 - 0.4, 0.72)
    A.box("Mortar", ((bx0 + bx1) / 2, (by0 + by1) / 2, 0.3), (bx1 - bx0 - 1.2, by1 - by0 - 1.0, 0.6), bev=0.0)
    sx, sy = 8.0, 12.4
    A.box("StoneAtlas", (sx, sy, 1.4), (2.6, 2.4, 1.4), bev=0.14, cell=rnd.randrange(12, 16))       # plinth
    A.box("Limestone", (sx, sy, 2.18), (2.9, 2.7, 0.2), bev=0.06)
    z0 = 2.28
    A.lathe("Limestone", [(1.35, 0.0), (1.42, 0.25), (1.2, 1.6), (1.0, 3.2), (1.08, 4.3), (1.22, 4.95), (0.95, 5.45), (0.42, 5.65),
                          (0.01, 5.7)], segs=14, center=(sx, sy, z0))
    for k in range(9):                                                               # robe folds
        a = math.pi * (0.15 + 0.7 * k / 8) + math.pi
        A.tube("Limestone", [(sx + 1.25 * math.cos(a), sy + 1.25 * math.sin(a), z0 + 0.1), (sx + 1.02 * math.cos(a), sy + 1.02 * math.sin(a), z0 + 2.8),
                             (sx + 1.1 * math.cos(a), sy + 1.1 * math.sin(a), z0 + 4.5)], 0.12, segs=5)
    A.lathe("Limestone", [(0.01, -0.1), (0.62, 0.05), (0.74, 0.5), (0.66, 1.0), (0.4, 1.32), (0.01, 1.4)], segs=12,
            center=(sx, sy - 0.25, z0 + 5.35), lean=(0.0, -0.45))                            # hood, bowed forward
    A.box("Soot", (sx, sy - 0.95, z0 + 5.7), (0.62, 0.1, 0.7), bev=0.08, rot=(0.35, 0, 0))   # the shadow under the hood
    for sg in (-1, 1):                                                               # arms to the clasped hands
        A.tube("Limestone", [(sx + sg * 1.05, sy - 0.1, z0 + 4.9), (sx + sg * 0.95, sy - 0.7, z0 + 3.7), (sx + sg * 0.25, sy - 1.05, z0 + 3.95)],
               0.28, segs=6)
    sphere(A, "Limestone", (sx, sy - 1.1, z0 + 3.95), 0.36, segs=7)
    A.box("Iron", (sx, sy - 1.2, z0 + 1.55), (0.36, 0.08, 3.3), bev=0.03)            # blade, point on the plinth
    A.box("Iron", (sx, sy - 1.2, z0 + 3.35), (1.3, 0.16, 0.16), bev=0.03)            # cross guard
    A.box("Iron", (sx, sy - 1.15, z0 + 4.4), (0.14, 0.14, 0.7), bev=0.02)
    for k in range(7):
        GS.moss_tuft(A, rnd, sx + J(rnd, 1.2), sy - 1.0 + J(rnd, 0.3), z0 + rnd.uniform(0.0, 0.5), rnd.uniform(0.25, 0.4))
    for x in (4.0, 12.0):                                                            # candle ledges in front
        A.push(M((x, 9.5, 0.0)))
        GS.candle_group(A, seed=rnd.randrange(1000), n=4)
        A.pop()
    A.light((sx, sy - 3.0, 9.5), colour=COLD, power=260, roblox_range=20, brightness=0.8, radius=1.0, kind="cold")
    A.collider(((bx0 + bx1) / 2, (by0 + by1) / 2, 0.5), (bx1 - bx0, by1 - by0, 1.0))
    A.collider((sx, sy, 4.5), (2.8, 2.6, 9.0))


def Sarcophagus(A):
    """(tomb) a chained sarcophagus with a knight's effigy on a two-step dais against the north wall (y >= 9.6)."""
    rnd = A.rnd
    A.box("StoneAtlas", (8.0, 12.0, 0.25), (11.0, 4.8, 0.5), bev=0.08, cell=rnd.randrange(12, 16))
    A.box("StoneAtlas", (8.0, 12.4, 0.75), (8.6, 4.0, 0.5), bev=0.08, cell=rnd.randrange(12))
    A.box("Limestone", (8.0, 12.2, 2.0), (6.6, 2.9, 2.0), bev=0.1)                    # chest
    for k in range(5):                                                               # blind arcade on the chest front
        x = 5.4 + k * 1.3
        A.box("Mortar", (x, 10.72, 2.0), (0.8, 0.08, 1.3), bev=0.0)
        A.lathe("Limestone", [(0.12, 0.0), (0.12, 1.4)], segs=6, center=(x + 0.65, 10.72, 1.25))
    A.box("Limestone", (8.0, 12.2, 3.2), (7.0, 3.3, 0.4), bev=0.12)                  # lid
    # effigy: a lying knight, hands on a sword
    A.lathe("Limestone", [(0.01, 0.0), (0.5, 0.2), (0.62, 1.2), (0.7, 2.4), (0.5, 3.4), (0.3, 4.4), (0.01, 4.6)], segs=10,
            center=(5.9, 12.2, 3.75), rot=(0, math.pi / 2, 0))
    sphere(A, "Limestone", (5.4, 12.2, 3.85), 0.45, segs=8)
    A.box("Iron", (8.1, 12.2, 4.35), (3.2, 0.16, 0.08), bev=0.02)
    A.box("Iron", (6.6, 12.2, 4.36), (0.12, 0.8, 0.1), bev=0.02)
    # chains round the chest and a padlock
    for x in (6.0, 10.0):
        path = [(x, 10.6, 1.0), (x, 10.6, 3.45), (x, 13.8, 3.45), (x, 13.8, 1.0)]
        links = []
        for a, b in zip(path, path[1:]):
            n = int(math.dist(a, b) / 0.38)
            for i in range(n):
                links.append(tuple(a[k] + (b[k] - a[k]) * (i + 0.5) / n for k in range(3)))
        for i, p in enumerate(links):
            if i % 2:
                A.tube("Iron", [(p[0] + 0.12 * math.cos(2 * math.pi * k / 8), p[1], p[2] + 0.2 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
                       0.045, segs=4, closed=True)
            else:
                A.tube("Iron", [(p[0], p[1] + 0.12 * math.cos(2 * math.pi * k / 8), p[2] + 0.2 * math.sin(2 * math.pi * k / 8)) for k in range(8)],
                       0.045, segs=4, closed=True)
    A.box("Iron", (8.0, 10.45, 2.4), (0.55, 0.22, 0.6), bev=0.05)
    for x in (3.3, 12.7):
        A.push(M((x, 10.6, 0.5)))
        GS.candle_group(A, seed=rnd.randrange(1000), n=3)
        A.pop()
    A.collider((8.0, 12.0, 0.5), (11.0, 4.8, 1.0))
    A.collider((8.0, 12.2, 2.3), (7.0, 3.3, 3.0))


def bell_chain(A, p0, p1, sag=0.0):
    n = int(math.dist(p0, p1) / 0.42)
    for i in range(n):
        t = (i + 0.5) / n
        p = [p0[k] + (p1[k] - p0[k]) * t for k in range(3)]
        p[0] += sag * math.sin(math.pi * t)
        if i % 2:
            pts = [(p[0] + 0.16 * math.cos(2 * math.pi * k / 8), p[1], p[2] + 0.26 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
        else:
            pts = [(p[0], p[1] + 0.16 * math.cos(2 * math.pi * k / 8), p[2] + 0.26 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
        A.tube("Iron", pts, 0.06, segs=4, closed=True)


def Bell(A):
    """(arena set piece, the north apse cell) the Drowned Bell: a great bell fallen from the vault, lying tilted and
    half-sunk in the kerbed pool, its broken oak yoke beside it and its snapped chains still hanging from the boss.
    Clear of the fight floor: everything sits in y >= 3.4 of this cell (the pool)."""
    rnd = A.rnd
    bx, by = 8.0, 9.2
    A.push(M((bx, by, -1.35), rx=math.radians(-24), ry=math.radians(8)))
    A.lathe("Iron", [(3.7, 0.0), (4.05, 0.25), (3.95, 0.55), (3.35, 1.3), (2.75, 2.9), (2.5, 4.8), (2.4, 6.4), (2.0, 7.3), (1.1, 7.75),
                     (0.01, 7.8)], segs=24, center=(0, 0, 0))
    A.lathe("Soot", [(3.5, 0.02), (3.0, 1.2), (2.3, 3.2), (1.7, 5.2), (0.01, 6.0)], segs=18, center=(0, 0, 0.0), cap_bot=False)
    for z, r in ((0.9, 3.62), (5.3, 2.47), (6.7, 2.32)):                             # cast bands
        A.tube("Iron", [(r * math.cos(2 * math.pi * k / 28), r * math.sin(2 * math.pi * k / 28), z) for k in range(28)], 0.1, segs=5, closed=True)
    for k in range(4):                                                               # crown loops (canons)
        a = 2 * math.pi * k / 4
        A.tube("Iron", [(0.55 * math.cos(a) + 0.4 * math.cos(a) * math.cos(t) * 0, 0.55 * math.sin(a), 7.75 + 0.0) for t in (0,)] +
               [(0.55 * math.cos(a) * (1 - math.sin(math.pi * t / 6)), 0.55 * math.sin(a) * (1 - math.sin(math.pi * t / 6)), 7.75 + 0.9 * math.sin(math.pi * t / 6))
                for t in range(1, 7)], 0.16, segs=6)
    A.pop()
    # broken yoke: two great oak beams with iron straps, one across the kerb
    for (c, yaw, tilt, L) in (((3.6, 6.2, 0.3), 0.5, 0.18, 7.5), ((12.6, 10.8, 0.1), -0.25, -0.1, 6.0)):
        A.box("Timber", c, (L, 1.0, 1.0), rot=(tilt, 0, yaw), bev=0.08)
        for d in (-L * 0.3, L * 0.3):
            A.box("Iron", (c[0] + d * math.cos(yaw), c[1] + d * math.sin(yaw), c[2] + d * math.sin(-tilt) * 0), (0.25, 1.1, 1.1),
                  rot=(tilt, 0, yaw), bev=0.02)
    # snapped chains hanging from the vault boss (arena springing 20, boss ~ 29.3) toward the bell
    zb = arch_apex(E, C - E, HZS, LAN) + 0.9
    bell_chain(A, (7.4, 8.0, zb - 0.5), (7.2, 8.3, 13.0), sag=0.3)
    bell_chain(A, (8.6, 8.0, zb - 0.5), (9.0, 8.6, 16.5), sag=-0.2)
    for k in range(9):
        GS.moss_tuft(A, rnd, bx + J(rnd, 3.2), by + J(rnd, 3.0), -0.3, rnd.uniform(0.35, 0.6))
    A.light((8.0, 8.0, zb - 3.0), colour=COLD, power=1800, roblox_range=40, brightness=1.4, radius=2.0, kind="cold")
    A.collider((bx, by, 2.5), (8.6, 7.4, 5.0))


def Brazier(A):
    """a tall iron brazier with a live fire (gothic kit brazier on a stone foot): the arena's warm accents."""
    rnd = A.rnd
    A.box("StoneAtlas", (0, 0, 0.3), (2.6, 2.6, 0.6), bev=0.1, cell=rnd.randrange(12, 16))
    A.push(M((0, 0, 0.6)))
    GS.brazier(A, seed=rnd.randrange(1000))
    A.pop()


def HighWall(A, door=False, lit=False):
    """the arena's wall (south-edge frame): 20 studs of ashlar to the high springing, a string at 6.4, a blind arcade of
    three lancets in the upper tier, a cornice, the lunette under the high edge rib.  door=True opens the central
    12 x 17.4 doorway (the arena's south port)."""
    rnd = A.rnd
    wall_frame(A)
    ops = []
    if door:
        ops.append(dict(x=2.0, w=12.0, z=0.0, h=arch_apex(2, 14, DOOR_ZS, LAN), arch=True, lancet=LAN))
    else:
        for k in range(3):
            ops.append(dict(x=2.0 + k * 4.2, w=3.4, z=11.6, h=7.0, arch=True, lancet=0.8))
    kit.stone_wall(A, C, HZS, T, ops, inner=None, seed=rnd.randrange(10 ** 6), plinth=True, strings=(6.4, 11.0), cornice=True,
                   colliders=False)
    if not door:
        for o in ops:                                                                # blind: dark recess with a colonnette
            A.box("Mortar", (o["x"] + o["w"] / 2, T - 0.15, o["z"] + o["h"] / 2), (o["w"] + 0.1, 0.3, o["h"]), bev=0.0)
            A.lathe("Limestone", [(0.16, 0.0), (0.16, 4.6)], segs=6, center=(o["x"] + o["w"] / 2, T - 0.5, o["z"]))
        A.collider((C / 2, T / 2, HZS / 2), (C, T, HZS))
    else:
        A.collider((1.0, T / 2, HZS / 2), (2.0, T, HZS))
        A.collider((15.0, T / 2, HZS / 2), (2.0, T, HZS))
    lunette(A, HZS)
    if lit:
        cresset(A, rnd, 8.0, 8.4, out=1.25)
    wall_dressing(A, rnd, HZS, door=door)
    A.pop()


def HighDoor(A):
    HighWall(A, door=True)


def HighWallLit(A):
    HighWall(A, lit=True)


# ===================================================================================================  REGISTRY
# kind: floor (walk surface, skipped by the lane test), edge, corner, vault, free (set piece / pier)
PARTS = {
    "Flags": (Flags, "floor"), "Flooded": (Flooded, "floor"), "Grate": (Grate, "floor"), "Pool": (Pool, "floor"),
    "Wall": (Wall, "edge"), "Ossuary": (Ossuary, "edge"), "Sluice": (Sluice, "edge"), "Ruin": (Ruin, "edge"),
    "Lancet": (Lancet, "edge"), "Doors": (Doors, "edge"), "Grille": (Grille, "edge"),
    "Inner": (Inner, "corner"), "Outer": (Outer, "corner"),
    "Vault": (Vault, "vault"), "Breach": (Breach, "vault"),
    "Flight": (Flight, "floor"), "DescentWall": (DescentWall, "edge"), "DescentSide": (DescentSide, "edge"),
    "Saint": (Saint, "free"), "Sarcophagus": (Sarcophagus, "free"),
    "HighWall": (HighWall, "edge"), "HighWallLit": (HighWallLit, "edge"), "HighDoor": (HighDoor, "edge"), "HighInner": (HighInner, "corner"),
    "HighVault": (HighVault, "vault"), "Pillar": (Pillar, "free"), "Bell": (Bell, "free"), "Brazier": (Brazier, "free"),
}
SEED = {n: 7000 + 37 * i for i, n in enumerate(PARTS)}


def corners(kinds):
    """corner pieces for a one-cell room: kinds = (SW, SE, NE, NW) part names."""
    pos = [(0, 0, 0, 0), (16, 0, 0, 1), (16, 16, 0, 2), (0, 16, 0, 3)]
    return [[k, [float(p[0]), float(p[1]), float(p[2]), p[3]]] for k, p in zip(kinds, pos)]


def edge(part, side, z=0.0):
    p = {"S": (0, 0, 0), "E": (16, 0, 1), "N": (16, 16, 2), "W": (0, 16, 3)}[side]
    return [part, [float(p[0]), float(p[1]), float(z), p[2]]]


def at(part, x=0.0, y=0.0, z=0.0, q=0):
    return [part, [float(x), float(y), float(z), q]]


def sanctum():
    ch = []
    floors = {(1, 2): "Pool", (0, 0): "Flooded", (2, 0): "Flooded", (1, 1): "Flags"}
    for i in range(3):
        for j in range(3):
            ch.append(at(floors.get((i, j), "Flags"), 16 * i, 16 * j))
            ch.append(at("HighVault", 16 * i, 16 * j))
    for i in range(3):
        ch.append(at("HighDoor" if i == 1 else "HighWall", 16 * i, 0, 0, 0))                # south
        ch.append(at("HighWall", 16 * i + 16, 48, 0, 2))                                    # north
        ch.append(at("HighWallLit" if i == 1 else "HighWall", 48, 16 * i, 0, 1))             # east
        ch.append(at("HighWallLit" if i == 1 else "HighWall", 0, 16 * i + 16, 0, 3))         # west
    seen = set()
    for i in range(3):
        for j in range(3):
            walls = {"S": j == 0, "N": j == 2, "W": i == 0, "E": i == 2}
            for (cx, cy, q, need) in ((0, 0, 0, ("S", "W")), (16, 0, 1, ("S", "E")), (16, 16, 2, ("N", "E")), (0, 16, 3, ("N", "W"))):
                if walls[need[0]] or walls[need[1]]:
                    key = (16 * i + cx, 16 * j + cy, q, i, j)
                    if key not in seen:
                        seen.add(key)
                        ch.append(at("HighInner", 16 * i + cx, 16 * j + cy, 0, q))
    for (x, y) in ((16, 16), (32, 16), (16, 32), (32, 32)):
        ch.append(at("Pillar", x - 8, y - 8))
    ch.append(at("Bell", 16, 32))
    for (x, y) in ((5.5, 5.5), (42.5, 5.5), (11.0, 36.0), (37.0, 36.0)):
        ch.append(at("Brazier", x, y))
    return ch


I4 = ["Inner"] * 4
RECIPES = {
    "Straight": [at("Flags"), at("Vault"), edge("Ossuary", "E"), edge("Wall", "W"), edge("Lancet", "S")] + corners(I4),
    "Moonwell": [at("Flooded"), at("Breach"), edge("Sluice", "E"), edge("Ruin", "W")] + corners(I4),
    "Turn": [at("Flags"), at("Vault"), edge("Wall", "S"), edge("Ossuary", "W")] + corners(["Inner", "Inner", "Outer", "Inner"]),
    "Tee": [at("Flags"), at("Vault"), edge("Sluice", "N")] + corners(["Outer", "Outer", "Inner", "Inner"]),
    "Cross": [at("Grate"), at("Vault")] + corners(["Outer"] * 4),
    "Shrine": [at("Flags"), at("Vault"), edge("Wall", "E"), edge("Wall", "N"), edge("Ossuary", "W"), edge("Lancet", "S"), at("Saint")] + corners(I4),
    "Tomb": [at("Flags"), at("Vault"), edge("Ossuary", "E"), edge("Wall", "N"), edge("Ossuary", "W"), edge("Lancet", "S"), at("Sarcophagus")]
            + corners(I4),
    "Gate": [edge("Lancet", "S"), edge("Doors", "S")],
    "Portcullis": [edge("Lancet", "S"), edge("Grille", "S")],
    "Descent": [at("Flight"), edge("DescentWall", "E"), edge("DescentWall", "W"), at("DescentSide"),
                edge("Lancet", "S"), edge("Grille", "S")] + [at("Inner", 0, 0, 0, 0), at("Inner", 16, 0, 0, 1), at("Inner", 16, 16, -12.0, 2),
                                                             at("Inner", 0, 16, -12.0, 3)],
    "Sanctum": sanctum(),
}
# dressing variants of the same shape (same ports): sample entries may carry a variant index
VARIANTS = {
    "Straight": [[at("Flags"), at("Vault"), edge("Sluice", "E"), edge("Ossuary", "W")] + corners(I4),
                 [at("Flooded"), at("Vault"), edge("Wall", "E"), edge("Ossuary", "W"), edge("Lancet", "S")] + corners(I4)],
    "Moonwell": [[at("Flooded"), at("Breach"), edge("Ruin", "E"), edge("Ossuary", "W")] + corners(I4)],
}
SIDES = {"Straight": "SN", "Moonwell": "SN", "Turn": "EN", "Cross": "SENW", "Tee": "SEW", "Tomb": "S", "Shrine": "S", "Descent": "SN",
         "Sanctum": "S"}

# the proof: the crypt's nine placements (same cells -> DungeonConfig.Rooms cell numbers carry over unchanged), plus a
# branch that proves Turn, Cross, Tomb and both closures (see layout.py)
SAMPLE = json.load(open(os.path.join(HERE, "sample.json")))


# ===================================================================================================  BUILD
def recipe_of(name, variant):
    if variant and name in VARIANTS:
        return VARIANTS[name][variant - 1]
    return RECIPES[name]


def build_part(A, name, mat4):
    """build part `name` into asset A under mat4 with its own deterministic random stream."""
    fn, kind = PARTS[name]
    saved = A.rnd
    A.rnd = random.Random(SEED[name])
    A.push(mat4)
    fn(A)
    A.pop()
    A.rnd = saved


def vcount(A):
    return {m: len(p.v) for m, p in A.parts.items()}


def placement_matrix(p):
    x, y, z, q = p
    return M((x, y, z), rz=q * math.pi / 2)


def lane_boxes(name, ports):
    """room-local lane boxes (x0, x1, y0, y1, z0, z1) before rotation."""
    z0, z1 = LANE_Z
    if name == "Descent":                       # follows the stair: 1-stud slices, floor-relative heights
        fl = lambda y: 0.0 if y <= FLIGHT_TOP else -12.0 if y >= FLIGHT_BOT else -12.0 * (y - FLIGHT_TOP) / (FLIGHT_BOT - FLIGHT_TOP)
        return [(2.0, 14.0, max(1.7, y), y + 1.0, fl(y + 1.0) + z0, fl(y) + z1) for y in range(0, 16)]
    if name == "Sanctum":
        return [(18.0, 30.0, 0.0, 30.0, z0, z1), (8.0, 40.0, 18.6, 29.4, z0, z1)]
    b = []
    for s in ports:
        b.append({"S": (2.0, 14.0, 0.0, 10.0), "N": (2.0, 14.0, 6.0, 16.0), "E": (6.0, 16.0, 2.0, 14.0), "W": (0.0, 10.0, 2.0, 14.0)}[s] + (z0, z1))
    if len(ports) == 1:
        b = [(2.0, 14.0, 0.0, 8.4, z0, z1)]
    return b


def build():
    hm.reset()
    os.makedirs(os.path.join(BUILD, "parts"), exist_ok=True)
    os.makedirs(os.path.join(BUILD, "source"), exist_ok=True)
    t0 = time.time()
    coll = bpy.data.collections.new("Kit"); bpy.context.scene.collection.children.link(coll)
    parts_meta = {}
    # ---- parts, one asset each (origin = the cell's SW floor corner)
    for name, (fn, kind) in PARTS.items():
        A = hm.Asset(name, seed=SEED[name])
        build_part(A, name, Matrix.Identity(4))
        root, objs = A.finish(coll)
        tri = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}
        assert max(tri.values()) <= hm.TRI_LIMIT, (name, tri)
        hm.export_fbx(root, os.path.join(BUILD, "parts", name + ".fbx"))
        parts_meta[name] = dict(kind=kind, triangles=sorted(tri.values(), reverse=True), meshes=tri,
                                lights=[[[round(v, 3) for v in L["p"]], L["w"], [round(c, 3) for c in L["c"]], L["range"], L["brightness"], L.get("kind")]
                                        for L in A.lights],
                                colliders=[[[round(v, 3) for v in c["c"]], [round(abs(v), 3) for v in c["s"]], round(math.degrees(c["yaw"]), 2)]
                                           for c in A.cols])
        for o in [root] + objs:
            bpy.data.objects.remove(o, do_unlink=True)
        print(f"PART {name}: {sum(tri.values())} tris in {len(tri)} meshes (max {max(tri.values())}), "
              f"{len(A.lights)} lights, {len(A.cols)} colliders")
    # ---- the proof source: one asset per placement (meshes stay inside the room's own cells)
    src = []
    lane_fail = []
    for idx, ent in enumerate(SAMPLE["placements"]):
        name, pl = ent[0], ent[1]
        variant = ent[2] if len(ent) > 2 else 0
        aname = f"P{idx:02d}{name}"
        A = hm.Asset(aname, seed=idx)
        Mp = placement_matrix(pl)
        solids = []
        for child, cp in recipe_of(name, variant):
            before = vcount(A)
            ncol = len(A.cols)
            build_part(A, child, Mp @ placement_matrix(cp))
            if PARTS[child][1] != "floor":
                for m, p in A.parts.items():
                    if m not in ("GrimeStreak", "GrimeBase"):          # flat decal cards on the wall face: no collision
                        solids.extend((child, m, v) for v in p.v[before.get(m, 0):])
            for c in A.cols[ncol:]:
                c["part"] = child; c["solid"] = PARTS[child][1] != "floor"
        # lane test: solid geometry + solid colliders against the room's lane boxes (world space)
        if name in SIDES:
            inv = Mp.inverted()
            for (x0, x1, y0, y1, z0, z1) in lane_boxes(name, SIDES[name]):
                hits = {}
                for child, m, v in solids:
                    lv = inv @ Vector(v)
                    if x0 < lv.x < x1 and y0 < lv.y < y1 and z0 < lv.z < z1:
                        d = min(lv.x - x0 if x0 > 0.01 else 99, x1 - lv.x if x1 < 15.99 else 99, lv.y - y0 if y0 > 0.01 else 99, y1 - lv.y if y1 < 15.99 else 99)
                        if d > 0.08:                  # a graze under 0.08 (a moss cushion edge) is not a block
                            k = (child, m); hits[k] = max(hits.get(k, 0), round(d, 2))
                for c in A.cols:
                    if not c["solid"]:
                        continue
                    lc = inv @ Vector(c["c"]); h = [abs(s) / 2 for s in c["s"]]
                    yaw = c["yaw"] - pl[3] * math.pi / 2
                    hx = abs(math.cos(yaw)) * h[0] + abs(math.sin(yaw)) * h[1]
                    hy = abs(math.sin(yaw)) * h[0] + abs(math.cos(yaw)) * h[1]
                    if lc.x + hx > x0 + 1e-3 and lc.x - hx < x1 - 1e-3 and lc.y + hy > y0 + 1e-3 and lc.y - hy < y1 - 1e-3 \
                            and lc.z + h[2] > z0 and lc.z - h[2] < z1:
                        lane_fail.append((aname, c["part"], [round(v, 2) for v in c["c"]]))
                if hits:
                    lane_fail.append((aname, (x0, x1, y0, y1), sorted(hits.items(), key=lambda kv: -kv[1])[:6]))
        root, objs = A.finish(coll)
        tri = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}
        assert max(tri.values()) <= hm.TRI_LIMIT, (aname, tri)
        hm.export_fbx(root, os.path.join(BUILD, "source", aname + ".fbx"))
        meshes = []
        for o in objs:
            vs = [o.matrix_world @ v.co for v in o.data.vertices]
            lo = Vector([min(v[k] for v in vs) for k in range(3)]); hi = Vector([max(v[k] for v in vs) for k in range(3)])
            c = (lo + hi) / 2
            meshes.append(dict(name=o.name, tris=tri[o.name], centre=[round(c.x, 3), round(c.z, 3), round(-c.y, 3)]))
        cols = [dict(pos=[round(c["c"][0], 3), round(c["c"][2], 3), round(-c["c"][1], 3)],
                     size=[round(abs(c["s"][0]), 3), round(abs(c["s"][2]), 3), round(abs(c["s"][1]), 3)],
                     yaw_deg=round(math.degrees(c["yaw"]), 2), part=c["part"], walk=not c["solid"]) for c in A.cols]
        lights = [dict(pos=[round(L["p"][0], 3), round(L["p"][2], 3), round(-L["p"][1], 3)], color=[int(255 * min(1, v)) for v in L["c"]],
                       range=L["range"], brightness=L["brightness"], kind=L.get("kind", "int")) for L in A.lights]
        src.append(dict(index=idx, asset=aname, room=name, placement=pl, variant=variant, tris=sum(tri.values()), meshes=meshes,
                        colliders=cols, lights=lights))
        print(f"PLACE {aname}: {sum(tri.values())} tris, {len(objs)} meshes, {len(cols)} colliders, {len(lights)} lights")
        if MODE == "build":
            for o in [root] + objs:
                bpy.data.objects.remove(o, do_unlink=True)
    json.dump(dict(parts=parts_meta, source=src, lane_fail=lane_fail, recipes=RECIPES, variants=VARIANTS, sides=SIDES, lane=dict(x=[2.0, 14.0], z=list(LANE_Z), boxes={n: lane_boxes(n, SIDES[n]) for n in SIDES})), open(os.path.join(BUILD, "meta.json"), "w"), indent=1)
    print("LANE", "PASS" if not lane_fail else f"FAIL {lane_fail[:12]}")
    print(f"BUILD done in {round(time.time() - t0, 1)} s")
    return coll


# ===================================================================================================  RENDER
def r15(at_xy, yaw=0.0, grey=(0.42, 0.42, 0.44), z0=0.0):
    J_ = json.load(open(R15J))
    m = bpy.data.materials.get("R15") or bpy.data.materials.new("R15")
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*grey, 1); b.inputs["Roughness"].default_value = 0.6
    foot = 0.342 - 0.312 / 2
    Mm = Matrix.Translation((at_xy[0], at_xy[1], z0 - foot)) @ Matrix.Rotation(yaw, 4, "Z")
    for p in J_["parts"]:
        if p["name"] == "HumanoidRootPart":
            continue
        sx, sy, sz = p["size"]; x, y, z = p["pos"]
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object; o.name = "R15_" + p["name"]
        o.data.transform(Matrix.Diagonal((sx, sz, sy, 1)))
        bev = o.modifiers.new("b", "BEVEL"); bev.width = 0.04; bev.segments = 2
        o.data.materials.append(m)
        o.matrix_world = Mm @ Matrix.Translation((x, -z, y))


def scene_setup(samples):
    import nightrender as NR
    for o in list(bpy.data.objects):             # factory startup: drop the default cube, light and camera
        bpy.data.objects.remove(o, do_unlink=True)
    NR.setup(samples=samples, res=(1600, 1000), exposure=0.0, moon_strength=0.0, sky_strength=0.0, ground=False,
             grade_rgb=(0.8, 0.3, 1.3))
    sc = bpy.context.scene
    w = sc.world; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.05, 0.025, 0.11, 1); bg.inputs["Strength"].default_value = float(os.environ.get("DR_WORLD", "2.5"))
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    for o in [o for o in bpy.data.objects if o.name == "Moon"]:
        bpy.data.objects.remove(o)
    # Roblox's Ambient stand-in: Cycles fast GI adds the violet world colour inside a short AO radius, so the deepest
    # crevices (rib joints, bone gaps) lift off pure black the way Studio's Ambient does
    try:
        sc.view_settings.look = os.environ.get("DR_LOOK", "AgX - Punchy")     # keeps fire orange instead of washed pink
    except TypeError:
        pass
    sc.cycles.use_fast_gi = True
    sc.cycles.fast_gi_method = "ADD"
    w.light_settings.ao_factor = float(os.environ.get("DR_AMB", "2.5"))
    w.light_settings.distance = 6.0
    return NR


def asset_lights(scale=1.0, warm=1.0):
    """Cycles point lights from every asset's light anchors (render watts).  warm scales the fire lights only."""
    for root in [o for o in bpy.data.objects if o.type == "EMPTY" and "lights" in o.keys()]:
        for L in json.loads(root["lights"]):
            ld = bpy.data.lights.new("L", "POINT"); ld.energy = L["w"] * scale * (warm if L.get("kind") != "cold" else 1.0)
            if L.get("kind") != "cold":
                ld.color = (1.0, 0.36, 0.08)          # fire: saturated so it survives the violet fill and AgX
                ld["fire_w"] = L["w"] * scale; ld.color = L["c"]; ld.shadow_soft_size = L["r"]
            lo = bpy.data.objects.new("L", ld); bpy.context.scene.collection.objects.link(lo); lo.location = L["p"]


def fill(loc, size, energy, colour=(0.6, 0.27, 1.0), rot=(0, 0, 0), name="Fill"):
    """render-only stand-in for Studio's violet Ambient: a soft area light (nothing exported)."""
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = energy; l.color = colour
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    return o


# per-shot exposure and fire strength (render only: Studio brightness comes from kit.json light anchors)
SHOT_LOOK = {"corridor": (1.5, 11.0), "arena": (0.8, 18.0), "descent": (1.2, 7.0)}


def render():
    samples = int(os.environ.get("DR_SAMPLES", "64"))
    only = os.environ.get("DR_ONLY", "")
    os.makedirs(REN, exist_ok=True)
    NR = scene_setup(samples)
    build()
    import nightrender as NR
    NR.no_card_shadows()
    asset_lights(scale=float(os.environ.get("DR_LSCALE", "1.0")), warm=float(os.environ.get("DR_WARM", "3.0")))
    sc = bpy.context.scene
    shots = {
        # corridor, eye level from the first Straight looking north (Straight -> Moonwell -> Tee junction)
        "corridor": ((8.4, 7.5, 5.25), (7.4, 44.0, 7.0), 24, [((9.6, 19.5), math.pi * 0.9)], [((8, 8, 15), (12, 12), 1400), ((8, 24, 15), (12, 12), 1100),
                                                                                       ((8, 40, 15), (12, 12), 1100), ((8, 56, 15), (12, 12), 1100), ((8, 72, 15), (12, 12), 1100)]),
        # boss arena from the south doorway: fight floor, piers, the bell in its pool
        "arena": ((8.0, 97.5, 6.4), (8.0, 138.0, 9.5), 20, [((6.2, 112.0), math.pi)], [((8, 112, 26), (40, 30), 9000), ((8, 135, 26), (40, 18), 5000)]),
        # the stair from the top landing
        "descent": ((8.0, -15.0, 17.2), (8.0, 2.0, 4.0), 22, [((8.8, -2.6), math.pi)], [((8, -8, 20), (12, 14), 1300), ((8, 6, 14), (12, 12), 1100), ((8, 22, 14), (12, 12), 1100)]),
    }
    for name, (loc, tgt, lens, actors, fills) in shots.items():
        if only and name not in only.split(","):
            continue
        for o in [o for o in bpy.data.objects if o.name.startswith(("R15_", "Fill"))]:
            bpy.data.objects.remove(o, do_unlink=True)
        for xy, yaw in actors:
            zf = 0.0
            r15(xy, yaw, z0=zf)
        for (c, s, e) in fills:
            fill(c, s, e)
            fill((c[0], c[1], 4.0 if name != "descent" else c[2] - 9.0), s, e * 0.6, rot=(math.pi, 0, 0))   # bounce up into the vault
        exp, warm = SHOT_LOOK[name]
        sc.view_settings.exposure = float(os.environ.get("DR_EXP", exp))
        for ld in bpy.data.lights:
            if "fire_w" in ld.keys():
                ld.energy = ld["fire_w"] * float(os.environ.get("DR_WARM", warm))
        NR.camera(loc, tgt, lens=lens)
        NR.render(os.path.join(REN, f"{name}.png"))
    print("RENDERS", sorted(os.listdir(REN)))


def render_sheet():
    """every part on a dark floor in rows, a blocky R15 for scale; labels drawn afterwards (sheet_labels.json)."""
    samples = int(os.environ.get("DR_SAMPLES", "64"))
    os.makedirs(REN, exist_ok=True)
    NR = scene_setup(samples)
    coll = bpy.data.collections.new("Sheet"); bpy.context.scene.collection.children.link(coll)
    rows = [["Flags", "Flooded", "Grate", "Pool", "Flight"],
            ["Wall", "Ossuary", "Sluice", "Ruin", "DescentWall"],
            ["Lancet", "Doors", "Grille", "Inner", "Outer"],
            ["Vault", "Breach", "Saint", "Sarcophagus", "Pillar"],
            ["HighWall", "HighDoor", "HighInner", "Bell", "Brazier", "HighWallLit"]]
    labels = []
    G = hm.Asset("Ground", seed=1)
    G.box("Mortar", (60, -70, -1.65), (500, 500, 1.0), bev=0.0, front_axis="z")
    G.finish(coll)
    pitch_x, pitch_y = 26.0, 34.0
    for r, row in enumerate(rows):
        for c, name in enumerate(row):
            A = hm.Asset(name, seed=SEED[name])
            ox, oy = (5 - c) * pitch_x, -r * pitch_y            # camera looks from +Y: reverse so the rows read left to right
            lift = 12.0 if name in ("Flight", "DescentWall") else 0.0          # the stair parts drop to Z -12
            build_part(A, name, M((ox, oy, lift)))
            root, objs = A.finish(coll)
            vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
            labels.append(dict(name=name, at=[(min(v.x for v in vs) + max(v.x for v in vs)) / 2, max(v.y for v in vs) + 1.5,
                                              max(-1.1, min(v.z for v in vs))]))
            for L in A.lights:
                ld = bpy.data.lights.new("L", "POINT"); ld.energy = L["w"]; ld.color = L["c"]; ld.shadow_soft_size = L["r"]
                lo = bpy.data.objects.new("L", ld); bpy.context.scene.collection.objects.link(lo); lo.location = L["p"]
    r15((-6.0, 8.0), 0.0)
    labels.append(dict(name="blocky R15", at=[-6.0, 10.5, -1.1]))
    import nightrender as NR
    NR.no_card_shadows()
    sun = bpy.data.lights.new("Key", "SUN"); sun.energy = 1.1; sun.color = (0.62, 0.5, 1.0); sun.angle = math.radians(12)
    so = bpy.data.objects.new("Key", sun); bpy.context.scene.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    fill((60, -70, 80), (240, 240), 60000, colour=(0.5, 0.36, 1.0), rot=(0, 0, 0))
    cam = NR.camera((66.0, 128.0, 78.0), (66.0, -62.0, -2.0), lens=30)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 2400, 1700
    sc.view_settings.exposure = float(os.environ.get("DR_EXP", "0.4"))
    from bpy_extras.object_utils import world_to_camera_view
    for L in labels:
        v = world_to_camera_view(sc, cam, Vector(L["at"]))
        L["px"] = [round(v.x * 2400), round((1 - v.y) * 1700)]
    json.dump(labels, open(os.path.join(BUILD, "sheet_labels.json"), "w"), indent=1)
    raw = os.path.join(BUILD, "kit_sheet_raw.png")
    NR.render(raw)
    try:                                         # labels with Pillow if Blender's Python has it, else label_sheet.py
        from PIL import Image, ImageDraw
    except ImportError:
        return
    label_sheet(raw, labels, os.path.join(REN, "kit_sheet.png"))


def label_sheet(raw, labels, out):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(raw).convert("RGB"); d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("georgia.ttf", 30)
    except OSError:
        f = ImageFont.load_default()
    for L in labels:
        x, y = L["px"]
        w = d.textlength(L["name"], font=f)
        d.rectangle((x - w / 2 - 8, y - 4, x + w / 2 + 8, y + 36), fill=(18, 12, 30))
        d.text((x - w / 2, y), L["name"], fill=(226, 214, 250), font=f)
    d.text((24, 20), "Drowned Ossuary kit - 16-stud cells, parts at their file origin (SW floor corner)", fill=(236, 226, 255), font=f)
    im.save(out)


if MODE == "build":
    build()
elif MODE == "render":
    render()
elif MODE == "sheet":
    render_sheet()
elif MODE == "scene":
    # the lit proof dungeon as a .blend (build/drowned_scene.blend, gitignored): the stage the Ossuary enemies are
    # rendered in (art/enemies/render_ossuary.py)
    scene_setup(int(os.environ.get("DR_SAMPLES", "64")))
    build()
    import nightrender as NR
    NR.no_card_shadows()
    asset_lights(scale=1.0, warm=3.0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, "drowned_scene.blend"))
    print("SCENE saved")
