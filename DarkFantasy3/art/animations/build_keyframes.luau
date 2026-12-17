--[[
	build_keyframes - turns attacks.json (build_attacks.py) into KeyframeSequences, in Studio Edit mode.
	Run through execute_luau / the command bar with the JSON text in `JSON` (e.g. HttpService:GetAsync from a local
	file server, or pasted): makes ServerStorage.DF3_AttackAnims with one KeyframeSequence per clip, named as in the
	JSON, Priority Action3, each with a "Hit" KeyframeMarker at the clip's contact time.

	Pose tree: HumanoidRootPart (weight 0) > LowerTorso > UpperTorso > limbs; each Pose.CFrame is the transform of
	the joint whose Part1 is that part (LowerTorso also carries the hip offset). An _Upper clip leaves the legs out
	and gives LowerTorso weight 0, so a walk keeps the legs and hips.

	Upload (Atlas, on the place owner's account), per sequence:
	  AssetService:CreateAssetAsync(seq, Enum.AssetType.Animation, { Name = "DF3_" .. seq.Name, CreatorType = ..., CreatorId = ... })
	then copy the returned ids into AnimationConfig.Clips[name].Id.
]]
local HttpService = game:GetService("HttpService")
local ServerStorage = game:GetService("ServerStorage")

local PART = { -- joint name -> the part it moves (its Part1) and that part's parent part
	Root = { "LowerTorso", "HumanoidRootPart" },
	Waist = { "UpperTorso", "LowerTorso" },
	Neck = { "Head", "UpperTorso" },
	LeftShoulder = { "LeftUpperArm", "UpperTorso" },
	LeftElbow = { "LeftLowerArm", "LeftUpperArm" },
	LeftWrist = { "LeftHand", "LeftLowerArm" },
	RightShoulder = { "RightUpperArm", "UpperTorso" },
	RightElbow = { "RightLowerArm", "RightUpperArm" },
	RightWrist = { "RightHand", "RightLowerArm" },
	LeftHip = { "LeftUpperLeg", "LowerTorso" },
	LeftKnee = { "LeftLowerLeg", "LeftUpperLeg" },
	LeftAnkle = { "LeftFoot", "LeftLowerLeg" },
	RightHip = { "RightUpperLeg", "LowerTorso" },
	RightKnee = { "RightLowerLeg", "RightUpperLeg" },
	RightAnkle = { "RightFoot", "RightLowerLeg" },
}

local function rotation(m, position: Vector3): CFrame
	return CFrame.new(position.X, position.Y, position.Z, m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8], m[9])
end

local function keyframe(clip, key): Keyframe
	local frame = Instance.new("Keyframe")
	frame.Time = key.T
	local poses = {}
	local root = Instance.new("Pose")
	root.Name, root.Weight = "HumanoidRootPart", 0
	root.Parent = frame
	poses.HumanoidRootPart = root
	local function pose(part: string): Pose
		if poses[part] then
			return poses[part]
		end
		local joint
		for name, p in PART do
			if p[1] == part then
				joint = name
			end
		end
		local p = Instance.new("Pose")
		p.Name = part
		p.EasingStyle = Enum.PoseEasingStyle.Linear
		local m = key.J[joint]
		if m then
			local at = if part == "LowerTorso" then Vector3.new(key.Root[1], key.Root[2], key.Root[3]) else Vector3.zero
			p.CFrame = rotation(m, at)
		else
			p.Weight = 0 -- an _Upper clip's LowerTorso: only there to carry the chest
		end
		p.Parent = pose(PART[joint][2])
		poses[part] = p
		return p
	end
	for joint in key.J do
		pose(PART[joint][1])
	end
	pose("UpperTorso")
	return frame
end

return function(JSON: string): Folder
	local data = HttpService:JSONDecode(JSON)
	local folder = ServerStorage:FindFirstChild("DF3_AttackAnims") or Instance.new("Folder")
	folder.Name = "DF3_AttackAnims"
	for _, clip in data.Clips do
		local old = folder:FindFirstChild(clip.Name)
		if old then
			old:Destroy()
		end
		local seq = Instance.new("KeyframeSequence")
		seq.Name = clip.Name
		seq.Loop = clip.Loop
		seq.Priority = Enum.AnimationPriority.Action3
		local hitDone = false
		for _, key in clip.Keys do
			local frame = keyframe(clip, key)
			if not hitDone and key.T >= clip.Hit - 1e-3 then
				hitDone = true
				local marker = Instance.new("KeyframeMarker")
				marker.Name = "Hit"
				marker.Parent = frame
			end
			frame.Parent = seq
		end
		seq.Parent = folder
	end
	folder.Parent = ServerStorage
	return folder
end
