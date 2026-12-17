--[[ Sunken Crypt into Studio (Forge's hand-off: art/dungeon/crypt/studio/, forge/crypt-pass3 @ 7ea3743).

Run with execute_luau in Edit, with the data table prepended as `local D = <data.luau chunk>`
(data.luau = gen.py over SunkenCrypt_studio.json: GLBS, COLS, LIGHTS, PROBES) and `local fit = <fit_glb.luau chunk>`.
Expects the 10 uploaded GLBs inserted as Workspace.SunkenCrypt.Raw.sc_00..sc_09.

Frame: crypt Roblox-local, origin = SW floor corner of the first gallery, +Z south, runs north (-Z).
World = ORIGIN + local (yaw 0). The crypt sits under the far terrain, reached only by PortalService.
]]
local ORIGIN = Vector3.new(400, -200, 800)
if game.PlaceId ~= 81079930569057 then
	return "WRONG PLACE"
end
local root = workspace.SunkenCrypt
local raw = root.Raw
local out = {}

-- 1. fit every GLB onto its bbox + material fix-ups by suffix
local geo = root:FindFirstChild("Geometry") or Instance.new("Folder")
geo.Name = "Geometry"
geo.Parent = root
for _, g in D.GLBS do
	local m = raw:FindFirstChild(g.name) or geo:FindFirstChild(g.name)
	assert(m, "missing " .. g.name)
	local mn = { g.mn[1] + ORIGIN.X, g.mn[2] + ORIGIN.Y, g.mn[3] + ORIGIN.Z }
	local mx = { g.mx[1] + ORIGIN.X, g.mx[2] + ORIGIN.Y, g.mx[3] + ORIGIN.Z }
	local r = fit(m, mn, mx)
	table.insert(out, string.format("%s err %.3f k %.4f parts %d", g.name, r.err, r.scale, r.parts))
	for _, p in m:GetDescendants() do
		if p:IsA("MeshPart") then
			p.Anchored = true
			p.CanCollide, p.CanTouch = false, false
			p.CanQuery = false
			p.CollisionFidelity = Enum.CollisionFidelity.Box
			local suffix = p.Name:match("__(%a+)") or ""
			local sa = p:FindFirstChildWhichIsA("SurfaceAppearance")
			if suffix == "Flame" then
				p.Material, p.Transparency, p.CastShadow = Enum.Material.Neon, 0.3, false
				p.Color = Color3.fromRGB(255, 150, 70)
			elseif suffix == "Smoke" then
				p.Transparency, p.CastShadow = 0.6, false
			elseif suffix == "Taper" or suffix == "Grime" then
				p.CastShadow = false
				if sa then
					sa.AlphaMode = Enum.AlphaMode.Transparency
				end
			elseif suffix == "Coal" then
				p.Material, p.Color = Enum.Material.Neon, Color3.fromRGB(255, 110, 40)
				if sa then
					sa:Destroy()
				end
			end
		end
	end
	m.Parent = geo
end
raw:Destroy()

-- 2. colliders (invisible boxes, local frame + ORIGIN)
local cols = root:FindFirstChild("Colliders") or Instance.new("Folder")
cols.Name = "Colliders"
cols:ClearAllChildren()
for i, c in D.COLS do
	local p = Instance.new("Part")
	p.Name = string.format("%s_%02d", c.k, i)
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, true, false, true
	p.Transparency, p.CastShadow = 1, false
	p.Size = Vector3.new(c.s[1], c.s[2], c.s[3])
	p.CFrame = CFrame.new(ORIGIN + Vector3.new(c.p[1], c.p[2], c.p[3])) * CFrame.Angles(0, math.rad(c.y), 0)
	p.Parent = cols
end
cols.Parent = root

-- 3. lights (each in an invisible anchored holder part)
local lights = root:FindFirstChild("Lights") or Instance.new("Folder")
lights.Name = "Lights"
lights:ClearAllChildren()
for _, l in D.LIGHTS do
	local h = Instance.new("Part")
	h.Name = l.n
	h.Size = Vector3.new(0.2, 0.2, 0.2)
	h.Anchored, h.CanCollide, h.CanTouch, h.CanQuery = true, false, false, false
	h.Transparency, h.CastShadow = 1, false
	local pos = ORIGIN + Vector3.new(l.p[1], l.p[2], l.p[3])
	local light
	if l.t == "SpotLight" then
		local dir = Vector3.new(l.d[1], l.d[2], l.d[3]).Unit
		h.CFrame = CFrame.lookAt(pos, pos + dir)
		light = Instance.new("SpotLight")
		light.Face = Enum.NormalId.Front
		light.Angle = math.clamp(2 * l.a, 1, 180)
	else
		h.CFrame = CFrame.new(pos)
		light = Instance.new("PointLight")
	end
	light.Color = Color3.fromRGB(l.c[1], l.c[2], l.c[3])
	-- Forge's values (retuned from Cycles watts) flooded the crypt blue in Studio: 57 lights stack. Tuned by eye
	-- in Studio 2026-12-16: cool fills way down, warm practicals a little down. B0/R0 keep the source values.
	h:SetAttribute("B0", l.b)
	h:SetAttribute("R0", l.r)
	local cool = l.c[3] > l.c[1]
	if cool and l.t == "SpotLight" then
		light.Brightness, light.Range = l.b * 0.35, math.min(l.r, 60)
	elseif cool then
		light.Brightness, light.Range = l.b * 0.2, math.min(l.r * 0.6, 60)
	else
		light.Brightness, light.Range = l.b * 0.8, math.min(l.r, 60)
	end
	light.Shadows = l.sh
	light.Parent = h
	h.Parent = lights
end
lights.Parent = root

-- 4. arrival + exit portal at the stair foot / stair top
local function portal(name, localPos, look, attrs)
	local p = root:FindFirstChild(name) or Instance.new("Part")
	p.Name = name
	p.Size = Vector3.new(4, 0.2, 4)
	p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = true, false, false, false
	p.Transparency = 1
	local pos = ORIGIN + localPos
	p.CFrame = CFrame.lookAt(pos, pos + look)
	for k, v in attrs do
		p:SetAttribute(k, v)
	end
	p:AddTag("Portal")
	p.Parent = root
	return p
end
-- arrival: on the flat floor at the stair foot (spawn = (8, 0, -3) facing -Z); the part sits on the floor,
-- ArriveOffset (3) puts the player at z -3
portal("CryptArrival", Vector3.new(8, 0.1, 0), Vector3.new(0, 0, -1), { PortalId = "CryptArrival" })
-- exit: at the top of the stair, just inside the (sealed) entrance; players land back at the valley gate
portal("CryptExit", Vector3.new(8, 12.1, 13), Vector3.new(0, 0, -1), {
	PortalId = "CryptExit",
	Target = "CryptGate",
	Prompt = "Climb out",
	Place = "Hollowmere",
})

-- 5. doorway probes: nothing solid inside any 4x7 probe
local blocked = {}
local params = OverlapParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { cols }
for _, pr in D.PROBES do
	local a = ORIGIN + Vector3.new(pr.mn[1], pr.mn[2], pr.mn[3])
	local b = ORIGIN + Vector3.new(pr.mx[1], pr.mx[2], pr.mx[3])
	local hits = workspace:GetPartBoundsInBox(CFrame.new((a + b) / 2), (b - a) - Vector3.new(0.05, 0.05, 0.05), params)
	if #hits > 0 then
		table.insert(blocked, pr.n .. " <- " .. hits[1].Name)
	end
end
table.insert(out, string.format("colliders %d lights %d probes %d blocked %d", #cols:GetChildren(), #lights:GetChildren(), #D.PROBES, #blocked))
for _, b in blocked do
	table.insert(out, "  BLOCKED " .. b)
end
return table.concat(out, "\n")
