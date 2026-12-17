--[[
	Hollowmere valley terrain generator (Dark Fantasy 3, docs/WORLD.md section 3).
	ModuleScript: put it in ServerStorage as DF3_TerrainGen and call require(it).run(z0, z1) from Studio Edit
	(execute_luau) one Z band at a time (the full map in one call can drop the MCP connection).
	River Mire flows W->E along zr(x); falls at x = -650 (80-stud drop); town terrace on the south bank
	(market square near the origin); north slope climbs to cliffs and jagged peaks; Ravencrest crag far NE.
	Deterministic (math.noise) so bands line up and a rerun reproduces the same valley.
]]
local RES = 4
local X0, X1 = -1000, 1200
local YMIN = -24
local T = workspace.Terrain

local function smooth(e0, e1, x)
	local t = math.clamp((x - e0) / (e1 - e0), 0, 1)
	return t * t * (3 - 2 * t)
end

local Gen = {}

function Gen.riverZ(x)
	return -90 + 28 * math.sin(x / 170) + 12 * math.sin(x / 61 + 1.3)
end
function Gen.riverW(x)
	return 20 + 6 * math.sin(x / 97)
end
local FALLS_X = -650
local UPPER = 80 -- plateau height above the falls

-- returns surface height, water top (or nil), is-bank, is-bed
function Gen.height(x, z)
	local zr = Gen.riverZ(x)
	local w = Gen.riverW(x)
	local d = z - zr
	local ad = math.abs(d)
	local n1 = math.noise(x / 140, z / 140, 0.37)
	local n2 = math.noise(x / 45, z / 45, 3.1)
	local h
	if d < 0 then -- north slope -> cliffs -> peaks
		local t = math.clamp((ad - 40) / 420, 0, 1)
		h = 4 + (t ^ 1.6) * 250 + (n1 * 22 + n2 * 8) * t
		local far = math.max(0, ad - 460)
		local ridge = 1 - math.abs(math.noise(x / 210, z / 210, 7.7))
		h += far * 0.35 + far / 600 * ridge * ridge * 220
		-- terraced cliff bands on the steep part
		if t > 0.25 and t < 0.95 then
			local step = 26
			local terr = math.floor(h / step) * step + (h % step) ^ 1.8 / step ^ 0.8
			h = h + (terr - h) * 0.45
		end
	else -- south bank: flat town terrace, then gentle meadow rise
		local t = math.clamp((d - 320) / 420, 0, 1)
		h = 5 + d * 0.008 + n1 * (1.2 + 22 * t) + n2 * (0.4 + 4 * t) + t * t * 95
	end
	-- river banks ease down to the water
	local bankW = w + 16
	if ad < bankW then
		local k = smooth(w, bankW, ad)
		h = 1 + (h - 1) * k
	end
	-- west end: plateau above the falls, closed by cliffs
	local up = smooth(FALLS_X, FALLS_X - 14, x) * UPPER
	local westWall = smooth(-640, -900, x) * smooth(70, 200, ad) * 240
	h += up + westWall
	-- castle crag (Ravencrest) far north-east, flat-topped
	local cx, cz = x - 950, z + 1050
	local g = math.exp(-(cx * cx + cz * cz) / (2 * 150 * 150))
	h += g * 200
	local isBank = ad < bankW + 4
	local water
	local isBed = false
	if ad < w then
		local bed = -10 * (1 - (d / w) ^ 2) - 1 + up
		h = math.min(h, bed)
		water = up - 0.5
		isBed = true
	end
	return h, water, isBank, isBed
end

function Gen.material(x, z, h, isBank, isBed)
	if isBed then
		return Enum.Material.Pebble
	end
	local hx = Gen.height(x + RES, z) - Gen.height(x - RES, z)
	local hz = Gen.height(x, z + RES) - Gen.height(x, z - RES)
	local slope = math.sqrt(hx * hx + hz * hz) / (2 * RES)
	if slope > 1.0 then
		return Enum.Material.Slate
	elseif slope > 0.55 then
		return Enum.Material.Rock
	elseif isBank then
		return Enum.Material.Mud
	elseif h > 260 then
		return Enum.Material.Rock
	end
	local n = math.noise(x / 60, z / 60, 9.2)
	if n > 0.25 then
		return Enum.Material.LeafyGrass
	elseif n < -0.35 then
		return Enum.Material.Ground
	end
	return Enum.Material.Grass
end

local CH = 64 -- columns per chunk side (64 * 4 = 256 studs)

function Gen.run(BAND_Z0, BAND_Z1)
local count = 0
for cz = BAND_Z0, BAND_Z1 - 1, CH * RES do
	for cx = X0, X1 - 1, CH * RES do
		local nx = math.min(CH, (X1 - cx) // RES)
		local nz = math.min(CH, (BAND_Z1 - cz) // RES)
		-- sample heights
		local hs, ws, ms = {}, {}, {}
		local top = YMIN
		for i = 1, nx do
			hs[i], ws[i], ms[i] = {}, {}, {}
			for k = 1, nz do
				local x = cx + (i - 0.5) * RES
				local z = cz + (k - 0.5) * RES
				local h, wt, bank, bed = Gen.height(x, z)
				hs[i][k], ws[i][k] = h, wt
				ms[i][k] = Gen.material(x, z, h, bank, bed)
				top = math.max(top, h, wt or YMIN)
			end
		end
		local ny = math.ceil((top - YMIN) / RES) + 1
		local mat, occ = {}, {}
		for i = 1, nx do
			mat[i], occ[i] = {}, {}
			for j = 1, ny do
				mat[i][j], occ[i][j] = {}, {}
				local y0 = YMIN + (j - 1) * RES
				for k = 1, nz do
					local h, wt = hs[i][k], ws[i][k]
					local o = math.clamp((h - y0) / RES, 0, 1)
					if o > 0 then
						mat[i][j][k] = (h - y0 > RES * 2.5) and Enum.Material.Rock or ms[i][k]
						occ[i][j][k] = o
					elseif wt and y0 < wt then
						mat[i][j][k] = Enum.Material.Water
						occ[i][j][k] = 1
					else
						mat[i][j][k] = Enum.Material.Air
						occ[i][j][k] = 0
					end
				end
			end
		end
		local region = Region3.new(
			Vector3.new(cx, YMIN, cz),
			Vector3.new(cx + nx * RES, YMIN + ny * RES, cz + nz * RES)
		)
		T:WriteVoxels(region, RES, mat, occ)
		count += 1
		task.wait()
	end
end
return ("band %d..%d: %d chunks"):format(BAND_Z0, BAND_Z1, count)
end

return Gen
