--[[ village_import - build one of Forge's town packages in the place (Edit, execute_luau).

Data: VillageImportData (village_data.py). Needs the fit_glb module (fit_glb.luau) beside it.
  local VI = require(game.ServerStorage._Import.village_import)
  VI.build(VI.data("Smithy"), workspace.Town)              -- new building: Workspace.Town.Smithy
  VI.buildTavernVisuals(VI.data("GildedRaven"), ...)        -- see below

Every GLB is loaded with InsertService:LoadAsset (own uploads), fitted in the building's LOCAL frame at the
world origin (fit_glb: undo the importer's yaw, rescale, centre on the json min/max), then moved rigidly by
the placement CFrame. Colliders, lights and door hinges are placed with the same CFrame, so they line up.
Visual MeshParts: anchored, CanCollide off, Box fidelity (the json colliders are the solid shell).
]]
local InsertService = game:GetService("InsertService")
local CollectionService = game:GetService("CollectionService")

local here = script.Parent
local fit = require(here.fit_glb)
local DATA = require(here.VillageImportData)

local VI = {}

-- plain (no texture) materials: the GLB importer brings them in grey Plastic
local PLAIN = {
	Flame = { Enum.Material.Neon, Color3.fromRGB(255, 107, 20), 0 },
	Ember = { Enum.Material.Neon, Color3.fromRGB(255, 77, 13), 0 },
	FlameCard = { Enum.Material.Neon, Color3.fromRGB(255, 120, 40), 0.35 },
	MagicGlow = { Enum.Material.Neon, Color3.fromRGB(150, 70, 210), 0.2 },
	Gold = { Enum.Material.Metal, Color3.fromRGB(212, 158, 64), 0 },
	BottleGlass = { Enum.Material.Glass, Color3.fromRGB(51, 115, 64), 0.35 },
	Ale = { Enum.Material.SmoothPlastic, Color3.fromRGB(140, 82, 20), 0 },
	Moss = { Enum.Material.Grass, Color3.fromRGB(26, 40, 30), 0 },
	Sign = { Enum.Material.Wood, Color3.fromRGB(70, 48, 30), 0 },
}

function VI.data(name: string)
	for _, b in DATA do
		if b.name == name then
			return b
		end
	end
	error("no building " .. name)
end

local function v3(t)
	return Vector3.new(t[1], t[2], t[3])
end

function VI.placement(b): CFrame
	return CFrame.new(v3(b.origin)) * CFrame.Angles(0, math.rad(b.yaw), 0)
end

-- load + fit + place one GLB; returns the model and the fit error
function VI.loadGlb(id: number, mn, mx, place: CFrame, parent: Instance, name: string)
	local box = InsertService:LoadAsset(id)
	local model = box:FindFirstChildWhichIsA("Model") or box
	model.Parent = parent
	model.Name = name
	if model ~= box then
		box:Destroy()
	end
	local r = fit(model, mn, mx, { anchored = true })
	model:PivotTo(place * model:GetPivot())
	for _, p in model:GetDescendants() do
		if p:IsA("MeshPart") then
			p.CanCollide = false
			p.CollisionFidelity = Enum.CollisionFidelity.Box
			p.CanTouch = false
			local suffix = (p.Name:match("_([%a]+)_?%d*$") or "")
			local plain = PLAIN[suffix]
			if plain and not p:FindFirstChildOfClass("SurfaceAppearance") then
				p.Material, p.Color, p.Transparency = plain[1], plain[2], plain[3]
				if plain[1] == Enum.Material.Neon or plain[1] == Enum.Material.Glass then
					p.CastShadow = false
				end
			end
			-- guard: the GLB importer once stored glTF texture INDICES as asset ids on EmissiveMaskContent
			-- (rbxassetid://27 ...), which broke every TexturePack upload in the place (2026-12-17)
			local sa = p:FindFirstChildOfClass("SurfaceAppearance")
			if sa and sa.EmissiveMaskContent.SourceType == Enum.ContentSourceType.Uri then
				local n = tonumber((sa.EmissiveMaskContent.Uri or ""):match("%d+$") or "")
				if n and n < 100000 then
					sa.EmissiveMaskContent = Content.none
				end
			end
		end
	end
	return model, r.err
end

function VI.colliders(b, place: CFrame, parent: Instance)
	local folder = Instance.new("Folder")
	folder.Name = "Colliders"
	for _, c in b.colliders do
		local part = Instance.new("Part") -- taste-ok: blender-not-parts invisible collision shell from the Blender json
		part.Name = c.n or "Col"
		part.Anchored, part.CanCollide, part.CanTouch = true, c.cc ~= false, false
		if c.cc == false then
			part.CanQuery = false -- a named marker volume (PortalTrigger, GateArrival), not a wall
		end
		part.Transparency = 1
		part.Size = v3(c.s)
		part.CFrame = place * CFrame.new(v3(c.p)) * CFrame.Angles(0, math.rad(c.y), 0)
		part.Parent = folder
	end
	folder.Parent = parent
	return folder
end

-- kinds: int (interior), win (window glow), spill (outside light from openings)
function VI.lights(b, place: CFrame, parent: Instance, tune: { [string]: { b: number, r: number, color: Color3? } }?)
	local folder = Instance.new("Folder")
	folder.Name = "Lights"
	for _, l in b.lights do
		local t = tune and tune[l.k]
		local holder = Instance.new("Part") -- taste-ok: blender-not-parts invisible light anchor from the Blender json
		holder.Name = "Light_" .. l.k
		holder.Size = Vector3.one * 0.2
		holder.Transparency = 1
		holder.Anchored, holder.CanCollide, holder.CanQuery, holder.CanTouch = true, false, false, false
		holder.CFrame = place * CFrame.new(v3(l.p))
		local light = Instance.new("PointLight")
		light:SetAttribute("B0", l.b)
		light:SetAttribute("R0", l.r)
		light.Brightness = l.b * (t and t.b or 1)
		light.Range = l.r * (t and t.r or 1)
		light.Color = (t and t.color) or Color3.fromRGB(l.c[1], l.c[2], l.c[3])
		light.Shadows = l.k == "int" and l.r >= 18
		light.Parent = holder
		holder.Parent = folder
	end
	folder.Parent = parent
	return folder
end

function VI.doors(b, place: CFrame, parent: Instance)
	local folder = parent:FindFirstChild("Doors") or Instance.new("Folder")
	folder.Name = "Doors"
	folder.Parent = parent
	local out = {}
	for _, d in b.doors do
		local model = VI.loadGlb(d.id, d.min, d.max, place, folder, d.name)
		local planks
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") then
				p.CanCollide = true
				if p.Name:find("DoorPlanks") then
					planks = p
				end
			end
		end
		assert(planks, "no DoorPlanks in door " .. d.name)
		model.PrimaryPart = planks
		model:SetAttribute("OpenYaw", d.openYaw)
		model:SetAttribute("StartOpen", d.startOpen)
		model:SetAttribute("HingeOffset", planks.CFrame:PointToObjectSpace(place * v3(d.hinge)))
		CollectionService:AddTag(model, "SwingDoor")
		table.insert(out, model)
	end
	return out
end

-- a new building as Workspace.Town.<name>: visual GLB models, Colliders, Lights, Doors
function VI.build(b, town: Instance, tune)
	assert(not town:FindFirstChild(b.name), b.name .. " already exists")
	local place = VI.placement(b)
	local root = Instance.new("Model")
	root.Name = b.name
	root:SetAttribute("Source", "forge/town-photoreal")
	local report = {}
	for i, g in b.glbs do
		local _, err = VI.loadGlb(g.id, g.min, g.max, place, root, string.format("%s_%02d", b.name:lower(), i - 1))
		table.insert(report, string.format("%s err %.3f", g.file, err))
	end
	VI.colliders(b, place, root)
	VI.lights(b, place, root, tune)
	VI.doors(b, place, root)
	root.WorldPivot = place
	root.Parent = town
	return root, table.concat(report, "; ")
end

VI.DATA = DATA
return VI
