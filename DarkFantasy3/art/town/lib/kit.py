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
def arch_geo(o):
    """pointed (lancet) arch of an opening: every arched opening is gothic two-centred unless o['round'].
    Returns (r, xc, R, rise, zs): half width, centre x, arc radius, rise above the spring line, spring z."""
    x0, w, z1 = o["x"], o["w"], o["z"] + o["h"]
    r = w / 2
    if o.get("round"):
        return r, x0 + r, r, r, z1 - r
    R = w * o.get("lancet", 1.0)                      # 1.0 = equilateral arch; >1 = sharper lancet
    rise = math.sqrt(R * R - (R - r) ** 2)
    return r, x0 + r, R, rise, z1 - rise


def arch_left(o, t, off=0.0):
    """point on the LEFT half of the arch at parameter t (0 = spring, 1 = apex), offset outward by off."""
    r, xc, R, rise, zs = arch_geo(o)
    cx = o["x"] + R if not o.get("round") else xc
    Ro = R + off
    if o.get("round"):
        a = math.pi - t * math.pi / 2
    else:
        a_ap = math.acos(max(-1.0, min(1.0, -(R - r) / Ro)))
        a = math.pi + t * (a_ap - math.pi)
    return (cx + Ro * math.cos(a), zs + Ro * math.sin(a))


def arch_right(o, t, off=0.0):
    x, z = arch_left(o, t, off)
    xc = o["x"] + o["w"] / 2
    return (2 * xc - x, z)


def intrados_z(o, x):
    """top of the opening at x (arched openings), or z1."""
    z1 = o["z"] + o["h"]
    if not o.get("arch"):
        return z1
    r, xc, R, rise, zs = arch_geo(o)
    if o.get("round"):
        return zs + math.sqrt(max(0.0, r * r - (x - xc) ** 2))
    cx = o["x"] + R if x <= xc else o["x"] + o["w"] - R
    return zs + math.sqrt(max(0.0, R * R - (x - cx) ** 2))


def opening_poly(o, n_arch=12):
    x0, x1, z0, z1 = o["x"], o["x"] + o["w"], o["z"], o["z"] + o["h"]
    if not o.get("arch"):
        return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    r, xc, R, rise, zs = arch_geo(o)
    m = max(3, n_arch // 2)
    pts = [(x0, z0), (x1, z0)]
    pts += [arch_right(o, k / m) for k in range(0, m)]          # right spring -> just below apex
    pts.append((xc, z1))
    pts += [arch_left(o, k / m) for k in range(m - 1, -1, -1)]  # just below apex -> left spring
    return pts


def excl_interval(o, zb, zt, m):
    """x-interval an opening (plus margin m for its dressed frame) blocks between heights zb..zt, or None."""
    x0, x1, z0, z1 = o["x"], o["x"] + o["w"], o["z"], o["z"] + o["h"]
    bottom = z0 - (m * 0.75 if o.get("sill") else 0.0)
    if zt < bottom or zb > z1 + m * 1.3:
        return None
    if not o.get("arch"):
        if zb > z1 + m:
            return None
        return (x0 - m, x1 + m)
    r, xc, R, rise, zs = arch_geo(o)
    if zb <= zs:
        return (x0 - m, x1 + m)
    dz = zb - zs
    Ro = R + m
    if o.get("round"):
        if dz >= Ro:
            return None
        half = math.sqrt(Ro * Ro - dz * dz)
        return (xc - half, xc + half)
    cx = x0 + R
    if dz >= math.sqrt(max(0.0, Ro * Ro - (R - r) ** 2)):
        return None
    xl = cx - math.sqrt(Ro * Ro - dz * dz)
    return (xl, 2 * xc - xl)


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
    d = depth if depth is not None else rnd.uniform(0.07, 0.27)
    if rnd.random() < 0.12:
        d *= 0.45                                       # weathered back, eroded face
    j = lambda s=0.07: rnd.uniform(-s, s)
    w, h = x1 - x0, z1 - z0
    js = min(0.19, w * 0.1, h * 0.13)
    if face == "out":
        yf, yb = -d, SINK
        A_ = [(x0 + j(js), yf + j(0.06), z0 + j(js)), (x1 + j(js), yf + j(0.06), z0 + j(js)),
              (x1 + j(js), yf + j(0.06), z1 + j(js)), (x0 + j(js), yf + j(0.06), z1 + j(js))]
        B_ = [(x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1)]
    else:
        yf, yb = T + d, T - SINK
        A_ = [(x1 + j(js), yf + j(0.04), z0 + j(js)), (x0 + j(js), yf + j(0.04), z0 + j(js)),
              (x0 + j(js), yf + j(0.04), z1 + j(js)), (x1 + j(js), yf + j(0.04), z1 + j(js))]
        B_ = [(x1, yb, z0), (x0, yb, z0), (x0, yb, z1), (x1, yb, z1)]
    bev = min(0.11, w * 0.12, h * 0.12) * rnd.uniform(0.7, 1.6)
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
               course=(0.8, 1.65), stone_len=(1.0, 3.3), base_plinth=True, plinth=False, strings=(), cornice=False,
               colliders=True):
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
    if colliders:                                     # (dormers on a roof skip them: unreachable)
        add_wall_colliders(A, L, H, T, ops)           # boxes around the openings - doors stay walkable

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
    mouldings(A, L, H, ops, rnd, frame_m, plinth=plinth, strings=strings, cornice=cornice,
              x_ext=(-0.9 if ends[0] else 0.0, L + (0.9 if ends[1] else 0.0)))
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
    if arch:
        r, xc, R, rise, zs = arch_geo(o)
    else:
        zs = z1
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
        # voussoirs radial to each arc centre, meeting in an apex joint (gothic two-centred arch), plus a
        # projecting hood moulding (drip mould) over the arch that throws the rain off - grime runs below its ends
        n = max(4, int(rise * 1.15 / 1.05) + 2)
        g = 0.012
        for half in (arch_left, arch_right):
            for i in range(n):
                t0, t1 = i / n + (g if i else 0), (i + 1) / n - (g if i < n - 1 else 0)
                pi0, pi1 = half(o, t0), half(o, t1)
                po0, po1 = half(o, t0, m), half(o, t1, m * (1.12 if i == n - 1 else 1.0))
                pts = [pi0, pi1, po1, po0]
                if half is arch_right:
                    pts = [pts[1], pts[0], pts[3], pts[2]]
                wedge_stone(A, pts, T, rnd, out_d=0.38, ext_in=both)
        hood = [arch_left(o, k / 10, m + 0.25) for k in range(0, 11)] + [arch_right(o, k / 10, m + 0.25) for k in range(10, -1, -1)]
        for i in range(len(hood) - 1):
            p, q = Vector(hood[i]), Vector(hood[i + 1])
            if (q - p).length < 0.05:
                continue
            mid = (p + q) / 2; dv = q - p
            A.box("StoneAtlas", (mid.x, -0.55, mid.y), (dv.length + 0.12, 0.55, 0.42), rot=(0, -math.atan2(dv.y, dv.x), 0),
                  bev=0.08, cell=stone_cell(A, rnd, mid.x, mid.y))
        for side, xx in ((0, x0 - m - 0.25), (1, x1 + m + 0.25)):          # hood stops (label stops)
            A.box("StoneAtlas", (xx, -0.55, zs - 0.25), (0.7, 0.6, 0.8), bev=0.1, cell=stone_cell(A, rnd, xx, zs))
            decal(A, "GrimeStreak", xx - 0.6, xx + 0.6, zs - 0.65, zs - 0.65 - rnd.uniform(1.8, 3.0), y=-0.36)
    else:
        through_stone(A, x0 - m * 0.9, x1 + m * 0.9, z1 + GAP_V / 2, z1 + 1.25, T, rnd, out_d=0.4, ext_in=both)   # lintel
    if o.get("sill"):
        A.box("StoneAtlas", ((x0 + x1) / 2, T / 2 - 0.25, z0 - 0.35), (o["w"] + 1.4, T + 1.3, 0.62), bev=0.1,
              cell=stone_cell(A, rnd, x0, z0))
        decal(A, "GrimeStreak", x0 - 0.5, x1 + 0.5, z0 - 0.7, max(0.3, z0 - 0.7 - rnd.uniform(2.4, 4.4)), y=-0.335)   # wash under the sill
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


def add_wall_colliders(A, L, H, T, openings):
    """record a wall's collision boxes, cut around its openings.  stone_wall / timber_storey call this themselves,
    so builders must NOT add wall_colliders again (that used to leave a whole-wall box sealing every door)."""
    for c in wall_colliders(L, H, T, openings):
        A.collider((c[0], c[1], c[2]), (c[3], c[4], c[5]))


# ------------------------------------------------------------------ windows and doors
def _bar_chain(A, mat, pts, yy, wd, dp, closed=False, cellrnd=None):
    """a chain of straight bars along a 2D (x, z) polyline at depth yy: tracery ribs, window frames."""
    n = len(pts) if closed else len(pts) - 1
    for i in range(n):
        p, q = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
        dv = q - p
        if dv.length < 0.03:
            continue
        mid = (p + q) / 2
        kw = dict(cell=stone_cell(A, cellrnd, mid.x, mid.y)) if (mat == "StoneAtlas" and cellrnd) else {}
        A.box(mat, (mid.x, yy, mid.y), (dv.length + wd * 0.9, dp, wd), rot=(0, -math.atan2(dv.y, dv.x), 0), bev=min(0.06, wd * 0.25), **kw)


def inset_poly(pts, d):
    """offset a convex (x, z) polygon inward by d (mitred corners, duplicate points dropped)."""
    q = []
    for p in pts:
        if not q or math.hypot(p[0] - q[-1][0], p[1] - q[-1][1]) > 1e-5:
            q.append(p)
    if len(q) > 2 and math.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) <= 1e-5:
        q.pop()
    area = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
    s = 1.0 if area > 0 else -1.0                     # CCW: inward normal is the left of each edge
    out = []
    for i in range(len(q)):
        a, b, c = q[i - 1], q[i], q[(i + 1) % len(q)]
        def nrm(p0, p1):
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dz)
            return (-dz / L * s, dx / L * s)
        n1, n2 = nrm(a, b), nrm(b, c)
        k = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
        k = max(k, 0.3)                               # cap very sharp mitres (arch apex)
        out.append((b[0] + d * (n1[0] + n2[0]) / k, b[1] + d * (n1[1] + n2[1]) / k))
    return out


def window(A, o, T, seed=1, depth_in=0.9, lattice=True, shutters=False, glow=1.0, dark_mat="WindowDark"):
    """window set deep in its reveal.  Arched (gothic) windows: a stone frame, a stone mullion and simple
    tracery (two sub-lancets + an oculus) for openings 3+ studs wide, leaded diamond came, amber glass
    (WindowGlow, its own MeshPart).  Square windows keep an oak frame.  A dim warm light just inside."""
    rnd = random.Random(seed)
    x0, x1, z0, z1 = o["x"], o["x"] + o["w"], o["z"], o["z"] + o["h"]
    yg = depth_in
    arch = o.get("arch")
    poly = opening_poly(o, 16)
    # glass (z-fight fix 2026-12-17, Preston): inset 0.14 from the opening so its edges hide inside the frame bars
    # instead of lying on the wall reveal, and set 0.03-0.07 behind the frame plane so no face is coplanar with
    # the stone frame, tracery (backs at yg+0.105..0.155) or the lead came (backs at gy0-0.05).
    gy0, gy1 = yg + 0.03, yg + 0.07
    A.panel("WindowGlow" if glow > 0 else dark_mat, inset_poly(poly, 0.14), [], gy0, gy1, faces=(True, True), edges=False)
    fmat = "StoneAtlas" if arch else "Timber"
    fw = 0.34 if arch else 0.32
    _bar_chain(A, fmat, poly, yg - 0.12, fw, 0.5, closed=True, cellrnd=rnd)
    xm = (x0 + x1) / 2
    if arch:
        r, xc, R, rise, zs = arch_geo(o)
        if o["w"] >= 2.8:                                # simple tracery
            mw = 0.36
            A.box("StoneAtlas", (xm, yg - 0.12, (z0 + zs) / 2 + 0.05), (mw, 0.55, zs - z0), bev=0.06, cell=stone_cell(A, rnd, xm, z0))
            for sub in (dict(x=x0, w=o["w"] / 2, z=z0, h=0), dict(x=xm, w=o["w"] / 2, z=z0, h=0)):
                sr = sub["w"] / 2
                sub_rise = math.sqrt(sub["w"] ** 2 - sr ** 2)
                sub["h"] = (zs - z0) + sub_rise; sub["arch"] = True
                pts = [arch_left(sub, k / 6) for k in range(7)] + [arch_right(sub, k / 6) for k in range(6, -1, -1)]
                _bar_chain(A, "StoneAtlas", pts, yg - 0.12, 0.26, 0.5, cellrnd=rnd)
            top_sub = zs + math.sqrt((o["w"] / 2) ** 2 - (o["w"] / 4) ** 2)
            oc_r = min(o["w"] * 0.17, (z1 - top_sub) * 0.42)
            if oc_r > 0.25:
                oz = (top_sub + z1) / 2 - oc_r * 0.1
                ring = [(xm + oc_r * math.cos(2 * math.pi * k / 12), oz + oc_r * math.sin(2 * math.pi * k / 12)) for k in range(12)]
                _bar_chain(A, "StoneAtlas", ring, yg - 0.12, 0.22, 0.5, closed=True, cellrnd=rnd)
                for k in range(4):                     # quatrefoil cusps
                    a = math.pi / 4 + k * math.pi / 2
                    A.box("StoneAtlas", (xm + oc_r * 0.55 * math.cos(a), yg - 0.12, oz + oc_r * 0.55 * math.sin(a)),
                          (oc_r * 0.75, 0.45, 0.16), rot=(0, -a, 0), bev=0.03)
        else:
            A.box("Iron", (xm, yg - 0.13, (z0 + zs) / 2), (0.12, 0.2, zs - z0), bev=0.02)
    else:
        zt = z0 + (z1 - z0) * 0.55
        A.box("Timber", (xm, yg - 0.11, (z0 + z1) / 2), (0.26, 0.36, (z1 - z0) - 0.3), bev=0.04)
        A.box("Timber", (xm, yg - 0.11, zt), (o["w"] - 0.2, 0.34, 0.24), bev=0.04)
    if lattice:   # leaded diamond came (thin lead strips) - real content on the glass, not a blank glowing pane
        step = 0.8
        for k in range(-16, 16):
            for sgn in (1, -1):
                xa = x0 + k * step
                t_lo, t_hi = z0, z1
                if sgn > 0:
                    t_lo = max(t_lo, z0 + (x0 - xa)); t_hi = min(t_hi, z0 + (x1 - xa))
                else:
                    t_lo = max(t_lo, z0 - (x1 - xa)); t_hi = min(t_hi, z0 - (x0 - xa))
                if t_hi - t_lo < 0.3:
                    continue
                def inside(t):
                    x = xa + sgn * (t - z0)
                    return t <= intrados_z(o, x) - 0.12
                while t_hi > t_lo and not inside(t_hi):
                    t_hi -= 0.05
                if t_hi - t_lo < 0.3:
                    continue
                pa = (xa + sgn * (t_lo - z0), t_lo); pb = (xa + sgn * (t_hi - z0), t_hi)
                mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
                ln = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
                ang = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
                A.box("Iron", (mid[0], gy0 - 0.08, mid[1]), (ln, 0.06, 0.05), rot=(0, -ang, 0), grain=None)
    if shutters and not arch:
        for side in (0, 1):
            w = o["w"] / 2
            xs = x0 - w / 2 - 0.15 if side == 0 else x1 + w / 2 + 0.15
            shutter(A, xs, z0, z1, w, rnd)
    if glow > 0:
        A.light(((x0 + x1) / 2, yg + 1.5, (z0 + z1) / 2), power=30 * glow, roblox_range=12, brightness=0.7 * glow, kind="win")
        # warm spill outside the window; Roblox: shadowless, short range
        A.light(((x0 + x1) / 2, -1.8, z0 + (z1 - z0) * 0.4), power=14 * glow, roblox_range=8, brightness=0.4 * glow, kind="spill")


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
    od = dict(x=x0, w=w, z=z0, h=h, arch=arch)
    zs = arch_geo(od)[4] if arch else z0 + h
    nb = max(4, int(round(w / 0.85)))
    bw = w / nb
    t = 0.32
    for i in range(nb):
        bx0 = x0 + i * bw + 0.03; bx1 = x0 + (i + 1) * bw - 0.03
        mx = (bx0 + bx1) / 2
        top = min(intrados_z(od, bx0 + 0.02), intrados_z(od, bx1 - 0.02)) - 0.05 if arch else z0 + h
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
    add_wall_colliders(A, L, H, T, ops)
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
               expo=1.15, sh_w=1.7, ends=True, ridge=True, gable_ext=1.2, deck_mat="Planks"):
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
        A.slab(deck_mat, Atop, Bbot, bevA=0.0, bevB=0.0, grain=(0, 0, 1) if True else None)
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


def dormer(A, x, w=6.0, h=6.5, slope_pitch=52, mat="TerracottaAtlas", seed=7, glow=0.0):
    """a small gabled dormer standing on a roof slope (local: centred at x, its front at y=0, base z=0).
    Built as walls + mini gable roof + window.  The builder places it so its back sinks into the roof."""
    """polish round: all stone, no timber.  Coursed ashlar front with quoins and a small lancet (stone frame,
    voussoirs, hood mould, deep sill), coursed stone cheeks, a stone gable with coping up both rakes and a
    springer at each foot, a slate roof (mat) on top."""
    rnd = random.Random(seed)
    d = 6.0
    Tf = 1.0                                           # front wall thickness
    o = dict(x=(w - 2.4) / 2, w=2.4, z=0.9, h=3.9, arch=True, sill=True)
    A.push(Matrix.Translation((x - w / 2, 0, 0)))
    stone_wall(A, w, h, T=Tf, openings=[o], inner="plaster", seed=seed, frame_m=0.75, ends=(True, True),
               course=(0.7, 1.05), stone_len=(0.8, 1.7), base_plinth=False, colliders=False)
    window(A, o, Tf, seed=seed, depth_in=Tf * 0.55, lattice=True, glow=glow, dark_mat="WindowDarkMatte")
    # cheeks: coursed stone, top edge falling from h (front) to h*0.25 (back, where it dies into the roof)
    for side in (0, 1):
        if side == 0:      # left cheek, outer face -X: local x runs from the back (y=d) to the front (y=0)
            xf = Matrix.Translation((0, d, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "Z"); hz = lambda u: h * 0.25 + (h * 0.75) * u / d
        else:              # right cheek, outer face +X: local x runs from the front to the back
            xf = Matrix.Translation((w, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z"); hz = lambda u: h - (h * 0.75) * u / d
        A.push(xf)
        A.panel("Mortar", [(0, 0), (d, 0)] + ([(d, h), (0, h * 0.25)] if side == 0 else [(d, h * 0.25), (0, h)]), [], 0.0, 0.7)
        z = 0.0
        while z < h - 0.4:
            ch = rnd.uniform(0.7, 1.05)
            zb, zt = z + GAP_V / 2, z + ch - GAP_V / 2
            if side == 0:     # free where hz(u) >= zt + 0.1
                u_lo, u_hi = max(0.0, (zt + 0.1 - h * 0.25) * d / (h * 0.75)), d
            else:
                u_lo, u_hi = 0.0, min(d, (h - zt - 0.1) * d / (h * 0.75))
            u = u_lo
            while u < u_hi - 0.4:
                sl = rnd.uniform(0.9, 1.8)
                if u_hi - (u + sl) < 0.6:
                    sl = u_hi - u
                face_stone(A, u + GAP_H / 2, u + sl - GAP_H / 2, zb, zt, "out", 0.7, rnd, depth=rnd.uniform(0.05, 0.13))
                u += sl
            z += ch
        A.pop()
    # mini gable roof, ridge running back into the main roof (along +Y)
    A.push(Matrix.Translation((w, -1.2, h)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    gable_roof(A, d + 1.2, w, 0.0, pitch_deg=55, overhang=0.9, mat=mat, seed=seed + 1, sag=0.1, expo=0.9, sh_w=1.2,
               gable_ext=0.3, ends=False, ridge=True, deck_mat="Mortar")      # stone verge under the slates, no plank edge
    A.pop()
    rz = (w / 2) * math.tan(math.radians(55))
    # stone gable over the front: coursed ashlar + coping up the rakes (gable_stone works in absolute z)
    gable_stone(A, w, h, h + rz, T=Tf, window_o=None, seed=seed + 2, glow=0.0)
    A.box("StoneAtlas", (w / 2, Tf / 2 - 0.2, h + rz + 0.55), (0.7, Tf + 0.9, 0.9), bev=0.1, cell=rnd.randrange(12))   # apex stone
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
    """cobblestone road tile (size x size, top about z=0): worn setts of mixed size in uneven rows, each at its own
    height and tilt (some sunk into the mud, a few missing), on a mud bed that fills the joints (puddles collect in
    it)."""
    rnd = random.Random(seed)
    A.box("Dirt", (size / 2, size / 2, -0.37), (size, size, 0.8), bev=0.0, front_axis="z")      # mud bed, top z=0.03
    y = 0.0; row = 0
    while y < size - 0.2:
        rh = rnd.uniform(0.65, 1.2) * cob
        rh = min(rh, size - y)
        x = -rnd.uniform(0, cob * 0.7) if row % 2 else -rnd.uniform(0, cob * 0.2)
        while x < size - 0.15:
            w = rnd.uniform(0.6, 1.55) * cob
            g = rnd.uniform(0.08, 0.2)                       # joint width varies (mud shows between)
            xa, xb = max(0.0, x) + g, min(size, x + w) - g
            ya, yb = y + g + rnd.uniform(-0.05, 0.05), y + rh - g + rnd.uniform(-0.05, 0.05)
            if xb - xa > 0.3 and yb - ya > 0.3 and rnd.random() > 0.05:          # ~5 % missing: a muddy hole
                sunk = rnd.random() < 0.14
                top = rnd.uniform(-0.04, 0.04) if sunk else rnd.uniform(0.06, 0.17)      # bedded in the mud, not standing proud
                tx, ty = rnd.uniform(-0.07, 0.07), rnd.uniform(-0.07, 0.07)       # tilt: settled unevenly
                j = lambda: rnd.uniform(-0.06, 0.06)
                def zt(px, py):
                    return top + tx * (px - (xa + xb) / 2) + ty * (py - (ya + yb) / 2) + j() * 0.4
                At = [(xa + j(), ya + j(), zt(xa, ya)), (xb + j(), ya + j(), zt(xb, ya)),
                      (xb + j(), yb + j(), zt(xb, yb)), (xa + j(), yb + j(), zt(xa, yb))]
                Bt = [(xa, ya, -0.35), (xb, ya, -0.35), (xb, yb, -0.35), (xa, yb, -0.35)]
                A.slab("CobbleAtlas", At, Bt, bevA=min(0.3, (xb - xa) * 0.4, (yb - ya) * 0.4) * rnd.uniform(0.75, 1.0),
                       cell=rnd.randrange(16), capB=False)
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


def round_tower(A, r=6.0, h=18.0, T=1.6, seed=21, windows=(), lean=(0.0, 0.0), strings=(), slits=(), parapet=False):
    """round ashlar tower shell (outer radius r, base z=0): irregular coursed blocks following the curve (course
    heights, block lengths and face depths all vary; some faces eroded), a mortar core, lancet windows
    dict(a=angle_rad, z=, w=, h=), arrow slits dict(a=, z=, h=), moulded string-course rings at `strings`, a battered
    plinth ring, grime under each ring, and (parapet=True) a corbelled, crenellated parapet round the top for a spire
    to sit inside (spire radius <= r - 0.9).  lean = top offset (crooked towers)."""
    rnd = random.Random(seed)
    def off(z):
        f = (z / h) ** 2
        return Vector((lean[0] * f, lean[1] * f, 0))
    def P(ang, rr, zz):
        o = off(zz)
        return (math.cos(ang) * rr + o.x, math.sin(ang) * rr + o.y, zz)
    segs = max(24, int(2 * math.pi * r / 1.6))
    A.lathe("Mortar", [(r - 0.05, 0.0), (r - 0.05, h)], segs=segs, lean=lean, cap_top=False, cap_bot=False)
    A.lathe("Plaster", [(r - T, 0.0), (r - T, h)], segs=segs, lean=lean, cap_top=False, cap_bot=False)
    A.collider((0, 0, h / 2), (r * 1.7, r * 1.7, h))
    holes = [dict(a=wv["a"], z=wv["z"], w=wv["w"], h=wv["h"] + 0.8) for wv in windows] + \
            [dict(a=sv["a"], z=sv["z"] - 0.4, w=1.9, h=sv["h"] + 0.8) for sv in slits]
    bands = [(zs, zs + 1.0) for zs in strings] + [(0.0, 2.0)]
    circ = 2 * math.pi * r
    z = 0.0
    while z < h - 0.3:
        ch = min(rnd.uniform(0.7, 1.8), h - z)
        if h - (z + ch) < 0.5:
            ch = h - z
        zb, zt = z + GAP_V / 2, z + ch - GAP_V / 2
        s = rnd.uniform(0, 1.2)
        while s < circ - 0.2:
            sl = min(rnd.uniform(0.8, 3.4), circ - s)
            a0 = (s + GAP_H / 2) / r; a1 = (s + sl - GAP_H / 2) / r
            amid = (a0 + a1) / 2
            blocked = any(abs(((amid - wv["a"] + math.pi) % (2 * math.pi) - math.pi)) * r < wv["w"] / 2 + 1.0
                          and zt > wv["z"] - 0.2 and zb < wv["z"] + wv["h"] for wv in holes)
            blocked = blocked or any(zt > b0 and zb < b1 for b0, b1 in bands)
            if not blocked:
                # flush ashlar (polish round): faces stand 0.05-0.15 proud, no random jutting - the string
                # courses, slits and corbelled parapet carry the relief.  Corners barely jittered, soft bevel.
                d = rnd.uniform(0.05, 0.15)
                j = lambda q=0.03: rnd.uniform(-q, q)
                ro, ri = r + d, r - SINK
                A_ = [P(a1 + j(0.004), ro + j(0.012), zb + j()), P(a0 + j(0.004), ro + j(0.012), zb + j()),
                      P(a0 + j(0.004), ro + j(0.012), zt + j()), P(a1 + j(0.004), ro + j(0.012), zt + j())]
                B_ = [P(a1, ri, zb), P(a0, ri, zb), P(a0, ri, zt), P(a1, ri, zt)]
                A.slab("StoneAtlas", A_, B_, bevA=min(0.09, sl * 0.08) * rnd.uniform(0.8, 1.2), cell=stone_cell(A, rnd, 0.0, zb))
            s += sl
        z += ch
    # rings: battered plinth (wet, mossy cells) and moulded string courses with an undercut drip
    def ring(z0, z1, out_b, out_t, n_cells, cells):
        n = int(circ / 1.9)
        for k in range(n):
            a0, a1 = 2 * math.pi * (k + 0.03) / n, 2 * math.pi * (k + 0.97) / n
            A.slab("StoneAtlas", [P(a1, r + out_b, z0), P(a0, r + out_b, z0), P(a0, r + out_t, z1), P(a1, r + out_t, z1)],
                   [P(a1, r - 0.35, z0), P(a0, r - 0.35, z0), P(a0, r - 0.35, z1 + 0.1), P(a1, r - 0.35, z1 + 0.1)],
                   bevA=0.07, cell=rnd.randrange(*cells))
    ring(0.0, 2.0, 0.85, 0.4, 0, (12, 16))
    for zs in strings:
        ring(zs, zs + 0.55, 0.55, 0.75, 0, (0, 12))
        ring(zs + 0.55, zs + 1.0, 0.75, 0.25, 0, (0, 12))
    # grime streaks below each string course and wet darkening above the plinth: decal strips round the drum
    n = int(circ / 1.1)                               # short chords: the strips hug the drum
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        for (zt_, zb_, mat) in [(zs - 0.02, zs - rnd.uniform(2.0, 3.8), "GrimeStreak") for zs in strings] + [(2.0 + rnd.uniform(1.0, 1.8), 1.9, "GrimeBase")]:
            u0 = rnd.random(); rr_ = r + 0.17
            A.P(mat).add_face([A.T(P(a1, rr_, zb_)), A.T(P(a0, rr_, zb_)), A.T(P(a0, rr_, zt_)), A.T(P(a1, rr_, zt_))],
                              [(u0, 0.0), (u0 + 0.3, 0.0), (u0 + 0.3, 1.0), (u0, 1.0)])
    for wv in windows:
        ang = wv["a"]
        c = Vector((math.cos(ang) * r, math.sin(ang) * r, 0))
        A.push(Matrix.Translation(c + off(wv["z"])) @ Matrix.Rotation(ang + math.pi / 2, 4, "Z") @ Matrix.Translation((-wv["w"] / 2, -0.2, 0)))
        o = dict(x=0.0, w=wv["w"], z=wv["z"], h=wv["h"], arch=True, sill=True)
        frame_opening(A, o, 1.0, rnd, m=0.9, both=False)
        window(A, o, 1.0, seed=seed, depth_in=0.5, lattice=True, glow=wv.get("glow", 0.0))
        A.pop()
    for sv in slits:
        # arrow slit: a tall, narrow dark slot between long jamb stones, a cross-oillet near the top
        ang = sv["a"]; w = 0.45
        c = Vector((math.cos(ang) * r, math.sin(ang) * r, 0))
        A.push(Matrix.Translation(c + off(sv["z"])) @ Matrix.Rotation(ang + math.pi / 2, 4, "Z"))
        z0, z1 = sv["z"], sv["z"] + sv["h"]
        A.box("Soot", (0, 0.55, (z0 + z1) / 2), (w + 0.1, 0.1, sv["h"] + 0.1), bev=0.0)
        A.box("Soot", (0, 0.5, z1 - 0.8), (1.3, 0.1, 0.32), bev=0.0)
        zz = z0 - 0.35
        k = 0
        while zz < z1 + 0.3:
            hh = min(rnd.uniform(0.8, 1.3), z1 + 0.7 - zz)
            for sgn in (-1, 1):
                ww = rnd.uniform(0.55, 0.85) if k % 2 else rnd.uniform(0.85, 1.15)
                A.box("StoneAtlas", (sgn * (w / 2 + ww / 2), -0.08, zz + hh / 2), (ww, 0.9, hh - 0.06), bev=0.07,
                      cell=stone_cell(A, rnd, 0.0, zz))
            zz += hh; k += 1
        A.box("StoneAtlas", (0, -0.1, z0 - 0.5), (w + 1.2, 0.95, 0.5), bev=0.07, cell=rnd.randrange(12))
        A.box("StoneAtlas", (0, -0.1, zz + 0.25), (w + 1.4, 0.95, 0.5), bev=0.07, cell=rnd.randrange(12))
        A.pop()
    if parapet:
        # corbels (three stepped courses) carrying a crenellated parapet proud of the drum
        nc = int(circ / 1.6)
        for k in range(nc):
            a = 2 * math.pi * (k + 0.5) / nc
            for step in range(3):
                zc = h - 2.4 + step * 0.55
                out = 0.35 + step * 0.28
                cx, cy, _ = P(a, r + out / 2 - 0.2, zc)
                A.box("StoneAtlas", (cx, cy, zc + 0.25), (out + 0.4, 0.75 - step * 0.05, 0.5), rot=(0, 0, a), bev=0.06,
                      cell=rnd.randrange(12))
            # machicolation gap between corbels reads dark: soot strip in the slot
        ro, ri = r + 1.05, r - 0.05
        ring_z0 = h - 0.75
        nm = int(circ / 1.25)
        for k in range(nm):
            a0, a1 = 2 * math.pi * (k + 0.04) / nm, 2 * math.pi * (k + 0.96) / nm
            top = ring_z0 + (2.6 if k % 2 == 0 else 1.6) + rnd.uniform(-0.12, 0.05)
            A.slab("StoneAtlas", [P(a1, ro, ring_z0), P(a0, ro, ring_z0), P(a0, ro, top), P(a1, ro, top)],
                   [P(a1, ri, ring_z0), P(a0, ri, ring_z0), P(a0, ri, top), P(a1, ri, top)], bevA=0.08, cell=rnd.randrange(12))
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            u0 = rnd.random(); rr_ = r + 0.17
            zt_ = h - 2.45
            A.P("GrimeStreak").add_face([A.T(P(a1, rr_, zt_ - 3.0)), A.T(P(a0, rr_, zt_ - 3.0)), A.T(P(a0, rr_, zt_)), A.T(P(a1, rr_, zt_))],
                                        [(u0, 0.0), (u0 + 0.3, 0.0), (u0 + 0.3, 1.0), (u0, 1.0)])


# ------------------------------------------------------------------ gothic mouldings: plinth, string courses, cornice
def moulding_run(A, rnd, xa, xb, z0, z1, d_front, d_back=0.25, slope=0.25, under=0.0, seg=(1.8, 3.2)):
    """a projecting moulded course along the outer face (y=0), cut into separate dressed blocks: front face at
    y=-d_front from z0+under to z1-slope, lofted to the back (sunk in the wall) from z0 to z1 -> a weathered,
    sloping top that throws the rain off (and an undercut drip when under > 0)."""
    x = xa
    while x < xb - 0.2:
        sl = min(rnd.uniform(*seg), xb - x)
        if xb - (x + sl) < 0.8:
            sl = xb - x
        a, b = x + 0.04, x + sl - 0.04
        j = lambda q=0.03: rnd.uniform(-q, q)
        Af = [(a, -d_front + j(), z0 + under), (b, -d_front + j(), z0 + under), (b, -d_front + j(), z1 - slope + j()), (a, -d_front + j(), z1 - slope + j())]
        Bb = [(a, d_back, z0), (b, d_back, z0), (b, d_back, z1), (a, d_back, z1)]
        A.slab("StoneAtlas", Af, Bb, bevA=0.08, cell=stone_cell(A, rnd, (a + b) / 2, z0))
        x += sl


def free_runs(L, ops, z0, z1, m, x_ext=None):
    xa, xb = x_ext if x_ext else (0.0, L)
    blocks = [excl_interval(o, z0, z1, m) for o in ops]
    out = []
    cur = xa
    for a, b in sorted(bl for bl in blocks if bl):
        if a > cur:
            out.append((cur, a))
        cur = max(cur, b)
    if cur < xb:
        out.append((cur, xb))
    return [(a, b) for a, b in out if b - a > 0.6]


def mouldings(A, L, H, ops, rnd, m, plinth=False, strings=(), cornice=False, x_ext=None):
    """gothic wall mouldings + the weathering they cause: a battered plinth with wet, mossy darkening at its foot,
    moulded string courses with grime streaks running down from them, a corbelled cornice with streaks below."""
    face_y = -0.335                                  # decal plane: just proud of nearly every face stone
    if plinth:
        ph = 2.2
        for a, b in free_runs(L, ops, 0.0, ph, 0.05, x_ext):
            moulding_run(A, rnd, a, b, 0.0, ph, 0.85, slope=0.55, seg=(2.0, 3.6))
            x = a + rnd.uniform(0.2, 1.2)
            while x < b - 0.4:                         # moss along the shaded, damp top of the plinth and at its foot
                if rnd.random() < 0.55:
                    moss_cushion(A, rnd, x, -0.45, ph - 0.12, rnd.uniform(0.25, 0.55))
                if rnd.random() < 0.45:
                    moss_cushion(A, rnd, x + 0.5, -1.05, 0.0, rnd.uniform(0.3, 0.7))
                x += rnd.uniform(0.9, 2.2)
            decal(A, "GrimeBase", a, b, 1.8 + rnd.uniform(0, 0.3), 0.0, y=-0.88)
            decal(A, "GrimeBase", a, b, ph + 1.6 + rnd.uniform(0, 0.8), ph - 0.1, y=face_y)
    for zs in strings:
        for a, b in free_runs(L, ops, zs - 0.1, zs + 0.8, m + 0.25, x_ext):
            moulding_run(A, rnd, a, b, zs, zs + 0.95, 0.85, slope=0.3, under=0.18)
            decal(A, "GrimeStreak", a, b, zs + 0.05, zs - rnd.uniform(2.2, 3.6), y=face_y)
    if cornice:
        for a, b in free_runs(L, ops, H - 1.3, H, 0.0, x_ext):
            moulding_run(A, rnd, a, b, H - 1.25, H - 0.6, 0.45, slope=0.05, under=0.0, seg=(1.2, 1.9))     # corbel course
            moulding_run(A, rnd, a - 0.2, b + 0.2, H - 0.62, H + 0.05, 0.95, slope=0.3, under=0.12)       # cornice
            decal(A, "GrimeStreak", a, b, H - 1.25, H - 1.25 - rnd.uniform(2.5, 4.5), y=face_y)


def moss_cushion(A, rnd, x, y, z, r):
    """a low lumpy moss cushion (Moss: scanned cushion moss, maps in art/gothic/textures) - shaded joints and ledges."""
    h = r * rnd.uniform(0.2, 0.34)
    A.lathe("Moss", [(r * rnd.uniform(0.95, 1.1), 0.0), (r * 0.88, h * 0.5), (r * 0.55, h * 0.92), (0.02, h)], segs=8,
            center=(x, y, z - 0.03), rot=(0, 0, rnd.uniform(0, 3)), cap_bot=False)


def gable_stone(A, W, eave_z, rz, T=2.0, window_o=None, seed=5, glow=0.4):
    """gothic stone gable: coursed ashlar clipped to the triangle on a mortar core, coping stones up both rakes,
    a springer at each foot, an optional lancet window (local XZ: x across 0..W, z from eave to ridge, face -Y)."""
    rnd = random.Random(seed)
    holes = [opening_poly(window_o)] if window_o else []
    A.panel("Mortar", [(0.2, eave_z), (W - 0.2, eave_z), (W / 2, rz - 0.4)], holes, 0.0, T)
    ops = [window_o] if window_o else []
    z = eave_z; ci = 0
    while z < rz - 1.2:
        ch = rnd.uniform(0.8, 1.5)
        zb, zt = z + GAP_V / 2, z + ch - GAP_V / 2
        f = (zt - eave_z) / (rz - eave_z)
        a, b = 0.3 + f * (W / 2 - 0.3) + 0.4, W - 0.3 - f * (W / 2 - 0.3) - 0.4
        blocks = [excl_interval(o, zb, zt, 1.0) for o in ops]
        for xa, xb in free_intervals(b - a, [(bl[0] - a, bl[1] - a) for bl in blocks if bl]):
            x = xa
            while x < xb - 0.05:
                sl = rnd.uniform(1.0, 3.0)
                if xb - (x + sl) < 0.9:
                    sl = xb - x
                face_stone(A, a + x + GAP_H / 2, a + x + sl - GAP_H / 2, zb, zt, "out", T, rnd)
                x += sl
        z += ch; ci += 1
    for o in ops:
        frame_opening(A, o, T, rnd, 1.0, both=False)
        window(A, o, T, seed=seed, depth_in=T * 0.5, glow=glow)
    # coping up the rakes: sloped slabs proud of the face
    for sgn in (-1, 1):
        n = 9
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n - 0.01
            pa = (W / 2 + sgn * (W / 2) * (1 - t0), eave_z + (rz - eave_z) * t0)
            pb = (W / 2 + sgn * (W / 2) * (1 - t1), eave_z + (rz - eave_z) * t1)
            mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
            ln = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
            ang = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
            A.box("StoneAtlas", (mid[0], T / 2 - 0.1, mid[1] + 0.3), (ln + 0.05, T + 0.9, 0.7), rot=(0, -ang, 0), bev=0.08,
                  cell=rnd.randrange(12))
        decal(A, "GrimeStreak", W / 2 + sgn * W * 0.36 - 1.0, W / 2 + sgn * W * 0.36 + 1.0, eave_z + (rz - eave_z) * 0.22,
              eave_z + (rz - eave_z) * 0.22 - 4.0, y=-0.335)
    for xx in (0.6, W - 0.6):
        A.box("StoneAtlas", (xx, T / 2 - 0.2, eave_z + 0.6), (1.6, T + 1.0, 1.2), bev=0.1, cell=rnd.randrange(12))


def buttress(A, x, H, d=3.4, w=2.8, seed=1):
    """stepped gothic buttress against the outer face (y=0) centred on x: two set-back stages of coursed ashlar,
    sloping weatherings at each set-back, a gabled cap, a plinth at the foot; wet base and streaks."""
    rnd = random.Random(seed)
    stages = [(0.0, H * 0.52, d), (H * 0.52, H * 0.86, d * 0.62)]
    for i, (za, zb, dd) in enumerate(stages):
        z = za
        k = 0
        while z < zb - 0.2:
            ch = min(rnd.uniform(1.05, 1.45), zb - z)
            if zb - (z + ch) < 0.5:
                ch = zb - z
            # each course: one or two blocks (joints alternate course to course)
            splits = [0.0, 1.0] if k % 2 == 0 else [0.0, rnd.uniform(0.4, 0.6), 1.0]
            for s0, s1 in zip(splits[:-1], splits[1:]):
                y0, y1 = -dd + (dd + 0.3) * s0, -dd + (dd + 0.3) * s1
                A.box("StoneAtlas", (x + rnd.uniform(-0.03, 0.03), (y0 + y1) / 2, z + ch / 2),
                      (w - (0.0 if i == 0 else 0.3), (y1 - y0) - 0.07, ch - 0.08), bev=0.09, cell=stone_cell(A, rnd, x, z))
            z += ch; k += 1
        # weathering: sloped slab from the stage front back to the next stage's face
        nd = stages[i + 1][2] if i + 1 < len(stages) else 0.25
        top = zb + (dd - nd) * 0.9
        Af = [(x - w / 2 - 0.12, -dd - 0.12, zb - 0.05), (x + w / 2 + 0.12, -dd - 0.12, zb - 0.05),
              (x + w / 2 + 0.05, -nd + 0.1, top), (x - w / 2 - 0.05, -nd + 0.1, top)]
        Bb = [(x - w / 2 - 0.12, -dd - 0.12, zb - 0.55), (x + w / 2 + 0.12, -dd - 0.12, zb - 0.55),
              (x + w / 2 + 0.05, -nd + 0.1, top - 0.55), (x - w / 2 - 0.05, -nd + 0.1, top - 0.55)]
        A.slab("StoneAtlas", Bb, Af, bevA=0.06, cell=rnd.randrange(12))
        decal(A, "GrimeStreak", x - w / 2, x + w / 2, zb - 0.6, zb - 0.6 - rnd.uniform(2.0, 3.5), y=-dd - 0.04)
    decal(A, "GrimeBase", x - w / 2, x + w / 2, 2.6 + rnd.uniform(0, 0.6), 0.0, y=-d - 0.04)
    # plinth at the foot
    A.box("StoneAtlas", (x, -d / 2 + 0.05, 0.6), (w + 0.7, d + 0.8, 1.2), bev=0.12, cell=rnd.randrange(12, 16))
    A.collider((x, -d / 2, H * 0.43), (w, d, H * 0.86))


def cap_spire(A, r=6.4, h=None, seed=31, pinnacles=4):
    """steep gothic slate spire for a round tower (replaces the storybook mushroom cap): a tall straight-sided
    shingled cone with a slight sprocket flare, an iron finial, and small stone pinnacles round its foot."""
    rnd = random.Random(seed)
    h = h or r * 3.4
    witch_hat(A, r=r, h=h, mat="SlateAtlas", seed=seed, flare=0.55, bend=(0.0, 0.0))
    # stone eaves course the spire sits on: a ring of dressed blocks
    n = int(2 * math.pi * r / 1.6)
    for k in range(n):
        a0, a1 = 2 * math.pi * (k + 0.03) / n, 2 * math.pi * (k + 0.97) / n
        ro, ri = r + 0.75, r - 0.9
        P = lambda a, rr, z: (math.cos(a) * rr, math.sin(a) * rr, z)
        A.slab("StoneAtlas", [P(a1, ro, -0.65), P(a0, ro, -0.65), P(a0, ro, 0.05), P(a1, ro, 0.05)],
               [P(a1, ri, -0.65), P(a0, ri, -0.65), P(a0, ri, 0.15), P(a1, ri, 0.15)], bevA=0.07, cell=rnd.randrange(12))
    for k in range(pinnacles):
        a = 2 * math.pi * (k + 0.5) / pinnacles
        px, py = math.cos(a) * (r + 0.15), math.sin(a) * (r + 0.15)
        A.box("StoneAtlas", (px, py, 1.6), (1.1, 1.1, 3.2), rot=(0, 0, a), bev=0.08, cell=rnd.randrange(12))
        q = [(px + 0.62 * math.cos(a + math.pi / 4 + i * math.pi / 2), py + 0.62 * math.sin(a + math.pi / 4 + i * math.pi / 2)) for i in range(4)]
        A.slab("StoneAtlas", [(px + (x - px) * 0.08, py + (y - py) * 0.08, 6.0) for x, y in q], [(x, y, 3.15) for x, y in q],
               cell=rnd.randrange(12))
        A.lathe("Iron", [(0.08, 0.0), (0.03, 0.6), (0.01, 0.7)], segs=6, center=(px, py, 5.9))
