--[[
	CameraController — first-person default with a third-person toggle (CameraConfig).
	The toggle is an Input Action System action (keyboard + gamepad binding), so it works on every device
	without ContextActionService. Client-only: the view is a local preference, nothing to replicate.
	  CameraController.SetView("First" | "Third")
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.CameraConfig)

local CameraController = {}

local player = Players.LocalPlayer
local view = Config.Default

local function apply()
	if view == "First" then
		player.CameraMode = Enum.CameraMode.LockFirstPerson
	else
		player.CameraMode = Enum.CameraMode.Classic
		player.CameraMinZoomDistance = Config.Third.MinZoom
		player.CameraMaxZoomDistance = Config.Third.MaxZoom
	end
	local cam = workspace.CurrentCamera
	if cam then
		cam.FieldOfView = Config.FieldOfView
	end
	player:SetAttribute(Config.Attribute, view)
end

function CameraController.SetView(newView: string)
	view = newView == "Third" and "Third" or "First"
	apply()
end

local function buildToggle()
	local context = Instance.new("InputContext")
	context.Name = "CameraContext"
	local action = Instance.new("InputAction")
	action.Name = "ToggleView"
	action.Type = Enum.InputActionType.Bool
	for _, key in { Config.Toggle.Keyboard, Config.Toggle.Gamepad } do
		local binding = Instance.new("InputBinding")
		binding.KeyCode = key
		binding.Parent = action
	end
	action.Parent = context
	context.Parent = player:WaitForChild("PlayerScripts")
	action.Pressed:Connect(function()
		CameraController.SetView(view == "First" and "Third" or "First")
	end)
end

function CameraController.Start()
	buildToggle()
	apply()
	player.CharacterAdded:Connect(function()
		task.defer(apply)
	end)
end

return CameraController
