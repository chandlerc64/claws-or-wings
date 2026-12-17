--[[
	build_armour_r15.luau - class armour on the locked R15 body into ServerStorage.ClassArmour/<Set> (execute_luau, Edit).
	Prepend `local DATA = <outfit_data_r15.luau table>` (python -I tools/studio_import/outfit_data.py --r15 <Set>),
	dropping its `return`. Same rules as build_outfits.luau: per piece LoadAsset -> the one MeshPart, half-turn check
	(theta) against the file's bbox centre c, Offset = Ry(-theta) * imported CFrame, posErr / sizeErr reported.
	Each piece: attributes Part / Offset / AssetId, Massless, no collide/query/touch, SmoothPlastic. The r15 GLBs carry
	only a base-colour map, so the importer makes TextureID (no SurfaceAppearance, no metalness at all).
	Replaces only ClassArmour/<Set>; other sets stay. No mannequins (players and keepers wear it via AvatarService.Dress).
]]
if game.PlaceId ~= 81079930569057 then
	return "WRONG PLACE"
end
local InsertService = game:GetService("InsertService")
local ServerStorage = game:GetService("ServerStorage")
local report = {}
local folder = ServerStorage:FindFirstChild("ClassArmour")
if not folder then
	folder = Instance.new("Folder")
	folder.Name = "ClassArmour"
	folder.Parent = ServerStorage
end
for set, entries in DATA do
	local old = folder:FindFirstChild(set)
	if old then
		old:Destroy()
	end
	local m = Instance.new("Model")
	m.Name = set
	for _, entry in entries do
		local model = InsertService:LoadAsset(entry.id)
		local parts = {}
		for _, d in model:GetDescendants() do
			if d:IsA("MeshPart") then
				table.insert(parts, d)
			end
		end
		assert(#parts == 1, entry.name .. ": " .. #parts .. " MeshParts")
		local mp = parts[1]
		local p, c = mp.Position, entry.c
		local d0 = (p - c).Magnitude
		local dpi = (p - Vector3.new(-c.X, c.Y, -c.Z)).Magnitude
		local theta, note = math.pi, ""
		if d0 < dpi - 1e-3 then
			theta = 0
		elseif math.abs(d0 - dpi) <= 1e-3 then
			note = " (near axis: half turn assumed)"
		end
		local offset = CFrame.Angles(0, -theta, 0) * mp.CFrame
		local sizeErr = math.max(
			math.abs(mp.Size.X - entry.s.X),
			math.abs(mp.Size.Y - entry.s.Y),
			math.abs(mp.Size.Z - entry.s.Z)
		)
		local posErr = (offset.Position - c).Magnitude
		table.insert(
			report,
			string.format("%s theta=%d posErr=%.4f sizeErr=%.4f%s", entry.name, math.deg(theta), posErr, sizeErr, note)
		)
		mp.Name = entry.name
		mp.Anchored = false
		mp.Massless = true
		mp.CanCollide, mp.CanQuery, mp.CanTouch = false, false, false
		mp.Material = Enum.Material.SmoothPlastic
		mp:SetAttribute("Part", entry.part)
		mp:SetAttribute("Offset", offset)
		mp:SetAttribute("AssetId", entry.id)
		mp.CFrame = offset
		mp.Parent = m
		model:Destroy()
		task.wait()
	end
	m.Parent = folder
end
return table.concat(report, "\n")
