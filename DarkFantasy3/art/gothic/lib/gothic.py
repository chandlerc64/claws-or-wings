"""gothic.py - the gothic dressing set for Dark Fantasy 3 (Hollowmere hub + ruins).  Each builder writes into an
hm.Asset in LOCAL coordinates: z = 0 is the ground, origin at the piece's base centre unless noted, studs.
Built on the town kit library (art/town/lib: hm, kit, props).  ART_DIRECTION v2: heavy, worn, inhabited-gothic;
no skulls, bones, cobwebs or gravestones in this set (7b); warmth = amber practicals, decay = grime, wet bases, moss.

Builders (signature -> footprint):
  pillar_broken(A, seed)        ~4.2 x 4.2 base, ~11 high; a fallen drum + chips lie to +X (to x = +6)
  ruin_wall_end(A, seed)        12 long (+X) x 4 thick (+Y), 14 high at x = 0 stepping down to one course at the broken end
  rubble_pile(A, seed, r=4.5)   round heap, radius r, ~2 high
  fence_iron(A, L=12, seed)     L along +X, curb 1.2 deep centred on y = 0, 7.4 high
  gate_iron(A, seed)            two piers + double gate, 14 wide (x -7..7), opening 9, piers 10 high
  brazier(A, seed)              tripod bowl r 1.6, 4.3 high, warm light + flames
  lantern_bracket(A, seed, mount=8.5)  wall plate at y = 0 (wall face) at z = mount, arm reaches -Y 2.6, lantern hangs
                                ~1.6 below; origin = the wall face at ground level
  banner_tattered(A, seed, mount=12.5)  wall rod at z = mount reaching -Y 3.2; cloth 3.6 x 8 hangs below it; origin =
                                the wall face at ground level
  clutter_stores(A, seed)       ~8 x 6 cluster: barrels, crates, sacks, a hay bale
  candle_group(A, seed)         stone ledge 2.6 x 1.4 x 1.2 with 4 candles, long drips, a wax pool
"""
import math, random
from mathutils import Vector, Matrix
import kit, props, hm
from kit import M, stone_cell, decal, face_stone

# materials this set adds (registered at runtime by build_gothic.py / any scene that uses the set)
STUDS = {"Limestone": 6.0, "Sacking": 2.5, "Hay": 3.0, "Banner": 1.0, "WaxOld": 1.2, "Moss": 2.0, "SootStain": 4.0}
ALPHA = {"Banner", "SootStain"}
OPEN = {"Banner"}
ROBLOX = {
    "Limestone": "SurfaceAppearance (Color/Normal/Roughness), tiling limestone for curved stone",
    "Sacking": "SurfaceAppearance, burlap", "Hay": "SurfaceAppearance, straw",
    "Banner": "SurfaceAppearance AlphaMode Transparency, MeshPart DoubleSided = true, CastShadow on",
    "WaxOld": "SurfaceAppearance, old tallow wax",
    "Moss": "SurfaceAppearance, cushion moss tufts (CanCollide off)",
    "SootStain": "decal card: SurfaceAppearance AlphaMode Transparency, CastShadow off, CanCollide off",
}


def register(hm, tex_dir):
    """add this set's texture folder + material flags to the shared hm library."""
    if tex_dir not in hm.TEX_DIRS:
        hm.TEX_DIRS.insert(0, tex_dir)
    hm.STUDS.update(STUDS)
    hm.ALPHA_MATS |= ALPHA
    hm.OPEN_MATS |= OPEN
    hm.ROBLOX_NOTE.update(ROBLOX)


def J(rnd, s):
    return rnd.uniform(-s, s)


# ------------------------------------------------------------------ helpers
def rough_block(A, rnd, c, size, yaw=0.0, tilt=(0.0, 0.0), mat="StoneAtlas", jag=0.18, cell=None):
    """an irregular broken stone: a chamfered slab whose corners are knocked about (no two alike)."""
    sx, sy, sz = size
    R = Matrix.Translation(Vector(c)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt[0], 4, "X") @ Matrix.Rotation(tilt[1], 4, "Y")
    j = lambda s: rnd.uniform(-s, s)
    def P(x, y, z):
        return tuple(R @ Vector((x + j(jag * sx * 0.3), y + j(jag * sy * 0.3), z + j(jag * sz * 0.3))))
    Af = [P(-sx / 2, -sy / 2, -sz / 2), P(sx / 2, -sy / 2, -sz / 2), P(sx / 2, -sy / 2, sz / 2), P(-sx / 2, -sy / 2, sz / 2)]
    Bb = [P(-sx / 2, sy / 2, -sz / 2), P(sx / 2, sy / 2, -sz / 2), P(sx / 2, sy / 2, sz / 2), P(-sx / 2, sy / 2, sz / 2)]
    A.slab(mat, Af, Bb, bevA=min(0.12, sx * 0.15, sz * 0.15), bevB=min(0.08, sx * 0.1, sz * 0.1),
           cell=(cell if cell is not None else rnd.randrange(16)) if mat.endswith("Atlas") else None)


def jag_cyl(A, rnd, mat, cx, cy, r, z0, z1, jag, segs=16):
    """a cylinder snapped off: its top edge is a ragged break and the break face is rough."""
    P = A.P(mat)
    tops = [z1 - abs(J(rnd, jag)) - (jag * 0.6 if rnd.random() < 0.3 else 0.0) for _ in range(segs)]
    ring_b = [(cx + r * math.cos(2 * math.pi * k / segs), cy + r * math.sin(2 * math.pi * k / segs), z0) for k in range(segs)]
    ring_t = [(cx + r * math.cos(2 * math.pi * k / segs), cy + r * math.sin(2 * math.pi * k / segs), tops[k]) for k in range(segs)]
    for k in range(segs):
        k2 = (k + 1) % segs
        P.face_tiled([A.T(ring_b[k]), A.T(ring_b[k2]), A.T(ring_t[k2]), A.T(ring_t[k])])
    # break surface: a fan of jittered triangles to an off-centre low point, plus an inner ring of chips
    mid = [(cx + r * 0.55 * math.cos(2 * math.pi * (k + 0.5) / segs) + J(rnd, 0.08),
            cy + r * 0.55 * math.sin(2 * math.pi * (k + 0.5) / segs) + J(rnd, 0.08),
            min(tops[k], tops[(k + 1) % segs]) - abs(J(rnd, jag * 0.5))) for k in range(segs)]
    ctr = (cx + J(rnd, r * 0.2), cy + J(rnd, r * 0.2), min(tops) - jag * 0.3)
    for k in range(segs):
        k2 = (k + 1) % segs
        P.face_tiled([A.T(ring_t[k]), A.T(ring_t[k2]), A.T(mid[k])])
        P.face_tiled([A.T(mid[k]), A.T(ring_t[k2]), A.T(mid[k2])])
        P.face_tiled([A.T(mid[k]), A.T(mid[k2]), A.T(ctr)])


def drum(A, mat, cx, cy, r, z0, h, segs=16):
    """one column drum with chamfered joints (so the coursing reads)."""
    A.lathe(mat, [(r - 0.05, 0.0), (r, 0.06), (r, h - 0.06), (r - 0.05, h)], segs=segs, center=(cx, cy, z0), cap_top=False, cap_bot=False)


def flame_cards(A, rnd, x, y, z, n, w=(0.5, 1.0), hh=(0.8, 1.6), spread=0.5):
    """crossed emissive flame cards (FlameCard sheet: 4 flames across)."""
    for i in range(n):
        ox, oy = J(rnd, spread), J(rnd, spread)
        H = rnd.uniform(*hh) * (1.25 if (abs(ox) + abs(oy)) < spread * 0.6 else 0.8)
        W = rnd.uniform(*w); yaw = rnd.uniform(0, math.pi); cell = rnd.randrange(4); lean = J(rnd, 0.25)
        c, s_ = math.cos(yaw), math.sin(yaw)
        for dx, dy in ((c, s_), (-s_, c)):
            pa = (x + ox - dx * W / 2, y + oy - dy * W / 2, z); pb = (x + ox + dx * W / 2, y + oy + dy * W / 2, z)
            u0, u1 = cell / 4.0 + 0.01, (cell + 1) / 4.0 - 0.01
            A.P("FlameCard").add_face([A.T(pa), A.T(pb), A.T((pb[0] + lean, pb[1], z + H)), A.T((pa[0] + lean, pa[1], z + H))],
                                      [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)])


def spear_bar(A, rnd, x, y, z0, z1, lean=(0.0, 0.0), w=0.13):
    """square wrought-iron bar with a leaf-shaped spear tip."""
    lx, ly = lean
    L = z1 - z0
    A.box("Iron", (x + lx / 2, y + ly / 2, z0 + L / 2), (w, w, L), rot=(-math.atan2(ly, L), math.atan2(lx, L), 0), bev=0.02, grain=(0, 0, 1))
    A.lathe("Iron", [(0.11, 0.0), (0.2, 0.25), (0.14, 0.55), (0.01, 0.85)], segs=4, center=(x + lx, y + ly, z1 - 0.02), rot=(0, 0, math.pi / 4))


# ------------------------------------------------------------------ 1. broken pillar
def pillar_broken(A, seed=1):
    rnd = random.Random(seed)
    A.box("StoneAtlas", (0, 0, 0.6), (4.2, 4.2, 1.2), bev=0.14, cell=rnd.randrange(12, 16), front_axis="z")
    A.box("StoneAtlas", (0, 0, 1.5), (3.5, 3.5, 0.62), bev=0.1, cell=rnd.randrange(12, 16), front_axis="z")
    A.lathe("Limestone", [(1.75, 1.8), (1.78, 2.05), (1.55, 2.3), (1.62, 2.45), (1.42, 2.7)], segs=20)
    shafts = [(0.0, 0.0, 1.15)] + [(1.15 * math.cos(math.pi / 4 + k * math.pi / 2), 1.15 * math.sin(math.pi / 4 + k * math.pi / 2), 0.5) for k in range(4)]
    top_core = rnd.uniform(9.5, 11.0)
    for si, (sx, sy, r) in enumerate(shafts):
        top = top_core - (0 if si == 0 else rnd.uniform(0.4, 2.6))
        z = 2.7
        while z < top - 1.6:
            h = min(rnd.uniform(1.5, 2.1), top - 1.6 - z)
            if h < 0.4:
                break
            drum(A, "Limestone", sx, sy, r, z, h, segs=16 if si == 0 else 10)
            z += h
        jag_cyl(A, rnd, "Limestone", sx, sy, r, z, top, 0.5 if si == 0 else 0.3, segs=16 if si == 0 else 10)
    # the fallen upper drum and chips to +X
    A.push(M((5.2, 0.8, 1.12), rz=0.4, ry=math.pi / 2 + 0.06))
    drum(A, "Limestone", 0, 0, 1.12, -1.0, 2.0, segs=16)
    A.disc("Limestone", (0, 0, 1.0), 1.07, normal=(0, 0, 1), segs=16)
    A.disc("Limestone", (0, 0, -1.0), 1.07, normal=(0, 0, -1), segs=16)
    A.pop()
    for i in range(9):
        a = rnd.uniform(-1.2, 1.4); d = rnd.uniform(2.4, 6.5); s = rnd.uniform(0.25, 0.8)
        rough_block(A, rnd, (math.cos(a) * d, math.sin(a) * d, s * 0.3), (s * 1.3, s, s * 0.7), yaw=rnd.uniform(0, 3), tilt=(J(rnd, 0.3), J(rnd, 0.3)))
    for i in range(7):                               # moss in the shade of the base
        a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(2.2, 2.9)
        moss_tuft(A, rnd, math.cos(a) * d, math.sin(a) * d, 0.0, rnd.uniform(0.35, 0.8))
    A.collider((0, 0, top_core / 2), (3.0, 3.0, top_core))
    A.collider((5.2, 0.8, 1.1), (2.2, 2.2, 2.2), yaw=0.4)


# ------------------------------------------------------------------ 2. ruined wall end
def worn_block(A, rnd, c, size, yaw=0.0, tilt=(0.0, 0.0), round_=0.32, cell=None, mat="StoneAtlas"):
    """a big weathered ashlar block as a true rounded box (every edge and corner worn round with radius
    round_ x its smallest side) with a low, lumpy weathering displacement - centuries of rain, not a fresh
    break.  One closed shell; seam verts are computed from the same cube point so they weld."""
    sx, sy, sz = size
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    r = min(min(sx, sy, sz) * round_ * rnd.uniform(0.85, 1.15), min(hx, hy, hz) * 0.92)
    ix, iy, iz = hx - r, hy - r, hz - r
    amp = min(sx, sy, sz) * 0.035
    ph = [rnd.uniform(0, 6.3) for _ in range(6)]
    R = Matrix.Translation(Vector(c)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt[0], 4, "X") @ Matrix.Rotation(tilt[1], 4, "Y")
    cell = cell if cell is not None else rnd.randrange(12)
    def axis(h, i):
        k = max(1, int(2 * i / 1.1))
        return [-h, -i - r * 0.55, -i] + [-i + 2 * i * m / k for m in range(1, k)] + [i, i + r * 0.55, h]
    AX, AY, AZ = axis(hx, ix), axis(hy, iy), axis(hz, iz)
    def surf(p):
        cl = Vector((max(-ix, min(ix, p.x)), max(-iy, min(iy, p.y)), max(-iz, min(iz, p.z))))
        d = p - cl
        nrm = d.normalized()
        q = cl + nrm * r
        w = math.sin(p.x * 1.9 + ph[0]) * math.sin(p.y * 2.3 + ph[1]) * math.sin(p.z * 2.1 + ph[2]) + \
            0.5 * math.sin(p.x * 4.7 + ph[3]) * math.sin(p.z * 5.3 + ph[4]) * math.sin(p.y * 4.1 + ph[5])
        return tuple(R @ (q + nrm * amp * w))
    P_ = A.P(mat)
    # faces: (fixed axis, sign, axis u samples, axis v samples, builder)
    specs = [
        ("y", -1, AX, AZ, lambda u, v: Vector((u, -hy, v))), ("y", 1, AX, AZ, lambda u, v: Vector((u, hy, v))),
        ("x", -1, AY, AZ, lambda u, v: Vector((-hx, u, v))), ("x", 1, AY, AZ, lambda u, v: Vector((hx, u, v))),
        ("z", -1, AX, AY, lambda u, v: Vector((u, v, -hz))), ("z", 1, AX, AY, lambda u, v: Vector((u, v, hz))),
    ]
    for _, sg, US, VS, fp in specs:
        u0, u1, v0, v1 = US[0], US[-1], VS[0], VS[-1]
        for a in range(len(US) - 1):
            for b in range(len(VS) - 1):
                cs = [(US[a], VS[b]), (US[a + 1], VS[b]), (US[a + 1], VS[b + 1]), (US[a], VS[b + 1])]
                if sg < 0:
                    cs = cs[::-1]
                pts = [A.T(surf(fp(u, v))) for u, v in cs]
                uvs = [hm.cell_uv(cell, (u - u0) / (u1 - u0), (v - v0) / (v1 - v0)) for u, v in cs]
                P_.add_face(pts, uvs)


def ruin_wall_end(A, seed=2, L=12.0, T=4.0, H=14.0):
    """polish round: a few big, rounded, weathered through-blocks in tall courses (not stacked boxes), a clear
    broken silhouette (full height at x = 0, stepping down in two or three ragged steps to one course at the
    broken end), missing stones in the top courses, fallen blocks and rubble spilling out onto the ground on
    both sides of the break.  Top beds are clean stone (catch the moonlight); moss only in the damp foot."""
    rnd = random.Random(seed)
    # the standing profile: height still standing at x (piecewise steps, ragged)
    n_steps = 3
    xs = [L * (0.36 + rnd.uniform(-0.04, 0.06)), L * (0.6 + rnd.uniform(-0.05, 0.05)), L * (0.8 + rnd.uniform(-0.04, 0.05))]
    hs = [H * f for f in (1.0, rnd.uniform(0.62, 0.74), rnd.uniform(0.36, 0.48), rnd.uniform(0.14, 0.24))]
    def top_at(x):
        for k, xk in enumerate(xs):
            if x < xk:
                return hs[k]
        return hs[-1]
    x_end = L
    A.box("Mortar", (x_end * 0.45, T / 2, 0.7), (x_end * 0.85, T - 1.4, 1.4), bev=0.0)    # joint backing at the foot
    z = 0.0; ci = 0
    tops = []                                        # (x0, x1, z_top) of each course's last stones -> moss/rubble spots
    while z < H - 0.5:
        ch = 1.75 if ci == 0 else rnd.uniform(1.45, 2.05)
        if H - (z + ch) < 0.9:
            ch = H - z
        zb, zt = z + 0.06, z + ch - 0.06
        x = -rnd.uniform(0.0, 0.5) if ci % 2 else 0.0
        while x < x_end - 0.6:
            sl = rnd.uniform(2.1, 3.6) * (0.65 if (x <= 0.0 and ci % 2) else 1.0)
            if x_end - (x + sl) < 1.2:
                sl = x_end - x
            stand = top_at(x + sl * 0.5)
            if zt > stand + 0.2:                     # above the standing profile: gone
                x += sl; continue
            last = top_at(x + sl + 0.3) < zt - 0.1 or x + sl >= x_end - 0.05      # the stone at a step edge
            if last and ci > 0 and rnd.random() < 0.25:      # a missing stone at the edge: a notch in the silhouette
                x += sl; continue
            disp = (J(rnd, 0.12), J(rnd, 0.18), J(rnd, 0.05)) if last else (J(rnd, 0.03), J(rnd, 0.06), 0.0)
            worn_block(A, rnd, (x + sl / 2 + disp[0], T / 2 + disp[1], (zb + zt) / 2 + disp[2]), (sl - 0.1, T, zt - zb),
                       yaw=J(rnd, 0.06 if last else 0.015), tilt=(J(rnd, 0.05 if last else 0.01), J(rnd, 0.07 if last else 0.01)),
                       round_=0.3 if last else 0.2, cell=stone_cell(A, rnd, x, zb) if ci == 0 else rnd.randrange(12))
            if last:
                tops.append((x, x + sl, zt))
            x += sl
        z += ch; ci += 1
    # fallen blocks lying at the foot of each step, then a rubble spill that runs out onto the ground both sides
    for (x0, x1, zt) in tops:
        if rnd.random() < 0.6 and zt > 2.5:
            s = rnd.uniform(1.1, 1.7)
            side = rnd.choice((-1, 1))
            worn_block(A, rnd, (rnd.uniform(x0, x1 + 1.0), T / 2 + side * (T / 2 + s * 0.7), s * 0.36), (s * 1.6, s, s * 0.75),
                       yaw=rnd.uniform(0, 3), tilt=(J(rnd, 0.25), J(rnd, 0.3)), round_=0.38)
    for k in range(4):                               # big fallen blocks off the broken end
        s = rnd.uniform(1.0, 1.6)
        worn_block(A, rnd, (L + rnd.uniform(-0.6, 2.4), T / 2 + rnd.uniform(-T * 1.1, T * 1.1), s * 0.34), (s * 1.6, s, s * 0.7),
                   yaw=rnd.uniform(0, 3), tilt=(J(rnd, 0.3), J(rnd, 0.35)), round_=0.4)
    rubble_pile(A, seed + 7, r=max(2.4, H * 0.3), cx=L - 0.6, cy=T / 2, n=26)
    for k in range(10):                              # small spill fanning out across the ground on both faces
        s = rnd.uniform(0.3, 0.75); side = rnd.choice((-1, 1))
        rough_block(A, rnd, (rnd.uniform(L * 0.45, L + 3.5), T / 2 + side * rnd.uniform(T * 0.6, T * 1.6), s * 0.28),
                    (s * 1.4, s, s * 0.6), yaw=rnd.uniform(0, 3), tilt=(J(rnd, 0.3), J(rnd, 0.3)), jag=0.3, cell=rnd.randrange(12))
    # weathering: wet, dark foot both faces; streaks from the step edges; moss only low and in the shade
    decal(A, "GrimeBase", -0.1, L * 0.8, 2.2, 0.0, y=-0.05)
    A.push(Matrix.Translation((L, T, 0)) @ Matrix.Rotation(math.pi, 4, "Z"))
    decal(A, "GrimeBase", L * 0.2, L + 0.1, 2.2, 0.0, y=-0.05)
    A.pop()
    for (x0, x1, zt) in tops:
        if zt > 3.0:
            decal(A, "GrimeStreak", x0 + 0.2, min(x1, x0 + 2.4), zt - 0.1, zt - rnd.uniform(1.8, 3.2), y=-0.05)
    for (x0, x1, zt) in tops:                        # moss cushions on the exposed, damp top beds of the steps
        for k in range(rnd.randrange(1, 3)):
            moss_tuft(A, rnd, rnd.uniform(x0 + 0.3, x1 - 0.3), rnd.uniform(0.5, T - 0.5), zt + 0.04, rnd.uniform(0.35, 0.7))
    for i in range(9):
        y = rnd.choice((-0.5 - rnd.uniform(0, 0.4), T + 0.5 + rnd.uniform(0, 0.4)))
        moss_tuft(A, rnd, rnd.uniform(0.0, L * 0.75), y, 0.0, rnd.uniform(0.3, 0.7))
    A.collider((L * 0.4, T / 2, H * 0.4), (L * 0.8, T, H * 0.8))


# ------------------------------------------------------------------ 3. rubble pile
def rubble_pile(A, seed=3, r=4.5, cx=0.0, cy=0.0, n=55):
    rnd = random.Random(seed)
    hmax = r * 0.38
    A.lathe("Dirt", [(r * 1.05, -0.05), (r * 0.8, hmax * 0.25), (r * 0.5, hmax * 0.6), (r * 0.2, hmax * 0.85), (0.02, hmax * 0.9)],
            segs=20, center=(cx, cy, 0.0), cap_bot=False)
    for i in range(n):
        u = rnd.random()
        s = 0.25 + 1.5 * rnd.random() ** 2.6
        d = r * math.sqrt(u) * 0.95
        a = rnd.uniform(0, 2 * math.pi)
        zg = hmax * 0.9 * max(0.0, 1 - (d / r) ** 1.6)
        rough_block(A, rnd, (cx + math.cos(a) * d, cy + math.sin(a) * d, zg + s * 0.18),
                    (s * rnd.uniform(1.0, 1.7), s * rnd.uniform(0.7, 1.1), s * rnd.uniform(0.45, 0.8)),
                    yaw=rnd.uniform(0, 3.2), tilt=(J(rnd, 0.45), J(rnd, 0.45)), cell=rnd.randrange(16))
    # two dressed fragments: a piece of moulding and a voussoir - this rubble was a building
    A.push(M((cx + r * 0.35, cy - r * 0.2, hmax * 0.55), rz=0.7, rx=0.25))
    kit.moulding_run(A, rnd, -1.0, 1.0, -0.4, 0.4, 0.5, slope=0.2, under=0.1, seg=(2.2, 2.2))
    A.pop()
    A.push(M((cx - r * 0.4, cy + r * 0.25, hmax * 0.4), rz=-0.5, ry=0.5))
    kit.wedge_stone(A, [(-0.4, 0.0), (0.4, 0.0), (0.6, 1.1), (-0.6, 1.1)], 0.9, rnd, out_d=0.0, in_d=0.0)
    A.pop()
    for i in range(int(r * 1.5)):                  # moss creeping over the settled edge of the heap
        a = rnd.uniform(0, 2 * math.pi); d = r * rnd.uniform(0.7, 1.0)
        moss_tuft(A, rnd, cx + math.cos(a) * d, cy + math.sin(a) * d, hmax * 0.9 * max(0.0, 1 - (d / r) ** 1.6) * 0.5, rnd.uniform(0.3, 0.7))
    A.collider((cx, cy, hmax * 0.4), (r * 1.6, r * 1.6, hmax * 0.8))


# ------------------------------------------------------------------ 4. iron fence on a stone curb
def fence_iron(A, L=12.0, seed=4):
    rnd = random.Random(seed)
    x = 0.0
    while x < L - 0.2:
        sl = min(rnd.uniform(2.0, 3.0), L - x)
        A.box("StoneAtlas", (x + sl / 2, 0, 0.5), (sl - 0.06, 1.2, 1.0), bev=0.1, cell=stone_cell(A, rnd, x, 0.0))
        A.box("StoneAtlas", (x + sl / 2, 0, 1.08), (sl - 0.1, 0.9, 0.18), bev=0.05, cell=stone_cell(A, rnd, x, 1.0))
        x += sl
    zb, zt = 1.17, 7.0
    posts = [0.3 + k * (L - 0.6) / 3 for k in range(4)]
    for px in posts:
        A.box("Iron", (px, 0, (zb + zt) / 2 + 0.1), (0.3, 0.3, zt - zb + 0.2), bev=0.04, grain=(0, 0, 1))
        A.lathe("Iron", [(0.22, 0), (0.24, 0.12), (0.12, 0.2), (0.22, 0.42), (0.12, 0.62), (0.02, 1.05)], segs=8, center=(px, 0, zt + 0.2))
    for zr in (zb + 0.45, zt - 1.0):
        A.box("Iron", (L / 2, 0, zr), (L - 0.4, 0.1, 0.32), bev=0.02, grain=(1, 0, 0))
    xb = 0.55; k = 0
    while xb < L - 0.4:
        if any(abs(xb - p) < 0.3 for p in posts):
            xb += 0.45; continue
        k += 1
        if rnd.random() < 0.06:                  # a missing bar: two stubs
            A.box("Iron", (xb, 0, zb + 0.3), (0.13, 0.13, 0.6), bev=0.02)
            xb += 0.45; continue
        bent = (J(rnd, 0.5), J(rnd, 0.35)) if rnd.random() < 0.12 else (J(rnd, 0.04), J(rnd, 0.04))
        spear_bar(A, rnd, xb, 0, zb, zt + rnd.uniform(-0.05, 0.1), lean=bent)
        xb += 0.45
    # rust bleeding down the curb under every post and a few bars, damp foot
    for px in posts:
        decal(A, "GrimeStreak", px - 0.35, px + 0.35, 1.18, 0.15, y=-0.62)
    decal(A, "GrimeBase", 0, L, 0.9, 0.0, y=-0.62)
    A.collider((L / 2, 0, 0.6), (L, 1.2, 1.2))
    A.collider((L / 2, 0, 4.0), (L, 0.4, 6.0))


# ------------------------------------------------------------------ 5. iron gate between stone piers
def pier(A, rnd, x, h=10.0, w=2.4):
    z = 0.0; k = 0
    while z < h - 1.2:
        ch = min(rnd.uniform(1.0, 1.35), h - 1.2 - z)
        A.box("StoneAtlas", (x + J(rnd, 0.02), J(rnd, 0.02), z + ch / 2), (w - (0.0 if k else -0.4), w - (0.0 if k else -0.4), ch - 0.08),
              bev=0.1, cell=stone_cell(A, rnd, x, z))
        z += ch; k += 1
    A.box("StoneAtlas", (x, 0, z + 0.25), (w + 0.6, w + 0.6, 0.5), bev=0.1, cell=rnd.randrange(12))
    q = [(x + (w * 0.5) * sx, (w * 0.5) * sy) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    A.slab("StoneAtlas", [(px * 0.0 + x + (px - x) * 0.15, py * 0.15, z + 2.0) for px, py in q], [(px, py, z + 0.5) for px, py in q],
           cell=rnd.randrange(12))
    A.lathe("Limestone", [(0.05, 0), (0.42, 0.25), (0.45, 0.55), (0.2, 0.85), (0.02, 0.95)], segs=12, center=(x, 0, z + 1.75))
    decal(A, "GrimeBase", x - w / 2, x + w / 2, 2.4, 0.0, y=-w / 2 - 0.25)
    decal(A, "GrimeStreak", x - w / 2, x + w / 2, z - 0.05, z - rnd.uniform(2.5, 3.5), y=-w / 2 - 0.05)
    A.collider((x, 0, h / 2), (w, w, h))


def gate_leaf(A, rnd, w, h, open_deg, hinge_x, sgn):
    """one wrought-iron gate leaf hinged at hinge_x; sgn = +1 leaf extends +X, -1 extends -X."""
    R = Matrix.Translation((hinge_x, 0, 0)) @ Matrix.Rotation(math.radians(open_deg) * sgn, 4, "Z")
    A.push(R)
    xs = [sgn * (0.15 + k * (w - 0.3) / 9) for k in range(10)]
    def top(x):                                     # top rail rises toward the meeting stiles
        t = abs(x) / w
        return h + 1.1 * t ** 1.6
    for x in xs:
        spear_bar(A, rnd, x, 0, 0.5, top(x) + 0.4, lean=(J(rnd, 0.02), 0))
    for zr in (0.6, 2.2):
        A.box("Iron", (sgn * w / 2, 0, zr), (w, 0.12, 0.3), bev=0.02, grain=(1, 0, 0))
    rail = [(sgn * (0.05 + k * (w - 0.1) / 12), 0, top(sgn * (0.05 + k * (w - 0.1) / 12)) - 0.6) for k in range(13)]
    A.tube("Iron", rail, 0.09, segs=6)
    for x in (sgn * 0.08, sgn * (w - 0.08)):        # stiles
        A.box("Iron", (x, 0, (0.4 + top(x)) / 2), (0.2, 0.2, top(x) - 0.4), bev=0.03, grain=(0, 0, 1))
    for k in range(3):                              # C-scrolls in the band between the rails
        cx = sgn * (0.7 + k * (w - 1.4) / 2)
        sc = [(cx + 0.35 * math.cos(a) * (1 - a / 9), 0, 1.4 + 0.35 * math.sin(a) * (1 - a / 9)) for a in [i * 0.5 for i in range(14)]]
        A.tube("Iron", sc, 0.045, segs=5)
    A.pop()


def gate_iron(A, seed=5):
    rnd = random.Random(seed)
    pier(A, rnd, -5.7, 10.0); pier(A, rnd, 5.7, 10.0)
    gw = 4.4
    gate_leaf(A, rnd, gw, 7.0, 24.0, -4.5, 1)
    gate_leaf(A, rnd, gw, 7.0, -9.0, 4.5, -1)
    for hx in (-4.5, 4.5):                          # hinge pins on the piers
        for zz in (1.0, 6.0):
            A.box("Iron", (hx - 0.05 * (1 if hx < 0 else -1), 0, zz), (0.3, 0.3, 0.45), bev=0.04)
    A.box("StoneAtlas", (0, 0, 0.08), (9.0, 1.6, 0.25), bev=0.05, cell=rnd.randrange(12, 16))   # worn threshold
    decal(A, "GrimeBase", -4.5, 4.5, 0.4, 0.0, y=-0.82)


def moss_tuft(A, rnd, x, y, z=0.0, r=0.6):
    """a low cushion of moss: a squashed, lumpy dome (shaded joints, wall feet, rubble)."""
    h = r * rnd.uniform(0.18, 0.32)
    prof = [(r * rnd.uniform(0.95, 1.08), 0.0), (r * 0.9, h * 0.45), (r * 0.6, h * 0.9), (0.02, h)]
    A.lathe("Moss", prof, segs=10, center=(x, y, z - 0.03), lean=(J(rnd, 0.1), J(rnd, 0.1)), rot=(0, 0, rnd.uniform(0, 3)),
            cap_bot=False)


# ------------------------------------------------------------------ 6. brazier
def brazier(A, seed=6):
    rnd = random.Random(seed)
    zb = 2.7
    A.lathe("Iron", [(0.25, 0.0), (0.9, 0.18), (1.35, 0.55), (1.58, 0.95), (1.66, 1.05), (1.52, 1.08), (1.4, 0.85), (0.85, 0.42), (0.2, 0.3)],
            segs=20, center=(0, 0, zb), cap_top=False, cap_bot=True)
    for k in range(3):                               # tripod legs, splayed, with clawed feet
        a = 2 * math.pi * k / 3 + 0.3
        top = (1.05 * math.cos(a), 1.05 * math.sin(a), zb + 0.55)
        knee = (1.6 * math.cos(a), 1.6 * math.sin(a), 1.2)
        foot = (2.0 * math.cos(a), 2.0 * math.sin(a), 0.12)
        A.tube("Iron", [top, knee, foot], 0.11, segs=6)
        A.lathe("Iron", [(0.28, 0.0), (0.22, 0.12), (0.08, 0.2)], segs=6, center=(foot[0], foot[1], 0.0))
    A.tube("Iron", [(1.45 * math.cos(2 * math.pi * k / 18), 1.45 * math.sin(2 * math.pi * k / 18), 1.55) for k in range(18)], 0.06, segs=5, closed=True)
    for i in range(46):                              # coal and embers heaped in the bowl
        a = rnd.uniform(0, 2 * math.pi); d = 1.15 * math.sqrt(rnd.random())
        z = zb + 0.75 + 0.35 * (1 - d / 1.2) + J(rnd, 0.05)
        s = rnd.uniform(0.18, 0.38)
        rough_block(A, rnd, (math.cos(a) * d, math.sin(a) * d, z), (s, s * 0.85, s * 0.6), yaw=rnd.uniform(0, 3),
                    tilt=(J(rnd, 0.5), J(rnd, 0.5)), mat=("Ember" if rnd.random() < 0.42 else "Soot"), jag=0.25)
    flame_cards(A, rnd, 0, 0, zb + 0.8, 12, w=(0.35, 0.8), hh=(1.0, 2.5), spread=0.62)      # tongues of flame, not a blob
    for i in range(10):                              # sparks / embers lifting off
        A.box("Ember", (J(rnd, 0.7), J(rnd, 0.7), zb + rnd.uniform(2.2, 4.6)), (0.05, 0.05, 0.05), bev=0.0)
    A.light((0, 0, zb + 1.9), colour=(1.0, 0.55, 0.22), power=320, roblox_range=26, brightness=2.2, radius=0.6)
    A.collider((0, 0, zb / 2 + 0.5), (3.2, 3.2, zb + 1.0))


# ------------------------------------------------------------------ 7. wall lantern bracket
def lantern_bracket(A, seed=7, mount=8.5):
    rnd = random.Random(seed)
    A.push(Matrix.Translation((0, 0, mount)))
    A.box("Iron", (0, -0.06, 0.0), (0.9, 0.12, 2.4), bev=0.03)
    for zz in (-0.8, 0.8):
        A.lathe("Iron", [(0.12, 0), (0.08, 0.1)], segs=6, center=(0, -0.12, zz), rot=(math.pi / 2, 0, 0))
    arm = 2.6
    A.box("Iron", (0, -arm / 2, 0.75), (0.16, arm + 0.1, 0.16), bev=0.03, grain=(0, 1, 0))
    sc = [(0, -0.1, -0.9)]
    for k in range(14):
        t = k / 13; a = t * 4.0
        sc.append((0, -0.2 - t * arm * 0.7 - 0.22 * math.sin(a), -0.6 + t * 1.1 - 0.22 * math.cos(a) * (1 - t)))
    A.tube("Iron", sc, 0.06, segs=6)
    A.lathe("Iron", [(0.15, 0), (0.05, 0.35)], segs=6, center=(0, -arm, 0.82))
    ly = -arm + 0.15
    for k in range(3):
        A.tube("Iron", [(0.12 * math.cos(2 * math.pi * q / 8), ly, 0.55 - k * 0.3 + 0.13 * math.sin(2 * math.pi * q / 8)) for q in range(8)], 0.03,
               segs=4, closed=True)
    lz = -1.5
    A.lathe("Iron", [(0.05, 0.9), (0.55, 0.45), (0.62, 0.35), (0.6, 0.3)], segs=8, center=(0, ly, lz + 0.6), cap_bot=True, cap_top=False)
    A.lathe("LampGlass", [(0.38, 0), (0.46, 0.5), (0.43, 1.0)], segs=8, center=(0, ly, lz - 0.15))
    for k in range(4):
        a = 2 * math.pi * k / 4 + math.pi / 4
        A.box("Iron", (0.5 * math.cos(a), ly + 0.5 * math.sin(a), lz + 0.35), (0.07, 0.07, 1.3), bev=0.0)
    A.lathe("Iron", [(0.55, 0), (0.5, 0.18), (0.2, 0.25)], segs=8, center=(0, ly, lz - 0.45))
    A.lathe("Flame", [(0.0, 0), (0.1, 0.1), (0.07, 0.3), (0.0, 0.45)], segs=6, center=(0, ly, lz + 0.05))
    A.light((0, ly, lz + 0.3), colour=(1.0, 0.62, 0.3), power=70, roblox_range=18, brightness=1.3)
    decal(A, "GrimeStreak", -0.6, 0.6, -1.2, -3.2 - rnd.uniform(0, 1), y=-0.02)      # soot/rust bleed under the plate
    A.collider((0, -arm / 2, 0.0), (1.2, arm, 2.6))
    A.pop()


# ------------------------------------------------------------------ 8. tattered banner
def banner_tattered(A, seed=8, w=3.6, L=8.0, reach=3.2, mount=12.5):
    rnd = random.Random(seed)
    A.push(Matrix.Translation((0, 0, mount)))
    A.box("Iron", (0, -0.06, 0.0), (0.8, 0.12, 1.6), bev=0.03)
    A.box("Iron", (0, -reach / 2, 0.0), (0.14, reach, 0.14), bev=0.03, grain=(0, 1, 0))
    A.tube("Iron", [(0, -0.12, -0.9), (0, -reach * 0.45, -0.2), (0, -reach * 0.7, -0.02)], 0.05, segs=5)
    yb = -reach + 0.25
    A.box("Iron", (0, yb, -0.05), (w + 0.6, 0.12, 0.12), bev=0.02, grain=(1, 0, 0))
    for sx in (-1, 1):
        A.lathe("Iron", [(0.12, 0), (0.1, 0.12), (0.02, 0.32)], segs=6, center=(sx * (w / 2 + 0.3), yb, -0.05), rot=(0, sx * math.pi / 2, 0))
    nx, nz = 24, 22
    ph = [rnd.uniform(0, 6.3) for _ in range(4)]
    def P(i, k):
        u, t = i / nx, k / nz
        x = (u - 0.5) * w * (1 - 0.06 * t)
        z = -0.15 - t * L
        y = yb + 0.08 + 0.22 * math.sin(u * 6.0 + t * 2.5 + ph[0]) * (0.3 + t) + 0.35 * t * t + 0.12 * math.sin(t * 9 + ph[1]) * t \
            + 0.16 * math.sin(u * 2 * math.pi * 3.5 + ph[3]) * (0.35 + 0.65 * t)      # heavy wool hangs in pleats
        x += 0.12 * math.sin(t * 5 + ph[2]) * t
        return (x, y, z)
    G = [[P(i, k) for i in range(nx + 1)] for k in range(nz + 1)]
    for k in range(nz):
        for i in range(nx):
            q = [G[k + 1][i], G[k + 1][i + 1], G[k][i + 1], G[k][i]]
            uv = [(i / nx, 1 - (k + 1) / nz), ((i + 1) / nx, 1 - (k + 1) / nz), ((i + 1) / nx, 1 - k / nz), (i / nx, 1 - k / nz)]
            A.P("Banner").add_face([A.T(p) for p in q], uv)
    A.collider((0, yb, -L / 2), (w, 0.6, L))
    A.pop()


def display_wall(A, seed=11):
    """render-only backdrop for the wall-mounted pieces: a gothic wall stub 8 x 16 (wall face at y = 0)."""
    A.push(Matrix.Translation((-4.0, 0, 0)))
    kit.stone_wall(A, 8.0, 16.0, 3.5, [], inner=None, seed=seed, plinth=True, strings=(7.0,), cornice=True)
    A.pop()


# ------------------------------------------------------------------ 9. stores: barrels, crates, sacks, hay
def sack(A, rnd, x, y, z=0.0, s=1.0, lying=False, yaw=0.0):
    lean = (J(rnd, 0.25), J(rnd, 0.25))
    prof = [(0.02, 0.0), (0.82, 0.08), (1.0, 0.55), (0.95, 1.2), (0.7, 1.75), (0.34, 2.05), (0.24, 2.2), (0.3, 2.38), (0.22, 2.5), (0.02, 2.55)]
    prof = [(r * s * rnd.uniform(0.94, 1.06), zz * s * (0.85 if lying else 1.0)) for r, zz in prof]
    rot = (math.pi / 2 - 0.15, 0, yaw) if lying else (0, 0, yaw)
    A.lathe("Sacking", prof, segs=12, center=(x, y, z + (0.85 * s if lying else 0.0)), lean=lean, rot=rot, cap_top=False, cap_bot=False)
    if not lying:
        A.tube("Sacking", [(x + lean[0] * 0.75 + 0.27 * s * math.cos(2 * math.pi * k / 8), y + lean[1] * 0.75 + 0.27 * s * math.sin(2 * math.pi * k / 8), z + 2.18 * s)
                           for k in range(8)], 0.06, segs=4, closed=True)


def clutter_stores(A, seed=9):
    rnd = random.Random(seed)
    A.push(M((-2.6, 1.4, 0.0))); props.barrel(A, r=1.15, h=3.0, seed=seed + 1); A.pop()
    A.push(M((-0.3, 2.2, 0.0))); props.barrel(A, r=1.05, h=2.8, seed=seed + 2); A.pop()
    A.push(M((-1.5, 1.8, 3.02))); props.crate(A, 2.0, seed + 3, 0, 0, 0, 0.3); A.pop()
    h0 = props.crate(A, 2.8, seed + 4, 2.3, 1.6, 0.0, 0.12)
    props.crate(A, 2.3, seed + 5, 2.1, 1.4, h0 + 0.02, -0.2)
    sack(A, rnd, 0.4, -0.3, s=0.95); sack(A, rnd, -0.9, -0.6, s=0.85); sack(A, rnd, -1.2, 0.5, s=0.9, lying=True, yaw=0.6)
    sack(A, rnd, 1.1, -0.9, s=0.8, lying=True, yaw=-0.3)
    # hay bale with twine, and loose straw at its foot
    A.push(M((4.6, -1.2, 0.0), rz=0.25))
    A.box("Hay", (0, 0, 0.75), (3.0, 1.6, 1.5), bev=0.25)
    for xx in (-0.7, 0.7):
        A.box("Sacking", (xx, 0, 0.75), (0.08, 1.68, 1.58), bev=0.02)
    for i in range(14):
        a = rnd.uniform(0, 6.3); d = rnd.uniform(1.6, 2.4)
        A.box("Hay", (math.cos(a) * d, math.sin(a) * d * 0.7, 0.03), (rnd.uniform(0.5, 1.1), 0.06, 0.04), rot=(0, 0, rnd.uniform(0, 3)), bev=0.0)
    A.pop()
    A.collider((0.5, 0.8, 1.5), (8.0, 5.0, 3.0))


# ------------------------------------------------------------------ 10. candle group
def candle_group(A, seed=10, n=4):
    rnd = random.Random(seed)
    lw, ld, lh = 2.6, 1.4, 1.2
    A.box("StoneAtlas", (0, 0, lh / 2), (lw, ld, lh), bev=0.12, cell=rnd.randrange(12, 16))
    A.push(Matrix.Translation((0.1, 0.05, lh)) @ Matrix.Scale(1.0, 4, (1, 0, 0)))
    A.lathe("WaxOld", [(1.05, 0.0), (0.95, 0.04), (0.6, 0.07), (0.0, 0.08)], segs=16, center=(0, 0, 0.0))     # merged wax pool
    A.pop()
    spots = [(-0.75, 0.15), (-0.2, -0.25), (0.35, 0.2), (0.85, -0.15), (0.05, 0.35)][:n]
    for i, (x, y) in enumerate(spots):
        h = rnd.uniform(0.6, 1.7) if i != 1 else 0.45
        r = rnd.uniform(0.15, 0.22)
        z = lh + 0.06
        A.lathe("WaxOld", [(r * 1.25, 0), (r * 1.05, 0.1), (r, h * 0.5), (r * 0.96, h), (r * 0.7, h + 0.04), (0.02, h + 0.02)], segs=10,
                center=(x, y, z))
        A.box("Soot", (x, y, z + h + 0.09), (0.03, 0.03, 0.12), bev=0.0)                       # wick
        for d in range(rnd.randrange(2, 5)):                                                   # long drips down the side
            a = rnd.uniform(0, 2 * math.pi); ln = rnd.uniform(0.25, h * 0.85)
            A.lathe("WaxOld", [(0.0, 0.0), (0.06, 0.06), (0.05, ln), (0.03, ln + 0.05)], segs=5,
                    center=(x + math.cos(a) * r * 0.95, y + math.sin(a) * r * 0.95, z + h - ln + 0.02))
        A.lathe("Flame", [(0.0, 0), (0.055, 0.06), (0.045, 0.16), (0.0, 0.27)], segs=6, center=(x, y, z + h + 0.12))
        if i % 2 == 0:
            A.light((x, y, z + h + 0.35), colour=(1.0, 0.6, 0.28), power=28, roblox_range=9, brightness=0.7, radius=0.08)
    for k in range(3):                                   # wax that ran over the front edge of the ledge
        x = rnd.uniform(-0.9, 0.9); ln = rnd.uniform(0.35, 0.9)
        A.lathe("WaxOld", [(0.0, 0.0), (0.07, 0.05), (0.06, ln), (0.09, ln + 0.06), (0.0, ln + 0.1)], segs=6, center=(x, -ld / 2 - 0.02, lh - ln))
    decal(A, "GrimeStreak", -lw / 2, lw / 2, lh - 0.05, 0.1, y=-ld / 2 - 0.03)
    A.collider((0, 0, lh / 2), (lw, ld, lh))
