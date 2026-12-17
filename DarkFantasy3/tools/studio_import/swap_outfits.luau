--[[
	swap_outfits.luau - replace some class sets in the place with a new upload, leaving the others alone
	(run with execute_luau in Edit). Prepend `local DATA = <outfit_data.luau table with only the sets to swap>`.

	For every set in DATA:
	  * builds ServerStorage.ClassOutfits/<Set> from the new GLBs (same rules as build_outfits.luau: half-turn check
	    per piece, Offset attribute, massless, no collide/query/touch); the previous model is parked in
	    ServerStorage.ClassOutfits_Prev/<Set> (one generation back, for a rollback);
	  * strips the old pieces off Workspace.ClassOutfitMannequins["<Set> (mannequin)"] and welds the new ones to
	    their body parts with C0 = Offset.
	Returns one report line per piece (posErr / sizeErr against the file's bbox).
]]
local InsertService = game:GetService("InsertService")
local ServerStorage = game:GetService("ServerStorage")

local report = {}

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
	local theta = if d0 < dpi - 1e-3 then 0 else math.pi
	local offset = CFrame.Angles(0, -theta, 0) * mp.CFrame
	local sizeErr = math.max(
		math.abs(mp.Size.X - entry.s.X),
		math.abs(mp.Size.Y - entry.s.Y),
		math.abs(mp.Size.Z - entry.s.Z)
	)
	local posErr = (offset.Position - c).Magnitude
	table.insert(
		report,
		string.format("%s theta=%d posErr=%.4f sizeErr=%.4f", entry.name, math.deg(theta), posErr, sizeErr)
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

local outfits = ServerStorage:FindFirstChild("ClassOutfits")
assert(outfits, "ServerStorage.ClassOutfits missing: run build_outfits.luau first")
local prev = ServerStorage:FindFirstChild("ClassOutfits_Prev")
if not prev then
	prev = Instance.new("Folder")
	prev.Name = "ClassOutfits_Prev"
	prev.Parent = ServerStorage
end
local mannequins = workspace:FindFirstChild("ClassOutfitMannequins")
assert(mannequins, "Workspace.ClassOutfitMannequins missing")

for set, entries in DATA do
	local m = Instance.new("Model")
	m.Name = set
	for _, entry in entries do
		loadPiece(entry).Parent = m
		task.wait()
	end
	local old = outfits:FindFirstChild(set)
	if old then
		local older = prev:FindFirstChild(set)
		if older then
			older:Destroy()
		end
		old.Parent = prev
	end
	m.Parent = outfits

	local mq = mannequins:FindFirstChild(set .. " (mannequin)")
	assert(mq, `no mannequin for {set}`)
	for _, d in mq:GetChildren() do
		if d:IsA("BasePart") and d:GetAttribute("Part") then
			d:Destroy()
		end
	end
	for _, piece in m:GetChildren() do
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
	task.wait()
end

return table.concat(report, "\n")
