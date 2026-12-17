--[[
	ui_previews.lua — fake-data previews of every pack-built window, for edit-mode screenshots (ui_preview.lua
	does the fresh-require swap). Nothing here touches save data, bridges or the LocalPlayer.
	  local run = loadstring(Http:GetAsync("http://127.0.0.1:34990/ui_previews.lua?" .. tick()))()
	  run(Http, "Rewards", { Tab = "Playtime" })   -- "Shop" | "Rewards" | "Rebirth" | "Upgrades" | "Settings"
	                                               -- | "ShopOffer" | "Clear"
	Views a game adds (an Index, its own upgrade rows) get a BUILD entry here in the game's copy.
	The built view is left in _G.__Preview (e.g. _G.__Preview:ScrollTo("Cash") for the shop).
]]
local function money(text: string, hex: string): string
	return ('<font color="#%s">%s</font>'):format(hex, text)
end

local BUILD = {}

function BUILD.Shop(req, root, opts)
	local Cfg, ShopMath, ShopView = req("Config.ShopUiConfig"), req("Modules.ShopMath"), req("Modules.PackViews.ShopView")
	local sections = {}
	for _, section in Cfg.Sections do
		local rows = {}
		for _, ids in section.Rows do
			local cards = {}
			for _, id in ids do
				local v = table.clone(Cfg.Cards[id])
				v.Id = id
				if v.Key then
					local d = ShopMath.Items[v.Key].Def
					v.Price, v.Title, v.Desc = d.Price, v.Title or d.Name, v.Desc or d.Desc or "Get $12.3K cash now!"
				end
				if v.Buttons then
					v.Buttons = table.clone(v.Buttons)
					for i, b in v.Buttons do
						v.Buttons[i] = table.clone(b)
						v.Buttons[i].Price = ShopMath.Items[b.Key].Def.Price
					end
				end
				table.insert(cards, v)
			end
			table.insert(rows, cards)
		end
		local copy = table.clone(section)
		copy.Rows = rows
		table.insert(sections, copy)
	end
	local view = ShopView.new({ Window = { Parent = root }, Sections = sections }, print)
	for id, odds in opts.Odds or {} do -- { [cardId] = { { Chance, Name, Art } } } for Offer cards
		view:SetOdds(id, odds)
	end
	for _, key in opts.Owned or {} do
		view:SetOwned(key, true)
	end
	view:Open(opts.Tab) -- Tab = the section to scroll to
	return view
end

function BUILD.Rewards(req, root, opts)
	local UC, RC, RewardsView = req("Config.RewardsUiConfig"), req("Config.RewardsConfig"), req("Modules.PackViews.RewardsView")
	local amounts = { money("$1.2K", "78ff6e"), money("10 Gems", "6ed2ff"), money("$4.8K", "78ff6e"), money("25 Gems", "6ed2ff"),
		money("$12K", "78ff6e"), money("50 Gems", "6ed2ff"), money("$50K", "78ff6e") .. " + " .. money("100 Gems", "6ed2ff") }
	local leads = { "Cash", "Gems", "Cash", "Gems", "Cash", "Gems" }
	local days, gifts = {}, {}
	for i = 1, 7 do
		days[i] = { Tag = "DAY " .. i, Amount = amounts[i], Art = UC.DayArt[i] or UC.Kinds[leads[i]].Art }
	end
	for i, g in RC.Playtime do
		gifts[i] = { Tag = g.Minutes .. " MIN", Amount = amounts[i], Art = UC.GiftArt }
	end
	local view = RewardsView.new({ Window = { Parent = root }, Days = days, Gifts = gifts, Session = { Tag = "PLAYTIME", Art = UC.SessionArt },
		OnClaimDaily = print, OnClaimGift = print, OnClaimAll = print })
	for i = 1, 7 do
		view:SetDay(i, if i <= 2 then "Claimed" elseif i == 3 then "Ready" elseif i == 4 then "Next" else "Locked", "5:12:03")
	end
	for i = 1, 6 do
		view:SetGift(i, if i == 1 then "Done" elseif i == 2 then "Ready" else "Wait", "4:1" .. i)
	end
	view:SetSession("12:34")
	view:SetBadge("Daily", 1)
	view:SetBadge("Playtime", 1)
	view:Open(opts.Tab)
	return view
end

function BUILD.Rebirth(req, root, opts)
	local view = req("Modules.PackViews.RebirthView").new({ Window = { Parent = root }, SkipPrice = 149, SkipNote = "[no cash needed]",
		OnRebirth = print, OnSkip = print })
	local ready = opts.Ready == true
	view:Set({ Now = "Rebirth 2", NowValue = "x2 Money", Next = "Rebirth 3", NextValue = "x2.5 Money", Need = "Requirements: $12.7M cash",
		Desc = "+20 Gems. Resets your cash and upgrades.", Share = if ready then 1 else 0.42, Ready = ready,
		Button = if ready then "Rebirth" else "Need $7.36M" })
	view:Open()
	return view
end

local function rows(req, root, menu, defs)
	local UpgradesView = req("Modules.PackViews.UpgradesView")
	local list = {}
	for _, def in defs do
		table.insert(list, { Key = def[1], Title = def[2], Icon = def[3], OnPress = print })
	end
	local view = UpgradesView.new(menu, { Window = { Parent = root }, Rows = list })
	for _, def in defs do
		view:SetRow(def[1], def[4])
	end
	view:Open()
	return view
end

function BUILD.Upgrades(req, root)
	local IconPick = req("Modules.IconPick")
	return rows(req, root, "Upgrades", {
		{ "Income", "Income", IconPick.Image("Cash"), { Title = "Income  Lv 3/25", Before = "+30%", After = "+40%", Button = "37 Gems", Color = "Green" } },
		{ "Speed", "Walk Speed", IconPick.Image("Boost"), { Title = "Walk Speed  Lv 0/10", Before = "+0", After = "+1", Button = "15 Gems", Color = "Gray" } },
		{ "Luck", "Luck", IconPick.Image("Gem"), { Title = "Luck  Lv 8/8", Before = "x2", After = "MAX", Button = "MAX", Color = "Purple" } },
	})
end

function BUILD.Settings(req, root)
	local S = req("Config.SettingsConfig")
	local defs = {}
	for i, row in S.Rows do
		defs[i] = { row.Key, row.Title, row.Icon, { Before = row.Desc, Button = if i == 2 then "OFF" else "ON", Color = if i == 2 then "Gray" else "Green" } }
	end
	return rows(req, root, "Settings", defs)
end

function BUILD.ShopOffer(req, root)
	local UiPack, ShopCards, Cfg, ShopMath = req("Modules.UiPack"), req("Modules.PackViews.ShopCards"), req("Config.ShopUiConfig"), req("Modules.ShopMath")
	local Shop = req("Config.ShopConfig")
	local window = UiPack.Window(Shop.Ui.OfferMenu, { Parent = root })
	local list = window.Panel.Scrolling
	for _, child in list:GetChildren() do
		if child:IsA("GuiObject") and child.Name ~= "_" then
			child:Destroy()
		end
	end
	list.CanvasSize, list.ScrollingEnabled, list.ScrollBarThickness = UDim2.fromScale(0, 1), false, 0
	local key = Shop.Offer.Key
	local v = table.clone(Cfg.Cards[key])
	v.Id, v.Price = key, ShopMath.Items[key].Def.Price
	ShopCards.new(list, 1, v, print, list).Card.Size = UDim2.fromScale(0.968, 0.92)
	window:Open()
	UiPack.Art.SetActive(list, true)
	return window
end

return function(Http, name: string, opts)
	local preview = loadstring(Http:GetAsync("http://127.0.0.1:34990/ui_preview.lua?" .. tick()))()
	if name == "Clear" then
		preview.Clear()
		return "cleared"
	end
	return preview.Show(name, function(req, root)
		_G.__Preview = BUILD[name](req, root, opts or {})
	end)
end
