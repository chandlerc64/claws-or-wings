# build_rogue.py - the Rogue leathers, built on the LOCKED R15 Man body the same way as Ironbound and Wizard (run 887).
#   blender -b --factory-startup --python-exit-code 1 -P build_rogue.py -- [fast] [export] [shots]
#   (pipeline: ../kit/armour_set.py; cloth shapes: ../kit/garments.py; plate kit: ../kit/qkit.py)
# Look: a close hood with a deep dark face over a ragged cowl, a dark leather jerkin with a baldric, ONE
# boiled-leather pauldron on the left shoulder (asymmetric on purpose), bracers, a belt with a dagger sheathed across the
# small of the back, leather thigh flaps, tall strapped boots. The hands stay bare: the under-suit (dark oiled leather)
# reads as gloves. The body parts the set replaces are hidden in game (AvatarConfig.HideUnderArmour.Rogue).
# Frame: Blender x = -Roblox X (the character's LEFT is +x), y = Roblox Z (FRONT = -y), z = up, 1 unit = 1 stud.
# Joint pivots: neck 5.24, shoulder 4.81, elbow 4.07, wrist 3.12, waist 3.25, hip 2.75, knee 1.38, ankle 0.57.
import bpy, os, sys, math
RG_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(RG_DIR, "..", "kit"))
bpy.ops.wm.read_factory_settings(use_empty=True)
from qkit import *
from armour_set import fr, side, palette, suits, run, under_layer, cover
from garments import hood, panel, strap
PI = math.pi

# ---------------------------------------------------------------- Rogue palette (sRGB file values: shadow / mid / light)
palette({HORN: [(0.030, 0.022, 0.017), (0.120, 0.082, 0.058), (0.260, 0.185, 0.130)],         # dark oiled leather (median 0.10 lifted it to orange-tan in game)
         CLOTH: [(0.026, 0.029, 0.027), (0.095, 0.102, 0.096), (0.230, 0.240, 0.230)],        # charcoal wool, a breath of green
         PLATE: [(0.040, 0.040, 0.044), (0.190, 0.188, 0.196), (0.460, 0.455, 0.465)],        # dark steel (studs, hilt, chape)
         TRIM: [(0.060, 0.045, 0.025), (0.250, 0.185, 0.100), (0.530, 0.420, 0.250)],         # dull brass buckles
         UNDER: [(0.006, 0.005, 0.005), (0.016, 0.014, 0.014), (0.040, 0.037, 0.035)]},       # eye band, linings, trousers: near black so the eye band reads against the hood
        pale=(0.520, 0.470, 0.410))
LEATHER_R = HORN

HEAD, TORSO, ARMS, LEGS = suits("RG")

# ================================================================= hood + mask: close, no peak; only an eye band is deep and dark
def build_hood(S):
    S.piece("RG_Hood", "Head")
    # (z, rx, ry, cy, face depth): a close hood (no peak) with a deep, dark face opening. v1-v4 had a shallow cloth mask over the
    # lower face and only an eye band dark: in game that read as a bell helmet / welding mask (Atlas 23a, 23c). Now the whole
    # face is a recess, ramped in over 0.10 so it curves, under a brow that juts 0.06 forward to shade it; it sits on a ragged cowl (build_torso) so the hem is not a bucket rim
    hood(S, [(5.02, 1.02, 0.82, 0.04, 0.0), (5.14, 0.86, 0.76, 0.04, 0.10), (5.34, 0.68, 0.71, 0.03, 0.40), (5.56, 0.65, 0.70, 0.03, 0.54),
             (5.80, 0.65, 0.72, 0.02, 0.56), (5.97, 0.65, 0.76, -0.02, 0.44), (6.08, 0.62, 0.72, 0.03, 0.22), (6.24, 0.52, 0.58, 0.12, 0.0),
             (6.36, 0.38, 0.44, 0.17, 0.0), (6.44, 0.22, 0.26, 0.22, 0.0), (6.48, 0.06, 0.07, 0.26, 0.0)],
         th=0.045, open_w=0.80, N=32, sq=1.95, reg=CLOTH, void_at=0.45, label="hood")

# ================================================================= torso: jerkin + baldric, belt with a dagger across the back
def build_torso(S):
    S.piece("RG_Jerkin", "UpperTorso")
    zs = [5.04, 4.70, 4.30, 3.90, 3.55, 3.36]
    rings = [fr("UpperTorso", min(z, 4.95), 0.09, g) for z, g in zip(zs, (0.0, 0.03, 0.09, 0.05, 0.0, 0.0))]   # broad chest under the pauldron, drawn-in waist
    S.band((0, 0), rings, N=32, sq=2.15, reg=LEATHER_R, inner_reg=HID, th=0.05, label="jerkin")   # no keel: the straps lie on its plain surface
    # a short cloth cowl the hood falls onto: torn points front, back and at the right shoulder (the left one carries the pauldron)
    S.piece("RG_Cowl", "UpperTorso")
    S.band((0, 0.04), [(5.22, .58, .46), (5.12, .80, .58), (5.00, 1.00, .68), (4.90, 1.08, .73)], N=40, sq=2.15,
           hem=hems(vhem(0.20, 0.0, 0.34), vhem(0.22, PI, 0.36), vhem(0.14, -PI / 2, 0.30)),
           hemw=[0, .2, .7, 1], th=0.045, reg=CLOTH, inner_reg=UNDER, label="cowl")
    # the baldric: right shoulder to left hip across the chest, a brass buckle on it
    strap(S, rings, (-0.62, 4.86), (0.58, 3.52), w=0.15, off=0.015, reg=LEATHER_R, label="baldric")
    S.stud((0.0, -0.70, 4.20), (0, -1, 0.1), r=0.07, h=0.04, reg=TRIM, label="baldric buckle")
    # buckled straps closing the jerkin's front, above and below where the baldric crosses the middle
    for z in (4.62, 3.78):
        strap(S, rings, (-0.20, z), (0.20, z), w=0.07, off=0.012, reg=LEATHER_R, label="front strap")
    S.piece("RG_Belt", "LowerTorso")
    belt = [(3.46, .92, .66, 0, 0.01), (3.33, .94, .68, 0, 0.01), (3.20, .93, .67, 0, 0.01)]
    S.band((0, 0), belt, N=32, sq=2.1, reg=LEATHER_R, th=0.05, rivets=(0.9, -0.9, 2.2, -2.2), rivet_up=0.05, label="belt")
    S.stud((0, -0.69, 3.33), (0, -1, 0), r=0.07, h=0.04, reg=TRIM, label="belt buckle")
    # the dagger: a sheath across the small of the back, hilt to the right hand (the character's right = -x)
    S.sweep([(0.50, 0.70, 3.22), (0.15, 0.74, 3.25), (-0.20, 0.74, 3.30), (-0.42, 0.70, 3.34)], 0.045, 0.075, N=10, reg=LEATHER_R, label="sheath", power=1.0)
    S.sweep([(-0.40, 0.70, 3.34), (-0.56, 0.68, 3.37), (-0.70, 0.66, 3.40)], 0.035, 0.035, N=8, reg=PLATE, label="hilt", power=1.0)
    S.stud((-0.72, 0.66, 3.40), (-1, 0, 0.1), r=0.055, h=0.04, reg=PLATE, label="pommel")
    S.piece("RG_Skirt", "LowerTorso")
    S.band((0, 0.02), [(3.20, .90, .66), (3.02, .95, .71), (2.84, 1.02, .78)], N=32, sq=2.1, hem=hems(vhem(0.05, 0, 0.7), vhem(0.05, PI, 0.7)), hemw=[0, 0, 1],
           reg=LEATHER_R, inner_reg=UNDER, th=0.045, label="hip skirt")
    # coat tails: two long leather tails behind, split up the middle, flared clear of the thighs' backward swing
    for k, a in enumerate((PI - 0.36, PI + 0.36)):
        S.piece("RG_Tail%d" % (k + 1), "LowerTorso")
        out = V((math.sin(a), -math.cos(a), 0)); root = V((0, 0.02, 3.02)) + V((math.sin(a) * 0.92, -math.cos(a) * 0.76, 0))
        prof = lambda f: 1.0 if f < 0.8 else max(0.15, 1 - (f - 0.8) / 0.2 * 0.85)
        S.plate(leaf(root, V((0, 0, -1)) + out * 0.22, out, L=1.30, W=0.60, R=8, C=7, wprof=prof, bow=0.16, keel=0.02, curl=5), thin(0.045, 0.60, prof, 8),
                reg=LEATHER_R, rim=LEATHER_R, root_rim=LEATHER_R, under=UNDER, label="coat tail%d" % (k + 1), away=V((0, 0, 2.6)))

# ================================================================= arms: ONE pauldron (left), arm straps, bracers
def build_arm(S):
    S.piece("RG_L_Pauldron", "LeftUpperArm")                     # left only: no mirror
    pc = (1.14, 0.05)
    S.pod([(5.08, .50, .50, *pc), (5.18, .47, .47, *pc), (5.27, .38, .38, *pc), (5.34, .22, .23, *pc), (5.37, .07, .07, *pc), (5.38, .02, .02, *pc)],
          reg=LEATHER_R, cap0=HID, cap1=LEATHER_R, label="pauldron cap", inner=0.55, sq=2.05, soft=60)
    for k, rings in enumerate((((5.24, .42, .42), (5.12, .55, .54), (4.98, .64, .62), (4.92, .68, .65)),
                               ((5.00, .52, .50), (4.88, .62, .58), (4.76, .69, .64), (4.70, .72, .66)))):
        S.band(pc, list(rings), N=28, sq=2.15, inner=0.14, reg=LEATHER_R, hem=hems(vhem(0.10, PI / 2, 0.9, 1.0)), hemw=[0, 0, .6, 1],
               rivets=(PI / 2 - 0.5, PI / 2 + 0.5, PI / 2), rivet_up=0.06, label="pauldron lame%d" % (k + 1))
    S.stud((1.62, 0.05, 5.02), (1, 0, 0.35), r=0.07, h=0.05, reg=PLATE, label="pauldron stud")
    S.piece("RG_L_ArmStrap", "LeftUpperArm", mirror=True)
    S.band((0, 0), [fr("LeftUpperArm", 4.42, 0.06), fr("LeftUpperArm", 4.34, 0.065), fr("LeftUpperArm", 4.26, 0.06)], N=24, sq=2.1, reg=LEATHER_R, th=0.03,
           inner_reg=HID, label="arm strap")
    S.piece("RG_L_Bracer", "LeftLowerArm", mirror=True)
    zs = [3.98, 3.76, 3.54, 3.34, 3.22]
    S.band((0, 0), [fr("LeftLowerArm", z, 0.06 + 0.02 * i * i / 16) for i, z in enumerate(zs)], N=24, sq=2.1, reg=LEATHER_R, inner_reg=UNDER, th=0.04,
           hem=hems(vhem(0.05, PI / 2, 0.8)), hemw=[0, 0, 0, .6, 1], rivets=(PI / 2 - 0.6, PI / 2 + 0.6), label="bracer")
    for z in (3.86, 3.48):
        S.band((0, 0), [fr("LeftLowerArm", z + 0.03, 0.075 + 0.01 * (z < 3.6)), fr("LeftLowerArm", z - 0.03, 0.075 + 0.01 * (z < 3.6))], N=24, sq=2.1,
               reg=TRIM, th=0.02, inner_reg=HID, label="bracer band")

# ================================================================= legs: leather thigh flaps, tall strapped boots
def build_leg(S):
    for k, (a, L, W) in enumerate(((0.25, 0.86, 0.58), (1.35, 0.78, 0.52))):
        S.piece("RG_L_Flap%d" % (k + 1), "LeftUpperLeg", mirror=True)
        panel(S, "LeftUpperLeg", a, 2.92, L=L, W=W, pad=0.10, flare=0.08, curl=4, bow=0.22, reg=LEATHER_R, under=UNDER, th=0.045, label="thigh flap%d" % (k + 1))
    S.piece("RG_L_BootShaft", "LeftLowerLeg", mirror=True)
    zs = [1.30, 1.10, 0.90, 0.72, 0.62]
    S.band((0, 0), [fr("LeftLowerLeg", z, 0.06 + (0.02 if i == 0 else 0.0)) for i, z in enumerate(zs)], N=24, sq=2.15, reg=LEATHER_R, inner_reg=UNDER, th=0.045,
           inner=0.85, hem=hems(vhem(-0.08, PI, 0.9)), hemw=[1, 0, 0, 0, 0], label="boot shaft")
    for z in (1.12, 0.84):
        S.band((0, 0), [fr("LeftLowerLeg", z + 0.03, 0.08), fr("LeftLowerLeg", z - 0.03, 0.08)], N=24, sq=2.15, reg=LEATHER_R, th=0.025, inner_reg=HID, inner=0.85,
               rivets=(PI / 2,), rivet_up=0.03, label="boot strap")
    S.piece("RG_L_Boot", "LeftFoot", mirror=True)
    rings = []
    for z in (0.66, 0.52, 0.38, 0.22, 0.08):
        cx, cy, rx, ry = slice_of("LeftFoot", z); rings.append((z, rx + 0.045, ry + 0.045, cx, cy))
    rings.append((0.02, rings[-1][1], rings[-1][2], rings[-1][3], rings[-1][4]))
    S.pod(rings, reg=LEATHER_R, cap0=HID, cap1=UNDER, label="boot", inner=0.85, sq=2.15)    # inner: the boots never meet

build_hood(HEAD); build_torso(TORSO); build_arm(ARMS); build_leg(LEGS)
# the under-layer replaces the hidden box body parts (AvatarConfig.HideUnderArmour.Rogue; the feet are the boots, the hands stay bare)
under_layer("RG", {"UpperTorso": TORSO, "LowerTorso": TORSO, "LeftUpperArm": ARMS, "LeftLowerArm": ARMS, "LeftUpperLeg": LEGS, "LeftLowerLeg": LEGS},
            ["UpperTorso", "LowerTorso", "LeftUpperArm", "LeftLowerArm", "LeftUpperLeg", "LeftLowerLeg"])
run("Rogue", RG_DIR, [HEAD, TORSO, ARMS, LEGS], "rg", median=0.055, paint_kw=dict(edge_s=0.5, chroma=0.45))
