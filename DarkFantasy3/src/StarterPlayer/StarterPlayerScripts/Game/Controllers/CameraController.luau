--[[
	CameraController — first-person default with a third-person toggle (CameraConfig).
	The toggle is an Input Action System action (keyboard + gamepad binding), so it works on every device
	without ContextActionService. The view is a saved setting (CameraConfig.SettingKey, the Settings window's Camera
	row): applied when the snapshot lands and on every change; the toggle key saves the new view too.
	While a ClientState menu is open, a zero-size Modal button frees the first-person mouse so the window can be
	clicked (CameraConfig.FreeMouseInMenus). Holding CameraConfig.FreeMouseKey frees it too (buttons that are not
	windows). Each reason is one entry in a request table, so any number can hold the mouse without clobbering the
	others; the button shows while any is held.
	  CameraController.SetView("First" | "Third")
	  CameraController.RequestMouse(owner, on)   hold / release the free mouse under a name of your own
	  CameraController.MouseFree() -> boolean    true while any request is held (a click is then UI, not a swing)
]]
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.CameraConfig)
local ClientState = require(script.Parent.Parent.State.ClientState)

local CameraController = {}

local player = Players.LocalPlayer
local view = Config.Default
local mouseRequests: { [string]: boolean } = {}
local mouseButton: TextButton? = nil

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
		ClientState.SetSetting(Config.SettingKey, view)
	end)
end

local function refreshMouse()
	if mouseButton then
		mouseButton.Visible = next(mouseRequests) ~= nil
	end
end

function CameraController.RequestMouse(owner: string, on: boolean)
	mouseRequests[owner] = if on then true else nil
	refreshMouse()
end

function CameraController.MouseFree(): boolean
	return next(mouseRequests) ~= nil
end

-- A visible Modal GuiButton is Roblox's way to free the mouse in LockFirstPerson; zero size so it takes no clicks.
local function buildMouseFree()
	local gui = Instance.new("ScreenGui")
	gui.Name = "MenuMouse"
	gui.ResetOnSpawn = false
	local button = Instance.new("TextButton")
	button.Name = "Free"
	button.Modal = true
	button.Size = UDim2.fromOffset(0, 0)
	button.BackgroundTransparency = 1
	button.Text = ""
	button.Visible = false
	button.Parent = gui
	gui.Parent = player:WaitForChild("PlayerGui")
	mouseButton = button
	ClientState.On("Menu", function(name: string?)
		CameraController.RequestMouse("Menu", name ~= nil)
	end)
	CameraController.RequestMouse("Menu", ClientState.MenuOpen() ~= nil) -- a window opened before this ran
	local key = Config.FreeMouseKey
	if key then
		local context = Instance.new("InputContext")
		context.Name = "MouseFreeContext"
		local action = Instance.new("InputAction")
		action.Name = "FreeMouse"
		action.Type = Enum.InputActionType.Bool
		local binding = Instance.new("InputBinding")
		binding.KeyCode = key
		binding.Parent = action
		action.Parent = context
		context.Parent = player:WaitForChild("PlayerScripts")
		action.Pressed:Connect(function()
			CameraController.RequestMouse("Key", true)
		end)
		action.Released:Connect(function()
			CameraController.RequestMouse("Key", false)
		end)
		-- Alt-Tab away with the key down never sends the release: drop the hold when the window loses focus.
		UserInputService.WindowFocusReleased:Connect(function()
			CameraController.RequestMouse("Key", false)
		end)
	end
end

function CameraController.Start()
	buildToggle()
	if Config.FreeMouseInMenus then
		buildMouseFree()
	end
	apply()
	-- the saved view (the Settings window, or the toggle key in an earlier session): on join once the snapshot lands,
	-- and on every change
	local function applySaved()
		local saved = ClientState.Settings[Config.SettingKey]
		if saved and saved ~= view then
			CameraController.SetView(saved)
		end
	end
	ClientState.On("Settings", applySaved)
	applySaved() -- the snapshot may have landed while Start waited for PlayerGui
	player.CharacterAdded:Connect(function()
		task.defer(apply)
	end)
end

return CameraController
