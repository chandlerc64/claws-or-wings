--[[
	build_outfits.luau - rigid blocky-R15 class outfits into the place (run with execute_luau in Edit).
	Prepend `local DATA = <outfit_data.luau table>` (generated from art/armor/blocky/export/roblox_ids.json).

	For every uploaded GLB (one MeshPart, one blocky body part):
	  * LoadAsset, take the MeshPart (SurfaceAppearance from the GLB's embedded maps rides along).
	  * The importer recentres the mesh and turns it half a turn about Y. The weld offset that puts the file's geometry
	    back in its body part's space is  Offset = Ry(-theta) * importedCFrame, theta found by comparing the imported
	    centre with the file's bbox centre (c). Size is checked against the file's bbox (s).
	  * Name = mesh name, Massless, no collide/query/touch, attributes Part (body part) and Offset (CFrame).
	Outfits: ServerStorage.ClassOutfits/<Set> (Model of pieces). Old layered folder kept as ClassOutfits_LayeredOld.
	Mannequins: Workspace.ClassOutfitMannequins/<Set> - clones of the blocky R15 body, each piece welded to its part.
]]
local InsertService = game:GetService("InsertService")
local ServerStorage = game:GetService("ServerStorage")

local ORDER = { "Ironbound", "Voidcrystal", "Wizard", "Rogue" }
local report = {}

local function yaw(cf: CFrame): number
	local look = cf.LookVector
	return math.atan2(-look.X, -look.Z)
end

local function loadPiece(entry)
	local model = InsertService:LoadAsset(entry.id)
	local parts = {}
	for _, d in model:GetDescendants() do
		if d:IsA("MeshPart") then
			table.insert(parts, d)
		end
	end
	assert(#parts == 1, `{entry.name}: {#parts} MeshParts`)
	local mp = parts[1]
	local p, c = mp.Position, entry.c
	local d0 = (p - c).Magnitude
	local dpi = (p - Vector3.new(-c.X, c.Y, -c.Z)).Magnitude
	local theta, note = math.pi, ""
	if d0 < dpi - 1e-3 then
		theta = 0
	elseif math.abs(d0 - dpi) <= 1e-3 then
		note = " (centre on axis: assumed half turn)"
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
		string.format(
			"%s theta=%d yawImp=%.0f posErr=%.4f sizeErr=%.4f%s",
			entry.name,
			math.deg(theta),
			math.deg(yaw(mp.CFrame)),
			posErr,
			sizeErr,
			note
		)
	)
	mp.Name = entry.name
	mp.Anchored = false
	mp.Massless = true
	mp.CanCollide = false
	mp.CanQuery = false
	mp.CanTouch = false
	mp:SetAttribute("Part", entry.part)
	mp:SetAttribute("Offset", offset)
	mp:SetAttribute("AssetId", entry.id)
	mp.CFrame = offset
	mp.Parent = nil
	model:Destroy()
	return mp
end

-- 1. outfits
local old = ServerStorage:FindFirstChild("ClassOutfits")
if old and not ServerStorage:FindFirstChild("ClassOutfits_LayeredOld") then
	old.Name = "ClassOutfits_LayeredOld"
elseif old then
	old:Destroy() -- a previous run of this script (the layered set is already parked)
end
local outfits = Instance.new("Folder")
outfits.Name = "ClassOutfits"
for _, set in ORDER do
	local m = Instance.new("Model")
	m.Name = set
	for _, entry in DATA[set] do
		loadPiece(entry).Parent = m
		task.wait()
	end
	m.Parent = outfits
end
outfits.Parent = ServerStorage

-- 2. mannequins
local oldMq = workspace:FindFirstChild("ClassOutfitMannequins")
local template
if oldMq then
	template = oldMq:FindFirstChildWhichIsA("Model"):Clone()
	if not ServerStorage:FindFirstChild("ClassOutfitMannequins_LayeredOld") then
		oldMq.Name = "ClassOutfitMannequins_LayeredOld"
		oldMq.Parent = ServerStorage
	else
		oldMq:Destroy()
	end
end
for _, d in template:GetChildren() do
	if d:IsA("Accessory") or d:IsA("Clothing") or (d:IsA("BasePart") and d:GetAttribute("Part")) then
		d:Destroy()
	end
end
local hum = template:FindFirstChildOfClass("Humanoid")
local hrp = template:FindFirstChild("HumanoidRootPart")
hrp.Anchored = true

local folder = Instance.new("Folder")
folder.Name = "ClassOutfitMannequins"
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.FilterDescendantsInstances = { folder, oldMq }
for i, set in ORDER do
	local mq = template:Clone()
	mq.Name = set .. " (mannequin)"
	local x, z = 3 + (i - 1) * 4.5, 14
	local hit = workspace:Raycast(Vector3.new(x, 60, z), Vector3.new(0, -120, 0), params)
	local groundY = hit and hit.Position.Y or 4
	local y = groundY + hum.HipHeight + hrp.Size.Y / 2
	mq:PivotTo(CFrame.lookAt(Vector3.new(x, y, z), Vector3.new(x, y, z + 1)))
	for _, piece in outfits[set]:GetChildren() do
		local bp = mq:FindFirstChild(piece:GetAttribute("Part"))
		assert(bp, piece.Name .. ": no body part " .. tostring(piece:GetAttribute("Part")))
		local p = piece:Clone()
		local offset = piece:GetAttribute("Offset")
		p.CFrame = bp.CFrame * offset
		local w = Instance.new("Weld")
		w.Name = "OutfitWeld"
		w.Part0 = bp
		w.Part1 = p
		w.C0 = offset
		w.Parent = p
		p.Parent = mq
	end
	mq:SetAttribute("Outfit", set)
	mq.Parent = folder
	task.wait()
end
folder.Parent = workspace
template:Destroy()

return table.concat(report, "\n")
