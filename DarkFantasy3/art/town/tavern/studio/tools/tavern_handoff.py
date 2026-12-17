import json, sys
src, glbinfo, out = sys.argv[1:4]
d = json.load(open(src)); g = json.load(open(glbinfo))
T, LY, G, ROOM_Y = 3.5, 52.0, 16.0, 13.5
rw = (64.0 - 2 * T) / 4
doorways = [dict(name="FrontDoor (north wall, x 28-36)", probe_min=[30.0, 0.1, -LY - 2], probe_max=[34.0, 7.1, -(LY - T) + 2])]
for i in range(4):
    x0 = T + rw * i + 1.2
    doorways.append(dict(name=f"InnDoor{i+1} (upper partition)", probe_min=[x0, G + 0.1, -ROOM_Y - 2.4], probe_max=[x0 + 4.0, G + 7.1, -ROOM_Y + 2.4]))
doorways.append(dict(name="Stair foot (hall floor, approach from the north)", probe_min=[55.3, 0.1, -48.4], probe_max=[59.3, 7.1, -44.0]))
doorways.append(dict(name="Stair top (onto the gallery)", probe_min=[55.3, G + 0.1, -21.0], probe_max=[59.3, G + 7.1, -17.0]))
h = dict(
  asset="The Gilded Raven (fixed: clear stair foot, 4 bigger inn rooms, swing doors)",
  frame=("Roblox-local frame of the tavern. Origin = SW outside corner of the footprint at hall-floor level "
         "(= Blender world origin of build_tavern.py). Axes: +X east, +Y up, +Z south; Roblox (x,y,z) = Blender (x, z, -y). "
         "NOT raw Blender coordinates. The front door faces -Z. World = Origin * CFrame.Angles(0, yaw, 0) * localPos."),
  fit=("Every GLB's min/max below is in this same frame. After inserting a GLB, fit it with fit_glb.luau so its "
       "bounding box lands exactly on min/max (relative to the origin). Then every collider, light, door hinge "
       "and doorway here lines up with no extra offset. Previous placement: origin (8, 7, 152), yaw 0."),
  glbs=[dict(file=f["file"], min=[round(v, 3) for v in f["min"]], max=[round(v, 3) for v in f["max"]], mb=f["mb"], meshes=f["meshes"]) for f in g["files"]],
  doors=d["doors"], doors_note=d["doors_note"] + " Door GLBs: door_<Name>_00.glb, modelled closed, same frame.",
  colliders_note="Invisible, anchored, CanCollide boxes (Transparency 1). pos = centre, yaw_deg about +Y. Walls are cut around every opening; there is no whole-wall slab. Visual MeshParts: CanCollide off.",
  colliders=d["colliders"], lights_note="PointLights. brightness/range already tuned for Roblox; kind 'win'/'spill' are window glows and outside spill.",
  lights=d["lights"], doorways=doorways)
json.dump(h, open(out, "w"), indent=1)
