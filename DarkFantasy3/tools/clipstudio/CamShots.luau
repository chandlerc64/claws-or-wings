--[[
	CamShots: scripted camera moves for recording TikTok clips during a Studio playtest.
	Run the file's source in the CLIENT datamodel (execute_luau); it installs _G.CamShots.
	The camera is re-forced to Scriptable every frame because execute_luau resets CameraType between calls.

	_G.CamShots.orbit(focus, radius, height, seconds, turns)  -- focus: Vector3 | Instance
	_G.CamShots.dolly(fromCF, toCF, seconds)                    -- eased move between two CFrames
	_G.CamShots.follow(instance, offset: Vector3, seconds)      -- chase cam that looks at the target
	_G.CamShots.hud(false)                                      -- hide every ScreenGui (true restores)
	_G.CamShots.stop()                                          -- hand the camera back
]]

local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")

local BIND = "ClipStudioCam"
local CamShots = {}
local hidden = {}

local function position(target)
	if typeof(target) == "Vector3" then
		return target
	end
	return target:IsA("Model") and target:GetBoundingBox().Position or target.Position
end

local function run(seconds, frame)
	local camera = workspace.CurrentCamera
	local start = os.clock()
	RunService:UnbindFromRenderStep(BIND)
	RunService:BindToRenderStep(BIND, Enum.RenderPriority.Last.Value + 1, function()
		local alpha = math.clamp((os.clock() - start) / seconds, 0, 1)
		camera.CameraType = Enum.CameraType.Scriptable
		camera.CFrame = frame(alpha)
	end)
end

function CamShots.orbit(focus, radius, height, seconds, turns)
	run(seconds, function(alpha)
		local centre = position(focus)
		local angle = alpha * math.pi * 2 * (turns or 0.5)
		local eye = centre + Vector3.new(math.cos(angle) * radius, height, math.sin(angle) * radius)
		return CFrame.lookAt(eye, centre)
	end)
end

function CamShots.dolly(fromCF, toCF, seconds)
	run(seconds, function(alpha)
		return fromCF:Lerp(toCF, TweenService:GetValue(alpha, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut))
	end)
end

function CamShots.follow(instance, offset, seconds)
	run(seconds, function()
		local target = position(instance)
		return CFrame.lookAt(target + offset, target)
	end)
end

function CamShots.hud(visible)
	local gui = Players.LocalPlayer:WaitForChild("PlayerGui")
	if visible then
		for screen in hidden do
			screen.Enabled = true
		end
		table.clear(hidden)
		return
	end
	for _, screen in gui:GetChildren() do
		if screen:IsA("ScreenGui") and screen.Enabled then
			hidden[screen] = true
			screen.Enabled = false
		end
	end
end

function CamShots.stop()
	RunService:UnbindFromRenderStep(BIND)
	workspace.CurrentCamera.CameraType = Enum.CameraType.Custom
end

_G.CamShots = CamShots
return "CamShots installed"
