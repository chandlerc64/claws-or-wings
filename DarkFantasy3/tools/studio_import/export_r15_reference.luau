--[[
	export_r15_reference.luau - writes the locked R15 body (AvatarConfig.Body / Scales) to disk as the armour base:
	  art/armor/r15/reference/r15_model.json   parts (Size, MeshSize, MeshId, CFrame relative to HumanoidRootPart),
	                                           joints (AnimationConstraint or Motor6D: Part0, Part1, C0, C1), every
	                                           attachment, the scales
	  art/armor/r15/reference/parts/<Part>.obj each body part's mesh at TRUE size, in the part's own space
	  art/armor/r15/reference/r15_body_rest.obj every part in HumanoidRootPart space (rest pose), one object per part

	Run in EDIT mode through robloxstudio execute_luau (it reaches localhost; tools/sync.js must be serving):
		local Http = game:GetService("HttpService")
		return loadstring(Http:GetAsync("http://localhost:34990/studio_import/export_r15_reference.luau?" .. tick()))()(34991)
	sync.js writes into DarkFantasy3/assets/r15_reference/; move that folder to art/armor/r15/reference/.

	Units: studs, Roblox axes (+Y up, -Z forward). Blender: import OBJ with Forward -Z / Up Y (the default OBJ
	importer settings), scale 1 = 1 stud; see the README beside the export.

	Rest pose = every joint at its C0/C1 with no animation Transform: part1 = part0 * C0 * C1:Inverse(), walked from
	HumanoidRootPart. Mesh vertices come from AssetService:CreateEditableMeshAsync, centred on the mesh's bounding box
	and scaled by Size / MeshSize - the same mapping a MeshPart uses to draw it.
]]
local AssetService = game:GetService("AssetService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local function cf(c: CFrame)
	return { c:GetComponents() }
end

local function v3(v: Vector3)
	return { v.X, v.Y, v.Z }
end

local function fmt(n: number): string
	return string.format("%.6f", n)
end

return function(port: number)
	local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)
	local description = Instance.new("HumanoidDescription")
	for field, value in AvatarConfig.Body do
		description[field] = value
	end
	for field, value in AvatarConfig.Scales do
		description[field] = value
	end
	local model = Players:CreateHumanoidModelFromDescription(description, AvatarConfig.RigType)
	description:Destroy()
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart

	local function post(path: string, body: string)
		HttpService:PostAsync(`http://localhost:{port}/assets/r15_reference/{path}`, body, Enum.HttpContentType.TextPlain)
	end

	-- Rest pose relative to the root, walked through the joints. Characters built from a HumanoidDescription now use
	-- AnimationConstraints (Roblox's avatar joint upgrade: Attachment0 on the parent part, Attachment1 on the child);
	-- older rigs use Motor6D (Part0/Part1 with C0/C1). Both reduce to part1 = part0 * C0 * C1:Inverse().
	local rest: { [BasePart]: CFrame } = { [root] = CFrame.identity }
	local joints = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") and d.Part0 and d.Part1 then
			table.insert(joints, { Name = d.Name, Class = "Motor6D", Part0 = d.Part0, Part1 = d.Part1, C0 = d.C0, C1 = d.C1 })
		elseif d:IsA("AnimationConstraint") and d.Attachment0 and d.Attachment1 then
			local a0, a1 = d.Attachment0, d.Attachment1
			table.insert(joints, {
				Name = d.Name,
				Class = "AnimationConstraint",
				Part0 = a0.Parent :: BasePart,
				Part1 = a1.Parent :: BasePart,
				C0 = a0.CFrame,
				C1 = a1.CFrame,
				Attachment0 = a0.Name,
				Attachment1 = a1.Name,
			})
		end
	end
	local progressed = true
	while progressed do
		progressed = false
		for _, j in joints do
			if rest[j.Part0] and not rest[j.Part1] then
				rest[j.Part1] = rest[j.Part0] * j.C0 * j.C1:Inverse()
				progressed = true
			end
		end
	end

	local data = {
		Source = "DF3 AvatarConfig (locked R15 body)",
		Body = AvatarConfig.Body,
		Scales = AvatarConfig.Scales,
		HipHeight = humanoid.HipHeight,
		Units = "studs; Roblox axes +Y up, -Z forward; CFrame = 12 components (x y z R00 R01 R02 R10 R11 R12 R20 R21 R22)",
		Parts = {},
		Joints = {},
		Attachments = {},
	}

	local whole = { "# DF3 locked R15 body, rest pose, HumanoidRootPart space, studs" }
	local offset = 0
	local partList = {}
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") then
			table.insert(partList, part)
		end
	end
	table.sort(partList, function(a, b)
		return a.Name < b.Name
	end)

	for _, part in partList do
		local entry = {
			Name = part.Name,
			ClassName = part.ClassName,
			Size = v3(part.Size),
			CFrame = cf(rest[part] or CFrame.identity),
		}
		if part:IsA("MeshPart") then
			entry.MeshId = part.MeshId
			entry.TextureID = part.TextureID
			entry.MeshSize = v3(part.MeshSize)
			local ok, mesh = pcall(function()
				return AssetService:CreateEditableMeshAsync(Content.fromUri(part.MeshId))
			end)
			if ok and mesh then
				local ids = mesh:GetVertices()
				local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
				local pos = {}
				for _, id in ids do
					local p = mesh:GetPosition(id)
					pos[id] = p
					lo, hi = lo:Min(p), hi:Max(p)
				end
				local centre = (lo + hi) / 2
				local scale = part.Size / (hi - lo)
				local index = {}
				local lines = { `# {part.Name} - true size, part space (studs). MeshId {part.MeshId}` , `o {part.Name}` }
				local wlines = { `o {part.Name}` }
				local restCf = rest[part] or CFrame.identity
				for i, id in ids do
					index[id] = i
					local p = (pos[id] - centre) * scale
					local w = restCf * p
					table.insert(lines, `v {fmt(p.X)} {fmt(p.Y)} {fmt(p.Z)}`)
					table.insert(wlines, `v {fmt(w.X)} {fmt(w.Y)} {fmt(w.Z)}`)
				end
				local faces = mesh:GetFaces()
				for _, f in faces do
					local v = mesh:GetFaceVertices(f)
					local a, b, c = index[v[1]], index[v[2]], index[v[3]]
					table.insert(lines, `f {a} {b} {c}`)
					table.insert(wlines, `f {a + offset} {b + offset} {c + offset}`)
				end
				offset += #ids
				post(`parts/{part.Name}.obj`, table.concat(lines, "\n") .. "\n")
				table.insert(whole, table.concat(wlines, "\n"))
				entry.Vertices, entry.Faces = #ids, #faces
				entry.MeshBoundsMin, entry.MeshBoundsMax = v3(lo), v3(hi)
				mesh:Destroy()
			else
				-- Restricted meshes (the dynamic head: "no permission to load asset") export as their exact bounding
				-- box, so the size and placement are still true; the attachments in the JSON give hat/hair/face spots.
				entry.MeshError = tostring(mesh)
				entry.ExportedAs = "bounding box"
				local h = part.Size / 2
				local restCf = rest[part] or CFrame.identity
				local corners = {}
				for _, sx in { -1, 1 } do
					for _, sy in { -1, 1 } do
						for _, sz in { -1, 1 } do
							table.insert(corners, Vector3.new(sx * h.X, sy * h.Y, sz * h.Z))
						end
					end
				end
				local quads = { { 1, 2, 4, 3 }, { 5, 7, 8, 6 }, { 1, 5, 6, 2 }, { 3, 4, 8, 7 }, { 1, 3, 7, 5 }, { 2, 6, 8, 4 } }
				local lines = { `# {part.Name} - BOUNDING BOX ONLY (mesh {part.MeshId} is not loadable), part space`, `o {part.Name}_box` }
				local wlines = { `o {part.Name}_box` }
				for _, c in corners do
					local w = restCf * c
					table.insert(lines, `v {fmt(c.X)} {fmt(c.Y)} {fmt(c.Z)}`)
					table.insert(wlines, `v {fmt(w.X)} {fmt(w.Y)} {fmt(w.Z)}`)
				end
				for _, q in quads do
					table.insert(lines, `f {q[1]} {q[2]} {q[3]} {q[4]}`)
					table.insert(wlines, `f {q[1] + offset} {q[2] + offset} {q[3] + offset} {q[4] + offset}`)
				end
				offset += 8
				post(`parts/{part.Name}_box.obj`, table.concat(lines, "\n") .. "\n")
				table.insert(whole, table.concat(wlines, "\n"))
			end
		end
		table.insert(data.Parts, entry)
		for _, a in part:GetChildren() do
			if a:IsA("Attachment") then
				table.insert(data.Attachments, { Name = a.Name, Part = part.Name, CFrame = cf(a.CFrame) })
			end
		end
	end

	for _, j in joints do
		table.insert(data.Joints, {
			Name = j.Name,
			Class = j.Class,
			Part0 = j.Part0.Name,
			Part1 = j.Part1.Name,
			C0 = cf(j.C0),
			C1 = cf(j.C1),
			Attachment0 = j.Attachment0,
			Attachment1 = j.Attachment1,
		})
	end
	table.sort(data.Joints, function(a, b)
		return a.Name < b.Name
	end)
	table.sort(data.Attachments, function(a, b)
		return a.Part .. a.Name < b.Part .. b.Name
	end)

	post("r15_model.json", HttpService:JSONEncode(data))
	post("r15_body_rest.obj", table.concat(whole, "\n") .. "\n")
	model:Destroy()
	return `{#data.Parts} parts, {#data.Joints} joints, {#data.Attachments} attachments, {offset} vertices`
end
