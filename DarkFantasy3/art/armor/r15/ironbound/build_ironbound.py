# build_ironbound.py - the Ironbound knight armour, rebuilt from scratch on the LOCKED R15 Man body (run 887).
#   blender -b --factory-startup --python-exit-code 1 -P build_ironbound.py -- [fast] [export] [shots]
#     fast   = flat tones, no painting (look at the forms)
#     export = export/<Part>.glb (one MeshPart per body part, in that part's space, Roblox axes) + textures + parts.json
#     shots  = preview renders under a DF3-like night grade into renders/
# Method: RobloxKit plate toolkit (../kit/qkit.py, Hollow Errant q1): watertight all-quad plates, hard edges only where a plate
# ends, detail painted per pixel (tones, ray-cast AO, chipped pale edges, painted rivets). Every band is FITTED to the real
# body mesh: its rings come from cross-sections of ../reference/parts/<Part>.obj plus a clearance, so the plates follow the
# Man body's taper and the arms' outward slant. Plates split at the real joint pivots (r15_model.json):
#   neck 5.24, shoulder 4.81, elbow 4.07, wrist 3.12, waist 3.25, hip 2.75, knee 1.38, ankle 0.57 (Blender z, floor 0).
# Frame: Blender x = -Roblox X (the character's LEFT is +x), y = Roblox Z (FRONT = -y), z = up, 1 unit = 1 stud.
import bpy, os, sys, json, math, time, random
IB_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(IB_DIR, "..", "kit"))
bpy.ops.wm.read_factory_settings(use_empty=True)
import qkit
from qkit import *
IB_DIR = os.path.dirname(os.path.abspath(__file__))
from mathutils import Matrix
PI = math.pi
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FAST, EXPORT, SHOTS = "fast" in args, "export" in args, "shots" in args
OUT = os.path.join(IB_DIR, "renders"); EXP = os.path.join(IB_DIR, "export"); os.makedirs(OUT, exist_ok=True); os.makedirs(EXP, exist_ok=True)
t0 = time.time()

# ---------------------------------------------------------------- Ironbound palette (sRGB file values: shadow / mid / light)
# Blackened iron, NOT lilac: a neutral, faintly warm charcoal, matte (the game gives it metalness 0, so the night sky can't
# tint it). Aged brass trim, oxblood cloth, dark leather straps. Every worn edge chips to pale steel.
qkit.TONES[PLATE] = [(0.040, 0.038, 0.042), (0.180, 0.172, 0.176), (0.440, 0.420, 0.410)]
qkit.TONES[TRIM] = [(0.070, 0.048, 0.026), (0.300, 0.215, 0.110), (0.640, 0.500, 0.280)]
qkit.TONES[HORN] = [(0.040, 0.026, 0.018), (0.150, 0.090, 0.058), (0.330, 0.215, 0.140)]        # HORN = leather straps here
qkit.KIND[HORN] = LEATHER
qkit.TONES[CLOTH] = [(0.050, 0.012, 0.014), (0.230, 0.045, 0.040), (0.470, 0.120, 0.090)]       # oxblood
qkit.TONES[UNDER] = [(0.022, 0.020, 0.022), (0.075, 0.068, 0.066), (0.160, 0.145, 0.135)]       # black mail / padding
qkit.PALE[:] = (0.700, 0.680, 0.640)
qkit.EMBER[:] = (0.180, 0.040, 0.025)                                                          # cloth hems char, they don't glow
LEATHER_R = HORN

def fr(part, z, pad, gx=0.0, gy=None, hold=None, dz=0.0):
    """a band ring fitted to the body: (z + dz, rx + pad + gx, ry + pad + gy, cx, cy) from the part's real cross-section at z"""
    cx, cy, rx, ry = slice_of(part, z)
    if hold is not None: cx, cy = hold
    return (z + dz, rx + pad + gx, ry + pad + (gx if gy is None else gy), cx, cy)

side = lambda d, w=0.55: (vhem(-d, PI / 2, w), vhem(-d, -PI / 2, w))

HEAD, TORSO, ARMS, LEGS = Suit("IB_Head"), Suit("IB_Torso"), Suit("IB_Arms"), Suit("IB_Legs")

# ================================================================= helm: a great bascinet with a pointed visor and a real eye slit
def build_helm(S):
    c = (0.0, 0.02)
    S.piece("IB_Helm", "Head")
    # the dark skull inside: seen only through the eye slit and the breaths
    S.pod([(5.20, .56, .58, 0, .02), (5.50, .60, .62, 0, .02), (5.95, .60, .62, 0, .02), (6.20, .52, .54, 0, .02), (6.36, .34, .36, 0, .02), (6.42, .12, .13, 0, .02), (6.44, .04, .04, 0, .02)],
          reg=UNDER, cap0=UNDER, cap1=UNDER, label="helm lining", N=20, sq=2.15)
    # the bowl: tall, slightly egg-shaped, a raised keel front to back
    S.pod([(5.97, .665, .715, 0, .02), (6.14, .660, .710, 0, .03), (6.32, .600, .650, 0, .05), (6.48, .470, .520, 0, .07), (6.60, .300, .340, 0, .08), (6.67, .120, .140, 0, .08), (6.69, .040, .045, 0, .08)],
          reg=PLATE, cap0=HID, cap1=PLATE, label="helm bowl", N=28, sq=2.1, soft=60)
    S.plate(leaf((0, -0.70, 6.06), (0, 0.55, 0.84), (0, -0.84, 0.55), L=1.30, W=0.16, R=10, C=5, wprof=lambda f: 1 - 0.35 * f, curl=-62, bow=0.0, keel=0.30, power=1.0), 0.05,
            reg=PLATE, label="helm comb", away=(0, 0.05, 6.0), crease=(2,))
    # the brow: a riveted band that overhangs the slit
    S.band(c, [(6.06, .675, .725), (6.00, .700, .760), (5.94, .715, .785)], N=28, sq=2.1, reg=TRIM, prow=0.05, pw=0.8,
           rivets=(0.35, -0.35, 0.80, -0.80, 1.30, -1.30), rivet_up=0.04, label="brow band")
    # the visor: a sparrow-beak prow, its top edge 0.085 under the brow (the slit) across the front, closed at the back
    vis = S.band(c, [(5.855, .690, .740), (5.70, .700, .770), (5.52, .680, .760), (5.36, .640, .720), (5.27, .610, .690)], N=28, sq=2.15,
                 top=lambda a: 0.10 * max(0.0, 1 - abs(wrap(a - PI)) / 1.9) ** 0.6, hem=hems(vhem(0.10, 0, 1.0, 1.0)), hemw=[0, 0, .3, .7, 1],
                 prow=0.24, pw=1.35, spine=0.04, rivets=(1.25, -1.25, 2.2, -2.2), label="visor")
    # breaths: two rows of slots each side of the beak (dark strips on the visor face)
    for sg in (1, -1):
        for k in range(4):
            a = sg * (0.42 + 0.13 * k)
            for z in (5.56, 5.45):
                p, n = surf(vis, a, z)
                S.ribbon([(p + V((0, 0, 0.035)), n), (p, n), (p - V((0, 0, 0.035)), n)], w=0.032, th=0.02, lift=0.004, reg=UNDER, label="breath", taper=False)
    # the bevor: two lames under the visor, flaring onto the collar
    S.piece("IB_Bevor", "Head")
    for k, (z0, r0, h) in enumerate(((5.30, .60, .16), (5.18, .64, .16))):
        S.band(c, [(z0, r0, r0 + .05), (z0 - h * .5, r0 + .04, r0 + .09), (z0 - h, r0 + .08, r0 + .13)], N=28, sq=2.15, hem=hems(vhem(0.05, 0, 0.9)), hemw=[0, 0, 1],
               prow=0.12, pw=0.9, rivets=(0.9, -0.9), label="bevor%d" % (k + 1))

# ================================================================= torso: gorget, peascod breastplate with a keel, plackart, faulds, belt, cape
def build_torso(S):
    S.piece("IB_Gorget", "UpperTorso")
    S.band((0, 0.04), [(5.30, .50, .44), (5.20, .66, .54), (5.08, .84, .64), (5.00, .92, .68)], N=28, sq=2.15, hem=hems(vhem(0.10, 0, 0.9), vhem(0.08, PI, 0.9)), hemw=[0, 0, .6, 1],
           prow=0.06, pw=0.9, spine=0.04, rivets=(0.45, -0.45, 2.7, -2.7), label="gorget")
    S.piece("IB_Breastplate", "UpperTorso")
    zs = [5.06, 4.86, 4.55, 4.20, 3.90, 3.74]
    rings = [fr("UpperTorso", min(z, 4.95), 0.09, g, g * 1.2) for z, g in zip(zs, (0.0, 0.05, 0.08, 0.06, 0.03, 0.06))]
    bulge = (0.0, 0.06, 0.12, 0.13, 0.06, 0.06)                       # forward swell of the peascod, ring by ring
    pinch = (0.0, 0.0, 0.0, -0.03, -0.08, -0.06)                     # the waist draws in under the swell
    rings = [(z, rx + pc, ry + bg * 0.5, 0.0, cy - bg * 0.5) for z, (_, rx, ry, cx, cy), bg, pc in zip(zs, rings, bulge, pinch)]
    S.band((0, 0), rings, N=32, sq=2.15, hem=hems(vhem(0.26, 0, 1.0, 1.1), vhem(0.08, PI, 0.9)), hemw=[0, 0, 0, .3, .7, 1],
           prow=0.20, pw=1.0, spine=0.07, rivets=(0.55, -0.55, 1.25, -1.25, 2.4, -2.4), label="breastplate")
    # the plackart: a second shell over the lower chest, a pointed top edge, two lames under it
    S.band((0, 0), [(4.20, .97, .74, 0, -0.07), (4.05, .99, .76, 0, -0.06), (3.86, .94, .74, 0, -0.04), (3.76, .95, .75, 0, -0.03)], N=32, sq=2.15,
           top=lambda a: 0.30 * max(0.0, 1 - abs(wrap(a)) / 1.0) ** 1.2, hem=hems(vhem(0.20, 0, 1.0, 1.1)), hemw=[0, 0, .6, 1], prow=0.20, pw=1.0, spine=0.05,
           rivets=(0.5, -0.5, 1.1, -1.1), label="plackart")
    for k, z0 in enumerate((3.78,)):
        S.piece("IB_Lame%d" % (k + 1), "UpperTorso")
        r = [fr("UpperTorso", max(z0 - 0.05, 3.36), 0.10 + 0.02 * k, 0.0)]
        rx, ry, cy = r[0][1], r[0][2], r[0][4]
        S.band((0, 0), [(z0, rx, ry, 0, cy), (z0 - .22, rx + .03, ry + .04, 0, cy), (z0 - .44, rx + .07, ry + .08, 0, cy)], N=32, sq=2.15, hem=hems(vhem(0.12, 0, 1.0, 1.1)), hemw=[0, 0, 1],
               prow=0.14, pw=1.0, spine=0.05, rivets=(0.6, -0.6, 1.4, -1.4, 2.6, -2.6), label="lame%d" % (k + 1))
    # belt (leather) with a brass buckle, on the hips
    S.piece("IB_Belt", "LowerTorso")
    S.band((0, 0.02), [(3.30, .84, .60), (3.20, .87, .62), (3.10, .85, .60)], N=32, sq=2.1, reg=LEATHER_R, th=0.05, rivets=(0.9, -0.9, 1.7, -1.7, 2.5, -2.5), rivet_up=0.05, label="belt")
    S.plate(leaf((0, -0.66, 3.30), (0, 0.0, -1), (0, -1, 0), L=0.24, W=0.30, R=3, C=5, wprof=lambda f: 1.0, bow=0.05, keel=0.05), 0.05, reg=TRIM, rim=TRIM, root_rim=TRIM,
            label="buckle", away=(0, 0, 3.2), crease=(2,))
    # faulds: three lames round the hips, short in front so the thighs can swing
    for k, (z0, g) in enumerate(((3.10, 0.0), (2.94, 0.06))):
        S.piece("IB_Fauld%d" % (k + 1), "LowerTorso")
        S.band((0, 0.02), [(z0, .86 + g, .62 + g), (z0 - .08, .89 + g, .65 + g), (z0 - .16, .93 + g, .69 + g)], N=32, sq=2.1,
               hem=hems(vhem(-0.06, 0, 0.8), vhem(0.10, PI / 2, 0.7), vhem(0.10, -PI / 2, 0.7), vhem(0.06, PI, 0.8)), hemw=[0, 0, 1],
               spine=0.04, rivets=(0.0, 1.0, -1.0, 2.2, -2.2), label="fauld%d" % (k + 1))
    # the cape: oxblood, from under the pauldrons to the backs of the knees, cut into five torn tongues, rigid on the back
    rnd = random.Random(5)
    S.piece("IB_Cape", "UpperTorso")
    S.plate(leaf((0, 0.66, 5.02), (0, 0.18, -1), (0, 1, 0.12), L=0.40, W=1.80, R=3, C=9, wprof=lambda f: 1 + 0.08 * f, bow=-0.04, keel=0.0, curl=8), 0.05,
            reg=CLOTH, rim=CLOTH, root_rim=CLOTH, under=CLOTH, label="cape yoke", away=(0, 0, 4.8))
    for k in range(5):
        u = (k - 2) / 2.0; x = u * 0.70; L = (2.10 - 0.25 * abs(u)) * (0.92 + 0.10 * rnd.random()); W = 0.46 + 0.06 * rnd.random()
        root = V((x, 0.72 + 0.02 * abs(u) + 0.035 * (k % 2), 4.70)); fwd = V((u * 0.10, 0.17, -1)).normalized(); out = V((u * 0.20, 1, 0.15)).normalized()
        sd = rnd.random() * 10; teeth = 2 + rnd.randrange(2)
        def prof(f, sd=sd, teeth=teeth):
            rag = 0.28 * abs(((f * teeth + sd) % 1.0) * 2 - 1) * smooth1(0.55, 0.85, f)
            return max(0.08, (1.0 - rag) * (1.0 if f < 0.78 else max(0.0, 1 - ((f - 0.78) / 0.22) ** 1.4)))
        S.plate(leaf(root, fwd, out, L=L, W=W, R=12, C=5, wprof=prof, curl=6, bow=0.05 * (1 if k % 2 else -1), keel=0.02, power=1.5), thin(0.045, W, prof, 12),
                reg=CLOTH, rim=CLOTH, root_rim=CLOTH, under=CLOTH, label="cape%d" % (k + 1), away=root - out, soft=80)

def smooth1(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)

# ================================================================= arm (left, mirrored): pauldron, rerebrace, couter, vambrace, gauntlet
def build_arm(S):
    # ---- pauldron: a domed cap over the shoulder, three lames flaring down the arm, a standing haute-piece at the neck
    S.piece("IB_L_Pauldron", "LeftUpperArm", mirror=True)
    pc = (1.16, 0.06)
    S.pod([(5.10, .55, .55, *pc), (5.20, .52, .52, *pc), (5.30, .42, .42, *pc), (5.39, .26, .27, *pc), (5.43, .10, .10, *pc), (5.44, .03, .03, *pc)],
          reg=PLATE, cap0=HID, cap1=PLATE, label="pauldron cap", inner=0.55, sq=2.05, soft=60)
    tiers = [((5.30, .44, .45), (5.18, .58, .58), (5.02, .68, .66), (4.95, .74, .70)),
             ((5.06, .54, .52), (4.94, .66, .62), (4.80, .74, .68), (4.73, .79, .72)),
             ((4.84, .56, .52), (4.72, .66, .60), (4.58, .73, .65), (4.52, .77, .68))]
    for k, rings in enumerate(tiers):
        S.band(pc, list(rings), N=28, sq=2.15, inner=0.14, hem=hems(vhem(0.10, PI / 2, 0.9, 1.0), vhem(0.06, 0, 0.6), vhem(0.06, PI, 0.6)), hemw=[0, 0, .6, 1],
               wing=0.10, ww=0.8, wing_at=(PI / 2,), rivets=(PI / 2 - 0.5, PI / 2 + 0.5, PI / 2), rivet_up=0.06, label="pauldron tier%d" % (k + 1))
    S.plate(leaf((0.86, 0.02, 5.22), (-0.30, 0.0, 1.0), (-1.0, 0, 0.2), L=0.34, W=0.80, R=4, C=7, wprof=lambda f: 1 - 0.25 * f * f, curl=-14, bow=0.20, keel=0.04), 0.05,
            label="haute piece", away=(1.2, 0.0, 5.0), crease=(3,))
    S.stud((1.66, 0.06, 5.06), (1, 0, 0.35), r=0.09, h=0.06)
    # ---- rerebrace: two lames below the pauldron, fitted to the upper arm, down to the elbow
    S.piece("IB_L_Rerebrace", "LeftUpperArm", mirror=True)
    for k, (z0, z1) in enumerate(((4.62, 4.42), (4.46, 4.27))):
        r = [fr("LeftUpperArm", z, 0.06 + 0.015 * i) for i, z in enumerate((z0, (z0 + z1) / 2, z1))]
        S.band((0, 0), r, N=24, sq=2.1, hem=hems(vhem(0.07, PI / 2, 0.9)), hemw=[0, 0, 1], wing=0.05, wing_at=(0.0, PI), rivets=(PI / 2 - 0.6, PI / 2 + 0.6), label="rerebrace%d" % (k + 1))
    # ---- couter: a cupped cop on the point of the elbow with a round fan on the outside, riding the forearm
    S.piece("IB_L_Couter", "LeftLowerArm", mirror=True)
    S.band((0, 0), [fr("LeftLowerArm", 4.22, 0.07), fr("LeftLowerArm", 4.10, 0.09), fr("LeftLowerArm", 3.98, 0.08)], N=24, sq=2.1,
           hem=hems(vhem(0.05, PI / 2, 0.8)), hemw=[0, 0, 1], label="couter band")
    S.plate(leaf((1.30, 0.40, 4.28), (0.05, 0.25, -1), (0.2, 1, 0.1), L=0.46, W=0.46, R=6, C=7, wprof=kite2, bow=0.24, keel=0.16, power=1.0), thin(0.07, 0.46, kite2, 6),
            label="elbow cop", away=(1.3, 0.0, 4.1), crease=(3,))
    S.plate(leaf((1.66, 0.10, 4.16), (0.30, 0.2, -1), (1, 0.15, 0.2), L=0.42, W=0.52, R=6, C=7, wprof=lambda f: max(0.10, math.sin(PI * min(0.12 + 0.80 * f, 0.92)) ** 0.6), bow=0.14, keel=0.05), 0.05,
            label="couter fan", away=(1.3, 0.1, 4.1), crease=(3,))
    # ---- vambrace: one keeled plate down the forearm, flaring at the wrist
    S.piece("IB_L_Vambrace", "LeftLowerArm", mirror=True)
    zs = [3.94, 3.72, 3.50, 3.32, 3.20]
    S.band((0, 0), [fr("LeftLowerArm", z, 0.06 + 0.03 * i * i / 16) for i, z in enumerate(zs)], N=24, sq=2.1, hem=hems(vhem(0.06, PI / 2, 0.8)), hemw=[0, 0, 0, .6, 1],
           wing=0.04, wing_at=(0.0, PI), rivets=(PI / 2 - 0.7, PI / 2 + 0.7, -0.4), label="vambrace")
    # ---- gauntlet: a flared bell cuff over the wrist, an armoured mitten, three lames across the back of the hand
    S.piece("IB_L_Gauntlet", "LeftHand", mirror=True)
    S.band((0, 0), [fr("LeftHand", 3.22, 0.10), fr("LeftHand", 3.14, 0.14), fr("LeftHand", 3.04, 0.20)], N=24, sq=2.1, hem=hems(vhem(0.06, PI / 2, 0.9)), hemw=[0, 0, 1],
           rivets=(PI / 2 - 0.5, PI / 2 + 0.5), rivet_up=0.05, label="gauntlet cuff")
    rings = []
    for z in (3.06, 2.94, 2.80, 2.66, 2.56):
        cx, cy, rx, ry = slice_of("LeftHand", z); rings.append((z, rx + 0.035, ry + 0.035, cx, cy))
    rings.append((2.47, rings[-1][1] * 0.78, rings[-1][2] * 0.82, rings[-1][3] + 0.04, rings[-1][4] - 0.02))
    rings.append((2.42, rings[-1][1] * 0.45, rings[-1][2] * 0.50, rings[-1][3] + 0.02, rings[-1][4]))
    S.pod(rings, reg=PLATE, cap0=HID, cap1=PLATE, label="mitten", N=20, sq=2.1)
    for k, z in enumerate((3.00, 2.86, 2.72)):
        cx, cy, rx, ry = slice_of("LeftHand", z)
        S.plate(leaf((cx + rx + 0.05, cy + 0.02, z), (0.10, -0.05, -1), (1, 0, 0.15), L=0.20, W=0.62 - 0.05 * k, R=3, C=7, wprof=lambda f: 1 - 0.1 * f, curl=8, bow=0.30, keel=0.05), 0.05,
                label="hand lame%d" % (k + 1), away=(cx, cy, z), crease=(3,))

# ================================================================= leg (left, mirrored): tassets, cuisse, poleyn, greave, sabaton
def build_leg(S):
    # ---- tassets: a shield plate on the front and one on the outside of each thigh, hung from the faulds, riding the thigh
    for k, (a, L, W) in enumerate(((0.10, 0.72, 0.60), (PI / 2 - 0.10, 0.66, 0.52))):
        S.piece("IB_L_Tasset%d" % (k + 1), "LeftUpperLeg", mirror=True)
        cx, cy, rx, ry = slice_of("LeftUpperLeg", 2.70)
        out = V((math.sin(a), -math.cos(a), 0)); p0 = V((cx, cy, 2.80)) + V((math.sin(a) * (rx + 0.16), -math.cos(a) * (ry + 0.16), 0))
        S.plate(leaf(p0, V((0, 0, -1)) + out * 0.10, out, L=L, W=W, R=6, C=7, wprof=shield, curl=6, bow=0.20, keel=0.10, power=1.3), thin(0.06, W, shield, 6),
                label="tasset%d" % (k + 1), away=V((cx, cy, 2.5)), crease=(3,))
        tan = out.cross(V((0, 0, 1))); S.rivets.append((p0 + out * 0.02 + V((0, 0, -0.10)) + tan * 0.16, 0.022)); S.rivets.append((p0 + out * 0.02 + V((0, 0, -0.10)) - tan * 0.16, 0.022))
    # ---- cuisse: a keeled thigh plate fitted to the leg, from under the tassets to just above the knee
    S.piece("IB_L_Cuisse", "LeftUpperLeg", mirror=True)
    zs = [2.50, 2.20, 1.90, 1.66, 1.54]
    S.band((0, 0), [fr("LeftUpperLeg", z, 0.07 + (0.02 if i == len(zs) - 1 else 0.0)) for i, z in enumerate(zs)], N=24, sq=2.15, hem=hems(vhem(0.10, 0, 0.9, 1.2), *side(0.04), vhem(0.05, PI, 0.9)),
           hemw=[0, 0, 0, .6, 1], prow=0.10, pw=0.8, spine=0.03, inner=0.80, rivets=(0.6, -0.6, 1.3, -1.3), label="cuisse")
    # ---- poleyn: a round knee cop on the front of the knee with a fan on the outside, riding the shin
    S.piece("IB_L_Poleyn", "LeftLowerLeg", mirror=True)
    cx, cy, rx, ry = slice_of("LeftLowerLeg", 1.40)
    S.plate(leaf((cx, cy - ry - 0.10, 1.66), (0, -0.20, -1), (0, -1, 0.05), L=0.56, W=0.56, R=7, C=7, wprof=kite2, curl=-6, bow=0.26, keel=0.16, power=1.0), thin(0.08, 0.56, kite2, 7),
            label="knee cop", away=(cx, cy, 1.4), crease=(3,))
    S.plate(leaf((cx + rx + 0.10, cy - 0.10, 1.56), (0.10, 0.25, -1), (1, -0.25, 0.1), L=0.40, W=0.46, R=6, C=7, wprof=lambda f: max(0.10, math.sin(PI * min(0.12 + 0.80 * f, 0.92)) ** 0.6), bow=0.14, keel=0.04), 0.05,
            label="poleyn fan", away=(cx, cy, 1.4), crease=(3,))
    # ---- greave: closed, keeled shin plate down to the ankle
    S.piece("IB_L_Greave", "LeftLowerLeg", mirror=True)
    zs = [1.24, 1.02, 0.82, 0.68, 0.62]
    S.band((0, 0), [fr("LeftLowerLeg", z, 0.06 + (0.03 if i >= 3 else 0.0)) for i, z in enumerate(zs)], N=24, sq=2.15, hem=hems(vhem(0.06, 0, 0.9), *side(0.03)), hemw=[0, 0, 0, .6, 1],
           prow=0.12, pw=0.75, spine=0.03, inner=0.85, rivets=(1.0, -1.0, 2.0, -2.0), label="greave")
    # ---- sabaton: a plated boot fitted to the foot, four lames over the toes, a pointed toe cap
    S.piece("IB_L_Sabaton", "LeftFoot", mirror=True)
    rings = []
    for z in (0.62, 0.50, 0.38, 0.22, 0.08):
        cx, cy, rx, ry = slice_of("LeftFoot", z); rings.append((z, rx + 0.05, ry + 0.05, cx, cy))
    rings.append((0.02, rings[-1][1], rings[-1][2], rings[-1][3], rings[-1][4]))
    S.pod(rings, reg=PLATE, cap0=HID, cap1=UNDER, label="boot", inner=1.0, sq=2.15)
    cx = slice_of("LeftFoot", 0.3)[0]
    for k in range(4):
        y = -0.18 - 0.17 * k; z = 0.56 - 0.085 * k
        S.plate(leaf((cx, y, z + 0.02), (0, -0.88, -0.48), (0, -0.48, 0.88), L=0.24, W=0.80 - 0.04 * k, R=3, C=7, wprof=lambda f: 1 - 0.1 * f, curl=-6, bow=0.32, keel=0.04), 0.05,
                label="toe lame%d" % (k + 1), away=(cx, -0.2, 0.1), crease=(3,))

build_helm(HEAD); build_torso(TORSO); build_arm(ARMS); build_leg(LEGS)
suits = [HEAD, TORSO, ARMS, LEGS]
for s in suits:
    s.finish(); t = topology(s.ob); print("TOPO", s.name, t, "pieces", len(s.pieces))
    assert t["tris"] == 0 and t["ngons"] == 0 and t["boundary"] == 0 and t["non_manifold"] == 0, s.name

# ---------------------------------------------------------------- paint
bvh = world_bvh(suits)
objs = []
for s in suits:
    n, hid = unwrap(s.ob); d = density(s.ob, 1024)
    print("UV %s islands %d hidden %d px/stud median %.1f p10 %.1f" % (s.name, n, hid, np.median(d), np.percentile(d, 10)))
    png = os.path.join(EXP, s.name + ".png")
    if FAST:
        s.img = bpy.data.images.new(s.name, 8, 8); s.img.pixels.foreach_set(np.tile(np.array((0.2, 0.19, 0.19, 1), np.float32), 64))
    else:
        st = paint(s, 1024, png, bvh, seed=3 + suits.index(s), median=0.13, edge_s=0.75, wear_w=0.06)
        print("PAINT", s.name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in st.items()}, "%.0f s" % (time.time() - t0))
        assert not st["nan"] and st["clash"] == 0
    objs += split(s, material_for(s.img, s.name), s.name)
    s.ob.hide_render = True
names = [r["name"] for o, r in objs]; assert len(names) == len(set(names)), [n for n in names if names.count(n) > 1]
print("PIECES", len(objs), "tris", sum(r["triangles"] for o, r in objs))

# ---------------------------------------------------------------- the body, near-black (comparisons of dark armour on a grey body lie)
def body():
    mat = bpy.data.materials.new("Body"); mat.use_nodes = True; b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.045, 0.040, 0.040, 1); b.inputs["Roughness"].default_value = 0.9
    for name in R15:
        if name in ("HumanoidRootPart", "Head"): continue
        v, fs = body_mesh(name); me = bpy.data.meshes.new("body_" + name)
        me.from_pydata([tuple(p) for p in v], [], [list(reversed(f)) for f in fs]); me.update()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new("body_" + name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
body()

# ---------------------------------------------------------------- per body part: join, move into the part's space, export
if EXPORT:
    meta = {"set": "Ironbound", "body": "locked R15 Man (art/armor/r15/reference)", "frame": "each GLB is in its body part's space, Roblox axes "
            "(+X avatar right, +Y up, -Z forward), origin = part centre; c / s = the mesh's bbox centre / size in that space", "meshes": {}}
    byp = {}
    for o, r in objs: byp.setdefault(r["rides"], []).append((o, r))
    for part, lst in sorted(byp.items()):
        for o in bpy.context.selected_objects: o.select_set(False)
        name = "Ironbound_" + part
        meshes = [o.data.copy() for o, r in lst]
        tmp = [bpy.data.objects.new("tmp", m) for m in meshes]
        for t in tmp: bpy.context.scene.collection.objects.link(t)
        bpy.context.view_layer.objects.active = tmp[0]
        for t in tmp: t.select_set(True)
        bpy.ops.object.join(); j = bpy.context.view_layer.objects.active; j.name = name; j.data.name = name
        c, h = box_of(part)
        # Blender frame -> part space in Roblox axes via the glTF Y-up conversion: rotate 180 about Z after moving to the part centre,
        # so (x, y, z) -> glTF (x, z, -y) lands on Roblox (-x, z, y)
        j.data.transform(Matrix.Rotation(PI, 4, "Z") @ Matrix.Translation(-c)); j.data.update()
        vs = np.array([v.co[:] for v in j.data.vertices]); lo, hi = vs.min(0), vs.max(0)
        # Roblox = (x_b', z_b', -y_b') of the rotated mesh (x -> -x already applied by the rotation)
        rlo = np.array((lo[0], lo[2], -hi[1])); rhi = np.array((hi[0], hi[2], -lo[1]))
        tri = sum(len(p.vertices) - 2 for p in j.data.polygons); assert tri <= 19500, (name, tri)
        bpy.ops.export_scene.gltf(filepath=os.path.join(EXP, name + ".glb"), use_selection=True, export_format="GLB", export_yup=True, export_apply=True,
                                  export_image_format="AUTO", export_materials="EXPORT")
        meta["meshes"][name] = {"part": part, "tris": tri, "c": [round(float(x), 4) for x in (rlo + rhi) / 2], "s": [round(float(x), 4) for x in rhi - rlo],
                                "texture": lst[0][1]["tex"] + ".png", "pieces": [r["name"] for o, r in lst]}
        print("@@", name, part, tri, meta["meshes"][name]["c"], meta["meshes"][name]["s"])
        bpy.data.objects.remove(j)
    json.dump(meta, open(os.path.join(EXP, "parts.json"), "w"), indent=1)
    print("EXPORT", len(meta["meshes"]), "meshes", sum(m["tris"] for m in meta["meshes"].values()), "tris")

# ---------------------------------------------------------------- previews under a DF3-like night: violet ambient, warm lantern key, teal bounce
def night_lights():
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
    try: sc.eevee.taa_render_samples = 32
    except Exception: pass
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; nt = w.node_tree
    bgn = next(n for n in nt.nodes if n.type == 'BACKGROUND'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    bgn.inputs[0].default_value = (0.020, 0.010, 0.032, 1)
    amb = nt.nodes.new('ShaderNodeBackground'); amb.inputs[0].default_value = (0.30, 0.22, 0.42, 1); amb.inputs[1].default_value = 0.9
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac']); nt.links.new(amb.outputs['Background'], mx.inputs[1]); nt.links.new(bgn.outputs['Background'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    def L(name, rot, energy, col):
        ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy; ld.color = col; ld.angle = math.radians(15)
        o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.rotation_euler = [math.radians(r) for r in rot]
    L("lantern", (55, 0, 40), 3.6, (1.0, 0.66, 0.38)); L("moon", (-50, 0, 200), 1.1, (0.55, 0.50, 0.95)); L("bounce", (120, 0, -30), 0.35, (0.30, 0.75, 0.75))

if SHOTS:
    night_lights()
    for tag, loc, tgt, ortho, res in (("front", (0, -40, 3.4), (0, 0, 3.4), 7.4, (900, 1100)), ("q34", (24, -30, 8), (0, 0.1, 3.4), 7.6, (900, 1100)),
                                      ("back", (0, 40, 3.4), (0, 0, 3.4), 7.4, (900, 1100)), ("side", (40, 0, 3.4), (0, 0, 3.4), 7.4, (900, 1100)),
                                      ("helm", (14, -24, 7.4), (0, 0, 5.85), 2.6, (900, 800)), ("arm", (30, -18, 5), (1.2, 0, 3.9), 3.4, (900, 1000))):
        shot(os.path.join(OUT, "ib_%s.png" % tag), loc, tgt, ortho, res)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(IB_DIR, "Ironbound.blend"))
print("DONE %.0f s" % (time.time() - t0))
