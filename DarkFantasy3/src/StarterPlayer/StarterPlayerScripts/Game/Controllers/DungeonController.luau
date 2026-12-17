--[[
	DungeonController - the client side of a dungeon run (DungeonService decides everything; DungeonConfig).
	Turns DungeonEvent into the game's one notification look (NotifyController): a live "Descending in N" toast while
	the party gathers at the gate, a banner on landing, the boss's name as you step into the Sanctum, and the results
	window (DungeonConfig.Results: the pack's Daily window, one day card each for the gold, every item, the kills and the
	time), which closes itself as everyone climbs back up to the village.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.DungeonConfig)
local GearConfig = require(ReplicatedStorage.Shared.Config.GearConfig)
local IconPick = require(ReplicatedStorage.Shared.Modules.IconPick)
local Items = require(ReplicatedStorage.Shared.Modules.Items)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local NumberFormat = require(ReplicatedStorage.Shared.Modules.NumberFormat)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local ClientState = require(script.Parent.Parent.State.ClientState)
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

-- Results window ----------------------------------------------------------------------------------------------
local R = Config.Results
local results -- { Window, Body }
local closeToken = 0
local lost = "The crypt claims you" -- the current run's death toast (DungeonEvent Start sends its kit's Lost)

local function buildResults()
	local window = UiPack.Window(R.Menu, { OnClose = ClientState.CloseMenu })
	window:SetTitle(R.Title)
	local body = window.Panel.Main
	for _, child in body:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	local layout = body:FindFirstChildOfClass("UIListLayout") :: UIListLayout
	layout.FillDirection, layout.Wraps = Enum.FillDirection.Horizontal, true
	layout.HorizontalAlignment, layout.VerticalAlignment = Enum.HorizontalAlignment.Center, Enum.VerticalAlignment.Center
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	results = { Window = window, Body = body }
	ClientState.RegisterMenu(R.Menu, function()
		window:Open()
	end, function()
		window:Close()
	end)
end

local function card(order: number, label: string, icon: string, value: string, color: Color3?)
	local c = UiPack.DayCard(false, { Name = "Card" .. order, Size = R.CardSize, LayoutOrder = order, Parent = results.Body })
	UiPack.Text(c.Day, label)
	c.Icon.Image = icon
	UiPack.Text(c.ItemName, value)
	if color then
		c.ItemName.TextColor3 = color
		local top = c.ItemName:FindFirstChild("Color")
		if top then
			top.TextColor3 = color
		end
	end
	c.Claim.Visible = false
	c.Icon.Size, c.Icon.Position = R.Icon.Size, R.Icon.Position
	c.ItemName.Size, c.ItemName.Position = R.Value.Size, R.Value.Position
end

local function cleared(payload)
	local title = payload.Title or R.Title
	results.Window:SetTitle(title)
	NotifyController.Banner(title, Config.BannerMotion)
	for _, child in results.Body:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	local C = R.Cards
	card(1, C.Gold.Label, IconPick.Image(C.Gold.Icon), string.format(C.Gold.Value, NumberFormat.Commas(payload.Gold)))
	for i, entry in payload.Items or {} do
		local item = Items.Get(entry.Id)
		local name = if entry.Qty > 1 then `{item.Name} x{entry.Qty}` else item.Name
		local icon = IconPick.Image(if item.Kind == "Potion" then item.Icon else GearConfig.SlotIcons[item.Slot])
		card(1 + i, C.Item.Label, icon, string.format(C.Item.Value, name), item.Color)
	end
	local n = 2 + #(payload.Items or {})
	card(n, C.Kills.Label, IconPick.Image(C.Kills.Icon), string.format(C.Kills.Value, payload.Kills))
	card(n + 1, C.Time.Label, IconPick.Image(C.Time.Icon), string.format(C.Time.Value, payload.Seconds // 60, payload.Seconds % 60))
	-- after the banner has fully faded (In + Hold + Out): opening at In + Hold drew the fading title over the window
	-- for ~1 s (release playtest run 828, stop 11)
	local M = Config.BannerMotion
	task.delay(M.In + M.Hold + M.Out, function()
		ClientState.OpenMenu(R.Menu)
	end)
	closeToken += 1
	local token = closeToken
	task.delay(math.max(0, (payload.ReturnIn or 0) - 3), function()
		if token == closeToken then
			NotifyController.Toast("Climbing out", "Info")
		end
	end)
	-- keep the rewards up until just before the return portal fades the screen
	task.delay(math.max(0, (payload.ReturnIn or 0) - R.CloseBeforeReturn), function()
		if token == closeToken and ClientState.MenuOpen() == R.Menu then
			ClientState.CloseMenu()
		end
	end)
end

function DungeonController.Start()
	buildResults()
	Net.Get("DungeonEvent"):Connect(function(payload)
		local kind = payload.Kind
		if kind == "Gather" then
			gather(payload.Seconds, payload.Count)
		elseif kind == "Start" then
			dropGather()
			lost = payload.Lost or lost
			local name = string.upper(payload.Name or "The Sunken Crypt")
			task.delay(0.6, function() -- after the fade in
				NotifyController.Banner(name, Config.BannerMotion)
				NotifyController.Toast(`{Em(tostring(payload.Rooms), "Info")} chambers below`, "Info")
			end)
		elseif kind == "Boss" then
			NotifyController.Banner(string.upper(payload.Name), Config.BannerMotion)
		elseif kind == "Cleared" then
			cleared(payload)
		elseif kind == "Left" then
			dropGather()
			if payload.Why == "Died" then
				NotifyController.Toast(lost, "Error")
			end
		end
	end)
end

return DungeonController
