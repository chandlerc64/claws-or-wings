--[[
	HudConfig — the game's OWN lean HUD, built from GameUI pack COMPONENTS (UiPack/Widgets: Square, Wide, Offer,
	Gift, Cash, Chip + Parts.StatRow). The pack's HUD frames are never cloned as a layout: every element below
	exists because the game has that feature (no repurposed pack slots: no level bar, season pass, stock shop,
	friend boost...). Utility / inventory buttons (Settings, inventory toggles) are TopbarPlus icons
	(TopbarConfig), never HUD squares.

	 [Gift in 3:12 ]
	 [    Shop     ]                         (Settings = TopbarPlus icon)
	 12 gems
	 $786 [+]                                [chip][chip]

	Groups are transparent frames in ScreenGui "Hud" (UiPack.Hud()), sized as a share of screen HEIGHT
	(SizeConstraint RelativeYY) so they keep their shape on every device; Position is screen scale. An
	element's Box (Size / Position) is a share of its group; a group with Pack (Left) places its buttons itself. Celebration targets and Tutorial gates use the
	paths Hud.<Group>.<Name> (UiPackConfig.Targets, TutorialConfig.Gates).
	  HudController        Buttons (every group: menu buttons, offers, badges, locks; slid away while a menu is open)
	  HudStatsController   Stats (main currencies over the cash count-up with "+$" floats)
	  HudStatusController  Status (bottom-right timer chips; HudStatusController.Row() takes a game's own chips)

	Button defs (Buttons.<Group> = a list; a game adds Right / Offers / Top groups): Name, Widget ("Wide" | "Square" | "Offer" | "Gift"), Text, Color (UiPackConfig palette),
	Icon, Box (not in a Pack group), and ONE action. A Menu button takes Text / Color / Icon from the window it opens
	(UiPackConfig.Menus[Menu].Title / Color / Icon) when you leave them out - leave them out: a button and its
	window must look the same (a differing Color / Icon warns, except a Tab shortcut). The action: Menu (+ Tab = the menu's context) | Buy = a ShopMath key (Shop system) |
	  Fire = a bridge name fired with {} (a game action its server handles, e.g. "GoSurface" = teleport home).
	  Price    = a ShopMath key whose Robux price fills an Offer / Gift button's price
	  HideWhen = a player attribute that hides the button while true (bought offers, owned passes)
	  ShowWhen = a player attribute that must be set for the button to show (a mode's HUD, e.g. "Training")
	  Label    = a ClientState event whose text retitles the button (a live "Gifts 4:59" countdown)
	  Owned    = { Attribute, Event, On, Off }: once that pass attribute is true a click emits the ClientState Event
	             instead of buying; the label reads On / Off from player attribute Attribute .. "On" (green while on)
	  Badge    = a ClientState event whose count shows on the red "!" bubble (Rewards emits "RewardsReady")
	  Lock     = a key of Locks: the button keeps its NORMAL colour (never grey); while locked a click toasts
	             the Locked text, and reaching the unlock toasts the Unlocked text once
	  Needs    = a controller name: the button is only built when that optional system is installed (Rebirth,
	             Codes, Index below); in a Pack group the others close up around a missing one
	  Attention = { Look, When? }: an AttentionConfig.Looks look (rays / wiggle / pulse / ring); on while player
	             attribute When is true, always on with no When. A game drives its own with
	             HudController.Attention(name):Set(on). The button is centre-anchored on its Box (the rays need it).
]]
local IconPick = require(script.Parent.Parent.Modules.IconPick)
local UiPackConfig = require(script.Parent.UiPackConfig)

local icon = IconPick.Image -- icon("Gem") etc. for game Stats rows
local _P = UiPackConfig.Icons -- P.Daily etc. for the button examples below (rename to `P` when you use it)

-- at(x, y, w, h) for Box values
local function at(x: number, y: number, w: number, h: number)
	return { Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(w, h) }
end

return {
	Groups = {
		-- Main menu buttons ALWAYS vertically centred on the LEFT edge (standing rule): AnchorPoint (0, 0.5) at Y 0.5.
		-- Pack: the group lays out only its INSTALLED buttons in rows (shares of the full group): a Wide (or any
		-- non-Square widget) takes a whole row; Squares share a row left to right, Squares per row, each Square wide,
		-- the leftover width split evenly between them. Empty rows collapse and the group shrinks about its anchor
		-- (Size is the height with every row present: 3 x Row + 2 x Gap = 1 here), so it stays centred.
		Left = { Size = UDim2.fromScale(0.27, 0.29), Position = UDim2.fromScale(0.012, 0.5), Anchor = Vector2.new(0, 0.5),
			Pack = { Row = 0.278, Gap = 0.083, Square = 0.298, Squares = 3 } },
		-- Bottom-left: ONLY the main currencies, packed tight, at the pack's proportions (never a huge cash).
		Stats = { Size = UDim2.fromScale(0.42, 0.14), Position = UDim2.fromScale(0.012, 0.975), Anchor = Vector2.new(0, 1) },
		-- Bottom-right: status chips (timers, live events), right-aligned.
		Status = { Size = UDim2.fromScale(0.52, 0.1), Position = UDim2.fromScale(0.988, 0.975), Anchor = Vector2.new(1, 1) },
		-- Right edge: the Tracker system's squares fill it (TrackerConfig.Slots); a game's Right buttons share it (grow it).
		-- Sized for two trackers (SAHE 0.079 x 0.192, 2026-10-11 Preston: "buttons ~20% smaller" -> 0.061 x 0.148).
		Right = { Size = UDim2.fromScale(0.061, 0.148), Position = UDim2.fromScale(0.99, 0.45), Anchor = Vector2.new(1, 0.5) },
		-- Dark Fantasy 3, bottom centre: the health / mana / stamina bars (VitalsController) and the potion squares above
		-- them (PotionController). Width = 0.62 screen heights (a ~470 px health bar on a 764 px screen).
		Vitals = { Size = UDim2.fromScale(0.62, 0.075), Position = UDim2.fromScale(0.5, 0.982), Anchor = Vector2.new(0.5, 1), MaxWidth = 0.6 },
		Potions = { Size = UDim2.fromScale(0.15, 0.067), Position = UDim2.fromScale(0.5, 0.89), Anchor = Vector2.new(0.5, 1) },
		-- Dark Fantasy 3, left edge: the party in your dungeon run (PartyController), one row per other member.
		Party = { Size = UDim2.fromScale(0.5, 0.64), Position = UDim2.fromScale(0.012, 0.18), Anchor = Vector2.new(0, 0) }, -- top-anchored: rows grow down from under the topbar
		-- Dark Fantasy 3, top centre: the tutorial's one objective line (TutorialController): STEP n / N, the step, SKIP.
		-- A fixed 64 px down, under Roblox's top bar (a fixed ~58 px band holding the Class / Gear / Settings icons): a
		-- Scale position sat inside that band on a phone (389 px tall) and the icons covered SKIP and the line's end.
		Tutorial = { Size = UDim2.fromScale(1.1, 0.105), Position = UDim2.new(0.5, 0, 0, 64), Anchor = Vector2.new(0.5, 0), MaxWidth = 0.62 },
		-- Any group may take MaxWidth = a cap as a share of the screen WIDTH (RelativeYY sizes follow the height, so on
		-- squarish screens a wide group runs into the middle; Log Rolling capped Stats at 0.19 under its level bar).
	},
	-- Touch devices (UserInputService.PreferredInput Touch): these groups grow by Scale (a UIScale about their anchor)
	-- so buttons are easy to tap. Stats / Status stay put: the thumbstick and jump button sit under the bottom corners.
	-- 2026-10-14 Steal A Halloween Egg (Preston: "make buttons bigger on mobile"). Add Right / Offers when a game has them.
	Touch = { Scale = 1.3, Groups = { "Left", "Tutorial" } }, -- DF3: Tutorial too, so its SKIP pill is a real tap target

	-- Left column (Groups.Left.Pack, so no Box): two wide buttons, then a row of squares for the optional systems
	-- (Needs). Missing systems leave no hole: rows close up and squares pack from the left. Add a button by listing
	-- it in order (a 4th square starts a new row: grow Groups.Left.Size by Row + Gap to keep the button size).
	-- EMPTY by default (Preston 2026-10-26: "no default hud, just what I ask in the build"): list only the buttons the
	-- user asked for. The shipped examples (Rewards / Shop / Rebirth / Codes / Index), copy what is asked:
	-- Buttons = { Left = {
	-- 	-- Rewards' label is the next playtime gift ("Gift in 3:12" / "Gift READY!"); a game with RewardsConfig.DailyOn may
	-- 	-- prefer Text = "Daily Rewards" and no Label.
	-- 	{ Name = "Rewards", Widget = "Wide", Text = "Rewards", Color = "Blue", Icon = P.Daily, Menu = "Rewards", Badge = "RewardsReady",
	-- 		Label = "PlaytimeNext", Needs = "RewardsController" },
	-- 	{ Name = "Shop", Widget = "Wide", Menu = "Shop" }, -- passes live INSIDE the shop (no Passes button)
	-- 	-- Rebirth lights up (AttentionConfig "Ready") while RebirthController's RebirthReady attribute is true.
	-- 	{ Name = "Rebirth", Widget = "Square", Menu = "Rebirth", Needs = "RebirthController",
	-- 		Attention = { Look = "Ready", When = "RebirthReady" } },
	-- 	-- Codes draws its own window (CodesConfig.Ui: Title "Codes", Blue), so its look is given here.
	-- 	{ Name = "Codes", Widget = "Square", Text = "Codes", Color = "Blue", Icon = P.Ticket, Menu = "Codes", Needs = "CodesController" },
	-- 	{ Name = "Index", Widget = "Square", Menu = "Index", Badge = "IndexNew", Needs = "IndexController" },
	-- 	-- A locked feature (keeps its colour, toasts until unlocked), e.g.:
	-- 	-- { Name = "Upgrades", Widget = "Square", Text = "Upgrades", Color = "Green", Icon = P.Upgrades, Menu = "Upgrades", Lock = "Upgrades" },
	-- } },
	Buttons = { Left = {} },
	-- A right-edge offer column (grow Groups.Right, add it to Touch), e.g. a pass that becomes a switch:
	-- Right = { { Name = "AutoPlay", Widget = "Offer", Text = "AUTO PLAY", Color = "Blue", Price = "PassAuto", Buy = "PassAuto",
	--     Owned = { Attribute = "PassAuto", Event = "AutoToggle", On = "AUTO PLAY: ON", Off = "AUTO PLAY: OFF" }, Box = ... } },
	PriceText = "ONLY %s", -- an Offer / Gift button's price line (%s = the Robux price; both shipped games)
	OfferIconScale = 0.62, -- Offer art at this share of the pack size so the text reads over it (Log Rolling 2026-10-18: "icons a bit smaller")

	-- Locks: unlocked once player attribute Attribute >= Min (the server mirrors it). Locked %d = Min.
	Locks = {
		Upgrades = { Attribute = "Rebirths", Min = 1, Locked = "Rebirth %d time to unlock Upgrades!", Unlocked = "Upgrades unlocked!" },
	},

	-- Bottom-left stats: the main currencies only, directly over the big cash ("+" opens the shop on Tab).
	-- Text = UiPackConfig.Text gradient; Format? = e.g. "%s gems"; Max? = an attribute holding a cap, shown as
	-- "value / max" (a backpack: { Attribute = "CarryCount", Max = "CarryMax" }); Money? = formatted as cash;
	-- Float? = every gain floats "+N" right of the row; Plus? = { Menu, Tab?, Color, Size } a small "+" on the icon
	-- (Steal A Halloween Egg: { Menu = "Shop", Tab = "Speed", Color = "Orange", Size = 0.5 }). The server must mirror
	-- Attribute (DataConfig.Attributes / DataService.AddAttribute). A game whose cash is a Money + Float stat row sets
	-- Cash = nil (one big number per currency, never both).
	Stats = {
		-- e.g. { Name = "Gems", Attribute = "Gems", Icon = icon("Gem"), Text = "Blue", Box = at(0, 0, 0.55, 0.41) },
		-- Dark Fantasy 3: gold from crypt loot (DataConfig.Currency); every pickup floats "+N".
		{ Name = "Gold", Attribute = "Gold", Icon = icon("CoinStack"), Text = "Gold", Float = true, Box = at(0, 0.59, 0.55, 0.41) },
	},
	-- Off by default (no default HUD): when asked, e.g.
	-- Cash = { Attribute = "Cash", Menu = "Shop", Tab = "Cash", Box = at(0, 0.42, 0.64, 0.58) }, -- ~0.08 of the screen height
	-- HideWhen (any stat row or Cash): hidden while that player attribute is true (e.g. a run-only currency in a lobby,
	-- Find the Rubber Duck: HideWhen = "InLobby").
	Cash = nil,
	-- A stat icon's side = this x its number's rendered text height, so icon and number scale together on every screen
	-- (Log Rolling 2026-10-18, "same size, trophies too large"; nil = the pack row's own icon size).
	StatIcon = 1.15,

	-- While any menu window is open these groups slide off their edge (standing rule: windows never sit over HUD buttons).
	HideOnMenu = { Groups = { Left = -1, Right = 1 }, Time = 0.22 }, -- group -> direction (-1 off left, 1 off right)
	Count = 0.45, -- seconds: values count to their new number instead of jumping (the first value after load snaps)
	Float = { Rise = 0.035, Time = 1.1, Jitter = 0.5, Tilt = 10, Gap = 8 }, -- "+$N" pops RIGHT of the cash row and rises
	Hold = 2, -- max seconds a stat waits for a claim's flying icons before it counts up anyway (ClientState "StatHold")

	-- Bottom-right timer chips (right to left), each shown only while its attribute (a server-time "until"
	-- timestamp) is ahead: { Name, Attribute, Icon, Text ("%s" = the clock), Gradient?, Menu?, Tab?, Size }.
	-- e.g. { Name = "Boost", Attribute = "Boost2xUntil", Icon = icon("Boost"), Text = "2x %s", Menu = "Shop", Tab = "Boosts",
	--        Size = UDim2.fromScale(0.19, 1) }
	Status = { Gap = 0.02, Refresh = 0.25, Chips = {} },
}
