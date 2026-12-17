"""Dark Fantasy 3 loot drops (plan item 6): what a crypt kill leaves on the floor.

  GoldPile  a small heap of worn coins: a loose spill, two leaning stacks and a coin on edge (one mesh, "Coins")
  Satchel   a leather satchel: Body, Flap, Band (the tier-coloured strap LootService recolours), Buckle, Handle

Geometry only: in Studio each mesh is a MeshPart with a built-in Material (Metal / Leather) and a Color, set by
LootService from LootConfig (no textures to upload). Front = -Y (Studio -Z after the glTF export), Z up,
1 Blender unit = 1 stud. Origins at each model's bounding-box centre, so LootService places the centre.

Run (headless, from this folder):
  blender -b --factory-startup --python-exit-code 1 -P build_loot.py -- [render]
Writes GoldPile.glb, Satchel.glb, loot.json (tris + sizes) and, with "render", renders/loot_preview.png.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(6)

COIN_R, COIN_T, COIN_SEG = 0.2, 0.05, 16


def reset():
	bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh_object(name, bm, color):
	me = bpy.data.meshes.new(name)
	bm.to_mesh(me)
	bm.free()
	ob = bpy.data.objects.new(name, me)
	bpy.context.scene.collection.objects.link(ob)
	mat = bpy.data.materials.new(name)
	bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
	bsdf.inputs["Base Color"].default_value = (*[c / 255 for c in color], 1)
	bsdf.inputs["Roughness"].default_value = 0.55
	mat.diffuse_color = (*[c / 255 for c in color], 1)  # the preview render (Workbench) reads this
	me.materials.append(mat)
	for poly in me.polygons:
		poly.use_smooth = False
	return ob


def coin(bm, center, normal):
	"""A coin with a raised rim: a short cylinder whose faces are inset and pushed in."""
	z = Vector((0, 0, 1))
	rot = z.rotation_difference(normal.normalized()).to_matrix().to_4x4()
	geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=COIN_SEG, radius1=COIN_R, radius2=COIN_R, depth=COIN_T,
		matrix=Matrix.Translation(center) @ rot)
	verts = geom["verts"]
	caps = [f for f in {f for v in verts for f in v.link_faces} if len(f.verts) == COIN_SEG]
	for cap in caps:
		inset = bmesh.ops.inset_region(bm, faces=[cap], thickness=0.035, depth=-0.008)
		del inset


def gold_pile():
	bm = bmesh.new()
	spill = [(-0.25, -0.1), (0.05, -0.28), (0.3, 0.05), (-0.05, 0.22), (0.22, -0.3), (-0.38, 0.2), (0.4, 0.3)]
	for k, (x, y) in enumerate(spill):  # lying flat, a little tilted, overlapping like a real spill
		h = COIN_T / 2 + (0.03 * (k % 3))
		n = Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 1))
		coin(bm, Vector((x, y, h)), n)
	for base, count, lean in (((0.05, 0.0), 5, 0.12), ((-0.3, -0.22), 3, -0.08)):  # two stacks
		p = Vector((base[0], base[1], 0.07))
		for k in range(count):
			p = p + Vector((rng.uniform(-0.03, 0.03) + lean * 0.05, rng.uniform(-0.03, 0.03), COIN_T))
			coin(bm, p.copy(), Vector((lean, rng.uniform(-0.05, 0.05), 1)))
	coin(bm, Vector((0.45, -0.12, COIN_R + 0.005)), Vector((math.cos(0.6), math.sin(0.6), 0.15)))  # on edge
	bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
	return [mesh_object("Coins", bm, (232, 176, 58))]


def rounded_box(size, bevel, segments=3):
	bm = bmesh.new()
	bmesh.ops.create_cube(bm, size=1.0)
	bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
	bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segments, profile=0.5, affect="EDGES")
	return bm


def merge(*parts):
	"""One bmesh from several (each freed)."""
	out = bmesh.new()
	for part in parts:
		tmp = bpy.data.meshes.new("tmp")
		part.to_mesh(tmp)
		part.free()
		out.from_mesh(tmp)
		bpy.data.meshes.remove(tmp)
	return out


def satchel():
	W, D, H = 1.1, 0.48, 0.74  # body (x wide, y deep, z tall), bottom at z = 0
	obs = []
	body = rounded_box((W, D, H), 0.17, 4)
	bmesh.ops.translate(body, vec=Vector((0, 0, H / 2)), verts=body.verts)
	for v in body.verts:  # bag bulges a little at mid-height and sags at the top corners
		bulge = 1 + 0.12 * math.sin(math.pi * v.co.z / H)
		v.co.x *= bulge * (1 - 0.1 * v.co.z / H)  # tapers a little to the top
		v.co.y *= bulge
		if v.co.z > H * 0.85:
			v.co.z -= 0.04 * (abs(v.co.x) / (W / 2)) ** 2
	obs.append(mesh_object("Body", body, (96, 64, 44)))

	# the flap: a slab over the top and one down the front to half the height, its lower edge a rounded tongue
	top = rounded_box((W * 0.98, D + 0.04, 0.05), 0.02, 2)
	bmesh.ops.translate(top, vec=Vector((0, 0, H + 0.005)), verts=top.verts)
	front = rounded_box((W * 0.98, 0.05, H * 0.5), 0.02, 2)
	bmesh.ops.translate(front, vec=Vector((0, -(D / 2 + 0.06), H - H * 0.25 + 0.02)), verts=front.verts)
	for v in front.verts:  # rounded lower edge of the flap (a tongue shape)
		if v.co.z < H * 0.6:
			v.co.z += 0.08 * (abs(v.co.x) / (W / 2)) ** 3
	obs.append(mesh_object("Flap", merge(top, front), (78, 52, 36)))

	# the band: a strap round the body (over the flap, under, up the back), tier-coloured in game
	band = rounded_box((0.16, D + 0.2, H + 0.1), 0.03, 2)
	bmesh.ops.translate(band, vec=Vector((0.28, -0.01, H / 2 + 0.03)), verts=band.verts)
	obs.append(mesh_object("Band", band, (214, 214, 220)))

	# the buckle: a square iron frame on the band, on the front of the flap
	y = -(D / 2 + 0.1)
	pieces = []
	for (sx, sz, ox, oz) in ((0.2, 0.035, 0, 0.09), (0.2, 0.035, 0, -0.09), (0.035, 0.2, 0.0825, 0), (0.035, 0.2, -0.0825, 0)):
		piece = rounded_box((sx, 0.04, sz), 0.008, 1)
		bmesh.ops.translate(piece, vec=Vector((0.28 + ox, y, H * 0.52 + oz)), verts=piece.verts)
		pieces.append(piece)
	obs.append(mesh_object("Buckle", merge(*pieces), (120, 118, 112)))

	# the handle: a half ring of rolled leather on top
	handle = bmesh.new()
	ring_r, tube_r, seg, tseg = 0.26, 0.04, 14, 8
	verts = []
	for i in range(seg + 1):
		a = math.pi * i / seg
		c = Vector((math.cos(a) * ring_r, 0, H + 0.03 + math.sin(a) * ring_r * 0.8))
		tangent = Vector((-math.sin(a), 0, math.cos(a) * 0.8)).normalized()
		side = Vector((0, 1, 0))
		up = tangent.cross(side).normalized()
		row = []
		for j in range(tseg):
			b = math.tau * j / tseg
			row.append(handle.verts.new(c + (side * math.cos(b) + up * math.sin(b)) * tube_r))
		verts.append(row)
	for i in range(seg):
		for j in range(tseg):
			handle.faces.new((verts[i][j], verts[i][(j + 1) % tseg], verts[i + 1][(j + 1) % tseg], verts[i + 1][j]))
	for row in (verts[0], verts[-1]):
		handle.faces.new(row if row is verts[0] else list(reversed(row)))
	bmesh.ops.recalc_face_normals(handle, faces=handle.faces)
	obs.append(mesh_object("Handle", handle, (78, 52, 36)))
	return obs


def centre(objs):
	lo = Vector((1e9,) * 3)
	hi = Vector((-1e9,) * 3)
	for ob in objs:
		for v in ob.data.vertices:
			lo = Vector(map(min, lo, v.co))
			hi = Vector(map(max, hi, v.co))
	mid = (lo + hi) / 2
	for ob in objs:
		ob.data.transform(Matrix.Translation(-mid))
	return hi - lo


def tris(objs):
	return sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in objs)


def export(name, objs):
	bpy.ops.object.select_all(action="DESELECT")
	for ob in objs:
		ob.select_set(True)
	path = os.path.join(HERE, name + ".glb")
	bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format="GLB", export_apply=True,
		export_yup=True, export_materials="EXPORT")
	return path


def render(groups):
	scene = bpy.context.scene
	scene.render.engine = "BLENDER_WORKBENCH"
	scene.display.shading.light = "STUDIO"
	scene.display.shading.color_type = "MATERIAL"
	scene.display.shading.show_cavity = True
	scene.display.shading.show_shadows = True
	scene.render.resolution_x, scene.render.resolution_y = 1200, 600
	for i, objs in enumerate(groups):
		for ob in objs:
			ob.location = Vector(((i - 0.5) * 1.8, 0, 0))
	cam_data = bpy.data.cameras.new("Cam")
	cam_data.lens = 50
	cam = bpy.data.objects.new("Cam", cam_data)
	scene.collection.objects.link(cam)
	cam.location = Vector((0.9, -4.2, 2.2))
	cam.rotation_euler = (math.radians(65), 0, math.radians(12))
	scene.camera = cam
	world = bpy.data.worlds.new("W")
	scene.world = world
	os.makedirs(os.path.join(HERE, "renders"), exist_ok=True)
	scene.render.filepath = os.path.join(HERE, "renders", "loot_preview.png")
	bpy.ops.render.render(write_still=True)
	for objs in groups:
		for ob in objs:
			ob.location = Vector((0, 0, 0))


def main():
	args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
	reset()
	report = {}
	groups = []
	for name, build in (("GoldPile", gold_pile), ("Satchel", satchel)):
		for ob in list(bpy.data.objects):
			ob.hide_set(False)
		objs = build()
		size = centre(objs)
		groups.append(objs)
		report[name] = {"tris": tris(objs), "size": [round(s, 3) for s in size],
			"meshes": {ob.name: tris([ob]) for ob in objs}}
	for name, objs in zip(("GoldPile", "Satchel"), groups):
		export(name, objs)
	with open(os.path.join(HERE, "loot.json"), "w") as f:
		json.dump(report, f, indent=1)
	print("LOOT", json.dumps(report))
	if "render" in args:
		render(groups)


main()
