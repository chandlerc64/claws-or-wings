-- Dark Fantasy 3: shrink the world to the small village (Chandler, 2026-12-16:
-- "the map is wayyyy too big ... its a small village where you go into dungeons").
-- Run with execute_luau in Edit. Nothing is deleted: everything outside the village is
-- moved to ServerStorage.DF3_FarMap (same folder names), so it can be put back.
--
-- Village play area: X -170..250, Z -40..320 (420 x 360 studs). North edge = the river bank,
-- the other three = the pine wall that already rings the clearing around the Gilded Raven.
if game.PlaceId ~= 81079930569057 then return "WRONG PLACE" end

local VILLAGE = { minX = -170, maxX = 250, minZ = -40, maxZ = 320 }
local CENTER = Vector3.new(40, 0, 140)
local KEEP_PINES = 650      -- forest wall + near slopes; farther pines are parked

local map = workspace.Map
local far = game.ServerStorage:FindFirstChild("DF3_FarMap") or Instance.new("Folder")
far.Name = "DF3_FarMap"
far.Parent = game.ServerStorage

local function parkFolder(name)
	local f = far:FindFirstChild(name)
	if not f then f = Instance.new("Folder"); f.Name = name; f.Parent = far end
	return f
end

local function flat(p) return ((p - CENTER) * Vector3.new(1, 0, 1)).Magnitude end
local function inVillage(p, pad)
	pad = pad or 0
	return p.X >= VILLAGE.minX - pad and p.X <= VILLAGE.maxX + pad and p.Z >= VILLAGE.minZ - pad and p.Z <= VILLAGE.maxZ + pad
end
local function pos(inst)
	-- bounding box, not the pivot: the GLB terrain nodes all pivot at world (0,0,0)
	if inst:IsA("Model") then return (inst:GetBoundingBox()).Position end
	if inst:IsA("BasePart") then return inst.Position end
	local p = inst:FindFirstChildWhichIsA("BasePart", true)
	return p and p.Position
end

local moved = {}
local function park(inst, folderName)
	inst.Parent = parkFolder(folderName)
	moved[folderName] = (moved[folderName] or 0) + 1
end

-- 1. Whole pieces that read as "more world to explore" outside the village.
for _, n in { "Hamlet", "Cliffs" } do
	if map:FindFirstChild(n) then park(map[n], "_whole") end
end

-- 2. Far pines.
for _, f in map.Pines:GetChildren() do
	for i, t in f:GetChildren() do
		local p = pos(t)
		if p and flat(p) > KEEP_PINES then park(t, "Pines") end
		if i % 300 == 0 then task.wait() end
	end
end

-- 3. Lane lanterns that lit the long roads out of the valley.
for _, l in map.Lanterns:GetChildren() do
	local p = pos(l)
	if p and not inVillage(p, 30) then park(l, "Lanterns") end
end

-- 4. Rocks far out.
for _, r in map.Rocks:GetChildren() do
	local p = pos(r)
	if p and flat(p) > KEEP_PINES then park(r, "Rocks") end
end

-- 5. Ground chunks all STAY: they are the backdrop bowl and the horizon. Parking the far ones
-- (tried 2026-12-16) left Ravencrest floating over the void and a hole in the skyline.

-- 6. Invisible walls around the play area (river bank north, pine wall E/S/W).
local old = map:FindFirstChild("VillageBounds")
if old then old:Destroy() end
local bounds = Instance.new("Folder")
bounds.Name = "VillageBounds"
local H, T, Y = 160, 4, 60
local w = VILLAGE.maxX - VILLAGE.minX
local d = VILLAGE.maxZ - VILLAGE.minZ
local cx = (VILLAGE.minX + VILLAGE.maxX) / 2
local cz = (VILLAGE.minZ + VILLAGE.maxZ) / 2
for _, wall in {
	{ "North", Vector3.new(cx, Y, VILLAGE.minZ), Vector3.new(w + T, H, T) },
	{ "South", Vector3.new(cx, Y, VILLAGE.maxZ), Vector3.new(w + T, H, T) },
	{ "West", Vector3.new(VILLAGE.minX, Y, cz), Vector3.new(T, H, d + T) },
	{ "East", Vector3.new(VILLAGE.maxX, Y, cz), Vector3.new(T, H, d + T) },
} do
	local p = Instance.new("Part")
	p.Name = wall[1]
	p.Anchored = true
	p.CanCollide = true
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Transparency = 1
	p.Size = wall[3]
	p.Position = wall[2]
	p.Parent = bounds
end
bounds.Parent = map

local s = {}
for k, v in moved do table.insert(s, k .. "=" .. v) end
table.sort(s)
return "parked: " .. table.concat(s, ", ")
