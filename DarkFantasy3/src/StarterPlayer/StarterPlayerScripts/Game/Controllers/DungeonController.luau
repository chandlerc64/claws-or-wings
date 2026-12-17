--[[
	DungeonController - the client side of a dungeon run (DungeonService decides everything; DungeonConfig).
	Turns DungeonEvent into the game's one notification look (NotifyController): a live "Descending in N" toast while
	the party gathers at the gate, a banner on landing, the boss's name as you step into the Sanctum, and the results
	(gold, items, kills, time) with the count back up to the village.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.DungeonConfig)
local GearItems = require(ReplicatedStorage.Shared.Modules.GearItems)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local NotifyController = require(script.Parent.NotifyController)

local DungeonController = {}

local Em = NotifyController.Em
local gatherToast: Frame?
local gatherToken = 0

local function dropGather()
	gatherToken += 1
	if gatherToast then
		NotifyController.Dismiss(gatherToast)
		gatherToast = nil
	end
end

local function gather(seconds: number, count: number)
	dropGather()
	local token = gatherToken
	local function text(left: number): string
		local who = if count > 1 then `{count} descend` else "Descending"
		return `{who} in {Em(tostring(left), "Info")}`
	end
	gatherToast = NotifyController.Toast(text(seconds), "Info", true)
	task.spawn(function()
		for left = seconds - 1, 1, -1 do
			task.wait(1)
			if token ~= gatherToken or not gatherToast then
				return
			end
			local label = gatherToast:FindFirstChild("Text") :: TextLabel?
			if label then
				label.Text = text(left)
			end
		end
	end)
end

local function itemName(id: string): string
	local item = GearItems.Get(id)
	return if item then item.Name else (string.gsub(id, "(%l)(%u)", "%1 %2"))
end

local function cleared(payload)
	NotifyController.Banner("CRYPT CLEARED", Config.BannerMotion)
	NotifyController.Toast(`+{Em(tostring(payload.Gold), "Success")} gold`, "Success")
	for _, item in payload.Items or {} do
		NotifyController.Toast(`{Em(itemName(item.Id), "Success")} x{item.Qty}`, "Success")
	end
	local minutes, seconds = payload.Seconds // 60, payload.Seconds % 60
	NotifyController.Toast(`{payload.Kills} slain in {minutes}:{string.format("%02d", seconds)}`, "Info")
	task.delay(math.max(0, (payload.ReturnIn or 0) - 3), function()
		NotifyController.Toast("Climbing out", "Info")
	end)
end

function DungeonController.Start()
	Net.Get("DungeonEvent"):Connect(function(payload)
		local kind = payload.Kind
		if kind == "Gather" then
			gather(payload.Seconds, payload.Count)
		elseif kind == "Start" then
			dropGather()
			task.delay(0.6, function() -- after the fade in
				NotifyController.Banner("THE SUNKEN CRYPT", Config.BannerMotion)
				NotifyController.Toast(`{Em(tostring(payload.Rooms), "Info")} chambers below`, "Info")
			end)
		elseif kind == "Boss" then
			NotifyController.Banner(string.upper(payload.Name), Config.BannerMotion)
		elseif kind == "Cleared" then
			cleared(payload)
		elseif kind == "Left" then
			dropGather()
			if payload.Why == "Died" then
				NotifyController.Toast("The crypt claims you", "Error")
			end
		end
	end)
end

return DungeonController
