--[[
	bench - numbers for the class attack clips, in Studio Edit (no playtest, nothing uploaded).
	  local bench = loadstring(<this source>)()
	  bench(S, folder, { { Clip = "IronboundSwing1", Class = "Ironbound" }, ... }) -> report text
	S = the kit's anim_sheet module (Keys / Pose / Solve: FK of the blocky R15 from a KeyframeSequence).
	Weapons are welded the way WeaponService does it (WeaponConfig: Hand, C0 or HandC0, C1 = Grip * HalfTurn) onto
	the templates in ServerStorage.DF3_Weapons (each part: +Y = toward the tip, Z = through the flat).

	Per clip, sampled at 120 Hz of clip time:
	  edge   mean / max |flat normal . tip velocity| over the fast part (tip faster than half its peak):
	         0 = the edge leads (cuts), 1 = the flat leads (slaps). Taste: a cut leads with the edge.
	  thru   frames where a blade point (grip excluded) is inside a body part other than the hand holding it
	  chest  frames where a forearm or hand centre is inside the chest block
	  air    smallest gap (studs) between an upper-arm centre and the chest side, i.e. arms not pinned to the body
]]
return function(S, folder: Folder, list, handC0: CFrame?): string
	local WeaponConfig = require(game.ReplicatedStorage.Shared.Config.WeaponConfig:Clone())
	WeaponConfig.HandC0 = handC0 or WeaponConfig.HandC0 -- try a grip before changing WeaponConfig
	local weapons = game.ServerStorage.DF3_Weapons
	local body = { "Head", "UpperTorso", "LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg",
		"LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm", "LeftHand", "RightHand" }
	local rig = S.Rig()
	local size = {}
	for _, n in body do
		size[n] = rig.Model[n].Size
	end
	local function inside(cf: CFrame, s: Vector3, point: Vector3, shrink: number): boolean
		local l = cf:PointToObjectSpace(point)
		local h = s / 2 - Vector3.one * shrink
		return math.abs(l.X) < h.X and math.abs(l.Y) < h.Y and math.abs(l.Z) < h.Z
	end
	local out = {}
	for _, entry in list do
		local seq = folder[entry.Clip]
		local keys = S.Keys(seq)
		local len = keys[#keys].T
		local items = WeaponConfig.ByClass[entry.Class]
		local samples = {}
		local steps = math.floor(len * 120)
		for i = 0, steps do
			local cf = S.Solve(S.Pose(keys, len * i / steps), CFrame.new(0, -rig.Floor, 0) * CFrame.new(0, 0, 0))
			local blades = {}
			for k, item in items do
				local template = weapons[item.Mesh]
				local wcf = cf[item.Hand] * (item.C0 or WeaponConfig.HandC0) * (CFrame.new(WeaponConfig.Grip[item.Mesh]) * WeaponConfig.HalfTurn):Inverse()
				blades[k] = { CF = wcf, Size = template.Size, Hand = item.Hand }
			end
			table.insert(samples, { T = len * i / steps, CF = cf, Blades = blades })
		end
		-- edge
		local speeds, normals = {}, {}
		local peak = 0
		for i = 2, #samples do
			local a, b = samples[i - 1], samples[i]
			for k, blade in b.Blades do
				local tipA = a.Blades[k].CF * Vector3.new(0, blade.Size.Y / 2, 0)
				local tipB = blade.CF * Vector3.new(0, blade.Size.Y / 2, 0)
				local v = (tipB - tipA) / (b.T - a.T)
				table.insert(speeds, { V = v, N = blade.CF.LookVector, K = k })
				peak = math.max(peak, v.Magnitude)
			end
		end
		local sum, n, mx = 0, 0, 0
		for _, s in speeds do
			if s.V.Magnitude > peak / 2 and s.K == 1 then
				local d = math.abs(s.N:Dot(s.V.Unit))
				sum += d
				n += 1
				mx = math.max(mx, d)
			end
		end
		-- blade through body, arms in chest, arm air
		local thru, chest, air = {}, {}, 99
		for _, s in samples do
			for _, blade in s.Blades do
				for j = 3, 10 do
					local pt = blade.CF * Vector3.new(0, -blade.Size.Y / 2 + blade.Size.Y * j / 10, 0)
					for _, part in body do
						local holding = part == blade.Hand or (blade.Hand:find("Hand") and part == blade.Hand:gsub("Hand", "LowerArm"))
							or (blade.Hand:find("LowerArm") and (part == blade.Hand or part == blade.Hand:gsub("LowerArm", "Hand")))
						if not holding and inside(s.CF[part], size[part], pt, 0.05) then
							thru[part] = (thru[part] or 0) + 1
						end
					end
				end
			end
			for _, part in { "LeftLowerArm", "RightLowerArm", "LeftHand", "RightHand" } do
				if inside(s.CF.UpperTorso, size.UpperTorso, s.CF[part].Position, 0.1) then
					chest[part] = (chest[part] or 0) + 1
				end
			end
			for _, side in { "Left", "Right" } do
				local l = s.CF.UpperTorso:PointToObjectSpace(s.CF[side .. "UpperArm"].Position)
				air = math.min(air, math.abs(l.X) - size.UpperTorso.X / 2)
			end
		end
		local function list_(t)
			local r = {}
			for k, v in t do
				table.insert(r, k .. "=" .. v)
			end
			return if #r > 0 then table.concat(r, ",") else "none"
		end
		table.insert(out, string.format("%-16s %.2fs edge %.2f/%.2f (n%d, tip %.0f st/s)  thru %s  chest %s  air %.2f",
			entry.Clip, len, if n > 0 then sum / n else -1, mx, n, peak, list_(thru), list_(chest), air))
	end
	return table.concat(out, "\n")
end
