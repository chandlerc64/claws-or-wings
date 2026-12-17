# Sunken Crypt colliders / lights / entrance / spawn from the assembled sample in SunkenCrypt.blend.
#   blender -b <SunkenCrypt.blend> -P crypt_colliders.py -- <glbs.json> <out.json>
# Output frame: Roblox-local of the crypt = Blender world of SunkenCrypt.blend mapped (x, y, z) -> (x, z, -y).
import bpy, re, sys, json, math
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
glbs = json.load(open(a[0])); OUT = a[1]
R = lambda p: [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]          # Blender point -> Roblox-local
def box(lo, hi, kind):                                                  # Blender AABB -> Roblox box
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    return dict(pos=R(c), size=[round(hi[0] - lo[0], 3), round(hi[2] - lo[2], 3), round(hi[1] - lo[1], 3)], yaw_deg=0.0, kind=kind)
def bb(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
cols, seen = [], set()
meshes = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
for n, o in sorted(meshes.items()):
    base = re.sub(r"\.\d+$", "", n); lo, hi = bb(o)
    key = tuple(round(v) for v in lo + hi)
    if base in ("Flagstone", "Broken", "Drain"):
        cols.append(box([lo[0], lo[1], -1.0], [hi[0], hi[1], 0.0], "floor"))
    elif base in ("Wall", "Ossuary", "Loculus", "Ruin") and hi[2] - lo[2] > 23.9 and key not in seen:
        seen.add(key)                                   # structural partition only (full 24 high); niches/grime/bones are decor
        cols.append(box(lo, hi, "wall"))
    elif base == "Lancet" and n == "Lancet":            # sanctum south arch: 12-wide opening x 2-14, arch closes above ~z 15
        y0, y1 = lo[1], hi[1]
        cols += [box([lo[0], y0, 0], [lo[0] + 2, y1, 24], "jamb"), box([hi[0] - 2, y0, 0], [hi[0], y1, 24], "jamb"),
                 box([lo[0] + 2, y0, 15], [hi[0] - 2, y1, 24], "lintel")]
    elif base in ("HighPier", "Cresset", "Dais"):
        cols.append(box(lo, hi, "prop"))
    elif n in ("Saint", "Saint.001", "Saint.002"):      # plinth, robe, upper body; candles/sleeves are decor
        cols.append(box(lo, hi, "prop"))
# the stair (Flight): 20 treads, 0.6 rise / 0.8 run, from z 12 at y -16 down to z 0 at y 0, between the walls x 1.84-14.16
for i in range(20):
    top = 12.0 - 0.6 * i
    cols.append(box([1.84, -16.0 + 0.8 * i, -1.0], [14.16, -16.0 + 0.8 * (i + 1), top], "stair"))
# lights: Cycles watts -> Roblox range/brightness (retuned, not copied)
lights = []
for o in bpy.data.objects:
    if o.type != "LIGHT": continue
    W = o.data.energy; p = o.matrix_world.translation
    L = dict(name=o.name, type="SpotLight" if o.data.type == "SPOT" else "PointLight", pos=R(p),
             color=[round(c * 255) for c in o.data.color], range=round(min(60.0, 1.6 * W ** 0.4), 1),
             brightness=round(min(3.0, 0.12 * W ** 0.35), 2), shadows=W >= 900,
             kind="warm practical" if o.data.color[0] > 0.9 else "cool fill / moon")
    if o.data.type == "SPOT":
        d = o.matrix_world.to_3x3() @ Vector((0, 0, -1))
        L["direction"] = R(d); L["angle_deg"] = round(math.degrees(o.data.spot_size) / 2, 1)
    lights.append(L)
doorways = []
def probe(name, cx, cy, z0, along):                      # Blender centre of the port, floor height, crossing axis
    if along == "y": lo, hi = [cx - 2, cy - 3, z0 + 0.1], [cx + 2, cy + 3, z0 + 7.1]
    else: lo, hi = [cx - 3, cy - 2, z0 + 0.1], [cx + 3, cy + 2, z0 + 7.1]
    r0, r1 = R(lo), R(hi)
    doorways.append(dict(name=name, probe_min=[min(r0[k], r1[k]) for k in range(3)], probe_max=[max(r0[k], r1[k]) for k in range(3)]))
probe("Entrance (top of the stair, open port)", 8, -15.5, 12.0, "y")
for i in range(20):                                     # headroom over every tread: 4 wide, one tread deep, 7 tall
    lo, hi = [6, -16 + 0.8 * i + 0.02, 12.0 - 0.6 * i + 0.1], [10, -16 + 0.8 * (i + 1) - 0.02, 12.0 - 0.6 * i + 7.1]
    r0, r1 = R(lo), R(hi)
    doorways.append(dict(name=f"Stair headroom, tread {i + 1}/20", probe_min=[min(r0[k], r1[k]) for k in range(3)], probe_max=[max(r0[k], r1[k]) for k in range(3)]))
lo, hi = [6, 0.0, 0.1], [10, 6.0, 7.1]; r0, r1 = R(lo), R(hi)
doorways.append(dict(name="Stair foot (flat floor north of the last tread)", probe_min=[min(r0[k], r1[k]) for k in range(3)], probe_max=[max(r0[k], r1[k]) for k in range(3)]))
for nm, y in (("Straight -> Moonwell", 16), ("Moonwell -> Tee", 32), ("Tee -> Straight", 48),
              ("Straight -> Moonwell 2", 64), ("Moonwell 2 -> Straight", 80)):
    probe(nm, 8, y, 0.0, "y")
probe("Tee -> Shrine (east)", 16, 40, 0.0, "x")
probe("Sanctum lancet arch", 8, 96.9, 0.0, "y")
h = dict(
  asset="The Sunken Crypt, pass 3 (assembled sample layout: Descent, 3 Straight, 2 Moonwell, Tee, Shrine, Sanctum)",
  frame=("Roblox-local frame of the crypt. Origin = the SW floor corner of the first corridor cell, at corridor floor "
         "level (= Blender world origin of SunkenCrypt.blend). Axes: +X east, +Y up, +Z south; Roblox (x,y,z) = Blender (x, z, -y). "
         "NOT raw Blender coordinates. The crypt runs north = -Z. World = Origin * CFrame.Angles(0, yaw, 0) * localPos."),
  fit=("Every GLB's min/max below is in this same frame. After inserting a GLB, fit it with fit_glb.luau so its "
       "bounding box lands exactly on min/max (relative to the origin); then everything here lines up with no extra offset. "
       "The crypt is underground: floor at local y 0, the stair top (entrance) at y 12, the Sanctum vault reaches y 41.2."),
  entrance=dict(pos=R((8.0, -16.0, 12.0)), facing=R((0, 1, 0)), size_studs=[12.3, 24],
                note="Open port at the top of the stair, 12.3 wide between the walls. Connect a tunnel/hatch from the surface here, "
                     "walking -Z into the crypt. Nothing seals it: add 'entrance_seal' as a collider only if nothing is built there yet."),
  entrance_seal=box([1.84, -16.6, 12.0], [14.16, -16.0, 36.0], "optional seal"),
  spawn=dict(pos=R((8.0, 3.0, 0.0)), facing=R((0, 1, 0)),
             note="SpawnLocation top at this point: flat floor at the foot of the stair, facing -Z (north) down the first gallery. "
                  "The stair and entrance are right behind the player."),
  glbs=[{k: f[k] for k in ("file", "min", "max", "mb", "tris", "max_mesh_tris", "meshes")} for f in glbs["files"]],
  materials_note=("Textures ride inside each GLB (Ravencrest atlas Color/Normal/Roughness+Metal at 1024 JPEG). After import: "
                  "MeshParts ending __Flame: Neon, Transparency 0.3, CastShadow off (or swap for a Fire/ParticleEmitter); "
                  "__Smoke: Transparency 0.6, CastShadow off; __Taper / __Grime: SurfaceAppearance AlphaMode Transparency, CastShadow off; "
                  "__Coal: Neon, colour (255,110,40). All visual MeshParts: CanCollide off, CollisionFidelity Box, Anchored."),
  colliders_note=("Invisible, anchored, CanCollide boxes (Transparency 1). pos = centre, yaw_deg about +Y. Walls are the solid side "
                  "walls of each cell; every cell-to-cell port, the Sanctum arch and the entrance are left open (no whole-wall slab "
                  "across any opening). The stair is 20 step boxes (0.6 rise). Roots, rubble, bones, chains, candles and grime "
                  "cards have no collision. The 1.2-stud rubble mound under each Moonwell breach is walk-through."),
  colliders=cols, lights_note=("Retuned for Studio from the Cycles watts (range = 1.6 W^0.4, brightness = 0.12 W^0.35, capped). "
                               "SpotLights: put the light in an invisible part at pos looking along direction, Face = Front, Angle = 2*angle_deg. "
                               "shadows=true only for the big sources; the 16 x 64 W ring candles can be merged into the 4 x 430 W ones if the light budget bites."),
  lights=lights, doorways=doorways)
json.dump(h, open(OUT, "w"), indent=1)
print("[cols]", len(cols), "colliders", len(lights), "lights", len(doorways), "doorways")
