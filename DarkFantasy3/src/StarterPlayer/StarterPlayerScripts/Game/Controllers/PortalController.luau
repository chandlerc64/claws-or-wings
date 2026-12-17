--[[
	PortalController - the fade to black around a portal move (PortalService fires PortalEvent Out, moves the
	character, then In). Timings and colour: PortalConfig.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local PortalConfig = require(ReplicatedStorage.Shared.Config.PortalConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local ClientState = require(script.Parent.Parent.State.ClientState)

local PortalController = {}

local veil: Frame

local function fadeTo(transparency: number, time: number)
	TweenService:Create(veil, TweenInfo.new(time, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), {
		BackgroundTransparency = transparency,
	}):Play()
end

function PortalController.Start()
	Net.Get("PortalEvent"):Connect(function(payload)
		ClientState.Emit("PortalPhase", payload) -- LightingController times the grade swap to the black
		if payload.Phase == "Out" then
			fadeTo(0, PortalConfig.FadeOut)
		elseif payload.Phase == "In" then
			fadeTo(1, PortalConfig.FadeIn)
		end
	end)
	local screen = UiPack.Screen("PortalFade", 50)
	screen.IgnoreGuiInset = true
	screen.ScreenInsets = Enum.ScreenInsets.None
	veil = Instance.new("Frame")
	veil.Name = "Veil"
	veil.Size = UDim2.fromScale(1, 1)
	veil.BorderSizePixel = 0
	veil.BackgroundColor3 = PortalConfig.FadeColor
	veil.BackgroundTransparency = 1
	veil.Active = false
	veil.Parent = screen
end

return PortalController
