# Building json (build_village.py) + glbinfo (fbx_to_glb.py) -> <Name>_studio.json for Atlas's import.
#   py handoff.py <village/Name/Name.json> <studio/name.json glbinfo> <out_studio.json>
import json, sys
src, glbinfo, out = sys.argv[1:4]
d = json.load(open(src)); g = json.load(open(glbinfo))
P = d["placement"]
h = dict(
    asset=f"Hollowmere village: {d['building']}",
    frame=(d["frame"] + " NOT raw Blender coordinates: Roblox (x,y,z) = Blender (x, z, -y)."),
    placement=dict(origin=P["origin"], yaw_deg=P["yaw_deg"], world_aabb_xz=P["world_aabb"], faces=P["faces"],
                   note=("World CFrame = CFrame.new(origin) * CFrame.Angles(0, math.rad(yaw_deg), 0). origin.y = local floor "
                         "level (top of the terrain plus a step); the stone footing reaches footing_depth below it to meet "
                         f"the ground (ground y {P['ground']['min']}..{P['ground']['max']}, footing {P['footing_depth']}).")),
    fit=("Every GLB's min/max below is in the building's local frame. Fit each inserted GLB with fit_glb.luau so its "
         "bbox lands on min/max relative to the placement CFrame; colliders, lights, door hinges and doorways then line up."),
    glbs=[dict(file=f["file"], min=[round(v, 3) for v in f["min"]], max=[round(v, 3) for v in f["max"]], mb=f["mb"],
               meshes=f["meshes"]) for f in g["files"]],
    tris=d["tris_total"], footprint_studs=d["footprint_studs"], info=d["info"],
    doors=d["doors"], doors_note=d["doors_note"] + (" Door GLBs: door_<Door>_00.glb, modelled closed, same frame." if d["doors"] else ""),
    colliders_note=("Invisible, anchored, CanCollide boxes (Transparency 1). pos = centre, yaw_deg about +Y, local frame. "
                    "Visual MeshParts: CanCollide off. Entries with a 'name' and can_collide false are not walls: PortalTrigger "
                    "(the portal volume) and GateArrival (the arrival pad) - Transparency 1, CanCollide off, Anchored."),
    colliders=d["colliders"],
    lights_note="PointLights, local frame. brightness/range already scaled for Roblox; 'win'/'spill' = window glow and outside spill.",
    lights=d["lights"], doorways=d["doorways"],
    materials_note="Non-metal materials have the metalness (B) channel zeroed in the GLB (glb_zero_metal.py), Iron/Gold stay metal.")
json.dump(h, open(out, "w"), indent=1)
print(f"[handoff] {out}: {len(h['glbs'])} glbs, {len(h['colliders'])} colliders, {len(h['lights'])} lights, "
      f"{len(h['doors'])} doors, {len(h['doorways'])} doorways")
