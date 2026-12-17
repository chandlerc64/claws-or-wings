"""Pass 3 Saint: a sculpted hooded figure in weathered limestone (atlas cell 11).

Every surface is a smooth quad grid. Each vertex carries a cavity value (fold valleys, recesses, the
underside of the mantle, the hood interior, the hem) that build_crypt.flush writes into the V
coordinate of cell 11, whose texture runs from clean stone to grime-filled recess. That is the
baked AO and the grime in the recesses. Chips are inward noise bites along the hem, the hood rim,
the cuffs and the mantle edge. Built facing -Y about (8, 12) on top of the four-step plinth.
"""
from math import sin, cos, pi, tau, sqrt, exp
from mathutils import Vector, Matrix, noise

CX, CY = 8.0, 12.0
STONE = 11


def tab(t, pts):
    """Smoothstep interpolation through (t, value) pairs."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if t <= b:
            u = (t - a) / (b - a) if b > a else 0.0
            u = u * u * (3 - 2 * u)
            return va + (vb - va) * u
    return pts[-1][1]


def g(th):
    """Cloth fold profile: broad rounded ridges, narrow pinched valleys."""
    return 2 * abs(cos(th / 2)) ** .55 - 1


def clip(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def surf(add, P, ref, closed=True, chip=None, extra=None, weather=.024, seed=0.0, K=2.6, base=.24, override=None):
    """Quad grid P[row][col] -> outward faces with per-vertex cavity, added in bands under the flush limit."""
    nr, nc = len(P), len(P[0])
    def nbr(i, j):
        jl = (j - 1) % nc if closed else max(j - 1, 0)
        jr = (j + 1) % nc if closed else min(j + 1, nc - 1)
        return max(i - 1, 0), min(i + 1, nr - 1), jl, jr
    N = [[None] * nc for _ in range(nr)]
    vote = 0.0
    for i in range(nr):
        for j in range(nc):
            i0, i1, jl, jr = nbr(i, j)
            n = (P[i][jr] - P[i][jl]).cross(P[i1][j] - P[i0][j])
            if n.length < 1e-9:
                n = P[i][j] - ref(i, P[i][j])
            n.normalize()
            N[i][j] = n
            vote += n.dot(P[i][j] - ref(i, P[i][j]))
    flip = vote < 0
    if flip:
        N = [[-n for n in row] for row in N]
    o1 = Vector((seed, 3.1, 0)); o2 = Vector((0, seed, 7.7))
    Q = []
    for i in range(nr):
        row = []
        for j in range(nc):
            p = P[i][j]
            d = weather * noise.noise(p * 3.3 + o1) + .012 * noise.noise(p * 8.5 + o2)
            if chip is not None and chip[i][j] > 0:
                bite = noise.noise(p * 2.4 + o2)
                d -= chip[i][j] * max(0.0, bite - .12) * .55
            row.append(p + N[i][j] * d)
        Q.append(row)
    C = []
    for i in range(nr):
        row = []
        for j in range(nc):
            i0, i1, jl, jr = nbr(i, j)
            ring = [Q[i0][j], Q[i1][j], Q[i][jl], Q[i][jr]]
            lap = sum(ring, Vector()) / 4 - Q[i][j]
            edge = max(1e-4, sum((q - Q[i][j]).length for q in ring) / 4)
            q = Q[i][j]
            streak = noise.noise(Vector((q.x * 5.5, q.y * 5.5, q.z * .7)) + o2)      # rain-like grime runs
            c = (base + K * lap.dot(N[i][j]) / edge + .035 * noise.noise(q * 2.5 + o1)
                 + .07 * noise.noise(q * 7.0 + o2) + .16 * max(0.0, streak - .1))
            if extra is not None:
                c += extra(i, j, Q[i][j])
            if override is not None and override(i, j) is not None:
                c = override(i, j) + .03 * noise.noise(Q[i][j] * 2.5)
            row.append(clip(c, .02, .98))
        C.append(row)
    span = nc if closed else nc - 1
    band = max(1, 2300 // span)
    for i0 in range(0, nr - 1, band):
        i1 = min(nr - 1, i0 + band)
        verts = [tuple(Q[i][j]) for i in range(i0, i1 + 1) for j in range(nc)]
        cav = [C[i][j] for i in range(i0, i1 + 1) for j in range(nc)]
        faces = []
        for i in range(i1 - i0):
            for j in range(span):
                jn = (j + 1) % nc
                f = (i * nc + j, i * nc + jn, (i + 1) * nc + jn, (i + 1) * nc + j)
                faces.append(tuple(reversed(f)) if flip else f)
        add(verts, faces, STONE, cav)


def build(add, rod):
    NU = 88
    # ---------------- robe: hangs from the shoulders, pools on the plinth -----------------
    Z0, Z1, NV = 2.12, 9.0, 50
    R = []; chipR = []
    tuck = []
    for j in range(NU):
        a = j * tau / NU
        tuck.append(Vector((CX + 1.25 * cos(a), CY + 1.05 * sin(a), Z0 + .005)))
    R.append(tuck); chipR.append([0] * NU)
    for i in range(NV + 1):
        t = i / NV
        z = Z0 + (Z1 - Z0) * t
        rx = tab(t, [(0, 1.72), (.06, 1.5), (.2, 1.3), (.45, 1.08), (.62, 1.0), (.78, 1.08), (.9, 1.14), (1, 1.16)])
        ry = rx * tab(t, [(0, .86), (.6, .8), (1, .7)])
        amp = tab(t, [(0, .3), (.22, .22), (.52, .13), (.66, .04), (1, .03)])
        row = []
        for j in range(NU):
            a = j * tau / NU
            front = max(0.0, -sin(a))
            f = g(9 * a + .9 * sin(2 * a + 2.3 * t) + .6 * t) + .35 * g(17 * a - 1.4 * t + .5 * sin(3 * a))
            r = 1 + amp * f * (.8 + .45 * front) / rx
            zz = z
            if i == 0:
                zz = Z0 + .025 + .09 * max(0.0, f)
            row.append(Vector((CX + rx * r * cos(a), CY + ry * r * sin(a), zz)))
        R.append(row)
        chipR.append([1.0 if i < 3 else 0.0] * NU)
    def robe_extra(i, j, p):
        t = clip((p.z - Z0) / (Z1 - Z0))
        under = .34 * exp(-((p.z - 7.55) / .4) ** 2)            # shadow line under the mantle hem
        cord = .2 * exp(-((p.z - 6.55) / .14) ** 2)             # pinched under the cord belt
        return .22 * (1 - t) ** 2 + under + cord + (.25 if i <= 1 else 0)
    surf(add, R, lambda i, p: Vector((CX, CY, p.z)), chip=chipR, extra=robe_extra, seed=1)

    # ---------------- cord belt and its two hanging ends ---------------------------------
    B = []
    for k in range(7):
        ph = k * tau / 7
        row = []
        for j in range(NU // 2):
            a = j * tau / (NU // 2)
            ex, ey = 1.02 * cos(a), 1.02 * .8 * sin(a)
            nrm = Vector((cos(a), .8 * sin(a), 0)).normalized()
            row.append(Vector((CX + ex, CY + ey, 6.55)) + nrm * (.075 * cos(ph)) + Vector((0, 0, .075 * sin(ph))))
        B.append(row)
    Bt = [list(col) for col in zip(*B)]  # rows around the waist, columns around the cord section
    surf(add, Bt + [Bt[0]], lambda i, p: Vector((CX, CY, 6.55)), closed=True, seed=2, base=.45)
    for s, ln in [(-1, 1.7), (1, 1.25)]:
        p = Vector((CX + s * .22, CY - .86, 6.5))
        for k in range(6):
            q = p + Vector((s * .03 * sin(k), -.03 * k / 6, -ln / 6))
            rod(tuple(p), tuple(q), .055, STONE, 6, .052)
            p = q
        rod(tuple(p), tuple(p + Vector((0, 0, -.18))), .085, STONE, 6, .03)

    # ---------------- mantle over the shoulders, with a closed underside -----------------
    NM = 14
    Mn = []; chipM = []
    def body_r(z):
        t = clip((z - Z0) / (Z1 - Z0))
        rx = tab(t, [(0, 1.72), (.06, 1.5), (.2, 1.3), (.45, 1.08), (.62, 1.0), (.78, 1.08), (.9, 1.14), (1, 1.16)])
        return rx, rx * tab(t, [(0, .86), (.6, .8), (1, .7)])
    for i in range(NM + 1):
        t = i / NM
        row = []
        for j in range(NU):
            a = j * tau / NU
            front = -sin(a); side = abs(cos(a))
            hemz = 7.66 + .3 * front - .1 * side + .1 * g(13 * a + 1.0)
            z = 9.62 + (hemz - 9.62) * t ** .85
            rx = tab(t, [(0, .5), (.2, 1.06), (.38, 1.3), (1, 1.38)])
            ry = tab(t, [(0, .48), (.2, .8), (.38, .93), (1, 1.0)])
            fold = .07 * t ** 1.4 * g(11 * a + .8 * sin(2 * a))
            row.append(Vector((CX + (rx + fold) * cos(a), CY + (ry + fold) * sin(a), z)))
        Mn.append(row); chipM.append([1.0 if i >= NM - 1 else 0.0] * NU)
    lip = []; tuckm = []
    for j in range(NU):
        p = Mn[-1][j]
        d = Vector((p.x - CX, p.y - CY, 0)).normalized()
        lip.append(p - d * .09 + Vector((0, 0, .07)))
        bx, by = body_r(p.z + .3)
        a = j * tau / NU
        tuckm.append(Vector((CX + (bx + .03) * cos(a), CY + (by + .03) * sin(a), p.z + .32)))
    Mn += [lip, tuckm]; chipM += [[.6] * NU, [0] * NU]
    def mantle_extra(i, j, p):
        return .55 if i >= NM + 1 else .12 * (i / NM)
    surf(add, Mn, lambda i, p: Vector((CX, CY, min(p.z, 9.0))), chip=chipM, extra=mantle_extra, seed=3)

    # ---------------- bell sleeves: shoulder -> elbow -> praying hands ------------------
    for s in (-1, 1):
        S = Vector((CX + s * 1.0, 11.95, 8.65)); E = Vector((CX + s * 1.32, 11.6, 7.1)); W = Vector((CX + s * .32, 10.74, 7.6))
        def path(u):
            # quadratic Bezier with E as the pulled control point
            return S * (1 - u) ** 2 + E * 2 * u * (1 - u) * 1.0 + W * u * u
        NS, NR = 24, 22
        Ss = []; chipS = []; centres = []
        for k in range(NS + 1):
            u = k / NS
            C = path(u)
            T = (path(min(1, u + .02)) - path(max(0, u - .02))).normalized()
            up = Vector((0, 0, 1)); Nn = (up - T * up.dot(T)).normalized(); Bn = T.cross(Nn)
            r = tab(u, [(0, .34), (.45, .38), (1, .4)])
            sag = .3 * tab(u, [(0, 0), (.4, 0), (1, 1)])
            row = []
            for m in range(NR):
                ph = m * tau / NR
                rr = r * (1 + .08 * g(5 * ph + 3 * u + s) * (.3 + u))
                down = max(0.0, -cos(ph)) ** 1.5
                row.append(C + (Nn * cos(ph) + Bn * sin(ph)) * rr - Vector((0, 0, sag * down)))
            Ss.append(row); centres.append(C - Vector((0, 0, sag * .3))); chipS.append([.8 if k >= NS - 1 else 0] * NR)
        # the cuff turns in, then the hollow of the sleeve
        last = Ss[-1]; C = centres[-1]
        T = (path(1) - path(.96)).normalized()
        for depth, shrink, cv in [(.07, .84, .7), (.3, .6, .95)]:
            Ss.append([C + (p - C) * shrink - T * depth for p in last]); centres.append(C - T * depth); chipS.append([0] * NR)
        n_out = NS + 1
        surf(add, Ss, lambda i, p: centres[i], chip=chipS, seed=4 + s,
             extra=lambda i, j, p: .18 * clip((p.z - 7.0) * -1.2) + .1,
             override=lambda i, j: .9 if i >= n_out + 1 else (.62 if i == n_out else None))

    # ---------------- praying hands ------------------------------------------------------
    H = []
    tilt = Matrix.Rotation(-.32, 3, 'X')
    for k in range(13):
        v = k / 12
        z = -1 + 2 * v
        row = []
        for m in range(18):
            ph = m * tau / 18
            lx = cos(ph); ly = sin(ph)
            taper = (1 - .5 * max(0.0, z) ** 2) * (1 + 1.1 * max(0.0, -z) ** 2)
            rz = sqrt(max(0.0, 1 - z * z))
            x = .2 * rz * lx * taper
            x *= 1 - .22 * exp(-(lx / .2) ** 2)
            y = .3 * rz * ly
            p = tilt @ Vector((x, y, .56 * z))
            row.append(Vector((CX, 10.58, 7.95)) + p)
        H.append(row)
    surf(add, H, lambda i, p: Vector((CX, 10.58, 7.95)), seed=6, base=.42, weather=.01)

    # ---------------- hood: deep pointed cowl with a turned rim -------------------------
    NA, NH = 30, 24
    Hd = []; chipH = []
    n_loop = 2 * NA + 2
    for i in range(NH + 1):
        v = i / NH
        c = Vector((CX, 11.72 + .14 * v, 9.05 + 2.17 * v))
        Rr = tab(v, [(0, 1.0), (.12, .96), (.3, .9), (.5, .82), (.75, .64), (.9, .4), (1, .07)])
        op = tab(v, [(0, .2), (.2, .5), (.4, .56), (.57, .54), (.65, .38), (.71, .05), (1, .02)])
        def pt(al, rad, fwd=0.0):
            fold = .04 * g(5 * al + 2 * v) * (1 - v)
            return c + Vector(((rad + fold) * sin(al), -(rad + fold) * cos(al) * .95 - fwd, 0))
        outer = []
        for k in range(NA):
            al = op + (tau - 2 * op) * k / (NA - 1)
            edge = max(0.0, 1 - min(al - op, tau - op - al) / .5)
            outer.append(pt(al, Rr, .07 * edge * max(0.0, 1 - v / .8)))
        rimA = pt(tau - op + .02, Rr - .05, .1 * max(0.0, 1 - v / .8))
        inner = [pt(op + (tau - 2 * op) * k / (NA - 1), max(.02, Rr - .11), .1 * max(0.0, 1 - v / .8)) for k in reversed(range(NA))]
        rimB = pt(op - .02, Rr - .05, .1 * max(0.0, 1 - v / .8))
        Hd.append(outer + [rimA] + inner + [rimB])
        chipH.append([.9 if i < NH - 4 and (k < 2 or NA - 3 < k < NA + 3 or k > n_loop - 3) else 0 for k in range(n_loop)])
    def hood_ref(i, p):
        v = i / NH
        return Vector((CX, 11.72 + .14 * v, 9.05 + 2.17 * v))
    surf(add, Hd, hood_ref, chip=chipH, seed=7,
         override=lambda i, j: .93 if NA < j < n_loop - 1 else None,
         extra=lambda i, j, p: .15 * (1 - i / NH))

    # ---------------- the face, mostly lost in the cowl ----------------------------------
    F = []
    for k in range(13):
        z = -1 + 2 * k / 12
        row = []
        for m in range(18):
            ph = m * tau / 18
            rz = sqrt(max(0.0, 1 - z * z))
            x = .37 * rz * cos(ph); y = .42 * rz * sin(ph); zz = .52 * z
            if y < 0:
                y -= .1 * exp(-(x / .07) ** 2) * exp(-((zz + .02) / .14) ** 2)       # nose
                y += .07 * exp(-((abs(x) - .14) / .08) ** 2) * exp(-((zz - .12) / .07) ** 2)  # sockets
            row.append(Vector((CX, 11.9, 9.95)) + Vector((x, y, zz)))
        F.append(row)
    surf(add, F, lambda i, p: Vector((CX, 11.9, 9.95)), seed=8, base=.86, weather=.006)
