--[[ Snap an inserted GLB (exported by art/map/bake_export.py or export_props.py) onto its exact Blender placement.

The GLB importer (measured on the DF3 valley):
  - turns the model 180 degrees about Y and drops it at the camera with a random yaw,
  - shrinks the WHOLE import if any mesh is over 2048 studs (the exporters cut meshes below that),
  - keeps the embedded textures as SurfaceAppearances, so nothing is re-uploaded.
The manifest has every GLB's true world bbox (Roblox coords). This rotates each part to the expected
CFrame.Angles(0, pi, 0) frame, scales by the bbox ratio and moves the bbox centre onto the manifest's.

Usage (execute_luau, Edit): local fit = <this chunk>; fit(model, {minX,minY,minZ}, {maxX,maxY,maxZ})
]]
return function(model: Model, mn: { number }, mx: { number }, opts: { anchored: boolean?, collide: boolean?, clearMetal: boolean? }?)
	opts = opts or {}
	local link = model:FindFirstChildWhichIsA("PackageLink")
	if link then
		link:Destroy()
	end
	local parts = {}
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			table.insert(parts, p)
		end
	end
	assert(#parts > 0, "no parts in " .. model:GetFullName())
	-- 1. undo the random yaw: make the first part's rotation read Angles(0, pi, 0)
	local want = CFrame.Angles(0, math.pi, 0)
	local have = parts[1].CFrame.Rotation
	local fix = want * have:Inverse()
	local pivot = model:GetPivot()
	model:PivotTo(CFrame.new(pivot.Position) * fix * pivot.Rotation)
	-- 2. world AABB from part corners
	local function aabb()
		local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
		for _, p in parts do
			local h = p.Size / 2
			for _, s in { Vector3.new(1, 1, 1), Vector3.new(-1, 1, 1), Vector3.new(1, -1, 1), Vector3.new(1, 1, -1),
				Vector3.new(-1, -1, 1), Vector3.new(-1, 1, -1), Vector3.new(1, -1, -1), Vector3.new(-1, -1, -1) } do
				local w = p.CFrame:PointToWorldSpace(h * s)
				lo, hi = lo:Min(w), hi:Max(w)
			end
		end
		return lo, hi
	end
	local tlo, thi = Vector3.new(mn[1], mn[2], mn[3]), Vector3.new(mx[1], mx[2], mx[3])
	local lo, hi = aabb()
	-- 3. scale (the 2048 clamp, or the FBX cm/m mix-up) - compare the longest axis
	local cur, tgt = hi - lo, thi - tlo
	local k = math.max(tgt.X, tgt.Y, tgt.Z) / math.max(cur.X, cur.Y, cur.Z)
	if math.abs(k - 1) > 0.002 then
		model:ScaleTo(model:GetScale() * k)
		lo, hi = aabb()
	end
	-- 4. move the bbox centre onto the manifest's
	model:PivotTo(model:GetPivot() + ((tlo + thi) / 2 - (lo + hi) / 2))
	for _, p in parts do
		-- Metal: DON'T touch the SurfaceAppearance here. Editing any SA property makes Studio build a new
		-- TexturePack, and in the DF3 place that upload fails ("Referenced Asset NN is NOT found"), so the
		-- texture renders blank WHITE (2026-12-16). Fix the "everything is polished metal" bug in the file
		-- instead: run glb_zero_metal.py on each GLB before upload (Blender's exporter writes metal = white
		-- when a material has no metal map; Roblox ignores metallicFactor). opts.clearMetal is the old,
		-- broken behaviour, kept only for places where TexturePack uploads work.
		local sa = p:FindFirstChildOfClass("SurfaceAppearance")
		if sa and opts.clearMetal then
			sa.MetalnessMap = ""
		end
		p.Anchored = opts.anchored ~= false
		if opts.collide == false then
			p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
		end
	end
	lo, hi = aabb()
	return { err = ((lo - tlo).Magnitude + (hi - thi).Magnitude), scale = k, parts = #parts }
end
