"""render_village.py - the combat props in the Hollowmere village lighting, next to the official blocky R15.

  blender -b --factory-startup --python-exit-code 1 -P render_village.py -- <Name|all> [samples]

Scene: the village render context (build_village.violet_night: violet night, blood-red moon key, violet fill, mist,
hills, wet cobbles) with House1 appended as the backdrop and one warm wall-lantern practical.  The R15 is built from
art/avatar_fit/reference/r15_blocky_official.json; weapons are put in its hands with the SAME weld the package json
tells Atlas to use (Hand * C0 * C1^-1, C0 = CFrame.new(0, -0.06, 0) * CFrame.Angles(-pi/2, 0, 0)), so the renders
check the grip numbers.  Writes renders/<Name>_scale.png (eye level, third person) and renders/<Name>_fp.png
(first person, Roblox's 70 deg vertical FOV); the dummy gets _scale and _close.
"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
TOWN = os.path.normpath(os.path.join(HERE, "..", "..", "town"))
sys.path.insert(0, os.path.join(TOWN, "lib"))
import bpy
from mathutils import Vector, Matrix
import hm, kit
sys.path.insert(0, os.path.join(TOWN, "..", "gothic", "lib"))
import gothic as GS
GS.register(hm, os.path.join(TOWN, "..", "gothic", "textures"))
import nightrender as NR

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WHICH = A[0] if A else "all"
SAMPLES = int(A[1]) if len(A) > 1 else 72
REN = os.path.join(HERE, "renders"); os.makedirs(REN, exist_ok=True)
R15J = os.environ.get("R15_JSON", "C:/tmp/forge/props/ref/r15_blocky_official.json")
MROB = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))).to_4x4()          # Blender -> Roblox axes
MINV = MROB.inverted()
C0 = Matrix.Translation((0, -0.06, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "X")     # Roblox hand frame


def rb_to_bl(Mr):
    return MINV @ Mr @ MROB


def violet_night():
    NR.setup(samples=SAMPLES, res=(1600, 1000), moon_strength=2.0, sky_strength=0.22, grade_rgb=(0.8, 0.28, 1.35),
             exposure=0.6)
    moon = bpy.data.objects["Moon"]; moon.data.color = (1.0, 0.55, 0.62)
    fill = bpy.data.lights.new("VioletFill", "SUN"); fill.energy = 0.35; fill.color = (0.55, 0.38, 1.0)
    fill.angle = math.radians(40)
    fo = bpy.data.objects.new("VioletFill", fill); bpy.context.scene.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(20), 0, math.radians(120))
    return moon


def append_coll(blend, name):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.collections = [name]
    c = dst.collections[0]
    bpy.context.scene.collection.children.link(c)
    return c


def r15(grey=(0.13, 0.13, 0.14)):
    """the blocky R15 as boxes (Roblox frame matrices kept per part for posing)."""
    J = json.load(open(R15J))
    m = bpy.data.materials.new("R15"); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*grey, 1); b.inputs["Roughness"].default_value = 0.55
    parts = {}
    for p in J["parts"]:
        if p["name"] == "HumanoidRootPart":
            continue
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object; o.name = "R15_" + p["name"]
        sx, sy, sz = p["size"]
        o.data.transform(Matrix.Diagonal((sx, sz, sy, 1)))                # Roblox (x, y, z) size -> Blender (x, z, y)
        bev = o.modifiers.new("b", "BEVEL"); bev.width = 0.04; bev.segments = 2
        o.data.materials.append(m)
        parts[p["name"]] = dict(obj=o, pos=Vector(p["pos"]), att=p.get("att", {}))
    return parts


FOOT_Y = 0.342 - 0.312 / 2                     # the JSON's sole height (y 0.186): stand the soles on the ground


def pose_r15(parts, base, yaw=0.0, arms=None):
    """place the R15 at base (Blender ground point), turned yaw (rad about Z; 0 = facing Blender +Y), arms:
    {"Right": theta_deg, "Left": theta_deg} raised forward about the shoulder.  Returns Roblox-frame hand matrices
    (in the model frame) for welding, and the model's Blender matrix."""
    Mmodel = Matrix.Translation(base + Vector((0, 0, -FOOT_Y))) @ Matrix.Rotation(yaw, 4, "Z")
    hands = {}
    ut = parts["UpperTorso"]
    for nm, P in parts.items():
        Mr = Matrix.Translation(P["pos"])
        for side in ("Right", "Left"):
            if nm.startswith(side) and ("Arm" in nm or "Hand" in nm) and arms and side in arms:
                piv = ut["pos"] + Vector(ut["att"].get(f"{side}ShoulderRigAttachment", (1.0 if side == "Right" else -1.0, 0.563, 0)))
                Mr = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(arms[side]), 4, "X") @ Matrix.Translation(-piv) @ Mr
        P["obj"].matrix_world = Mmodel @ rb_to_bl(Mr)
        if nm in ("RightHand", "LeftHand"):
            hands[nm] = Mr
    return hands, Mmodel


def weld(obj, hand_rb, Mmodel):
    """weapon object (origin = grip, +Z Blender = +Y Roblox blade) placed by Hand * C0 (C1 = grip offset, i.e. the
    object origin)."""
    obj.parent = None
    obj.matrix_world = Mmodel @ rb_to_bl(hand_rb @ C0)


def prop(name):
    blend = os.path.join(HERE, name, f"{name}.blend")
    c = append_coll(blend, name)
    objs = {o.name: o for o in c.objects}
    return c, objs


def lantern(loc, power=140.0):
    L = bpy.data.lights.new("Lantern", "POINT"); L.energy = power; L.color = (1.0, 0.62, 0.3); L.shadow_soft_size = 0.25
    o = bpy.data.objects.new("Lantern", L); bpy.context.scene.collection.objects.link(o); o.location = loc
    return o


def camera(loc, tgt, lens=35.0, vfov=None):
    cam = NR.camera(loc, tgt, lens=lens)
    if vfov:
        cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(vfov)
    return cam


def main():
    for o in list(bpy.data.objects):                      # factory-startup Cube / Camera / Light
        bpy.data.objects.remove(o)
    moon = violet_night()
    NR.street(kit.cobble_tile, -120, 120, -120, 120, cobble_rects=[(-32.0, -6.0, 4, 3)], seed=77)
    NR.wet(mat_names=("Dirt", "CobbleAtlas"), cover=0.32)
    NR.hills()
    mist = NR.haze((-150, -150, -1), (150, 150, 40), density=0.0012, colour=(0.5, 0.32, 0.85), anisotropy=0.3, name="Mist")
    house = append_coll(os.path.join(TOWN, "village", "House1", "House1.blend"), "House1")
    for o in house.objects:
        if o.parent is None:
            o.location += Vector((-13.0, -26.5, 0.0))
    NR.no_card_shadows()
    lantern((-2.6, -5.6, 3.6), 160.0)                 # a wall lantern on the house front, left of the actor
    lantern((4.5, -5.6, 3.4), 90.0)
    moon.rotation_euler = (math.radians(90 - 28), 0, math.radians(200))
    bpy.context.scene.view_settings.exposure = 0.75
    parts = r15()
    dummy_c, dummy = prop("TrainingDummy")
    dummy_root = dummy["HumanoidRootPart"]
    names = ["IronboundLongsword", "WizardStaff", "RogueDagger", "TrainingDummy"] if WHICH == "all" else [WHICH]
    loaded = {}
    for n in names:
        if n != "TrainingDummy":
            c, objs = prop(n)
            loaded[n] = (c, objs)
    def hide_weapons():
        for n, (c, objs) in loaded.items():
            for o in c.objects:
                o.hide_render = True
        for o in bpy.data.objects:
            if o.name.startswith("DaggerL"):
                o.hide_render = True
    def place_dummy(loc, yaw):
        dummy_root.location = Vector(loc) + Vector((0, 0, 1.0))
        dummy_root.rotation_euler = (0, 0, yaw)
    ARMS = {"IronboundLongsword": ({"Right": 42}, {"Right": 72}),
            "WizardStaff": ({"Right": 88}, {"Right": 66}),
            "RogueDagger": ({"Right": 38, "Left": 30}, {"Right": 62, "Left": 55})}
    for n in names:
        hide_weapons()
        if n == "TrainingDummy":
            hands, Mm = pose_r15(parts, Vector((-1.6, 0.6, 0)), yaw=math.radians(-20))
            place_dummy((1.6, 0.0, 0.0), math.radians(-10))
            camera((3.6, 10.5, 4.7), (0.2, 0.0, 2.9), lens=38)
            NR.render(os.path.join(REN, "TrainingDummy_scale.png"))
            camera((4.8, 9.0, 4.6), (1.5, 0.0, 3.7), lens=40)
            NR.render(os.path.join(REN, "TrainingDummy_close.png"))
            continue
        c, objs = loaded[n]
        w = objs[n]
        for o in c.objects:
            o.hide_render = (o.name != n)
        arms3, armsfp = ARMS[n]
        # third person, eye level: the actor in a ready stance, the dummy beside it for a second scale cue
        hands, Mm = pose_r15(parts, Vector((-1.7, 0.2, 0)), yaw=math.radians(-70), arms=arms3)   # faces the dummy, profile to camera
        weld(w, hands["RightHand"], Mm)
        left = None
        if n == "RogueDagger":
            left = bpy.data.objects.new("DaggerL", w.data); bpy.context.scene.collection.objects.link(left)
            weld(left, hands["LeftHand"], Mm)
        place_dummy((2.5, -0.4, 0.0), math.radians(70))
        tall = n == "WizardStaff"
        camera((0.4, 15.5 if tall else 12.0, 5.0 if tall else 4.4), (0.3, 0.0, 3.9 if tall else 3.1), lens=35)
        NR.render(os.path.join(REN, f"{n}_scale.png"))
        # first person: camera in the head, looking forward (Blender +Y), arms raised into view, the dummy ahead
        hands, Mm = pose_r15(parts, Vector((0.0, 0.0, 0)), yaw=0.0, arms=armsfp)
        weld(w, hands["RightHand"], Mm)
        if left is not None:
            weld(left, hands["LeftHand"], Mm)
        place_dummy((0.4, 5.5, 0.0), math.radians(180))
        for nm in ("Head",):
            parts[nm]["obj"].hide_render = True
        camera((0.0, -0.15, 4.85), (0.25, 6.0, 4.3 if n == "WizardStaff" else 3.2), vfov=70)
        NR.render(os.path.join(REN, f"{n}_fp.png"))
        parts["Head"]["obj"].hide_render = False
        if left is not None:
            bpy.data.objects.remove(left)
    print("RENDERS done:", sorted(os.listdir(REN)))


main()
