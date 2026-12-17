--[[
	shotcam_r15.luau - third-person armour shots in a DF3 playtest (robloxstudio eval_client_runtime, client-1).
	Paste once per playtest; then drive it with _G.SC from later evals and capture_screenshot after each:
		_G.SC.hud(false)                                   -- hide every ScreenGui (restore with hud(true))
		_G.SC.place(x, z, yawDeg)                          -- stand on the ground there, AutoRotate off
		_G.SC.set(eyeOffset, lookOffset, fov)              -- camera in HumanoidRootPart space (-Z = in front)
		_G.SC.fixedBase = someCFrame                       -- frame an NPC instead (nil = the player)
		_G.SC.walk = true ... _G.SC.freeze(true)           -- mid-stride: walk ~0.95 s, then freeze tracks + anchor
		_G.SC.loadSwings(class)                            -- attack clips of that class (Ironbound / Wizard / Rogue)
		_G.SC.pose(i, t)                                   -- attack i of the loaded class frozen at t s
		_G.SC.off()                                        -- back to the game camera (first person)
	Spots used in run 890: open square (-8, 74, yaw 200), lantern (-37, 26, yaw 160), walk from (-60, 45, yaw -90),
	Smith = workspace.ShopKeepers.Smith.HumanoidRootPart.CFrame with eye (-3, 0.8, -10.5).
	Full body: eye (0, 0.6, -13.5) look (0, -0.6, 0) fov 42; back z = +13.5; 3/4 (-8.5, 0.6, -10.5); helm (-1.6, 2, -4.6)
	-> (0, 1.75, 0) fov 40. Swing keys: 1 @ 0.1 from (3.5, 2.2, 5.5); 2 @ 0.2 from (-5.5, 3, 6.5); 3 @ 0.25 from
	(-4.5, 1.5, -6.5) and @ 0.05 from (1.5, 1.8, -6).
	Gotcha: CFrame.lookAt takes Vector3s; an error inside a RenderStep bind spams the log every frame and pushes the
	game's own lines out of get_runtime_logs (restart the playtest to read them clean).
]]
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local player = Players.LocalPlayer
local camera = workspace.CurrentCamera
_G.SC = _G.SC or {}
local S = _G.SC

pcall(function()
	RunService:UnbindFromRenderStep("ShotCam")
	RunService:UnbindFromRenderStep("ShotWalk")
end)
RunService:BindToRenderStep("ShotCam", Enum.RenderPriority.Last.Value + 5, function()
	local character = player.Character
	if not character or not S.cf then
		return
	end
	camera.CameraType = Enum.CameraType.Scriptable
	local base = S.fixedBase or character.HumanoidRootPart.CFrame
	local at = (base * S.lookOff).Position
	camera.CFrame = CFrame.lookAt((base * S.eyeOff).Position, at)
	camera.Focus = CFrame.new(at)
	camera.FieldOfView = S.fov
	for _, part in character:GetDescendants() do
		if part:IsA("BasePart") then
			part.LocalTransparencyModifier = 0
		end
	end
end)
RunService:BindToRenderStep("ShotWalk", Enum.RenderPriority.Last.Value, function()
	local character = player.Character
	if S.walk and character then
		character.Humanoid:Move(character.HumanoidRootPart.CFrame.LookVector, false)
	end
end)

function S.set(eye: Vector3, look: Vector3, fov: number?)
	S.eyeOff, S.lookOff, S.fov, S.cf = CFrame.new(eye), CFrame.new(look), fov or 45, true
end

function S.off()
	S.cf = nil
	camera.CameraType = Enum.CameraType.Custom
	camera.FieldOfView = 70
end

function S.hud(on: boolean)
	S.hidden = S.hidden or {}
	if on then
		for _, gui in S.hidden do
			gui.Enabled = true
		end
		S.hidden = {}
	else
		for _, gui in player.PlayerGui:GetChildren() do
			if gui:IsA("ScreenGui") and gui.Enabled then
				gui.Enabled = false
				table.insert(S.hidden, gui)
			end
		end
	end
end

function S.place(x: number, z: number, yaw: number)
	local character = player.Character
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { character }
	params.FilterType = Enum.RaycastFilterType.Exclude
	local hit = workspace:Raycast(Vector3.new(x, 200, z), Vector3.new(0, -400, 0), params)
	local y = (hit and hit.Position.Y or 10) + character.Humanoid.HipHeight + character.HumanoidRootPart.Size.Y / 2
	character.Humanoid.AutoRotate = false
	character:PivotTo(CFrame.new(x, y, z) * CFrame.Angles(0, math.rad(yaw), 0))
end

function S.freeze(on: boolean)
	local character = player.Character
	for _, track in character.Humanoid.Animator:GetPlayingAnimationTracks() do
		track:AdjustSpeed(if on then 0 else 1)
	end
	character.HumanoidRootPart.Anchored = on
end

-- Attack clips per class (CombatAnimConfig ids); S.loadSwings(class) reloads them on the current character (call it
-- after a class switch or a respawn: the tracks belong to the old Animator).
S.SWINGS = {
	Ironbound = { 107662033124819, 88135627870163, 105735540472199 }, -- IronboundSwing1..3
	Wizard = { 77945582103702, 122274047316383 }, -- WizardBolt, WizardNova
	Rogue = { 72277678106552, 108515515355282, 126755458018469, 97797085500019 }, -- RogueStab1..4
}
function S.loadSwings(class: string?)
	for _, track in S.tracks or {} do
		track:Stop(0)
	end
	S.tracks = {}
	for i, id in S.SWINGS[class or "Ironbound"] do
		local animation = Instance.new("Animation")
		animation.AnimationId = "rbxassetid://" .. id
		local track = player.Character.Humanoid.Animator:LoadAnimation(animation)
		track.Priority = Enum.AnimationPriority.Action4
		S.tracks[i] = track
	end
end
S.loadSwings(player.Character:GetAttribute("Outfit"))

function S.pose(i: number, t: number)
	local animator = player.Character.Humanoid.Animator
	for _, track in animator:GetPlayingAnimationTracks() do
		if track.Name == "JumpAnim" or track.Name == "FallAnim" or track.Name == "WalkAnim" or track.Name == "RunAnim" then
			track:Stop(0)
		end
	end
	for j, track in S.tracks do
		if j ~= i and track.IsPlaying then
			track:Stop(0)
		end
	end
	local track = S.tracks[i]
	if not track.IsPlaying then
		track:Play(0, 1, 0)
	end
	track.TimePosition = t
	for _, other in animator:GetPlayingAnimationTracks() do
		other:AdjustSpeed(0)
	end
	player.Character.HumanoidRootPart.Anchored = true
end

S.hud(false)
return "ShotCam ready"
