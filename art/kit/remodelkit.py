"""remodelkit.py - extra all-quad builders for the higher-detail animal remodel (on top of creaturekit).

lathe2: rings with their own (su, sv) shape per ring, so one shell can go from a wide cheek ruff to a narrow muzzle,
        or from a deep chest to a tucked waist, without extra parts.
paw:    rounded oval paw lying along +Y (toe forward), sunk into the leg's last ring.
smooth_profile: Catmull-Rom resample of a few hand key rings into many, so silhouettes stay round, not stepped.
"""
import math
from mathutils import Vector
from creaturekit import frame


def lathe2(K, p, rings, n, mat, twist=0.0):
    """rings: [(centre, axis, r, su, sv)]; all-quad, ladder caps; returns vertex rings"""
    m = K.mat_idx[mat]
    out = []
    for c, d, r, su, sv in rings:
        assert r > 0.004
        u, v = frame(d)
        out.append([p.bm.verts.new(c + u * math.cos(twist + 2 * math.pi * i / n) * r * su
                                   + v * math.sin(twist + 2 * math.pi * i / n) * r * sv) for i in range(n)])
    for a, b in zip(out, out[1:]):
        for i in range(n):
            j = (i + 1) % n
            p.bm.faces.new((a[i], a[j], b[j], b[i])).material_index = m
    K.ladder(p.bm, out[0], m)
    K.ladder(p.bm, out[-1], m)
    return out


def smooth_profile(keys, steps=3):
    """keys: list of tuples of floats (any length); Catmull-Rom through them, 'steps' samples per span"""
    out = []
    k = [keys[0]] + list(keys) + [keys[-1]]
    for i in range(1, len(k) - 2):
        p0, p1, p2, p3 = k[i - 1], k[i], k[i + 1], k[i + 2]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(keys[-1]))
    return out


def limb_root(exit_pt, axis, r, flare=1.45, inside=0.16, su=1.0, sv=1.0):
    """shared leg-top (Rook review 4): rings for a limb that FILLETS into the body instead of sitting on it as a plate.
    exit_pt = where the limb axis leaves the body surface at rest; axis points down the limb; r = limb radius below.
    Starts `inside` studs deep and small (sealed sink ring), swells to flare*r just inside the surface, then eases back
    to r over ~1.2r outside, so the outline meets the body at a shallow angle. Use with smooth shading.
    Returns [(centre, axis, r, su, sv)] to put in front of the rest of the limb's rings."""
    a = axis.normalized()
    return [(exit_pt - a * inside, a, 0.55 * r, su, sv),
            (exit_pt - a * (0.55 * inside), a, 1.05 * flare * r, su, sv),
            (exit_pt - a * (0.15 * inside), a, flare * r, su, sv),
            (exit_pt + a * (0.6 * r), a, 1.15 * r, su, sv),
            (exit_pt + a * (1.3 * r), a, r, su, sv)]


def paw(K, p, centre, length, width, height, mat, n=10):
    """rounded oval paw, long axis +Y, flat-ish sole a hair below centre.z - height/2"""
    Y = Vector((0, 1, 0))
    prof = [(-0.50, 0.30), (-0.42, 0.75), (-0.20, 0.98), (0.10, 1.0), (0.32, 0.90), (0.46, 0.62), (0.52, 0.25)]
    rings = [(centre + Y * (t * length), Y, width / 2 * s, 1.0, height / width * (0.85 + 0.15 * s)) for t, s in prof]
    return lathe2(K, p, rings, n, mat)
