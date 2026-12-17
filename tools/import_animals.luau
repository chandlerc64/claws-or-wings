--[[
	Imports Forge's creature mesh dumps (art/animals/<Name>: <Name>_mesh.json with triUVs, <Name>_Color.png and
	<Name>_Roughness.png) into ServerStorage.Animals.<Name>: every part a MeshPart with a matte SurfaceAppearance.
	Run in Studio EDIT mode. Upload both maps first (Studio's upload_image), serve the dumps on localhost, then:
		local import = loadstring(source)()
		import("Mouse", "http://127.0.0.1:35687/Mouse_mesh.json", "rbxassetid://<colour>", "rbxassetid://<roughness>")
	Re-running for a name replaces that model (this is how a repaint goes in).

	Dump space is +Y forward, +X = the side Forge calls left, +Z up. It maps to Roblox as (-x, z, -y):
	front = -Z, up = +Y and the L parts land on the animal's left. That map mirrors, so winding is
	re-derived from each part's signed volume, and the UVs follow their corners. UVs are v-up: 1 - v.
]]
local AssetService = game:GetService("AssetService")
local HttpService = game:GetService("HttpService")
local ServerStorage = game:GetService("ServerStorage")

local PLACE_ID = 134644699150330
local ATTEMPTS = 6
local SMOOTH_COS = math.cos(math.rad(50)) -- faces closer than this share a smoothed normal

local function convert(t, i)
	return Vector3.new(-t[i], t[i + 2], -t[i + 1])
end

local function buildMesh(part)
	local points = {}
	local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
	for i = 1, #part.verts, 3 do
		local p = convert(part.verts, i)
		table.insert(points, p)
		lo, hi = lo:Min(p), hi:Max(p)
	end
	local center = (lo + hi) / 2
	local faces, volume = {}, 0
	for i = 1, #part.tris, 3 do
		local f = { part.tris[i] + 1, part.tris[i + 1] + 1, part.tris[i + 2] + 1, tri = (i + 2) / 3, corner = { 1, 2, 3 } }
		local a, b, c = points[f[1]] - center, points[f[2]] - center, points[f[3]] - center
		volume += a:Dot(b:Cross(c))
		table.insert(faces, f)
	end
	local atVertex = {}
	for _, f in faces do
		if volume < 0 then
			f[2], f[3] = f[3], f[2]
			f.corner = { 1, 3, 2 }
		end
		f.area = (points[f[2]] - points[f[1]]):Cross(points[f[3]] - points[f[1]])
		if f.area.Magnitude > 1e-9 then
			for k = 1, 3 do
				atVertex[f[k]] = atVertex[f[k]] or {}
				table.insert(atVertex[f[k]], f)
			end
		end
	end
	local em = AssetService:CreateEditableMesh()
	local ids = {}
	for i, p in points do
		ids[i] = em:AddVertex(p - center)
	end
	for _, f in faces do
		if f.area.Magnitude > 1e-9 then
			local face = em:AddTriangle(ids[f[1]], ids[f[2]], ids[f[3]])
			local normals, uvs = {}, {}
			for k = 1, 3 do
				local sum = Vector3.zero
				for _, g in atVertex[f[k]] do
					if g.area.Unit:Dot(f.area.Unit) > SMOOTH_COS then
						sum += g.area
					end
				end
				normals[k] = em:AddNormal(sum.Unit)
				local j = (f.tri - 1) * 6 + (f.corner[k] - 1) * 2
				uvs[k] = em:AddUV(Vector2.new(part.triUVs[j + 1], 1 - part.triUVs[j + 2]))
			end
			em:SetFaceNormals(face, normals)
			em:SetFaceUVs(face, uvs)
		end
	end
	return em, center, hi - lo
end

local function upload(em, name)
	local result
	for attempt = 1, ATTEMPTS do
		local ok, r, id = pcall(AssetService.CreateAssetAsync, AssetService, em, Enum.AssetType.Mesh, {
			Name = name,
			Description = "Claws or Wings animal part",
		})
		if ok and r == Enum.CreateAssetResult.Success then
			return id
		end
		result = `{r} {id}`
		task.wait(4 * attempt)
	end
	error(`upload {name}: {result}`)
end

return function(name: string, url: string, colorMap: string, roughnessMap: string)
	assert(game.PlaceId == PLACE_ID, "WRONG PLACE")
	local data = HttpService:JSONDecode(HttpService:GetAsync(url))
	assert(data.name == name, `dump is {data.name}, expected {name}`)

	local model = Instance.new("Model")
	model.Name = name
	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = Vector3.new(0.2, 0.2, 0.2)
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide, root.CanQuery, root.CanTouch = false, false, false
	root.Parent = model
	model.PrimaryPart = root

	local built = {}
	local pending = table.clone(data.parts)
	while #pending > 0 do
		local part = table.remove(pending, 1)
		local parentName = if type(part.parent) == "string" then part.parent else nil
		if parentName and not built[parentName] then
			table.insert(pending, part)
			continue
		end
		local em, center, size = buildMesh(part)
		local id = upload(em, `{name}_{part.name}`)
		em:Destroy()
		local mesh = AssetService:CreateMeshPartAsync(Content.fromAssetId(id), {
			CollisionFidelity = Enum.CollisionFidelity.Box,
		})
		assert((mesh.Size - size).Magnitude < 0.02, `{name}.{part.name}: size {mesh.Size} expected {size}`)
		mesh.Name = part.name
		mesh.Color = Color3.new(1, 1, 1)
		mesh.Material = Enum.Material.SmoothPlastic
		mesh.CanCollide, mesh.Massless = false, true
		mesh.CFrame = CFrame.new(center)
		mesh:SetAttribute("MeshAssetId", id)
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = colorMap
		look.RoughnessMap = roughnessMap
		look.Parent = mesh
		mesh.Parent = model

		local parent = if parentName then built[parentName] else root
		local pivot = CFrame.new(convert(part.pivot, 1))
		local joint = Instance.new("Motor6D")
		joint.Name = part.name
		joint.Part0, joint.Part1 = parent, mesh
		joint.C0 = parent.CFrame:ToObjectSpace(pivot)
		joint.C1 = mesh.CFrame:ToObjectSpace(pivot)
		joint.Parent = parent
		built[part.name] = mesh
	end

	local folder = ServerStorage:FindFirstChild("Animals") or Instance.new("Folder")
	folder.Name, folder.Parent = "Animals", ServerStorage
	local old = folder:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	model.Parent = folder
	return model
end
