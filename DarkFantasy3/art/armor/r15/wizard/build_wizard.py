# build_wizard.py - the Wizard robes, built on the LOCKED R15 Man body the same way as Ironbound (run 887).
#   blender -b --factory-startup --python-exit-code 1 -P build_wizard.py -- [fast] [export] [shots]
#   (pipeline: ../kit/armour_set.py; cloth shapes: ../kit/garments.py; plate kit: ../kit/qkit.py)
# A rigid robe: every piece rides ONE body part, so the skirt is split into panels per thigh and per shin (they part when the legs
# swing, like a slit robe) and the hips carry a short tabard front and back. The head is hidden under the hood
# (AvatarConfig.HideUnderHelm: any worn piece riding Head hides the head).
# Look: near-black violet wool, bone-white stole and trims, dark leather sash and boots, a brass amulet.
# Frame: Blender x = -Roblox X (the character's LEFT is +x), y = Roblox Z (FRONT = -y), z = up, 1 unit = 1 stud.
# Joint pivots: neck 5.24, shoulder 4.81, elbow 4.07, wrist 3.12, waist 3.25, hip 2.75, knee 1.38, ankle 0.57.
import bpy, os, sys, math
WZ_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(WZ_DIR, "..", "kit"))
bpy.ops.wm.read_factory_settings(use_empty=True)
from qkit import *
from armour_set import fr, side, palette, suits, run, under_layer, cover
from garments import hood, panel, ragged
PI = math.pi

# ---------------------------------------------------------------- Wizard palette (sRGB file values: shadow / mid / light)
palette({CLOTH: [(0.020, 0.016, 0.028), (0.070, 0.056, 0.090), (0.190, 0.150, 0.235)],       # near-black violet wool
         TRIM: [(0.070, 0.060, 0.048), (0.250, 0.225, 0.180), (0.460, 0.420, 0.340)],         # old bone (cream was the brightest thing in game)
         PLATE: [(0.070, 0.048, 0.026), (0.300, 0.215, 0.110), (0.640, 0.500, 0.280)],        # aged brass (amulet, clasps)
         HORN: [(0.035, 0.024, 0.018), (0.130, 0.082, 0.055), (0.300, 0.200, 0.135)],         # dark leather
         UNDER: [(0.012, 0.010, 0.016), (0.040, 0.034, 0.050), (0.090, 0.080, 0.110)]},       # the hood's void, linings
        pale=(0.330, 0.310, 0.330))
LEATHER_R = HORN

HEAD, TORSO, ARMS, LEGS = suits("WZ")

# ================================================================= hood: a deep cowl with a long tip falling down the back
def build_hood(S):
    S.piece("WZ_Hood", "Head")
    # (z, rx, ry, cy, face depth): a broad drape over the mantle's collar, the face opening, the crown, then the tip leaning back
    # the head box is r 0.54, z 5.22..6.30: the crown sits just over it and rises to a peak leaning back (rings stay monotonic
    # in z: a tip that folds back down turns the shell inside out)
    hood(S, [(4.97, 1.16, 0.88, 0.04, 0.0), (5.10, 0.96, 0.82, 0.04, 0.10), (5.32, 0.76, 0.76, 0.04, 0.40), (5.60, 0.71, 0.75, 0.04, 0.56),
             (5.88, 0.70, 0.74, 0.07, 0.50), (6.10, 0.63, 0.69, 0.11, 0.34), (6.28, 0.50, 0.58, 0.18, 0.14), (6.42, 0.34, 0.40, 0.28, 0.0),
             (6.54, 0.21, 0.25, 0.40, 0.0), (6.64, 0.11, 0.13, 0.52, 0.0), (6.71, 0.04, 0.05, 0.62, 0.0)],
         th=0.05, open_w=1.05, N=32, sq=1.9, label="hood")

# ================================================================= torso: mantle, robe body, stole, amulet, sash, tabards
def build_torso(S):
    S.piece("WZ_Mantle", "UpperTorso")
    # a capelet over the shoulders, five long points (front pair, sides, back)
    S.band((0, 0.03), [(5.22, .60, .48), (5.10, .86, .62), (4.95, 1.16, .74), (4.80, 1.40, .82), (4.66, 1.50, .86)], N=40, sq=2.2,
           hem=hems(vhem(0.26, 0.42, 0.30), vhem(0.26, -0.42, 0.30), vhem(0.30, PI / 2, 0.34), vhem(0.30, -PI / 2, 0.34), vhem(0.34, PI, 0.36)),
           hemw=[0, 0, .3, .7, 1], th=0.05, reg=CLOTH, inner_reg=UNDER, label="mantle")
    S.piece("WZ_Robe", "UpperTorso")
    zs = [5.04, 4.70, 4.30, 3.90, 3.55, 3.36]
    S.band((0, 0), [fr("UpperTorso", min(z, 4.95), 0.10, g) for z, g in zip(zs, (0.0, 0.04, 0.05, 0.05, 0.03, 0.02))], N=32, sq=2.15, reg=CLOTH, inner_reg=HID, th=0.05, label="robe body")
    # the stole: two bone strips from the collar down past the sash
    for sg in (1, -1):
        S.plate(leaf((sg * 0.24, -0.70, 4.66), (sg * 0.02, 0.015, -1), (0, -1, 0), L=1.30, W=0.20, R=8, C=5, wprof=lambda f: 1 + 0.15 * f, bow=0.04, keel=0.01), 0.03,
                reg=TRIM, rim=TRIM, root_rim=TRIM, under=HID, label="stole", away=(sg * 0.24, 0, 4.0))
    S.stud((0, -0.74, 4.50), (0, -1, 0.1), r=0.12, h=0.06, reg=PLATE, label="amulet")
    S.piece("WZ_Sash", "LowerTorso")
    S.band((0, 0.01), [(3.46, .92, .66), (3.33, .94, .68), (3.20, .93, .67)], N=32, sq=2.1, reg=LEATHER_R, th=0.05, rivets=(0.8, -0.8, 2.4, -2.4), rivet_up=0.05, label="sash")
    S.stud((0, -0.69, 3.33), (0, -1, 0), r=0.08, h=0.05, reg=PLATE, label="sash clasp")
    S.pod([(3.20, .13, .08, 0.60, 0.62), (3.08, .16, .10, 0.60, 0.64), (2.90, .15, .10, 0.60, 0.64), (2.84, .10, .07, 0.60, 0.64)],
          reg=LEATHER_R, cap0=LEATHER_R, cap1=LEATHER_R, label="pouch", N=12, sq=2.4)
    S.piece("WZ_Skirt", "LowerTorso")
    S.band((0, 0.02), [(3.18, .88, .64), (3.00, .93, .69), (2.82, .98, .74)], N=32, sq=2.1, hem=hems(vhem(0.04, 0, 0.6), vhem(0.04, PI, 0.6)), hemw=[0, 0, 1],
           reg=CLOTH, inner_reg=UNDER, th=0.05, label="hip skirt")
    # tabards: a pointed bone-edged panel front and back, flared so the thighs swing under them
    for k, a in ((1, PI),):                                     # back only: a short front tabard read as a loincloth in game
        S.piece("WZ_Tabard%d" % (k + 1), "LowerTorso")
        out = V((math.sin(a), -math.cos(a), 0)); root = V((0, 0.02, 2.96)) + out * (0.75 if k == 0 else 0.77)
        prof = lambda f: 1.0 if f < 0.72 else max(0.12, 1 - (f - 0.72) / 0.28)
        S.plate(leaf(root, V((0, 0, -1)) + out * 0.12, out, L=0.76, W=0.60, R=8, C=7, wprof=prof, bow=0.14, keel=0.02, curl=4), thin(0.04, 0.60, prof, 8),
                reg=CLOTH, rim=TRIM, root_rim=CLOTH, under=UNDER, label="tabard%d" % (k + 1), away=V((0, 0, 2.6)))

# ================================================================= arm (left, mirrored): upper sleeve, bell sleeve, glove
def build_arm(S):
    S.piece("WZ_L_Sleeve", "LeftUpperArm", mirror=True)
    S.band((0, 0), [fr("LeftUpperArm", z, 0.07 + 0.01 * i) for i, z in enumerate((4.74, 4.50, 4.28, 4.12))], N=24, sq=2.1, reg=CLOTH, inner_reg=UNDER, th=0.045, label="upper sleeve")
    S.piece("WZ_L_Bell", "LeftLowerArm", mirror=True)
    hold = (1.44, -0.04)
    zs = [(4.04, 0.07), (3.84, 0.08), (3.58, 0.10), (3.32, 0.15), (3.12, 0.21), (2.98, 0.26)]
    rings = []
    for z, pad in zs:
        cx, cy, rx, ry = slice_of("LeftLowerArm", max(z, 3.33))
        if z < 3.6: cx, cy = hold
        rings.append((z, rx + pad, ry + pad, cx, cy))
    # the bell hangs long on the back of the forearm; its lining is dark
    S.band((0, 0), rings, N=28, sq=2.05, hem=hems(vhem(0.36, PI - 0.3, 0.9, 1.2)), hemw=[0, 0, 0, .2, .6, 1], reg=CLOTH, inner_reg=UNDER, th=0.045, label="bell sleeve")
    S.band((0, 0), [fr("LeftLowerArm", 3.86, 0.10), fr("LeftLowerArm", 3.80, 0.11)], N=28, sq=2.05, reg=TRIM, th=0.02, inner_reg=HID, label="sleeve band")
    S.piece("WZ_L_Glove", "LeftHand", mirror=True)
    S.band((0, 0), [cover("LeftHand", 3.18, 0.02), cover("LeftHand", 3.04, 0.025), cover("LeftHand", 2.90, 0.02)], N=24, sq=2.15, reg=LEATHER_R, th=0.035, inner_reg=UNDER,
           rivets=(PI / 2,), rivet_up=0.05, label="hand wrap")

# ================================================================= leg (left, mirrored): split robe panels on thigh and shin, boot
def build_leg(S):
    # four panels round each leg, open on the inside so the legs never touch each other's cloth
    for k, a in enumerate((0.20, 1.00, 1.85, 2.70)):
        S.piece("WZ_L_Panel%d" % (k + 1), "LeftUpperLeg", mirror=True)
        panel(S, "LeftUpperLeg", a, 2.92, L=1.52, W=0.66, pad=0.11, flare=0.07, curl=4, bow=0.20, under=UNDER, label="thigh panel%d" % (k + 1))
    for k, a in enumerate((0.20, 1.00, 1.85, 2.70)):
        S.piece("WZ_L_Hem%d" % (k + 1), "LeftLowerLeg", mirror=True)
        panel(S, "LeftLowerLeg", a, 1.50, L=0.86, W=0.64, pad=0.19, flare=0.08, curl=5, bow=0.20, under=UNDER, wprof=ragged(0.3 * k, teeth=2, depth=0.18, start=0.82),
              label="shin panel%d" % (k + 1))
    S.piece("WZ_L_Boot", "LeftFoot", mirror=True)
    rings = []
    for z in (0.66, 0.52, 0.38, 0.22, 0.08):
        cx, cy, rx, ry = slice_of("LeftFoot", z); rings.append((z, rx + 0.045, ry + 0.045, cx, cy))
    rings.append((0.02, rings[-1][1], rings[-1][2], rings[-1][3], rings[-1][4]))
    S.pod(rings, reg=LEATHER_R, cap0=HID, cap1=UNDER, label="boot", inner=0.85, sq=2.15)   # inner: the boots never meet
    S.band((0, 0), [fr("LeftFoot", 0.76, 0.05), fr("LeftFoot", 0.68, 0.07), fr("LeftFoot", 0.60, 0.08)], N=24, sq=2.1, reg=LEATHER_R, th=0.035, inner_reg=UNDER,
           hem=hems(vhem(0.06, 0, 0.8)), hemw=[0, 0, 1], inner=0.80, label="boot cuff")

build_hood(HEAD); build_torso(TORSO); build_arm(ARMS); build_leg(LEGS)
# the under-layer replaces the hidden box body parts (AvatarConfig.HideUnderArmour.Wizard; the feet are the boots, the hands stay bare)
under_layer("WZ", {"UpperTorso": TORSO, "LowerTorso": TORSO, "LeftUpperArm": ARMS, "LeftLowerArm": ARMS, "LeftUpperLeg": LEGS, "LeftLowerLeg": LEGS}, ["UpperTorso", "LowerTorso", "LeftUpperArm", "LeftLowerArm", "LeftUpperLeg", "LeftLowerLeg"])
run("Wizard", WZ_DIR, [HEAD, TORSO, ARMS, LEGS], "wz", median=0.05, paint_kw=dict(edge_s=0.45, chroma=0.4))
