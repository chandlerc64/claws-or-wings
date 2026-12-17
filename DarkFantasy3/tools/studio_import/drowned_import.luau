--[[ drowned_import - build Forge's Drowned Ossuary source (forge/town-photoreal 2f2b366, art/dungeon/drowned) in the
place as Workspace.DrownedOssuary {Geometry, Colliders, Lights}: the second DungeonService kit (DungeonConfig.Kits).

Data: DrownedImportData (drowned_data.py over glb/source/*.json + dungeon_colliders.json + dungeon_lights.json +
drowned_assets.json). Push DrownedImportData + fit_glb + this module into ServerStorage._Import (push_rbxm.py +
import_rbxm), then in Edit:  return require(game.ServerStorage._Import.drowned_import).build()

Frame: the package is Roblox-local to the source Origin (DungeonConfig.Kits.DrownedOssuary.Source.Origin), yaw 0,
cells 16 x 16 with (i, j) = x 16i.., z -16(j+1)..-16j - the same contract as the Sunken Crypt. Every GLB is loaded
with InsertService:LoadAsset, fitted on its json bbox (+ Origin) by fit_glb (undoes the importer's yaw, rescales,
centres). DungeonService cuts Geometry / Colliders / Lights into cells by part centre, so nothing here may move a
centre into another room's cell (Forge's layout.py checked all 365).
]]
local InsertService = game:GetService("InsertService")

local here = script.Parent
local fit = require(here.fit_glb)
local D = require(here.DrownedImportData)

local ORIGIN = Vector3.new(400, -300, 800) -- = DungeonConfig.Kits.DrownedOssuary.Source.Origin
local CELL = 16

-- untextured fire materials (the package ships Ember / Flame plain; FlameCard carries an alpha map)
local NEON = {
	Ember = Color3.fromRGB(255, 77, 13),
	Flame = Color3.fromRGB(255, 107, 20),
}

-- Studio light tuning (Forge's values are Cycles-derived; the crypt's 57 flooded it blue at 1:1). Fewer lights here,
-- so less cut than the crypt (cool x0.2): B0/R0 keep the source values on each holder.
local TUNE = {
	cold = { b = 0.45, r = 0.8 },
	warm = { b = 0.9, r = 1 },
	int = { b = 0.85, r = 1 },
}
-- a cell with no light of its own gets a dim cold fill (the corridors read pitch black otherwise)
local FILL = { color = Color3.fromRGB(142, 112, 255), b = 0.35, r = 22, y = 9 }

local M = {}

local function v3(t)
	return Vector3.new(t[1], t[2], t[3])
end

local function cellOf(localPos: Vector3)
	return math.floor(localPos.X / CELL), math.floor(-localPos.Z / CELL)
end

function M.build()
	if game.PlaceId ~= 81079930569057 then
		return "WRONG PLACE"
	end
	local out = {}
	local old = workspace:FindFirstChild("DrownedOssuary")
	if old then
		old:Destroy()
	end
	local root = Instance.new("Folder")
	root.Name = "DrownedOssuary"
	root:SetAttribute("Origin", ORIGIN)
	root:SetAttribute("Source", "forge/town-photoreal 2f2b366")
	local geo = Instance.new("Folder")
	geo.Name = "Geometry"
	geo.Parent = root
	root.Parent = workspace

	-- 1. geometry
	local worst = 0
	local cells = {} -- cells that own geometry
	for _, g in D.GLBS do
		local box = InsertService:LoadAsset(g.id)
		local model = box:FindFirstChildWhichIsA("Model") or box
		model.Name = g.name
		model.Parent = geo
		if model ~= box then
			box:Destroy()
		end
		local mn = { g.mn[1] + ORIGIN.X, g.mn[2] + ORIGIN.Y, g.mn[3] + ORIGIN.Z }
		local mx = { g.mx[1] + ORIGIN.X, g.mx[2] + ORIGIN.Y, g.mx[3] + ORIGIN.Z }
		local r = fit(model, mn, mx, { anchored = true })
		worst = math.max(worst, r.err)
		local fixed = 0
		for _, p in model:GetDescendants() do
			if p:IsA("MeshPart") then
				p.Anchored = true
				p.CanCollide, p.CanTouch, p.CanQuery = false, false, false
				p.CollisionFidelity = Enum.CollisionFidelity.Box
				local suffix = p.Name:match("^P%d+%a+_(%a+)") or ""
				local sa = p:FindFirstChildOfClass("SurfaceAppearance")
				if NEON[suffix] then
					p.Material, p.Color, p.CastShadow = Enum.Material.Neon, NEON[suffix], false
				elseif suffix == "FlameCard" then
					p.CastShadow = false
					if sa then
						sa.AlphaMode = Enum.AlphaMode.Transparency
					else
						p.Material, p.Color, p.Transparency = Enum.Material.Neon, Color3.fromRGB(255, 120, 40), 0.35
					end
				elseif suffix == "GrimeBase" or suffix == "GrimeStreak" then
					p.CastShadow = false
					if sa then
						sa.AlphaMode = Enum.AlphaMode.Transparency
					end
				end
				-- guard: glTF texture INDICES stored as asset ids break every TexturePack upload (NOTES 2026-12-17)
				if sa and sa.EmissiveMaskContent.SourceType == Enum.ContentSourceType.Uri then
					local n = tonumber((sa.EmissiveMaskContent.Uri or ""):match("%d+$") or "")
					if n and n < 100000 then
						sa:SetAttribute("BadEmissiveMask", sa.EmissiveMaskContent.Uri)
						sa.EmissiveMaskContent = Content.none
						fixed += 1
					end
				end
				local i, j = cellOf(p.Position - ORIGIN)
				cells[i .. "," .. j] = true
			end
		end
		table.insert(out, string.format("%s err %.4f k %.4f parts %d badmask %d", g.name, r.err, r.scale, r.parts, fixed))
		task.wait()
	end

	-- 2. colliders: invisible boxes (walk = floors and treads)
	local cols = Instance.new("Folder")
	cols.Name = "Colliders"
	for i, c in D.COLS do
		local p = Instance.new("Part") -- taste-ok: blender-not-parts invisible collision shell from Forge's json
		p.Name = string.format("%s_%03d", c.k, i)
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, true, false, true
		p.Transparency, p.CastShadow = 1, false
		p.Size = v3(c.s)
		p.CFrame = CFrame.new(ORIGIN + v3(c.p)) * CFrame.Angles(0, math.rad(c.y), 0)
		p:SetAttribute("Room", c.r)
		if c.w then
			p:SetAttribute("Walk", true)
		end
		p.Parent = cols
	end
	cols.Parent = root

	-- 3. lights, each in an invisible anchored holder
	local lights = Instance.new("Folder")
	lights.Name = "Lights"
	local lit = {}
	local function holder(name: string, pos: Vector3, color: Color3, b: number, r: number, b0: number?, r0: number?)
		local h = Instance.new("Part") -- taste-ok: blender-not-parts invisible light holder at Forge's anchor
		h.Name = name
		h.Size = Vector3.new(0.2, 0.2, 0.2)
		h.Anchored, h.CanCollide, h.CanTouch, h.CanQuery = true, false, false, false
		h.Transparency, h.CastShadow = 1, false
		h.CFrame = CFrame.new(pos)
		if b0 then
			h:SetAttribute("B0", b0)
			h:SetAttribute("R0", r0)
		end
		local light = Instance.new("PointLight")
		light.Color, light.Brightness, light.Range = color, b, math.min(r, 60)
		light.Shadows = b >= 1.2 -- the big fires cast shadows; the small candles don't
		light.Parent = h
		h.Parent = lights
	end
	for _, l in D.LIGHTS do
		local t = TUNE[l.k] or TUNE.warm
		local pos = ORIGIN + v3(l.p)
		holder("Light_" .. l.k, pos, Color3.fromRGB(l.c[1], l.c[2], l.c[3]), l.b * t.b, l.r * t.r, l.b, l.r)
		local i, j = cellOf(pos - ORIGIN)
		lit[i .. "," .. j] = true
	end
	local fills = 0
	for k in cells do
		if not lit[k] then
			local i, j = string.match(k, "(-?%d+),(-?%d+)")
			i, j = tonumber(i), tonumber(j)
			local pos = ORIGIN + Vector3.new(CELL * i + CELL / 2, FILL.y, -CELL * j - CELL / 2)
			holder("Light_fill", pos, FILL.color, FILL.b, FILL.r)
			fills += 1
		end
	end
	lights.Parent = root

	table.insert(out, string.format("worst fit err %.4f; colliders %d; lights %d (+%d cold fills in unlit cells)", worst, #cols:GetChildren(), #D.LIGHTS, fills))
	return table.concat(out, "\n")
end

return M
