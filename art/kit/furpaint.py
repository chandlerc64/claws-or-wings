"""furpaint.py - the Mouse's approved fur hook (paint_mouse.py, Rook's repaint notes) generalised for every animal.

Use from models/<Animal>/paint_<animal>.py after build_<animal>.py:
    run(here, name, size, tones, edge_hl, edge_dk, region_of, cfg, shots, kw)
cfg keys:
  fur        regions that get fur/feather treatment (tone from WHOLE-ANIMAL height + shared noise, strokes, back/belly)
  ztop       whole-animal height span used for that tone (no per-part steps at joins)
  legs       part names painted with the flank tone, AO mostly cancelled, darker only at the top (no wooden pegs)
  cream      belly colour or None (crow: dark all over); belly = strength of the belly lift
  strokes    (freq1, freq2, stretch, amp1, amp2); stroke axis = part grain (body: +Y head to tail)
  ramps      regions painted with a shadow-to-light ramp (nose, paws, beak, feet)
  eyes       {region: [eye centre, ...]} -> dark with one small pale highlight up-front-out
  marks      fn(ctx) -> col, per-animal markings, gets ctx dict with P, N, col, masks, part(name)->mask, fur_col(t)
"""
import os, sys, json
import numpy as np
from mathutils import Vector
KIT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
import importlib, paintanimal; importlib.reload(paintanimal)
from paintanimal import paint_animal, workbench_renders, L


def tone_mix(T, t):
    sh, md, li = T[..., 0, :], T[..., 1, :], T[..., 2, :]
    col = sh + (md - sh) * L.smooth(0.08, 0.52, t)[:, None]
    return col + (li - col) * L.smooth(0.58, 1.05, t)[:, None]


def make_factory(order, cfg):
    fur_regs, legs = cfg["fur"], set(cfg.get("legs", ()))
    f1, f2, stretch, a1, a2 = cfg.get("strokes", (34.0, 70.0, 0.30, 0.15, 0.08))
    cream = None if cfg.get("cream") is None else np.array(cfg["cream"])
    belly_amt, back_amt = cfg.get("belly", 0.62), cfg.get("back", 0.12)
    ztop = cfg["ztop"]

    def factory(R, grain):
        leg_ids = np.array([k for k, n in enumerate(order) if n in legs], dtype=int)

        def hook(c):
            col, P, N, reg, pid, seed = c["col"].copy(), c["P"], c["N"], c["reg"], c["pid"], c["seed"]
            nz = N[:, 2]
            masks = {k: reg == R[k] for k in R}
            fur = np.zeros(len(P), bool)
            for k in fur_regs: fur |= masks[k]
            is_leg = np.isin(pid, leg_ids)
            Hw = np.clip(P[:, 2] / ztop, 0, 1)
            H = np.where(is_leg, 0.5, Hw)

            def tone(t_extra=0.0, Hh=H):
                return 0.5 + 0.30 * nz + 0.20 * (Hh - 0.5) + 0.35 * (c["big"] - 0.5) + 0.12 * (c["med"] - 0.5) + t_extra

            t = tone(np.where(is_leg, 0.12, 0.0))
            T = L.TONES[reg]
            base = tone_mix(T, t)
            # strokes along each part's grain (body/head grain = +Y, so fur runs head to tail)
            D = grain[pid]
            s1 = np.zeros(len(P)); s2 = np.zeros(len(P))
            for k in np.unique(pid):
                m = pid == k
                s1[m] = L.stretched(P[m], D[k], f1, stretch, seed + 31, warp=0.04)
                s2[m] = L.stretched(P[m], D[k], f2, stretch, seed + 32)
            amp = a1 * (s1 - 0.5) + a2 * (s2 - 0.5)
            back = 1 - back_amt * L.smooth(0.35, 0.95, nz)
            f = base * back[:, None]
            if cream is not None:
                belly = belly_amt * L.smooth(-0.12, -0.70, nz)
                f = f + (cream - f) * np.where(is_leg, 0.0, belly)[:, None]
            f = f * (1 + amp)[:, None]
            legtop = 1 - 0.16 * L.smooth(0.70, 1.0, c["hgt"])
            undo_ao = 1.0 / np.maximum(1 - 0.5 * (1 - c["ao"]), 0.4) ** 0.8
            f = np.where(is_leg[:, None], f * (legtop * undo_ao)[:, None], f)
            col = np.where(fur[:, None], f, col)
            # ramps: underside/back dark, top-front light (paws, nose, beak, feet)
            for k in cfg.get("ramps", ()):
                m = masks[k]
                if not m.any(): continue
                r = 0.20 + 0.36 * c["hgt"] + 0.30 * np.clip(nz, 0, 1) + 0.16 * np.clip(N[:, 1], 0, 1) + 0.15 * (c["big"] - 0.5)
                col = np.where(m[:, None], tone_mix(T, r), col)
            # eyes: dark, one small pale highlight
            sx = np.where(P[:, 0] >= 0, 1.0, -1.0)
            for k, cents in cfg.get("eyes", {}).items():
                m = masks[k]
                if not m.any(): continue
                C = np.array([list(cents[0]) if s > 0 else [-cents[0][0], cents[0][1], cents[0][2]] for s in sx])
                h = np.stack([sx * 0.55, np.full_like(nz, 0.50), np.full_like(nz, 0.67)], 1)
                h /= np.linalg.norm(h, axis=1, keepdims=True)
                d = P - C; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
                spot = L.smooth(0.88, 0.95, (d * h).sum(1))
                col = np.where(m[:, None], col + (np.array((0.93, 0.94, 1.0)) - col) * spot[:, None], col)
            if cfg.get("marks"):
                ctx = dict(P=P, N=N, nz=nz, col=col, masks=masks, amp=amp, Hw=Hw, c=c, R=R,
                           part=lambda name: pid == order.index(name),
                           fur_col=lambda region, t_extra=0.0: tone_mix(L.TONES[np.full(len(P), R[region])], tone(t_extra, Hw)) * (1 + amp)[:, None])
                col = cfg["marks"](ctx)
            return col
        return hook
    return factory


def write_roughness(here, name, size, base=0.95, seed=7):
    """matte RoughnessMap for the SurfaceAppearance: base +- 0.04 soft noise, clamped 0.85-1.0 (no plastic sheen).
    Written with bpy (Blender's Python has no PIL)."""
    import bpy
    rng = np.random.default_rng(seed)
    g = rng.random((size // 16 + 1, size // 16 + 1))
    x = np.linspace(0, g.shape[0] - 1, size); i0 = np.floor(x).astype(int); i1 = np.minimum(i0 + 1, g.shape[0] - 1); f = x - i0
    g = g[i0] * (1 - f)[:, None] + g[i1] * f[:, None]
    g = g[:, i0] * (1 - f)[None, :] + g[:, i1] * f[None, :]
    r = np.clip(base + 0.08 * (g - 0.5), 0.85, 1.0).astype(np.float32)
    img = bpy.data.images.new(name + "_Roughness", size, size, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.dstack([r, r, r, np.ones_like(r)]).ravel())
    img.filepath_raw = os.path.join(here, name + "_Roughness.png"); img.file_format = "PNG"; img.save()
    return float(r.min()), float(r.mean())


def run(here, name, size, tones, edge_hl, edge_dk, region_of, cfg, shots, kw):
    rig = json.load(open(os.path.join(here, "%s_rig.json" % name.lower())))
    order = [p["name"] for p in rig["parts"]]
    poses = rig["posesTested"]

    def grain_of(n, ob):
        if n.startswith(("Body", "Head")): return (0.0, 1.0, 0.0)
        P = np.array([ob.matrix_world @ v.co for v in ob.data.vertices]); P -= P.mean(0)
        return tuple(np.linalg.eigh(P.T @ P)[1][:, -1])

    def seam_dir(c, axis):
        r = Vector((0, 0, -1)); r -= axis * r.dot(axis)
        if r.length < 0.3: r = Vector((-1 if c.x > 0 else 1, 0, 0)) if abs(c.x) > 1e-3 else Vector((0, -1, 0))
        return r.normalized()

    out = os.path.join(here, "renders", "painted")
    st, dens = paint_animal(os.path.join(here, name + ".blend"), name, order, size, tones, edge_hl, edge_dk, region_of,
                            grain_of, seam_dir, make_factory(order, cfg), kw,
                            lambda objs: workbench_renders(objs, out, poses, shots))
    rmin, rmean = write_roughness(here, name, size, cfg.get("roughness", 0.95))
    rep = dict(paint=st, size=size, density_median=float(np.median(dens)), density_p10=float(np.percentile(dens, 10)),
               density_p90=float(np.percentile(dens, 90)), roughness_min=rmin, roughness_mean=rmean)
    json.dump(rep, open(os.path.join(here, "paint_report.json"), "w"), indent=1)
    print("PAINT REPORT", rep)
