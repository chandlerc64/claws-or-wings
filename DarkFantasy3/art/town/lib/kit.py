"""kit.py - Hollowmere building pieces, built into an hm.Asset in LOCAL coordinates (use A.push(matrix) to place).

Conventions: a wall runs along +X from x=0 to x=L, its OUTER face is at y=0 facing -Y, thickness T to y=+T,
z=0 is the floor.  Openings: dict(x=left edge, w=width, z=sill/bottom, h=height, arch=True|False).
All sizes in studs (character 5.5-6, door 8 x 5, storey 13-16).
Rules followed (Rook's building rules + realism lane): parts sink into each other (never flush), every reachable
edge chamfered, irregular stones (no two alike), moss lives in the joints, warm emissive glass is its own material.
"""
import math, random
from mathutils import Vector, Matrix, Euler

GAP_H = 0.09      # mortar gap between stones in a course
GAP_V = 0.10      # mortar gap between courses
SINK = 0.15       # how far a stone sinks into the wall core


def M(loc=(0, 0, 0), rz=0.0, rx=0.0, ry=0.0, s=1.0):
    return Matrix.Translation(Vector(loc)) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Scale(s, 4)


# ------------------------------------------------------------------ openings helpers
def opening_poly(o, n_arch=12):
    x0, x1, z0, z1 = o["x"], o["x"] + o["w"], o["z"], o["z"] + o["h"]
    if not o.get("arch"):
        return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    r = o["w"] / 2; xc = x0 + r; zs = z1 - r
    pts = [(x0, z0), (x1, z0), (x1, zs)]
    for k in range(1, n_arch):
        a = math.pi * k / n_arch
        pts.append((xc + r * math.cos(a), zs + r * math.sin(a)))
    pts.append((x0, zs))
    return pts


def excl_interval(o, zb, zt, m):
    """x-interval an opening (plus margin m for its dressed frame) blocks between heights zb..zt, or None."""
    x0, x1, z0, z1 = o["x"], o["x"] + o["w"], o["z"], o["z"] + o["h"]
    bottom = z0 - (m * 0.75 if o.get("sill") else 0.0)
    if zt < bottom or zb > z1 + m:
        return None
    if not o.get("arch"):
        if zb > z1 + m:
            return None
        return (x0 - m, x1 + m)
    r = o["w"] / 2; xc = x0 + r; zs = z1 - r
    if zb <= zs:
        return (x0 - m, x1 + m)
    dz = zb - zs
    R = r + m
    if dz >= R:
        return None
    half = math.sqrt(R * R - dz * dz)
    return (xc - half, xc + half)


def free_intervals(L, blocks):
    blocks = sorted(b for b in blocks if b)
    out = []; cur = 0.0
    for a, b in blocks:
        if a > cur:
            out.append((cur, min(a, L)))
        cur = max(cur, b)
    if cur < L:
        out.append((cur, L))
    return [(a, b) for a, b in out if b - a > 0.35]


# ------------------------------------------------------------------ stones
def stone_cell(A, rnd, x, z):
    """atlas cell for a stone at local (x, z): cells 12-15 are damp mossy base stones, given to the lowest courses
    (by WORLD height, so a wall set on a plinth or a chimney high up stays clean); 0-11 are clean natural stone."""
    wz = (A.xf @ Vector((x, 0.0, z))).z
    p = 0.85 if wz < 1.7 else 0.45 if wz < 3.0 else 0.12 if wz < 4.5 else 0.0
    return rnd.randrange(12, 16) if rnd.random() < p else rnd.randrange(12)


def decal(A, mat, x0, x1, z_top, z_bot, y=-0.025, tile=8.0):
    """grime decal card on a flat outer face (facing -Y): GrimeStreak (image top = the drip line) or GrimeBase
    (image bottom = the ground).  Tiles along x every `tile` studs with a random offset."""
    if z_top - z_bot < 0.2 or x1 - x0 < 0.2:
        return
    u0 = A.rnd.random()
    A.P(mat).add_face([A.T((x0, y, z_bot)), A.T((x1, y, z_bot)), A.T((x1, y, z_top)), A.T((x0, y, z_top))],
                      [(u0, 0.0), (u0 + (x1 - x0) / tile, 0.0), (u0 + (x1 - x0) / tile, 1.0), (u0, 1.0)])


def face_stone(A, x0, x1, z0, z1, face, T, rnd, depth=None, mat="StoneAtlas"):
    """one irregular dressed fieldstone on a wall face.  face 'out' (y=0, facing -Y) or 'in' (y=T, facing +Y)."""
    d = depth if depth is not None else rnd.uniform(0.10, 0.22)
    j = lambda s=0.07: rnd.uniform(-s, s)
    w, h = x1 - x0, z1 - z0
    js = min(0.16, w * 0.09, h * 0.11)
    if face == "out":
        yf, yb = -d, SINK
        A_ = [(x0 + j(js), yf + j(0.04), z0 + j(js)), (x1 + j(js), yf + j(0.04), z0 + j(js)),
              (x1 + j(js), yf + j(0.04), z1 + j(js)), (x0 + j(js), yf + j(0.04), z1 + j(js))]
        B_ = [(x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1)]
    else:
        yf, yb = T + d, T - SINK
        A_ = [(x1 + j(js), yf + j(0.04), z0 + j(js)), (x0 + j(js), yf + j(0.04), z0 + j(js)),
              (x0 + j(js), yf + j(0.04), z1 + j(js)), (x1 + j(js), yf + j(0.04), z1 + j(js))]
        B_ = [(x1, yb, z0), (x0, yb, z0), (x0, yb, z1), (x1, yb, z1)]
    bev = min(0.11, w * 0.12, h * 0.12)
    A.slab(mat, A_, B_, bevA=bev, bevB=0.0, cell=stone_cell(A, rnd, (x0 + x1) / 2, z0), capB=True)


def through_stone(A, x0, x1, z0, z1, T, rnd, out_d=0.32, in_d=0.32, mat="StoneAtlas", ext_in=True):
    """a dressed block through the full wall (jambs, voussoirs, quoins) - shows on both faces + the reveal."""
    yf, yb = -out_d, (T + in_d) if ext_in else T - SINK
    A_ = [(x0, yf, z0), (x1, yf, z0), (x1, yf, z1), (x0, yf, z1)]
    B_ = [(x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1)]
    bev = min(0.12, (x1 - x0) * 0.15, (z1 - z0) * 0.15)
    A.slab(mat, A_, B_, bevA=bev, bevB=bev if ext_in else 0.0, cell=stone_cell(A, rnd, (x0 + x1) / 2, z0))


def wedge_stone(A, pts2d, T, rnd, out_d=0.34, in_d=0.34, mat="StoneAtlas", ext_in=True):
    """voussoir: a quad (x,z) prism through the wall.  pts2d = [inner-left, inner-right, outer-right, outer-left]."""
    yf, yb = -out_d, (T + in_d) if ext_in else T - SINK
    A_ = [(x, yf, z) for x, z in pts2d]
    B_ = [(x, yb, z) for x, z in pts2d]
    A.slab(mat, A_, B_, bevA=0.1, bevB=0.1 if ext_in else 0.0, cell=stone_cell(A, rnd, pts2d[0][0], min(z for _, z in pts2d)))


# ------------------------------------------------------------------ the fieldstone wall
def stone_wall(A, L, H, T=2.0, openings=(), inner="stone", seed=1, frame_m=1.25, ends=(False, False),
               course=(0.95, 1.5), stone_len=(1.3, 3.1), base_plinth=True):
    """Fieldstone wall: mossy mortar core with holes, irregular coursed stones on the outer face (and inner face if
    inner='stone'; 'plaster' gives a plastered inside, None leaves the core).  Openings get dressed jamb stones,
    voussoir arches or lintels and sills.  ends=(left,right) True -> quoin stones wrapping that end."""
    rnd = random.Random(seed)
    ops = [dict(o) for o in openings]
    holes = [opening_poly(o) for o in ops]
    # core (mortar, moss in the joints) - faces only where stones don't cover it fully; it sinks behind them
    A.panel("Mortar", [(0, 0), (L, 0), (L, H), (0, H)], holes, 0.0, T, faces=(True, inner != "plaster"))
    if inner == "plaster":
        A.panel("Plaster", [(0.05, 0.02), (L - 0.05, 0.02), (L - 0.05, H - 0.02), (0.05, H - 0.02)], holes,
                T - 0.3, T + 0.08, faces=(False, True))
    A.collider((L / 2, T / 2, H / 2), (L, T, H))      # coarse; openings are cut by the builder (see wall_colliders)

    faces = ["out"] + (["in"] if inner == "stone" else [])
    quoin_m = 1.0
    for face in faces:
        z = 0.0
        ci = 0
        while z < H - 0.3:
            ch = rnd.uniform(*course) if not (base_plinth and ci == 0) else rnd.uniform(1.4, 1.8)
            if H - (z + ch) < 0.7:
                ch = H - z
            zb, zt = z + GAP_V / 2, z + ch - GAP_V / 2
            blocks = [excl_interval(o, zb, zt, frame_m) for o in ops]
            if ends[0]:
                blocks.append((-1, quoin_m + 0.6))
            if ends[1]:
                blocks.append((L - quoin_m - 0.6, L + 1))
            for a, b in free_intervals(L, blocks):
                x = a
                first = True
                while x < b - 0.05:
                    sl = rnd.uniform(*stone_len) * (0.6 if first and ci % 2 else 1.0)
                    first = False
                    if b - (x + sl) < 1.0:
                        sl = b - x
                    face_stone(A, x + GAP_H / 2, x + sl - GAP_H / 2, zb, zt, face, T, rnd,
                               depth=rnd.uniform(0.22, 0.32) if (base_plinth and ci == 0) else None)
                    x += sl
            z += ch; ci += 1

    # dressed frames around openings
    for o in ops:
        frame_opening(A, o, T, rnd, frame_m, both=(inner == "stone"))
    # quoins at the ends (alternate long / short, wrap the corner by T so the next wall butts into them)
    for side, on in enumerate(ends):
        if not on:
            continue
        z = 0.0; k = 0
        while z < H - 0.2:
            h = min(rnd.uniform(1.1, 1.4), H - z)
            long_ = (k % 2 == 0)
            ln = quoin_m + (0.9 if long_ else 0.3)
            if side == 0:
                x0, x1 = -0.35, ln - 0.35
            else:
                x0, x1 = L - ln + 0.35, L + 0.35
            through_stone(A, x0, x1, z + GAP_V / 2, z + h - GAP_V / 2, T, rnd, out_d=0.4, in_d=0.35,
                          ext_in=(inner == "stone"))
            z += h; k += 1


def frame_opening(A, o, T, rnd, m=1.25, both=True):
    x0, x1, z0, z1 = o["x"], o["x"] + o["w"], o["z"], o["z"] + o["h"]
    arch = o.get("arch")
    r = o["w"] / 2; xc = x0 + r
    zs = z1 - r if arch else z1
    # jambs: alternating long/short blocks from the bottom to the spring line
    z = z0; k = 0
    while z < zs - 0.2:
        h = min(rnd.uniform(1.0, 1.5), zs - z)
        w = m * (1.0 if k % 2 == 0 else 0.7)
        for side in (0, 1):
            if side == 0:
                through_stone(A, x0 - w, x0, z + GAP_V / 2, z + h - GAP_V / 2, T, rnd, ext_in=both)
            else:
                through_stone(A, x1, x1 + w, z + GAP_V / 2, z + h - GAP_V / 2, T, rnd, ext_in=both)
        z += h; k += 1
    if arch:
        n = max(7, int(math.pi * (r + m / 2) / 1.05)) | 1        # odd -> a keystone in the middle
        for i in range(n):
            a0 = math.pi * (1 - i / n); a1 = math.pi * (1 - (i + 1) / n)
            g = 0.018
            ro = r + m * (1.25 if i == n // 2 else 1.0)
            pts = [(xc + r * math.cos(a0 - g), zs + r * math.sin(a0 - g)), (xc + r * math.cos(a1 + g), zs + r * math.sin(a1 + g)),
                   (xc + ro * math.cos(a1 + g), zs + ro * math.sin(a1 + g)), (xc + ro * math.cos(a0 - g), zs + ro * math.sin(a0 - g))]
            wedge_stone(A, pts, T, rnd, out_d=0.42 if i == n // 2 else 0.36, ext_in=both)
    else:
        through_stone(A, x0 - m * 0.9, x1 + m * 0.9, z1 + GAP_V / 2, z1 + 1.25, T, rnd, out_d=0.4, ext_in=both)   # lintel
    if o.get("sill"):
        A.box("StoneAtlas", ((x0 + x1) / 2, T / 2 - 0.25, z0 - 0.35), (o["w"] + 1.4, T + 1.3, 0.62), bev=0.1,
              cell=stone_cell(A, rnd, x0, z0))
    elif o.get("threshold"):
        A.box("StoneAtlas", ((x0 + x1) / 2, T / 2, 0.08), (o["w"] + 0.6, T + 0.9, 0.3), bev=0.08, cell=stone_cell(A, rnd, x0, 0.0))


def wall_colliders(L, H, T, openings):
    """boxes for a wall with rectangular holes (arch tops treated as solid above the spring line)."""
    out = []
    xs = sorted([(o["x"], o["x"] + o["w"], o["z"], o["z"] + o["h"]) for o in openings])
    cur = 0.0
    for x0, x1, z0, z1 in xs:
        if x0 > cur:
            out.append(((cur + x0) / 2, T / 2, H / 2, x0 - cur, T, H))
        if z0 > 0.05:
            out.append(((x0 + x1) / 2, T / 2, z0 / 2, x1 - x0, T, z0))
        out.append(((x0 + x1) / 2, T / 2, (z1 + H) / 2, x1 - x0, T, H - z1))
        cur = x1
    if cur < L:
        out.append(((cur + L) / 2, T / 2, H / 2, L - cur, T, H))
    return out


# ------------------------------------------------------------------ windows and doors
def window(A, o, T, seed=1, depth_in=0.9, lattice=True, shutters=False):
    """mullioned window set in an opening: oak frame, stone-coloured iron came lattice, amber emissive glass
    (WindowGlow, its own MeshPart so Studio lights it), a warm light just inside."""
    rnd = random.Random(seed)
    x0, x1, z0, z1 = o["x"], o["x"] + o["w"], o["z"], o["z"] + o["h"]
    yg = depth_in                                 # glass plane, set back into the reveal
    poly = opening_poly(o, 14)
    # glass (slightly inside the frame so frame sinks over its edge)
    gp = [(x, z) for x, z in poly]
    A.panel("WindowGlow", gp, [], yg, yg + 0.06, faces=(True, True))
    # frame: 4 members (arch top approximated by short straight members along the curve)
    fw = 0.32
    for i in range(len(poly)):
        p, q = Vector((poly[i][0], poly[i][1])), Vector((poly[(i + 1) % len(poly)][0], poly[(i + 1) % len(poly)][1]))
        mid = (p + q) / 2; dv = q - p; ln = dv.length
        ang = math.atan2(dv.y, dv.x)
        A.box("Timber", (mid.x, yg - 0.1, mid.y), (ln + fw, 0.42, fw), rot=(0, -ang, 0), bev=0.05)
    # mullion + transom
    xm = (x0 + x1) / 2
    zt = z0 + (z1 - z0) * (0.55 if not o.get("arch") else 0.5)
    A.box("Timber", (xm, yg - 0.08, (z0 + (z1 if not o.get("arch") else z1 - 0.3)) / 2), (0.26, 0.36, (z1 - z0) - 0.3), bev=0.04)
    A.box("Timber", (xm, yg - 0.08, zt), (o["w"] - 0.2, 0.34, 0.24), bev=0.04)
    if lattice:   # leaded diamond came (thin iron strips) - real content on the glass, not a blank glowing pane
        step = 0.95
        top = z1 if not o.get("arch") else z1 - 0.15
        for k in range(-12, 12):
            for sgn in (1, -1):
                # line x = x0 + k*step + sgn*(z - z0)
                pts = []
                zz = z0
                xa = x0 + k * step
                za, zb_ = z0, top
                # clip to rectangle [x0,x1]x[z0,top]
                t0 = max(za, z0 + (x0 - xa) * sgn if sgn > 0 else z0 - (x1 - xa))
                t_lo, t_hi = z0, top
                if sgn > 0:
                    t_lo = max(t_lo, z0 + (x0 - xa)); t_hi = min(t_hi, z0 + (x1 - xa))
                else:
                    t_lo = max(t_lo, z0 - (x1 - xa)); t_hi = min(t_hi, z0 - (x0 - xa))
                if t_hi - t_lo < 0.3:
                    continue
                if o.get("arch"):
                    r = o["w"] / 2; xc = x0 + r; zs = z1 - r
                    def inside(t):
                        x = xa + sgn * (t - z0)
                        return t <= zs or (x - xc) ** 2 + (t - zs) ** 2 <= (r - 0.12) ** 2
                    while t_hi > t_lo and not inside(t_hi):
                        t_hi -= 0.05
                    if t_hi - t_lo < 0.3:
                        continue
                pa = (xa + sgn * (t_lo - z0), t_lo); pb = (xa + sgn * (t_hi - z0), t_hi)
                mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
                ln = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
                ang = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
                A.box("Iron", (mid[0], yg - 0.025, mid[1]), (ln, 0.07, 0.06), rot=(0, -ang, 0), grain=None)
    if shutters and not o.get("arch"):
        for side in (0, 1):
            w = o["w"] / 2
            xs = x0 - w / 2 - 0.15 if side == 0 else x1 + w / 2 + 0.15
            shutter(A, xs, z0, z1, w, rnd)
    A.light(((x0 + x1) / 2, yg + 1.5, (z0 + z1) / 2), power=40, roblox_range=14, brightness=0.9, kind="win")
    # warm spill outside the window (the amber pools on the stone in the references); Roblox: shadowless, short range
    A.light(((x0 + x1) / 2, -1.8, z0 + (z1 - z0) * 0.4), power=22, roblox_range=9, brightness=0.5, kind="spill")


def shutter(A, xc, z0, z1, w, rnd):
    y = -0.55
    nb = max(2, int(w / 0.75))
    bw = w / nb
    for i in range(nb):
        A.box("DoorPlanks", (xc - w / 2 + bw * (i + 0.5), y, (z0 + z1) / 2 + rnd.uniform(-0.05, 0.05)), (bw - 0.05, 0.18, z1 - z0), bev=0.03,
              grain=(0, 0, 1))
    for zz in (z0 + 0.5, z1 - 0.5):
        A.box("DoorPlanks", (xc, y - 0.12, zz), (w, 0.14, 0.45), bev=0.03, grain=(1, 0, 0))


def door_leaf(A, x0, w, z0, h, arch=True, y=0.6, seed=1, open_deg=0.0, hinge="left"):
    """iron-strapped plank door: vertical boards, three strap hinges with scroll ends, studs, ring pull.
    open_deg swings it inward around its hinge (enterable buildings keep it open, pressed against the reveal)."""
    rnd = random.Random(seed)
    hx = x0 if hinge == "left" else x0 + w
    sgn = 1 if hinge == "left" else -1
    rot = Matrix.Translation((hx, y, 0)) @ Matrix.Rotation(math.radians(open_deg) * sgn, 4, "Z") @ Matrix.Translation((-hx, -y, 0))
    A.push(rot)
    r = w / 2; xc = x0 + r; zs = z0 + h - r
    nb = max(4, int(round(w / 0.85)))
    bw = w / nb
    t = 0.32
    for i in range(nb):
        bx0 = x0 + i * bw + 0.03; bx1 = x0 + (i + 1) * bw - 0.03
        mx = (bx0 + bx1) / 2
        if arch:
            top = zs + math.sqrt(max(0.0, r * r - (mx - xc) ** 2)) - 0.05
        else:
            top = z0 + h
        A.box("DoorPlanks", (mx, y + t / 2, (z0 + top) / 2), (bx1 - bx0, t, top - z0), bev=0.04, grain=(0, 0, 1))
    for k, zz in enumerate((z0 + 1.2, z0 + h * 0.5, zs - 0.4 if arch else z0 + h - 1.2)):
        L = w * 0.86
        sx = x0 + 0.1 if hinge == "left" else x0 + w - 0.1 - L
        A.box("Iron", (sx + L / 2, y - 0.04, zz), (L, 0.1, 0.42), bev=0.03, grain=(1, 0, 0))
        tip = sx + L if hinge == "left" else sx
        A.tube("Iron", [(tip, y - 0.06, zz), (tip + 0.3 * sgn, y - 0.06, zz + 0.25), (tip + 0.15 * sgn, y - 0.06, zz + 0.45),
                        (tip - 0.05 * sgn, y - 0.06, zz + 0.3)], 0.06, segs=6)
        for n in range(5):
            A.box("Iron", (sx + 0.3 + n * (L - 0.6) / 4, y - 0.12, zz), (0.12, 0.08, 0.12), bev=0.03)
    pull_x = x0 + w - 0.8 if hinge == "left" else x0 + 0.8
    A.disc("Iron", (pull_x, y - 0.08, z0 + 3.4), 0.28, normal=(0, -1, 0), segs=10)
    ring = [(pull_x + 0.38 * math.sin(2 * math.pi * k / 16), y - 0.16, z0 + 3.0 + 0.38 * math.cos(2 * math.pi * k / 16)) for k in range(16)]
    A.tube("Iron", ring, 0.05, segs=6, closed=True)
    A.pop()


# ------------------------------------------------------------------ timber-frame storey
def timber_storey(A, L, H, T=1.2, openings=(), seed=1, braces=True, jetty=0.0):
    """plaster infill panel with an oak frame proud of it: sole plate, head plate, posts every ~4 studs, a mid rail,
    curved-look diagonal braces at the ends, frames around windows."""
    rnd = random.Random(seed)
    ops = [dict(o) for o in openings]
    holes = [opening_poly(o) for o in ops]
    A.panel("Plaster", [(0, 0), (L, 0), (L, H), (0, H)], holes, 0.0, T)
    A.collider((L / 2, T / 2, H / 2), (L, T, H))
    pd = 0.25                              # how far timbers stand proud of the plaster
    tw = 0.75
    def beam_h(xa, xb, z, h=0.8):
        A.box("Timber", ((xa + xb) / 2, -pd / 2 + 0.1, z), (xb - xa, pd + 0.4, h), bev=0.07, grain=(1, 0, 0))
    def post(x, za, zb):
        A.box("Timber", (x, -pd / 2 + 0.1, (za + zb) / 2), (tw, pd + 0.4, zb - za), bev=0.07, grain=(0, 0, 1))
    beam_h(-0.3, L + 0.3, 0.4, 0.9)        # sole plate
    beam_h(-0.3, L + 0.3, H - 0.45, 0.9)   # head plate
    # posts, skipping window spans
    n = max(2, int(round(L / 4.0)))
    xs = [L * i / n for i in range(n + 1)]
    xs[0] = 0.4; xs[-1] = L - 0.4
    for x in xs:
        if any(o["x"] - 0.5 < x < o["x"] + o["w"] + 0.5 for o in ops):
            continue
        post(x, 0.85, H - 0.9)
    for o in ops:
        post(o["x"] - 0.4, 0.85, H - 0.9); post(o["x"] + o["w"] + 0.4, 0.85, H - 0.9)
        beam_h(o["x"] - 0.8, o["x"] + o["w"] + 0.8, o["z"] - 0.35, 0.6)
        beam_h(o["x"] - 0.8, o["x"] + o["w"] + 0.8, o["z"] + o["h"] + 0.35, 0.6)
    # mid rail between posts outside windows
    zr = H * 0.45
    for i in range(len(xs) - 1):
        a, b = xs[i] + tw / 2, xs[i + 1] - tw / 2
        if any(not (b < o["x"] - 0.8 or a > o["x"] + o["w"] + 0.8) for o in ops):
            continue
        beam_h(a - 0.1, b + 0.1, zr, 0.6)
    if braces:   # diagonal braces in the first and last bay (the storybook "herringbone" read)
        for (a, b, up) in ((xs[0], xs[1], True), (xs[-2], xs[-1], False)):
            if any(not (b < o["x"] - 0.8 or a > o["x"] + o["w"] + 0.8) for o in ops):
                continue
            za, zb = 0.9, H - 0.9
            p0 = Vector((a, za)) if up else Vector((b, za)); p1 = Vector((b, zb)) if up else Vector((a, zb))
            mid = (p0 + p1) / 2; dv = p1 - p0
            A.box("Timber", (mid.x, -pd / 2 + 0.05, mid.y), (dv.length, pd + 0.3, 0.6), rot=(0, -math.atan2(dv.y, dv.x), 0),
                  bev=0.06)
    # weathering decals on the plaster: rising damp along the foot, water streaks under every sill and under the
    # head plate (rain off the eaves)
    decal(A, "GrimeBase", 0.0, L, 2.4 + rnd.uniform(0, 0.6), 0.82)
    decal(A, "GrimeStreak", 0.0, L, H - 0.88, H - 0.88 - rnd.uniform(2.2, 3.2))
    for o in ops:
        zt = o["z"] - 0.66
        decal(A, "GrimeStreak", o["x"] - 0.4, o["x"] + o["w"] + 0.4, zt, max(0.9, zt - rnd.uniform(2.5, 4.0)), y=-0.03)
    # inner face timbers too (posts only) so the inside reads the same
    for x in xs:
        if any(o["x"] - 0.5 < x < o["x"] + o["w"] + 0.5 for o in ops):
            continue
        A.box("Timber", (x, T + 0.1, H / 2), (tw, 0.4, H - 0.2), bev=0.06, grain=(0, 0, 1))


# ------------------------------------------------------------------ roofs
def shingle_course(A, mat, p0, p1, up, normal, width, expo, thick, rnd, tilt=0.07, jitter=0.04, cell_set=None, deform=None):
    """a row of shingles from p0 to p1 (the butt line); each shingle runs 'up' the slope by expo*1.7 (overlapping the
    course above), lifted at the butt by tilt, slightly turned and offset - no two alike."""
    p0, p1, up, nrm = Vector(p0), Vector(p1), Vector(up).normalized(), Vector(normal).normalized()
    along = (p1 - p0); L = along.length; along.normalize()
    x = -rnd.uniform(0, width * 0.5)
    ln = expo * 1.75
    while x < L:
        w = width * rnd.uniform(0.8, 1.2)
        xa, xb = max(0.0, x), min(L, x + w - 0.06)
        if xb - xa > 0.25:
            yaw = rnd.uniform(-0.05, 0.05)
            lift = tilt + rnd.uniform(-0.03, 0.03)
            c = p0 + along * ((xa + xb) / 2)
            a2 = (along + up * yaw).normalized()
            u2 = (up - nrm * lift).normalized()                      # butt lifted off the deck
            n2 = a2.cross(u2).normalized()
            if n2.dot(nrm) < 0:
                n2 = -n2
            hw = (xb - xa) / 2
            base = c + nrm * (thick * 0.5 + rnd.uniform(0, jitter))
            # A = top face (front), corners bl, br, tr, tl with 'bottom' = butt edge
            def P(s, t, o):
                q = base + a2 * s + u2 * t + n2 * o
                return tuple(deform(q) if deform else q)
            Atop = [P(-hw, 0, thick / 2), P(hw, 0, thick / 2), P(hw, ln, thick / 2), P(-hw, ln, thick / 2)]
            Bbot = [P(-hw, 0, -thick / 2), P(hw, 0, -thick / 2), P(hw, ln, -thick / 2), P(-hw, ln, -thick / 2)]
            # Atop winding must face +n2: (br-bl) x (tl-bl) = a2 x u2 = n2  OK
            A.slab(mat, Atop, Bbot, bevA=min(0.06, thick * 0.4), bevB=0.0,
                   cell=(rnd.choice(cell_set) if cell_set else rnd.randrange(16)))
        x += w


def gable_roof(A, L, W, eave_z, pitch_deg=52, overhang=1.6, mat="TerracottaAtlas", seed=3, sag=0.6, deck=0.5,
               expo=1.15, sh_w=1.7, ends=True, ridge=True, gable_ext=1.2):
    """roof over a rectangle x 0..L, y 0..W (ridge along X at y=W/2).  Returns ridge z.
    deck (planks underside visible inside), shingle courses, ridge cap, barge boards; the whole roof sags a little
    in the middle of the ridge (sag studs) so the line is crooked, never ruler-straight."""
    rnd = random.Random(seed)
    p = math.radians(pitch_deg)
    half = W / 2
    rz = eave_z + half * math.tan(p)
    x0, x1 = -gable_ext, L + gable_ext
    def deform(q):
        t = (q.x - x0) / (x1 - x0)
        hgt = max(0.0, (q.z - eave_z) / (rz - eave_z + 1e-6))
        return Vector((q.x, q.y, q.z - sag * math.sin(math.pi * t) * (0.3 + 0.7 * hgt)))
    for side in (0, 1):
        sgn = -1 if side == 0 else 1                     # side 0 = the y=0 (front) slope
        # slope frame
        y_e = (0 if side == 0 else W) + sgn * overhang
        z_e = eave_z - overhang * math.tan(p)
        up = Vector((0, -sgn * math.cos(p), math.sin(p)))
        nrm = Vector((0, sgn * math.sin(p), math.cos(p)))
        slope_len = (half + overhang) / math.cos(p)
        # deck: a thick board slab (Planks), underside visible from inside
        e = Vector((0, y_e, z_e)); r = Vector((0, W / 2, rz))
        def dp(x, base, off):
            v = Vector((x, base.y, base.z)) + nrm * (off - sag - 0.08)     # deck sits under the sagged shingles
            return tuple(deform(v))
        if side == 0:
            Atop = [dp(x0, e, 0), dp(x1, e, 0), dp(x1, r, 0), dp(x0, r, 0)]
            Bbot = [dp(x0, e, -deck), dp(x1, e, -deck), dp(x1, r, -deck), dp(x0, r, -deck)]
        else:
            Atop = [dp(x1, e, 0), dp(x0, e, 0), dp(x0, r, 0), dp(x1, r, 0)]
            Bbot = [dp(x1, e, -deck), dp(x0, e, -deck), dp(x0, r, -deck), dp(x1, r, -deck)]
        A.slab("Planks", Atop, Bbot, bevA=0.0, bevB=0.0, grain=(0, 0, 1) if True else None)
        # shingle courses from eave to ridge
        s = 0.0; k = 0
        while s < slope_len - 0.4:
            base = e + up * s
            A.push(Matrix.Identity(4))
            shingle_course(A, mat, (x0 - 0.2, base.y, base.z), (x1 + 0.2, base.y, base.z), up, nrm, sh_w, expo, 0.22, rnd,
                           deform=deform)
            A.pop()
            s += expo * rnd.uniform(0.95, 1.05); k += 1
        # barge boards along both gable edges
        if ends:
            for xg in (x0 - 0.15, x1 + 0.15):
                pa = Vector((xg, y_e, z_e)) - nrm * 0.3; pb = Vector((xg, W / 2, rz)) - nrm * 0.3
                mid = (pa + pb) / 2; dv = pb - pa
                ob = Matrix.Translation(mid)
                ang = math.atan2(dv.z, dv.y * 1.0)
                A.box("Timber", tuple(deform(mid)), (0.45, dv.length, 1.0), rot=(ang, 0, 0), bev=0.07, grain=(0, 1, 0))
    if ridge:   # ridge cap: half-round tiles along the top
        n = int((x1 - x0) / 1.4)
        for i in range(n):
            xa = x0 + i * (x1 - x0) / n
            c = deform(Vector((xa + (x1 - x0) / n / 2, W / 2, rz + 0.2)))
            A.lathe(mat if mat != "SlateAtlas" else "SlateAtlas", [(0.55, 0), (0.6, (x1 - x0) / n + 0.1)], segs=8,
                    center=(c.x - (x1 - x0) / n / 2, c.y, c.z), rot=(0, math.pi / 2, 0), cap_top=True, cap_bot=True)
    return rz


def gable_end(A, W, eave_z, rz, T=1.2, mat="Plaster", window_o=None, x=0.0, y_in=0.0, timber=True, seed=5):
    """triangular gable infill (local XZ: x across 0..W, z from eave to ridge), timbered, with an optional window."""
    pts = [(0.2, eave_z), (W - 0.2, eave_z), (W / 2, rz - 0.4)]
    holes = [opening_poly(window_o)] if window_o else []
    A.panel(mat, pts, holes, 0.0, T)
    if timber:
        A.box("Timber", (W / 2, -0.05, eave_z + 0.4), (W, 0.6, 0.8), bev=0.07, grain=(1, 0, 0))
        A.box("Timber", (W / 2, -0.05, (eave_z + rz) / 2 + 0.2), (0.7, 0.6, rz - eave_z - 1.2), bev=0.07, grain=(0, 0, 1))
        for sgn in (-1, 1):
            pa = Vector((W / 2 + sgn * (W / 2 - 1.2), eave_z + 0.8)); pb = Vector((W / 2 + sgn * 1.4, eave_z + (rz - eave_z) * 0.55))
            mid = (pa + pb) / 2; dv = pb - pa
            A.box("Timber", (mid.x, -0.05, mid.y), (dv.length, 0.6, 0.6), rot=(0, -math.atan2(dv.y, dv.x), 0), bev=0.06)
    if window_o:
        window(A, window_o, T, seed=seed, depth_in=0.45)


def dormer(A, x, w=6.0, h=6.5, slope_pitch=52, mat="TerracottaAtlas", seed=7):
    """a small gabled dormer standing on a roof slope (local: centred at x, its front at y=0, base z=0).
    Built as walls + mini gable roof + window.  The builder places it so its back sinks into the roof."""
    rnd = random.Random(seed)
    d = 6.0
    # cheeks (plaster + timber) and front
    o = dict(x=x - 1.6, w=3.2, z=0.9, h=4.0, arch=False)
    A.push(Matrix.Translation((0, 0, 0)))
    timber_storey(A, w, h, T=0.8, openings=[dict(o, x=(w - 3.2) / 2)], seed=seed, braces=False) if False else None
    A.pop()
    A.push(Matrix.Translation((x - w / 2, 0, 0)))
    A.panel("Plaster", [(0, 0), (w, 0), (w, h), (0, h)], [opening_poly(dict(x=(w - 3.0) / 2, w=3.0, z=1.2, h=3.8))], 0.0, 0.7)
    for xx in (0.3, w - 0.3):
        A.box("Timber", (xx, -0.1, h / 2), (0.65, 0.7, h), bev=0.06, grain=(0, 0, 1))
    A.box("Timber", (w / 2, -0.1, 0.35), (w + 0.4, 0.75, 0.7), bev=0.06, grain=(1, 0, 0))
    A.box("Timber", (w / 2, -0.1, h - 0.3), (w + 0.4, 0.75, 0.6), bev=0.06, grain=(1, 0, 0))
    for side_x in (0.0, w):
        A.push(Matrix.Translation((side_x, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
        A.panel("Plaster", [(0, 0), (d, 0), (d, h * 0.25), (0, h)], [], -0.35, 0.35)
        A.pop()
    window(A, dict(x=(w - 3.0) / 2, w=3.0, z=1.2, h=3.8), 0.7, seed=seed, depth_in=0.35, lattice=True)
    # mini gable roof, ridge running back into the main roof (along +Y)
    A.push(Matrix.Translation((w, -1.2, h)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    gable_roof(A, d + 1.2, w, 0.0, pitch_deg=55, overhang=0.9, mat=mat, seed=seed + 1, sag=0.1, expo=0.9, sh_w=1.2,
               gable_ext=0.3, ends=False, ridge=True)
    A.pop()
    rz = (w / 2) * math.tan(math.radians(55))
    A.push(Matrix.Translation((0, 0, h)))
    A.panel("Plaster", [(0.1, 0), (w - 0.1, 0), (w / 2, rz - 0.3)], [], -0.1, 0.5)
    A.box("Timber", (w / 2, -0.2, rz * 0.45), (0.5, 0.5, rz * 0.8), bev=0.05, grain=(0, 0, 1))
    A.pop()
    A.pop()


def chimney(A, x, y, z0, h, w=3.4, d=3.0, seed=9, pots=2):
    """fieldstone stack with a projecting cap course and clay pots; the base sinks into the roof below z0."""
    rnd = random.Random(seed)
    A.box("Mortar", (x, y, z0 + h / 2), (w - 0.3, d - 0.3, h), bev=0.0)
    for face, (nx, ny) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        rot = math.atan2(-nx, ny) if False else [0, math.pi / 2, math.pi, -math.pi / 2][face]
        L = w if face % 2 == 0 else d
        A.push(Matrix.Translation((x, y, z0)) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Translation((-L / 2, -(d if face % 2 == 0 else w) / 2 + 0.15, 0)))
        z = 0.0
        while z < h - 0.2:
            ch = min(rnd.uniform(0.8, 1.2), h - z)
            xx = -0.15
            while xx < L + 0.1:
                sl = min(rnd.uniform(0.9, 1.6), L + 0.15 - xx)
                if sl < 0.35:
                    break
                face_stone(A, xx + 0.06, xx + sl - 0.06, z + 0.07, z + ch - 0.07, "out", 0.5, rnd, depth=rnd.uniform(0.12, 0.22))
                xx += sl
            z += ch
        A.pop()
    A.box("StoneAtlas", (x, y, z0 + h + 0.25), (w + 0.8, d + 0.8, 0.55), bev=0.1, cell=rnd.randrange(12), front_axis="z")
    for i in range(pots):
        px = x + (i - (pots - 1) / 2) * 1.3
        A.lathe("TerracottaAtlas" if False else "Soot", [(0.42, 0), (0.48, 0.4), (0.36, 1.2), (0.42, 1.5), (0.3, 1.5)], segs=12,
                center=(px, y, z0 + h + 0.5), cap_top=False)
    A.light((x, y, z0 + h + 1.2), colour=(1.0, 0.45, 0.15), power=0, roblox_range=0, brightness=0)   # ember source marker


# ------------------------------------------------------------------ tower caps
def witch_hat(A, r=7.0, h=16.0, mat="SlateAtlas", seed=11, flare=2.0, bend=(4.5, 1.6), courses=None):
    """witch-hat tower cap: flared eave, concave cone, crooked bent tip, shingled in rings.  Base at z=0."""
    rnd = random.Random(seed)
    def prof(t):            # t 0..1 up the cone -> radius (concave, flared)
        return (r + flare) * (1 - t) ** 1.7 + 0.12
    def ctr(t):
        return Vector((bend[0] * t ** 2, bend[1] * t ** 2, h * t))
    # core cone (deck)
    n_r = 28
    rings = []
    tN = 22
    prof_pts = []
    for i in range(tN + 1):
        t = i / tN
        prof_pts.append((prof(t) - 0.3, h * t))
    A.lathe("Planks", [(max(0.05, rr), z) for rr, z in prof_pts[:-1]] + [(0.05, h)], segs=n_r, lean=bend, cap_top=False)
    # shingle rings
    s = 0.0; k = 0
    expo = 0.85
    total = sum(math.hypot(prof(i / 60) - prof((i + 1) / 60), h / 60) for i in range(60))
    while s < total * 0.93:
        # find t at arc length s
        acc = 0.0; t = 0.0
        for i in range(400):
            dt = 1 / 400
            seg = math.hypot(prof(t) - prof(t + dt), h * dt)
            if acc + seg > s:
                break
            acc += seg; t += dt
        rr = prof(t); c = ctr(t)
        dr = prof(min(1, t + 0.01)) - rr; dz = h * 0.01
        slope = math.atan2(dz, -dr)                       # angle of the cone surface from horizontal
        circ = 2 * math.pi * rr
        nsh = max(6, int(circ / 1.15))
        off = rnd.random()
        for j in range(nsh):
            a = 2 * math.pi * (j + off + rnd.uniform(-0.08, 0.08)) / nsh
            radial = Vector((math.cos(a), math.sin(a), 0))
            tang = Vector((-math.sin(a), math.cos(a), 0))
            up = (-radial * math.cos(slope) + Vector((0, 0, 1)) * math.sin(slope)).normalized()
            nrm = tang.cross(up).normalized()
            if nrm.dot(radial) < 0:
                nrm = -nrm
            wv = circ / nsh * 1.08
            ln = expo * 1.8
            lift = 0.08
            u2 = (up - nrm * lift).normalized()
            base = c + radial * (rr - 0.05) + nrm * 0.12
            def P(si, ti, o):
                return tuple(base + tang * si + u2 * ti + nrm * o)
            hw = wv / 2; th = 0.16
            At = [P(-hw, 0, th / 2), P(hw, 0, th / 2), P(hw * 0.85, ln, th / 2), P(-hw * 0.85, ln, th / 2)]
            Bt = [P(-hw, 0, -th / 2), P(hw, 0, -th / 2), P(hw * 0.85, ln, -th / 2), P(-hw * 0.85, ln, -th / 2)]
            A.slab(mat, At, Bt, bevA=0.05, cell=rnd.randrange(16))
        s += expo; k += 1
    # tip finial (iron) on the bent end
    tip = ctr(1.0)
    A.lathe("Iron", [(0.3, 0), (0.18, 0.6), (0.25, 0.9), (0.06, 2.4), (0.01, 2.6)], segs=8, center=(tip.x, tip.y, tip.z - 0.6), cap_top=False)
    A.collider((0, 0, h * 0.3), (r * 1.6, r * 1.6, h * 0.6))


def mushroom_cap(A, r=7.5, h=5.5, seed=13, stem_r=5.2, spots=34):
    """mushroom-dome roof, built like a real fungus (photoreal pass): an asymmetric, lumpy cap whose margin curls
    under, fungal skin with subsurface (MushroomSkin), fine wavy gills beneath, and small irregular veil scales
    (pale, flattened, clustered toward the crown).  A faint violet glow from the gills (light only).  Base at z=0."""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 2 * math.pi) for _ in range(6)]
    lean = Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25)))

    def lump(a, t):
        return (0.055 * math.sin(3 * a + ph[0]) + 0.035 * math.sin(5 * a + ph[1]) + 0.02 * math.sin(9 * a + ph[2])) * (1 - 0.55 * t)

    # profile (radius factor, z) from the curled lip to the crown
    prof = [(0.90, -0.62), (0.965, -0.48), (1.0, -0.22)]
    for k in range(1, 15):
        t = k / 14.0
        a = math.pi / 2 * t
        prof.append((math.cos(a) ** 0.92 * (1 + 0.05 * math.sin(a * 2)), h * math.sin(a) ** 0.8))
    prof[-1] = (0.0, h * 1.0)
    S = 56

    def surf(i, j):
        f, z = prof[i]
        a = 2 * math.pi * j / S
        t = max(0.0, z / h)
        rr = r * f * (1 + lump(a, t))
        z = z + 0.18 * math.sin(4 * a + ph[3]) * math.sin(math.pi * min(1, t * 1.4)) + 0.08 * math.sin(7 * a + ph[4]) * (1 - t)
        return Vector((math.cos(a) * rr + lean.x * t * r * 0.1, math.sin(a) * rr + lean.y * t * r * 0.1, z))

    grid = [[surf(i, j) for j in range(S)] for i in range(len(prof))]
    skin = A.P("MushroomSkin")
    for i in range(len(prof) - 1):
        for j in range(S):
            j2 = (j + 1) % S
            if i == len(prof) - 2:                       # crown: triangles to the top point
                skin.face_tiled([A.T(grid[i][j]), A.T(grid[i][j2]), A.T(grid[i + 1][0])])
            else:
                skin.face_tiled([A.T(grid[i][j]), A.T(grid[i][j2]), A.T(grid[i + 1][j2]), A.T(grid[i + 1][j])])
    # underside: gill ring from the lip to the stem, then 96 thin wavy gills
    lip = grid[0]
    for j in range(S):
        j2 = (j + 1) % S
        a0, a1 = 2 * math.pi * j / S, 2 * math.pi * j2 / S
        ip0 = Vector((math.cos(a0) * stem_r, math.sin(a0) * stem_r, -0.25)); ip1 = Vector((math.cos(a1) * stem_r, math.sin(a1) * stem_r, -0.25))
        A.P("MushroomGill").face_tiled([A.T(lip[j2]), A.T(lip[j]), A.T(ip0), A.T(ip1)])
    n = 96
    for k in range(n):
        a = 2 * math.pi * (k + rnd.uniform(-0.2, 0.2)) / n
        c, s_ = math.cos(a), math.sin(a)
        ro = r * 0.9 * (1 + lump(a, 0)) - 0.1
        ri = stem_r + (0.0 if k % 2 == 0 else (ro - stem_r) * 0.45)          # short gills between the long ones
        p0 = Vector((c * ri, s_ * ri, -0.27)); p1 = Vector((c * ro, s_ * ro, -0.6))
        wob = Vector((-s_, c, 0)) * rnd.uniform(-0.12, 0.12)
        tang = Vector((-s_, c, 0)) * 0.035
        dz0, dz1 = 0.9, 0.25
        q1 = p1 + wob
        A.slab("MushroomGill", [tuple(p0 - tang), tuple(q1 - tang), tuple(q1 - tang + Vector((0, 0, dz1))), tuple(p0 - tang + Vector((0, 0, dz0)))],
               [tuple(p0 + tang), tuple(q1 + tang), tuple(q1 + tang + Vector((0, 0, dz1))), tuple(p0 + tang + Vector((0, 0, dz0)))])
    # veil scales: small flattened irregular patches, denser toward the crown
    for _ in range(spots):
        i = min(len(prof) - 3, max(4, int(len(prof) * (1 - rnd.random() ** 1.8))))
        j = rnd.randrange(S)
        c0 = grid[i][j]; cn = (grid[i + 1][j] - grid[i - 1][j]).cross(grid[i][(j + 1) % S] - grid[i][j - 1]).normalized()
        if cn.dot(c0 - Vector((0, 0, h * 0.3))) < 0:
            cn = -cn
        u_ = (grid[i][(j + 1) % S] - grid[i][j - 1]).normalized(); v_ = cn.cross(u_)
        sr = rnd.uniform(0.07, 0.2) * (1.3 if i > len(prof) * 0.7 else 1.0)
        m = 7
        ring = [c0 + cn * 0.03 + (u_ * math.cos(2 * math.pi * q / m) * rnd.uniform(0.7, 1.25) + v_ * math.sin(2 * math.pi * q / m) * rnd.uniform(0.6, 1.1)) * sr
                for q in range(m)]
        top = c0 + cn * rnd.uniform(0.03, 0.07)
        for q in range(m):
            A.P("MushroomGill").face_tiled([A.T(ring[q]), A.T(ring[(q + 1) % m]), A.T(top)])
    A.light((0, 0, -1.5), colour=(0.75, 0.3, 1.0), power=35, roblox_range=14, brightness=0.6)
    A.collider((0, 0, h / 2), (r * 2, r * 2, h))


# ------------------------------------------------------------------ cobbles + lanterns
def cobble_tile(A, size=16.0, seed=17, cob=0.95):
    """cobblestone road tile (size x size, top at z=0): domed setts in staggered rows on a dirt/moss bed."""
    rnd = random.Random(seed)
    A.box("Dirt", (size / 2, size / 2, -0.4), (size, size, 0.8), bev=0.0, front_axis="z")
    y = 0.0; row = 0
    while y < size - 0.2:
        rh = rnd.uniform(0.8, 1.05) * cob
        rh = min(rh, size - y)
        x = -rnd.uniform(0, cob * 0.6) if row % 2 else 0.0
        while x < size - 0.15:
            w = rnd.uniform(0.85, 1.35) * cob
            xa, xb = max(0.0, x) + 0.07, min(size, x + w) - 0.07
            ya, yb = y + 0.07, y + rh - 0.07
            if xb - xa > 0.3 and yb - ya > 0.3:
                top = rnd.uniform(0.12, 0.24)
                j = lambda: rnd.uniform(-0.05, 0.05)
                At = [(xa + j(), ya + j(), top + j() * 0.5), (xb + j(), ya + j(), top + j() * 0.5),
                      (xb + j(), yb + j(), top + j() * 0.5), (xa + j(), yb + j(), top + j() * 0.5)]
                Bt = [(xa, ya, -0.35), (xb, ya, -0.35), (xb, yb, -0.35), (xa, yb, -0.35)]
                A.slab("CobbleAtlas", At, Bt, bevA=min(0.16, (xb - xa) * 0.3, (yb - ya) * 0.3), cell=rnd.randrange(16), capB=False)
            x += w
        y += rh; row += 1
    A.collider((size / 2, size / 2, -0.4), (size, size, 0.8))


def lantern_post(A, h=11.0, seed=19, arm=2.2):
    """iron lantern post: stone footing, fluted post, scrolled bracket arm, hanging caged lantern with an amber
    glowing glass box (WindowGlow) and a flame; a warm light at the lantern."""
    rnd = random.Random(seed)
    A.box("StoneAtlas", (0, 0, 0.35), (1.6, 1.6, 0.7), bev=0.12, cell=stone_cell(A, rnd, 0.0, 0.0), front_axis="z")
    A.lathe("Iron", [(0.42, 0.6), (0.42, 0.9), (0.3, 1.1), (0.22, 1.4), (0.18, h - 0.6), (0.26, h - 0.4), (0.3, h - 0.2), (0.12, h), (0.04, h + 0.5)],
            segs=10, cap_top=False)
    # bracket arm with a scroll under it
    A.box("Iron", (arm / 2, 0, h - 0.9), (arm + 0.3, 0.16, 0.16), bev=0.03, grain=(1, 0, 0))
    scroll = [(0.15, 0, h - 2.4)]
    for k in range(14):
        t = k / 13
        a = t * 4.2
        rr = 0.85 * (1 - t * 0.6)
        scroll.append((0.2 + t * arm * 0.75 + 0.25 * math.sin(a), 0, h - 2.1 + t * 1.0 - 0.25 * math.cos(a) * (1 - t)))
    A.tube("Iron", scroll, 0.06, segs=6)
    # chain + lantern
    lx = arm - 0.15
    for k in range(3):
        A.tube("Iron", [(lx + 0.12 * math.cos(2 * math.pi * q / 8), 0, h - 1.15 - k * 0.32 + 0.14 * math.sin(2 * math.pi * q / 8)) for q in range(8)], 0.03, segs=4, closed=True)
    ly = h - 2.6
    A.lathe("Iron", [(0.05, 0.9), (0.55, 0.45), (0.62, 0.35), (0.6, 0.3)], segs=8, center=(lx, 0, ly + 0.6), cap_bot=True, cap_top=False)
    A.lathe("LampGlass", [(0.4, 0), (0.48, 0.5), (0.45, 1.0)], segs=8, center=(lx, 0, ly - 0.15), cap_top=True, cap_bot=True)
    for k in range(4):
        a = 2 * math.pi * k / 4 + math.pi / 4
        A.box("Iron", (lx + 0.5 * math.cos(a), 0.5 * math.sin(a), ly + 0.35), (0.07, 0.07, 1.3), bev=0.0)
    A.lathe("Iron", [(0.55, 0), (0.5, 0.18), (0.2, 0.25)], segs=8, center=(lx, 0, ly - 0.45))
    A.lathe("Flame", [(0.0, 0), (0.12, 0.12), (0.08, 0.35), (0.0, 0.5)], segs=6, center=(lx, 0, ly + 0.1))
    A.light((lx, 0, ly + 0.3), power=90, roblox_range=22, brightness=1.6)
    A.collider((0, 0, h / 2), (0.6, 0.6, h))


def round_tower(A, r=6.0, h=18.0, T=1.6, seed=21, windows=(), lean=(0.0, 0.0)):
    """round fieldstone tower shell (outer radius r, base z=0), coursed stones following the curve, a mortar core
    cylinder, slit/arched windows given as dict(a=angle_rad, z=, w=, h=).  lean = top offset (crooked towers)."""
    rnd = random.Random(seed)
    def off(z):
        f = (z / h) ** 2
        return Vector((lean[0] * f, lean[1] * f, 0))
    segs = max(24, int(2 * math.pi * r / 1.6))
    core = [(r - 0.05, 0.0), (r - 0.05, h)]
    A.lathe("Mortar", core, segs=segs, lean=lean, cap_top=False, cap_bot=False)
    A.lathe("Plaster", [(r - T, 0.0), (r - T, h)], segs=segs, lean=lean, cap_top=False, cap_bot=False)
    A.collider((0, 0, h / 2), (r * 1.7, r * 1.7, h))
    z = 0.0; ci = 0
    while z < h - 0.3:
        ch = min(rnd.uniform(0.95, 1.45), h - z)
        zb, zt = z + GAP_V / 2, z + ch - GAP_V / 2
        a = rnd.uniform(0, 1)
        acc = a * 0.5
        circ = 2 * math.pi * r
        s = rnd.uniform(0, 1.0)
        while s < circ - 0.2:
            sl = min(rnd.uniform(1.2, 2.4), circ - s)
            a0 = (s + GAP_H / 2) / r; a1 = (s + sl - GAP_H / 2) / r
            amid = (a0 + a1) / 2
            blocked = False
            for wv in windows:
                da = (amid - wv["a"] + math.pi) % (2 * math.pi) - math.pi
                if abs(da) * r < wv["w"] / 2 + 1.0 and zt > wv["z"] - 0.2 and zb < wv["z"] + wv["h"] + 0.8:
                    blocked = True
            if not blocked:
                d = rnd.uniform(0.12, 0.24)
                j = lambda q=0.06: rnd.uniform(-q, q)
                def P(ang, rr, zz):
                    o = off(zz)
                    return (math.cos(ang) * rr + o.x, math.sin(ang) * rr + o.y, zz)
                ro, ri = r + d, r - SINK
                # front cap faces outward: bl, br, tr, tl seen from outside (angles increase to the LEFT seen
                # from outside, so br is a0 and bl is a1)
                A_ = [P(a1 + j(0.01), ro + j(0.03), zb + j()), P(a0 + j(0.01), ro + j(0.03), zb + j()),
                      P(a0 + j(0.01), ro + j(0.03), zt + j()), P(a1 + j(0.01), ro + j(0.03), zt + j())]
                B_ = [P(a1, ri, zb), P(a0, ri, zb), P(a0, ri, zt), P(a1, ri, zt)]
                A.slab("StoneAtlas", A_, B_, bevA=min(0.1, sl * 0.1), cell=stone_cell(A, rnd, 0.0, zb))
            s += sl
        z += ch; ci += 1
    for wv in windows:
        # a small arched window punched through: glowing glass + an arch of voussoirs approximated by jamb stones
        ang = wv["a"]
        c = Vector((math.cos(ang) * r, math.sin(ang) * r, 0))
        A.push(Matrix.Translation(c + off(wv["z"])) @ Matrix.Rotation(ang + math.pi / 2, 4, "Z") @ Matrix.Translation((-wv["w"] / 2, -0.2, 0)))
        o = dict(x=0.0, w=wv["w"], z=wv["z"], h=wv["h"], arch=True, sill=True)
        frame_opening(A, o, 1.0, rnd, m=0.9, both=False)
        window(A, o, 1.0, seed=seed, depth_in=0.5, lattice=True)
        A.pop()
