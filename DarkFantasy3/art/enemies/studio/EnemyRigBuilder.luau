--!strict
--[[
	EnemyRigBuilder - turns an imported enemy GLB (one MeshPart per body part, names = the rig's part names) plus
	its generated data module (<Name>Data.luau: rig + animations, Roblox model space, origin = the ground point,
	facing -Z) into a body for EnemyService: HumanoidRootPart, Motor6Ds and one KeyframeSequence per animation.

	Run once in Studio (command bar / a plugin script) to make the template in ServerStorage.DF3_EnemyBodies:
		local B = require(path.EnemyRigBuilder)
		local data = require(path.CryptGhoulData)
		local model = B.Build(importedModel, data)          -- parts placed, Motor6Ds made, PrimaryPart = root
		local seqs = B.MakeSequences(data)                  -- { idle = KeyframeSequence, walk = ..., ... }
	Publish each KeyframeSequence (Animation Editor > Save to Roblox) and put the ids in EnemyConfig, or for a quick
	Studio test: AnimationClipProvider:RegisterAnimationClip(seq) gives a temporary id.

	Motor6D math (checked in Blender for every keyframe of every animation, error < 0.001 stud):
		Part1.CFrame = Part0.CFrame * C0 * Transform * C1:Inverse()
	C0/C1 are pure offsets (rest pose = identity rotations). Pose.CFrame = the Motor6D Transform.
]]
local EnemyRigBuilder = {}

type Vec = { number }
type PartSpec = { size: Vec, centre: Vec, parent: string, joint: string, pivot: Vec, C0: Vec, C1: Vec }

local function v3(t: Vec): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

function EnemyRigBuilder.Build(model: Model, data: any): Model
	local rig = data.rig
	-- the ground point under the imported body, found from the first part (the importer keeps relative positions)
	local first = model:FindFirstChild(rig.order[1], true) :: BasePart?
	assert(first, "missing part " .. rig.order[1])
	-- The Roblox GLB importer (Open Cloud Model upload + LoadAsset) turns the whole file a half turn about Y and
	-- bakes it into each mesh: part rotations read identity but x/z of every centre are negated. Detect it from two
	-- parts and give each part an extra Ry(pi) so the mesh shows as in Blender (C1 gets the same turn, so the
	-- Motor6D maths and every pose stay exactly as exported). NOTES 2026-12-17 "importer half turn".
	local c1 = v3(rig.parts[rig.order[1]].centre)
	local halfTurn = false
	do
		local a, b = rig.order[1], rig.order[#rig.order]
		local pa, pb = model:FindFirstChild(a, true) :: BasePart?, model:FindFirstChild(b, true) :: BasePart?
		if pa and pb then
			local fileD = v3(rig.parts[b].centre) - v3(rig.parts[a].centre)
			local haveD = pb.Position - pa.Position
			local mirrored = Vector3.new(-fileD.X, fileD.Y, -fileD.Z)
			halfTurn = (haveD - mirrored).Magnitude < (haveD - fileD).Magnitude
		end
	end
	local turn = if halfTurn then CFrame.Angles(0, math.pi, 0) else CFrame.identity
	local feet = CFrame.new(first.Position - (if halfTurn then Vector3.new(-c1.X, c1.Y, -c1.Z) else c1))
	local rootCentre = v3(rig.root.centre)
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		local p = Instance.new("Part")
		p.Name = "HumanoidRootPart"
		p.Size = v3(rig.root.size)
		p.Transparency = 1
		p.CanCollide = false
		p.Parent = model
		root = p
	end
	assert(root)
	root.CFrame = feet * CFrame.new(rootCentre)
	for _, name in rig.order do
		local spec: PartSpec = rig.parts[name]
		local part = model:FindFirstChild(name, true) :: BasePart?
		assert(part, "missing part " .. name .. " in the imported model")
		part.Parent = model
		part.Anchored = false
		part.CanCollide = false
		part.Massless = true
		part.CFrame = feet * CFrame.new(v3(spec.centre)) * turn
	end
	for _, name in rig.order do
		local spec: PartSpec = rig.parts[name]
		local m = Instance.new("Motor6D")
		m.Name = spec.joint
		m.Part0 = if spec.parent == "HumanoidRootPart" then root else model:FindFirstChild(spec.parent) :: BasePart
		m.Part1 = model:FindFirstChild(name) :: BasePart
		-- a turned Part0 (every part but the root) needs the same turn undone on C0
		m.C0 = (if spec.parent == "HumanoidRootPart" then CFrame.identity else turn:Inverse()) * CFrame.new(v3(spec.C0))
		m.C1 = turn:Inverse() * CFrame.new(v3(spec.C1)) -- Part1 = J * C1^-1 = (unturned frame) * turn
		m.Parent = m.Part1
	end
	for _, name in rig.glow do -- e.g. the wraith's Eyes: plain glow, no maps
		local p = model:FindFirstChild(name) :: BasePart?
		if p then
			p.Material = Enum.Material.Neon
			p.Color = Color3.fromRGB(150, 105, 230)
			p.Transparency = 0.15
		end
	end
	root.Anchored = false
	root.CanCollide = true -- the body's only collider (walls, the floor ray uses HipHeight); limbs never collide
	model.PrimaryPart = root
	model:SetAttribute("ImportHalfTurn", halfTurn)
	return model
end

-- One KeyframeSequence per animation. Every keyframe carries a Pose for every part (identity where unkeyed) so
-- Roblox interpolates exactly like the Blender curves (Cubic InOut). Markers sit on the keyframe at their time.
function EnemyRigBuilder.MakeSequences(data: any): { [string]: KeyframeSequence }
	local rig = data.rig
	local out = {}
	for animName, a in data.anims do
		local seq = Instance.new("KeyframeSequence")
		seq.Name = animName
		seq.Loop = a.loop
		seq.Priority = (Enum.AnimationPriority :: any)[a.priority]
		for _, kf in a.keyframes do
			local k = Instance.new("Keyframe")
			k.Time = kf.t
			local poses: { [string]: Pose } = {}
			local rootPose = Instance.new("Pose")
			rootPose.Name = "HumanoidRootPart"
			rootPose.Weight = 0
			rootPose.Parent = k
			poses.HumanoidRootPart = rootPose
			for _, name in rig.order do
				local p = Instance.new("Pose")
				p.Name = name
				p.EasingStyle = Enum.PoseEasingStyle.Cubic
				p.EasingDirection = Enum.PoseEasingDirection.InOut
				local s = kf.poses[name]
				if s then
					p.CFrame = CFrame.new(s.pos[1], s.pos[2], s.pos[3], s.quat[1], s.quat[2], s.quat[3], s.quat[4])
				end
				poses[name] = p
			end
			for _, name in rig.order do
				poses[name].Parent = poses[rig.parts[name].parent]
			end
			for _, mk in a.markers do
				if math.abs(mk.t - kf.t) < 1 / 60 then
					local marker = Instance.new("KeyframeMarker")
					marker.Name = mk.name
					k:AddMarker(marker)
				end
			end
			k.Parent = seq
		end
		out[animName] = seq
	end
	return out
end

return EnemyRigBuilder
