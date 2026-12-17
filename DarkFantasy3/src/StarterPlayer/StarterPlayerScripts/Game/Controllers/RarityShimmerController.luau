--[[
	RarityShimmerController — slides every "RarityShimmer" gradient (RarityText) along its text so
	the top rarities' names (Shimmer = true in UIConfig.Rarities) sweep with colour. Speed in
	UIConfig.RarityShimmer. The tagged set is kept from the tag signals, and hidden gradients (not on a visible
	GuiObject) are skipped.
]]
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local UIConfig = require(ReplicatedStorage.Shared.Config.UIConfig)
local RarityText = require(ReplicatedStorage.Shared.Modules.RarityText)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)

local RarityShimmerController = {}

local gradients = {} -- gradient -> true

function RarityShimmerController.Start()
	CollectionService:GetInstanceAddedSignal(RarityText.Tag):Connect(function(gradient)
		gradients[gradient] = true
	end)
	CollectionService:GetInstanceRemovedSignal(RarityText.Tag):Connect(function(gradient)
		gradients[gradient] = nil
	end)
	for _, gradient in CollectionService:GetTagged(RarityText.Tag) do
		gradients[gradient] = true
	end
	Scheduler.Bind("RarityShimmer", "Gui", function()
		-- Offset runs -1 -> 1 so the whole gradient passes across; stops wrap so it loops cleanly.
		local offset = Vector2.new((os.clock() * UIConfig.RarityShimmer.Speed) % 2 - 1, 0)
		for gradient in gradients do
			local host = gradient.Parent
			if host and host:IsA("GuiObject") and host.Visible then
				gradient.Offset = offset
			end
		end
	end)
end

return RarityShimmerController
